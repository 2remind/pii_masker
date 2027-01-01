"""한글(.hwpx): OWPML XML 을 직접 고칩니다."""
import copy
import io
import re

from PIL import Image

from core.data import has_surname
from core.model import Cell, Document, TextUnit
from handlers.base import UNREADABLE_NOTICE, BaseHandler, HandlerError
from handlers.xmlzip import (HidingSweeper, Package, Segments, child, children, hide, iter_local,
                             local, sibling_tag, sweep_tree, tree_strings)

# <hp:t> 안에서 글자 구실을 하는 요소
_SPECIAL = {"tab": "\t", "lineBreak": "\n", "nbSpace": " ", "fwSpace": "　",
            "hyphen": "-"}
_INFO_META = {"creator", "lastsaveby", "subject", "description", "keyword", "keywords"}


def _number(value, default, minimum):
    """표 속성의 숫자. 비었거나 숫자가 아니면 default, minimum 보다 작으면 minimum."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(number, minimum)


def _paragraph_of(element):
    parent = element.getparent()
    while parent is not None and local(parent) != "p":
        parent = parent.getparent()
    return parent


def _text_runs(paragraph):
    """(run, t) 목록 — 이 문단에 직접 속한 글자만."""
    return [(run, t) for run in children(paragraph, "run") for t in children(run, "t")]


def _segments(paragraph):
    segments = Segments()
    for _, t in _text_runs(paragraph):
        segments.add(t, "text")
        for node in t:
            if local(node) in _SPECIAL:
                segments.add(node, None, _SPECIAL[local(node)])
            segments.add(node, "tail")
    return segments


def _segments_of(t):
    return "".join(t.itertext())


def _text_length(t):
    return len(t.text or "") + sum(
        (1 if local(n) in _SPECIAL else 0) + len(n.tail or "") for n in t)


class HwpxHandler(BaseHandler):
    format_name = "한글"

    def extract(self):
        self.package = Package(self.path)
        self._check_encryption()
        self.sections = sorted(
            (n for n in self.package.names
             if re.match(r"Contents/(section|masterpage)\d*\.xml$", n)),
            key=lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)])
        if not self.sections:
            raise HandlerError("한글 문서의 본문을 찾을 수 없습니다.")
        self.document = Document()
        self.targets = {}       # unit id -> (부분, 문단 또는 None, Segments)
        for number, part in enumerate(self.sections, 1):
            root = self.package.xml(part)
            if root is None:
                raise HandlerError("한글 문서의 본문을 해석할 수 없습니다.")
            self._remove_deleted_text(part, root)
            label = f"구역{number}" if "section" in part else "바탕쪽"
            self._read_section(part, root, label)
        self._collect_authors()
        if self.package.has_unreadable():
            self.warn(UNREADABLE_NOTICE)
        if any(n.startswith("BinData/") for n in self.package.names):
            self.warn("그림(사진·서명·도장)과 삽입 개체 안의 내용은 처리하지 않았습니다.")
        if any(n.startswith("Scripts/") for n in self.package.names):
            self.warn("문서 안의 스크립트(매크로)를 확인하세요.")
        return self.document

    def _check_encryption(self):
        manifest = self.package.data.get("META-INF/manifest.xml", b"")
        if b"encryption-data" in manifest:
            raise HandlerError("암호가 걸린 한글 파일은 처리할 수 없습니다.")

    def _remove_deleted_text(self, part, root):
        """변경 내용 추적으로 지운 글자는 파일에 남아 있으므로 없앱니다."""
        if not any(True for _ in iter_local(root, "deleteBegin")):
            return
        depth = 0
        for t in iter_local(root, "t"):
            before = _segments_of(t)
            if depth:
                t.text = None
            for node in list(t):
                if local(node) == "deleteBegin":
                    depth += 1
                elif local(node) == "deleteEnd":
                    depth = max(depth - 1, 0)
                if depth:
                    node.tail = None
                    if local(node) in _SPECIAL:
                        t.remove(node)
            paragraph = _paragraph_of(t)
            if paragraph is not None and _segments_of(t) != before:
                self._drop_layout(paragraph)
        self.package.touch(part)
        self.warn("변경 내용 추적으로 삭제한 글자를 파일에서 제거했습니다.")

    @staticmethod
    def _drop_layout(paragraph):
        for node in children(paragraph, "linesegarray"):
            paragraph.remove(node)

    def _read_section(self, part, root, label):
        ids = {}
        for index, paragraph in enumerate(iter_local(root, "p"), 1):
            segments = _segments(paragraph)
            if segments.text.strip():
                uid = f"{part}:p{index}"
                self.document.add_unit(TextUnit(uid, segments.text, f"{label} 문단{index}"))
                self.targets[uid] = (part, paragraph, segments)
                ids[paragraph] = uid
        for number, table in enumerate(iter_local(root, "tbl"), 1):
            cells = []
            for row_index, row in enumerate(children(table, "tr")):
                for col_index, cell in enumerate(children(row, "tc")):
                    address, span = child(cell, "cellAddr"), child(cell, "cellSpan")
                    row_no, col_no, rows, cols = row_index, col_index, 1, 1
                    if address is not None:
                        row_no = _number(address.get("rowAddr"), row_index, 0)
                        col_no = _number(address.get("colAddr"), col_index, 0)
                    if span is not None:
                        rows = _number(span.get("rowSpan"), 1, 1)
                        cols = _number(span.get("colSpan"), 1, 1)
                    holder = child(cell, "subList")
                    units = [ids[p] for p in (children(holder, "p") if holder is not None else [])
                             if p in ids]
                    cells.append(Cell(row_no, col_no, units, rows, cols))
                    for uid in units:
                        self.document.units[uid].location = (
                            f"{label} 표{number} ({row_no + 1}행 {col_no + 1}열)")
            self.document.add_grid(f"{label} 표{number}", cells)
        # 누름틀(필드)의 이름과 안내문
        index = 0
        for field in iter_local(root, "fieldBegin"):
            targets = [Segments().add(field, "name")]
            targets += [Segments().add(n, "text") for n in iter_local(field, "stringParam")]
            for segments in targets:
                if segments.text.strip():
                    index += 1
                    uid = f"{part}:f{index}"
                    self.document.add_unit(TextUnit(uid, segments.text, f"{label} 누름틀"))
                    self.targets[uid] = (part, None, segments)

    def _collect_authors(self):
        if not self.options.clean_doc_info:
            return
        root = self.package.xml("Contents/content.hpf")
        for node in (iter_local(root, "meta") if root is not None else []):
            value = (node.text or "").strip()
            if node.get("name") in ("creator", "lastsaveby") \
                    and re.fullmatch(r"[가-힣]{3,4}", value) and has_surname(value):
                self.extra_names.add(value)

    # ───────────────────────── 쓰기 ─────────────────────────
    def apply(self, detections, sweeper):
        sweeper = HidingSweeper(sweeper)
        by_unit = {}
        for d in detections:
            if d.selected:
                by_unit.setdefault(d.unit_id, []).append(d)
        self.header = self.package.xml("Contents/header.xml")
        self._black = {}
        shading = {}            # 문단 -> 최종 글자 위치의 가릴 범위
        for uid, items in by_unit.items():
            part, paragraph, segments = self.targets[uid]
            segments.replace([(d.start, d.end, hide(d.replacement)) for d in items])
            self.package.touch(part)
            if paragraph is None:
                continue
            self._drop_layout(paragraph)
            shift = 0
            for d in sorted(items, key=lambda d: d.start):
                start = d.start + shift
                if d.method == "mask":
                    shading.setdefault((part, paragraph), []).append(
                        (start, start + len(d.replacement)))
                shift += len(d.replacement) - (d.end - d.start)
        for (part, paragraph), ranges in shading.items():
            self._shade(paragraph, ranges)
        if self.options.clean_doc_info:
            self._clean_doc_info()
        self._sweep(sweeper)
        self.package.reveal()
        self._rebuild_preview()

    def _black_style(self, base):
        """base 글자 모양에 검은 음영을 더한 새 모양의 번호."""
        if base not in self._black:
            holder = next(iter_local(self.header, "charProperties"), None) \
                if self.header is not None else None
            if holder is None:
                return base
            styles = children(holder, "charPr")
            source = next((s for s in styles if s.get("id") == base), None)
            if source is None:
                return base
            new = copy.deepcopy(source)
            new_id = str(max(int(s.get("id", 0)) for s in styles) + 1)
            new.set("id", new_id)
            new.set("shadeColor", "#000000")
            new.set("textColor", "#000000")
            holder.append(new)
            holder.set("itemCnt", str(len(children(holder, "charPr"))))
            self.package.touch("Contents/header.xml")
            self._black[base] = new_id
        return self._black[base]

    def _shade(self, paragraph, ranges):
        """가린 글자만 검은 음영이 되도록 run 을 나눕니다."""
        offset = 0
        for run in children(paragraph, "run"):
            groups = []         # [(가림 여부, [자식 요소])]

            def put(masked, node):
                if not groups or groups[-1][0] != masked:
                    groups.append((masked, []))
                groups[-1][1].append(node)

            for node in list(run):
                if local(node) != "t":
                    put(False, node)
                    continue
                length = _text_length(node)
                local_ranges = [(max(a - offset, 0), min(b - offset, length))
                                for a, b in ranges if a < offset + length and b > offset]
                offset += length
                if not local_ranges:
                    put(False, node)
                    continue
                for masked, piece in self._split_text(node, local_ranges):
                    put(masked, piece)
            if not any(masked for masked, _ in groups):
                continue
            base = run.get("charPrIDRef", "0")
            for masked, nodes in groups:
                new = run.makeelement(run.tag, dict(run.attrib))
                if masked:
                    new.set("charPrIDRef", self._black_style(base))
                for node in nodes:
                    new.append(node)
                run.addprevious(new)
            paragraph.remove(run)

    @staticmethod
    def _split_text(t, ranges):
        """<hp:t> 하나를 (가림 여부, <hp:t>) 조각들로."""
        tokens = [("text", t.text or "")]
        for node in t:
            tail, node.tail = node.tail or "", None
            tokens += [("node", node), ("text", tail)]
        inside = lambda position: any(a <= position < b for a, b in ranges)
        pieces = []             # [(가림 여부, [토큰])]

        def put(masked, kind, value):
            if not pieces or pieces[-1][0] != masked:
                pieces.append((masked, []))
            pieces[-1][1].append((kind, value))

        position = 0
        for kind, value in tokens:
            if kind == "node":
                special = local(value) in _SPECIAL
                put(inside(position) if special else
                    (pieces[-1][0] if pieces else False), "node", value)
                position += 1 if special else 0
                continue
            start = 0
            for index in range(1, len(value) + 1):
                if index == len(value) or inside(position + index) != inside(position + start):
                    put(inside(position + start), "text", value[start:index])
                    start = index
            position += len(value)
        result = []
        for masked, content in pieces:
            new = t.makeelement(t.tag, dict(t.attrib))
            last = None
            for kind, value in content:
                if kind == "node":
                    new.append(value)
                    last = value
                elif last is None:
                    new.text = (new.text or "") + value
                else:
                    last.tail = (last.tail or "") + value
            result.append((masked, new))
        return result

    def _clean_doc_info(self):
        root = self.package.xml("Contents/content.hpf")
        if root is not None:
            for node in iter_local(root, "meta"):
                if node.get("name") in _INFO_META:
                    node.text = None
            for node in iter_local(root, "title"):
                node.text = None
            self.package.touch("Contents/content.hpf")
        if self.header is not None:
            for node in iter_local(self.header, "trackChangeAuthor"):
                node.set("name", "작성자")
                self.package.touch("Contents/header.xml")

    def _sweep(self, sweeper):
        # 여러 run 으로 쪼개진 글자는 문단 단위로 먼저 찾습니다.
        for part in self.sections:
            for paragraph in iter_local(self.package.xml(part), "p"):
                segments = _segments(paragraph)
                spans = sweeper.spans(segments.text)
                if spans:
                    segments.replace(spans)
                    self._drop_layout(paragraph)
                    self._shade(paragraph, [(s, s + len(new)) for s, e, new, method in spans
                                            if method == "mask" and len(new) == e - s])
                    self.package.touch(part)
        for part in self.package.xml_names():
            root = self.package.xml(part)
            if root is not None and sweep_tree(root, sweeper):
                self.package.touch(part)

    def _rebuild_preview(self):
        """미리보기에는 첫 쪽의 글자와 화면이 그대로 들어 있어 다시 만듭니다."""
        for name in self.package.names:
            if name.lower() == "preview/prvtext.txt":
                lines = [_segments(p).text for part in self.sections if "section" in part
                         for p in iter_local(self.package.xml(part), "p")]
                text = "\r\n".join(line for line in lines if line.strip())[:2000]
                utf16 = self.package.data[name][:2] in (b"\xff\xfe", b"\xfe\xff")
                self.package.replace(name, text.encode("utf-16" if utf16 else "utf-8"))
            elif name.lower().startswith("preview/prvimage"):
                self.package.replace(name, self._blank_image(self.package.data[name], name))

    @staticmethod
    def _blank_image(data, name):
        try:
            size = Image.open(io.BytesIO(data)).size
        except Exception:
            size = (100, 140)
        extension = name.rsplit(".", 1)[-1].upper()
        buffer = io.BytesIO()
        Image.new("RGB", size, (255, 255, 255)).save(
            buffer, extension if extension in ("PNG", "BMP", "GIF") else "PNG")
        return buffer.getvalue()

    def save(self, out_path):
        self.package.save(out_path, first="mimetype")

    @classmethod
    def strings(cls, path, options):
        package = Package(path)
        for name in package.xml_names():
            root = package.xml(name)
            if root is None:
                yield package.data[name].decode("utf-8", "ignore")
            else:
                yield from tree_strings(root)
        for name in package.names:
            if name.lower() == "preview/prvtext.txt":
                data = package.data[name]
                utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff")
                yield data.decode("utf-16" if utf16 else "utf-8", "ignore")
        reader = cls(path, options)
        yield from (unit.text for unit in reader.extract().units.values())
