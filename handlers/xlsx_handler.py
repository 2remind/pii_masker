"""엑셀(.xlsx, .xlsm): 파일 안의 XML 을 직접 고쳐 서식·그림·차트를 보존합니다."""
import copy
import datetime as dt
import posixpath
import re
from urllib.parse import unquote

from core.data import has_surname
from core.model import Cell, Document, TextUnit
from core.patterns_util import parse_date
from handlers.base import UNREADABLE_NOTICE, BaseHandler, HandlerError
from handlers.xmlzip import (HidingSweeper, Package, Segments, child, children, hide, iter_local,
                             local, show, sibling_tag, sweep_tree, tree_strings)

_DATE_FORMAT_IDS = set(range(14, 18)) | {22} | set(range(27, 37)) | set(range(50, 59))
_REF = re.compile(r"([A-Z]+)(\d+)")
# 수식 안의 칸 참조: (시트!)A1 또는 (시트!)A1:B2
_FORMULA_REF = re.compile(
    r"(?:(?P<sheet>'(?:[^']|'')+'|[^\s'!=+\-*/^&,();:<>{}\"]+)!)?"
    r"(?<![A-Za-z0-9_.])\$?(?P<c1>[A-Z]{1,3})\$?(?P<r1>\d+)"
    r"(?::\$?(?P<c2>[A-Z]{1,3})\$?(?P<r2>\d+))?(?![A-Za-z0-9_.(!\[])")
# 머리글·바닥글의 서식 기호: 글꼴 &"…", 색 &K, 크기 &9, 그 밖의 &L &C &R &P …
_HEADER_CODE = re.compile(r'&"[^"]*"|&K[0-9A-Fa-f]{6}|&\d+|&[A-Za-z&]')
_BLACK = "FF000000"
_REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _column(letters):
    number = 0
    for c in letters:
        number = number * 26 + ord(c) - 64
    return number


def _parse_ref(ref):
    match = _REF.match(ref or "")
    return (int(match.group(2)), _column(match.group(1))) if match else None


def _ref_name(row, col):
    letters = ""
    while col:
        col, rest = divmod(col - 1, 26)
        letters = chr(65 + rest) + letters
    return f"{letters}{row}"


def _text_nodes(element):
    """<si>, <is>, <text> 안의 <t> 들 (윗주 rPh 제외)."""
    for node in element:
        if local(node) == "t":
            yield node
        elif local(node) == "r":
            yield from children(node, "t")


class _NumberCell:
    def __init__(self, element, text, is_date):
        self.element, self.text, self.is_date = element, text, is_date


class XlsxHandler(BaseHandler):
    format_name = "엑셀"

    # ───────────────────────── 읽기 ─────────────────────────
    def extract(self):
        self.package = Package(self.path)
        self.workbook = self.package.xml("xl/workbook.xml")
        if self.workbook is None:
            raise HandlerError("엑셀 통합 문서 구조를 찾을 수 없습니다. (.xlsb 는 지원하지 않습니다)")
        self.document = Document()
        self.targets = {}           # unit id -> (부분 이름, Segments | _NumberCell)
        self.shared_cells = {}      # unit id -> [(시트 부분, 셀 요소)]
        self.shared_places = {}     # unit id -> [시트!칸]
        self.cell_of = {}           # unit id -> (시트 부분, 셀 요소)
        self.sheet_names = {}       # 시트 부분 -> 시트 이름
        self.formula_cells = []
        self.filled = set()         # 값이 있는 칸 (시트 부분, 행, 열)
        self._load_styles()
        shared = self._load_shared_strings()
        for name, part in self._sheets():
            self.sheet_names[part] = name
            self._read_sheet(name, part, shared)
        self._label_shared(shared)
        self._read_other_parts()
        self._collect_authors()
        self._check_binary_parts()
        if self.package.has_unreadable():
            self.warn(UNREADABLE_NOTICE)
        return self.document

    def _add(self, uid, location, part, target, text=None):
        text = target.text if text is None else text
        if text.strip():
            self.document.add_unit(TextUnit(uid, text, location))
            self.targets[uid] = (part, target)
            return True
        return False

    def places(self, detection):
        """공유 문자열은 그것을 쓰는 칸마다."""
        return self.shared_places.get(detection.unit_id) or super().places(detection)

    def _relations(self, part):
        folder, base = posixpath.split(part)
        root = self.package.xml(posixpath.join(folder, "_rels", base + ".rels"))
        result = {}
        for rel in (root if root is not None else []):
            target = rel.get("Target", "")
            if rel.get("TargetMode") != "External":
                target = posixpath.normpath(target.lstrip("/") if target.startswith("/")
                                            else posixpath.join(folder, target))
            result[rel.get("Id")] = target
        return result

    def _sheets(self):
        relations = self._relations("xl/workbook.xml")
        for sheet in iter_local(self.workbook, "sheet"):
            part = relations.get(sheet.get(_REL_ID) or next(
                (v for k, v in sheet.attrib.items() if k.endswith("}id")), None))
            if part in self.package.data:
                yield sheet.get("name", ""), part

    def _load_styles(self):
        self.styles = self.package.xml("xl/styles.xml")
        self.xfs, formats = [], {}
        if self.styles is not None:
            for node in iter_local(self.styles, "numFmt"):
                formats[int(node.get("numFmtId"))] = node.get("formatCode", "")
            holder = child(self.styles, "cellXfs")
            self.xfs = list(holder) if holder is not None else []
        self.formats = formats
        properties = child(self.workbook, "workbookPr")
        old = properties is not None and properties.get("date1904") in ("1", "true")
        self.epoch = dt.date(1904, 1, 1) if old else dt.date(1899, 12, 30)

    def _number_cell(self, cell, raw):
        """숫자 칸을 화면에 보이는 모습에 가깝게. 개인정보가 될 수 없는 값은 None."""
        try:
            number = float(raw)
        except ValueError:
            return None
        style = int(cell.get("s", 0) or 0)
        fmt_id = int(self.xfs[style].get("numFmtId", 0)) if style < len(self.xfs) else 0
        code = self.formats.get(fmt_id, "")
        plain = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", code).lower()
        if fmt_id in _DATE_FORMAT_IDS or re.search(r"[yd]", plain):
            if not 1 <= number < 100000:
                return None
            date = self.epoch + dt.timedelta(days=int(number))
            return _NumberCell(cell, date.isoformat(), True)
        if number != int(number) or number < 0:
            return None
        text = str(int(number))
        zeros = re.sub(r'[\\"]', "", code.split(";")[0])
        if re.fullmatch(r"[0\- ]+", zeros) and zeros.count("0") >= len(text):
            digits = iter(text.zfill(zeros.count("0")))
            text = "".join(next(digits) if c == "0" else c for c in zeros)
        return _NumberCell(cell, text, False)

    def _load_shared_strings(self):
        root = self.package.xml("xl/sharedStrings.xml")
        shared = []
        for si in (children(root, "si") if root is not None else []):
            segments = Segments()
            for node in _text_nodes(si):
                segments.add(node, "text")
            shared.append((si, segments))
        return shared

    def _read_sheet(self, sheet_name, part, shared):
        root = self.package.xml(part)
        if root is None:
            raise HandlerError("시트 내용을 해석할 수 없습니다.")
        spans = {}
        for merge in iter_local(root, "mergeCell"):
            first, _, last = merge.get("ref", "").partition(":")
            a, b = _parse_ref(first), _parse_ref(last)
            if a and b:
                spans[a] = (b[0] - a[0] + 1, b[1] - a[1] + 1)
        grid, row_number = [], 0
        data = child(root, "sheetData")
        for row in (children(data, "row") if data is not None else []):
            row_number = int(row.get("r", row_number + 1))
            col_number = 0
            for cell in children(row, "c"):
                position = _parse_ref(cell.get("r")) or (row_number, col_number + 1)
                col_number = position[1]
                uid = self._read_cell(sheet_name, part, cell, position, shared)
                if uid:
                    rowspan, colspan = spans.get(position, (1, 1))
                    grid.append(Cell(position[0], position[1], [uid], rowspan, colspan))
        # 병합된 라벨 칸의 범위를 지키기 위해 내용이 있는 칸만 표에 넣습니다.
        self.document.add_grid(sheet_name, grid)
        for kind in ("oddHeader", "oddFooter", "evenHeader", "evenFooter",
                     "firstHeader", "firstFooter"):
            for index, node in enumerate(iter_local(root, kind)):
                segments = Segments().add(node, "text")
                # 서식 기호는 같은 길이의 빈칸·줄바꿈으로 가려 글자 위치를 지킵니다.
                plain = _HEADER_CODE.sub(
                    lambda m: ("\n" if m.group()[1] in "LCR" else " ")
                    + " " * (len(m.group()) - 1), segments.text)
                self._add(f"{part}:{kind}{index}", f"{sheet_name} 머리글·바닥글", part,
                          segments, plain)
        for index, node in enumerate(iter_local(root, "hyperlink")):
            self._add(f"{part}:link{index}", f"{sheet_name}!{node.get('ref')} 링크", part,
                      Segments().add(node, "display"))

    def _read_cell(self, sheet_name, part, cell, position, shared):
        kind = cell.get("t", "n")
        value = child(cell, "v")
        formula = child(cell, "f")
        if formula is not None:
            self.formula_cells.append((part, cell))
        location = f"{sheet_name}!{_ref_name(*position)}"
        if value is not None or child(cell, "is") is not None:
            self.filled.add((part, *position))
        if kind == "s" and value is not None:
            index = int(value.text)
            if index >= len(shared):
                return None
            uid = f"ss{index}"
            if uid not in self.document.units:
                if not self._add(uid, location, "xl/sharedStrings.xml", shared[index][1]):
                    return None
            self.shared_cells.setdefault(uid, []).append((part, cell))
            self.shared_places.setdefault(uid, []).append(location)
            return uid
        uid = f"{part}!{_ref_name(*position)}"
        if kind == "inlineStr":
            holder = child(cell, "is")
            if holder is None:
                return None
            segments = Segments()
            for node in _text_nodes(holder):
                segments.add(node, "text")
            target = segments
        elif value is None or not value.text:
            return None
        elif kind == "str":
            target = Segments().add(value, "text")
        elif kind == "n":
            target = self._number_cell(cell, value.text)
            if target is None:
                return None
        else:
            return None
        if not self._add(uid, location, part, target):
            return None
        self.cell_of[uid] = (part, cell)
        return uid

    def _label_shared(self, shared):
        """어느 칸에서도 쓰지 않는 공유 문자열도 검사합니다."""
        for index, (_, segments) in enumerate(shared):
            if f"ss{index}" not in self.document.units:
                self._add(f"ss{index}", "사용하지 않는 문자열", "xl/sharedStrings.xml", segments)

    def _read_other_parts(self):
        for part in self.package.xml_names():
            root = None
            if re.match(r"xl/comments[^/]*\.xml$|xl/.*/comment[^/]*\.xml$", part):
                root = self.package.xml(part)
                for index, node in enumerate(iter_local(root, "comment")
                                             if root is not None else []):
                    text = child(node, "text")
                    segments = Segments()
                    for t in (_text_nodes(text) if text is not None else []):
                        segments.add(t, "text")
                    self._add(f"{part}:{index}", f"메모 {node.get('ref', '')}", part, segments)
            elif part.startswith("xl/threadedComments/"):
                root = self.package.xml(part)
                for index, node in enumerate(iter_local(root, "text")
                                             if root is not None else []):
                    self._add(f"{part}:{index}", "스레드 메모", part,
                              Segments().add(node, "text"))
            elif re.match(r"xl/(drawings|charts|diagrams)/[^/]+\.xml$", part):
                self._read_drawing(part)
            elif re.match(r"xl/pivotCache/pivotCacheDefinition[^/]*\.xml$", part):
                self._read_pivot(part)
            elif part.startswith("xl/externalLinks/") and part.endswith(".xml"):
                root = self.package.xml(part)
                for index, node in enumerate(iter_local(root, "v") if root is not None else []):
                    self._add(f"{part}:{index}", "외부 연결 저장값", part,
                              Segments().add(node, "text"))
            elif part.startswith("xl/") and part.endswith(".rels"):
                root = self.package.xml(part)
                for index, node in enumerate(root if root is not None else []):
                    target = node.get("Target", "")
                    if node.get("TargetMode") == "External" \
                            and target.lower().startswith(("mailto:", "tel:")):
                        text = unquote(target.split(":", 1)[1])
                        self.document.add_unit(TextUnit(f"{part}:{index}", text, "하이퍼링크"))
                        self.targets[f"{part}:{index}"] = (part, node)

    def _read_drawing(self, part):
        root = self.package.xml(part)
        if root is None:
            return
        where = "차트" if "/charts/" in part else "도형·글상자"
        for index, paragraph in enumerate(iter_local(root, "p")):
            segments = Segments()
            for node in iter_local(paragraph, "t"):
                segments.add(node, "text")
            self._add(f"{part}:p{index}", where, part, segments)
        index = 0
        for cache in iter_local(root, "strCache", "strLit"):
            for node in iter_local(cache, "v"):
                self._add(f"{part}:v{index}", "차트 저장값", part, Segments().add(node, "text"))
                index += 1

    def _read_pivot(self, part):
        """피벗 원본 복사본의 항목을 '머리글 아래 열' 형태의 표로 봅니다."""
        root = self.package.xml(part)
        if root is None:
            return
        grid = []
        for col, field in enumerate(iter_local(root, "cacheField"), 1):
            uid = f"{part}:f{col}"
            if self._add(uid, "피벗 캐시", part, Segments().add(field, "name")):
                grid.append(Cell(1, col, [uid]))
            items = child(field, "sharedItems")
            for row, item in enumerate(items if items is not None else [], 2):
                uid = f"{part}:f{col}i{row}"
                if self._add(uid, "피벗 캐시", part, Segments().add(item, "v")):
                    grid.append(Cell(row, col, [uid]))
        self.document.add_grid("피벗 캐시", grid)

    def _collect_authors(self):
        authors = []
        for part in self.package.xml_names():
            root = self.package.xml(part) if (
                "comment" in part.lower() or part.startswith(("xl/persons/", "docProps/"))
            ) else None
            if root is None:
                continue
            authors += [n.text for n in iter_local(
                root, "author", "creator", "lastModifiedBy", "Manager")]
            authors += [n.get("displayName") for n in iter_local(root, "person")]
        if self.options.clean_doc_info:
            self.extra_names |= {a.strip() for a in authors
                                 if a and re.fullmatch(r"\s*[가-힣]{3,4}\s*", a)
                                 and has_surname(a.strip())}

    def _check_binary_parts(self):
        names = self.package.names
        if any(n.endswith("vbaProject.bin") for n in names):
            self.warn("매크로(VBA) 안의 내용은 검사·처리하지 않습니다.")
        if any(n.startswith("xl/media/") for n in names):
            self.warn("그림 안의 글자·사진은 처리하지 않았습니다.")
        if any(n.startswith("xl/embeddings/") for n in names):
            self.warn("삽입된 개체(다른 문서) 안의 내용은 처리하지 않았습니다.")

    # ───────────────────────── 쓰기 ─────────────────────────
    def apply(self, detections, sweeper):
        sweeper = HidingSweeper(sweeper)
        by_unit = {}
        for d in detections:
            if d.selected:
                by_unit.setdefault(d.unit_id, []).append(d)
        self._black_cache = {}
        frozen = self._freeze_formulas(by_unit)
        for uid, items in by_unit.items():
            part, target = self.targets[uid]
            spans = [(d.start, d.end, hide(d.replacement)) for d in items]
            text = self.document.units[uid].text
            whole = self._fully_masked(text, items)
            if isinstance(target, _NumberCell):
                self._write_number(target, text, spans)
            elif isinstance(target, Segments):
                target.replace(spans)
                if uid.startswith("ss"):
                    self._drop_phonetics(target)
            else:   # 하이퍼링크 관계
                target.set("Target", "mailto:removed@example.com")
            self.package.touch(part)
            if whole:
                cells = self.shared_cells.get(uid) or (
                    [self.cell_of[uid]] if uid in self.cell_of else [])
                for cell_part, cell in cells:
                    self._paint_black(cell_part, cell)
        for part, cell in frozen:
            value = child(cell, "v")
            if cell.get("t") == "str":
                self._set_inline(cell, (value.text or "") if value is not None else "")
        if by_unit:
            self._reset_formulas()
        self._reset_pivot_records(bool(by_unit))
        if self.options.clean_doc_info:
            self._clean_doc_info()
        if by_unit:
            self._normalize_pivot_items(by_unit, sweeper)
        self._rename_sheets(sweeper)
        self._sweep(sweeper)
        self.package.reveal()
        self._unique_pivot_items()
        self._match_table_headers()
        self._remove_thumbnail()

    def _freeze_formulas(self, by_unit):
        """다시 계산하면 원문이 되살아날 수 있는 수식은 수식을 없애고 값으로 바꿉니다.
        바뀌는 칸만 참조하는 수식은 그대로 둡니다. 반환: 수식을 없앤 (시트 부분, 칸) 목록"""
        detected = []
        for uid in by_unit:
            detected += self.shared_cells.get(uid) or (
                [self.cell_of[uid]] if uid in self.cell_of else [])
        changed = {(part, *_parse_ref(cell.get("r")))
                   for part, cell in detected if _parse_ref(cell.get("r"))}
        unsafe, groups = [], set()
        for part, cell in detected:
            formula = child(cell, "f")
            if formula is None:
                continue
            if not self._depends_only_on(part, formula.text, changed):
                unsafe.append((part, cell))
                if formula.get("t") == "shared":
                    groups.add((part, formula.get("si")))
        # 공유 수식은 기준 칸이 없어지면 나머지가 깨지므로 묶음 전체를 값으로 바꿉니다.
        for part, cell in self.formula_cells:
            formula = child(cell, "f")
            if formula is not None and formula.get("t") == "shared"                     and (part, formula.get("si")) in groups                     and (part, cell) not in unsafe:
                unsafe.append((part, cell))
        for part, cell in unsafe:
            cell.remove(child(cell, "f"))
            self.package.touch(part)
        if unsafe:
            self.formula_cells = [(p, c) for p, c in self.formula_cells
                                  if child(c, "f") is not None]
            self._remove_calc_chain()
            self.warn("개인정보가 나오는 수식 일부는 값으로 바꿨습니다.")
        return unsafe

    def _remove_calc_chain(self):
        """없어진 수식이 계산 순서 목록에 남으면 엑셀이 파일을 열지 못합니다. (엑셀이 다시 만듭니다)"""
        if "xl/calcChain.xml" not in self.package.data:
            return
        self.package.remove("xl/calcChain.xml")
        for part, attribute in (("[Content_Types].xml", "PartName"),
                                ("xl/_rels/workbook.xml.rels", "Target")):
            root = self.package.xml(part)
            for node in list(root if root is not None else []):
                if node.get(attribute, "").endswith("calcChain.xml"):
                    root.remove(node)
                    self.package.touch(part)

    def _depends_only_on(self, part, formula, changed):
        """수식이 참조하는 값 있는 칸이 모두 바뀌는 칸이면 True."""
        if not formula:
            return False
        text = re.sub(r'"(?:[^"]|"")*"', " ", formula)
        references = list(_FORMULA_REF.finditer(text))
        rest = _FORMULA_REF.sub(" ", text)
        rest = re.sub(r"[A-Za-z_][\w.]*\(|\b(?:TRUE|FALSE)\b", " ", rest)
        if not references or re.search(r"[A-Za-z_가-힣\[]", rest):
            return False    # 상수 수식이거나 이름·열 전체·외부 참조가 있음
        parts = {name: sheet for sheet, name in self.sheet_names.items()}
        used = False
        for match in references:
            sheet = match.group("sheet")
            target = part if sheet is None else parts.get(sheet.strip("'").replace("''", "'"))
            if target is None:
                return False
            first = (int(match.group("r1")), _column(match.group("c1")))
            last = (int(match.group("r2")), _column(match.group("c2")))                 if match.group("c2") else first
            if (last[0] - first[0] + 1) * (last[1] - first[1] + 1) > 10000:
                return False
            for row in range(first[0], last[0] + 1):
                for col in range(first[1], last[1] + 1):
                    if (target, row, col) in changed:
                        used = True
                    elif (target, row, col) in self.filled:
                        return False
        return used

    @staticmethod
    def _fully_masked(text, items):
        if any(d.method != "mask" for d in items):
            return False
        covered = {i for d in items for i in range(d.start, d.end)}
        return all(i in covered or c.isspace() for i, c in enumerate(text))

    @staticmethod
    def _drop_phonetics(segments):
        for element, _, _ in segments.parts:
            si = element.getparent()
            if local(si) == "r":
                si = si.getparent()
            for node in children(si, "rPh") + children(si, "phoneticPr"):
                si.remove(node)

    def _write_number(self, target, text, spans):
        for start, end, new in sorted(spans, reverse=True):
            text = text[:start] + new + text[end:]
        cell = target.element
        value = child(cell, "v")
        formula = child(cell, "f")
        if formula is not None:
            return      # 저장값은 _reset_formulas 에서 지웁니다.
        if target.is_date:
            date = parse_date(show(text))
            if date:
                value.text = hide(str((date - self.epoch).days))
                return
        elif re.fullmatch(r"[1-9]\d{0,14}", show(text)):
            value.text = hide(show(text))
            return
        self._set_inline(cell, text)

    def _append_style(self, holder_name, element):
        holder = child(self.styles, holder_name)
        holder.append(element)
        holder.set("count", str(len(holder)))
        return len(holder) - 1

    def _black_style(self, base):
        if base not in self._black_cache:
            xfs = child(self.styles, "cellXfs")
            xf = copy.deepcopy(xfs[base if base < len(xfs) else 0])
            fills, fonts = child(self.styles, "fills"), child(self.styles, "fonts")
            fill = fills.makeelement(sibling_tag(fills, "fill"), {})
            pattern = fill.makeelement(sibling_tag(fills, "patternFill"), {"patternType": "solid"})
            for tag in ("fgColor", "bgColor"):
                pattern.append(pattern.makeelement(sibling_tag(fills, tag), {"rgb": _BLACK}))
            fill.append(pattern)
            font = copy.deepcopy(fonts[int(xf.get("fontId", 0))])
            color = child(font, "color")
            if color is None:
                color = font.makeelement(sibling_tag(font, "color"), {})
                # 글꼴 요소의 순서 규칙: color 는 sz 앞
                size = child(font, "sz")
                if size is not None:
                    size.addprevious(color)
                else:
                    font.append(color)
            color.attrib.clear()
            color.set("rgb", _BLACK)
            xf.set("fillId", str(self._append_style("fills", fill)))
            xf.set("fontId", str(self._append_style("fonts", font)))
            xf.set("applyFill", "1")
            xf.set("applyFont", "1")
            self._black_cache[base] = self._append_style("cellXfs", xf)
        return self._black_cache[base]

    def _paint_black(self, part, cell):
        if self.styles is None or any(child(self.styles, n) is None
                                      for n in ("cellXfs", "fills", "fonts")):
            return
        cell.set("s", str(self._black_style(int(cell.get("s", 0) or 0))))
        self.package.touch(part)
        self.package.touch("xl/styles.xml")

    def _reset_formulas(self):
        """수식의 저장값에는 개인정보가 남을 수 있으므로 모두 지우고 다시 계산시킵니다."""
        if not self.formula_cells:
            return
        for part, cell in self.formula_cells:
            value = child(cell, "v")
            if value is not None:
                cell.remove(value)
                if cell.get("t") in ("str", "b", "e", "s", "n"):
                    del cell.attrib["t"]
                self.package.touch(part)
        calc = child(self.workbook, "calcPr")
        if calc is None:
            calc = self.workbook.makeelement(sibling_tag(self.workbook, "calcPr"), {})
            anchor = child(self.workbook, "definedNames")
            if anchor is None:
                anchor = child(self.workbook, "sheets")
            anchor.addnext(calc)
        calc.set("fullCalcOnLoad", "1")
        self.package.touch("xl/workbook.xml")
        self.warn("수식의 저장값을 지웠습니다. 엑셀에서 열면 다시 계산되며, "
                  "가린 칸을 참조하는 수식은 #VALUE! 가 될 수 있습니다.")

    def _reset_pivot_records(self, changed):
        if not changed:
            return
        for part in self.package.xml_names():
            if not part.startswith("xl/pivotCache/"):
                continue
            root = self.package.xml(part)
            if root is None:
                continue
            if local(root) == "pivotCacheRecords":
                for node in list(root):
                    root.remove(node)
                root.set("count", "0")
                self.warn("피벗 테이블의 원본 복사본을 비웠습니다. 열 때 새로 고침됩니다.")
            elif local(root) == "pivotCacheDefinition":
                root.set("refreshOnLoad", "1")
            self.package.touch(part)

    def _clean_doc_info(self):
        for part in self.package.xml_names():
            root = None
            if part in ("docProps/core.xml", "docProps/app.xml", "docProps/custom.xml"):
                root = self.package.xml(part)
            elif "comment" in part.lower() or part.startswith("xl/persons/"):
                root = self.package.xml(part)
            if root is None:
                continue
            if part == "docProps/custom.xml":
                for node in list(root):
                    root.remove(node)
            for node in iter_local(root, "creator", "lastModifiedBy", "title", "subject",
                                   "description", "keywords", "category", "contentStatus",
                                   "Company", "Manager", "HyperlinkBase"):
                if part.startswith("docProps/"):
                    node.text = None
            for node in iter_local(root, "author"):
                # 'tc={번호}' 는 스레드 메모와 연결하는 열쇠라 그대로 둡니다.
                if not (node.text or "").startswith("tc="):
                    node.text = "작성자"
            for node in iter_local(root, "person"):
                node.set("displayName", "작성자")
                if node.get("userId") is not None:
                    node.set("userId", "")
                if node.get("providerId") is not None:
                    node.set("providerId", "None")
            self.package.touch(part)

    def _rename_sheets(self, sweeper):
        """시트 이름의 개인정보를 바꾸고 수식의 참조도 함께 고칩니다."""
        sheets = list(iter_local(self.workbook, "sheet"))
        taken = {s.get("name", "").lower() for s in sheets}
        renames = {}
        for sheet in sheets:
            old = sheet.get("name", "")
            new = re.sub(r"[\[\]:*?/\\]", "○", show(sweeper.text(old)))[:31]
            if new == old:
                continue
            candidate, number = new, 1
            while candidate.lower() in taken:
                number += 1
                candidate = f"{new[:27]}({number})"
            taken.add(candidate.lower())
            sheet.set("name", hide(candidate))
            renames[old] = hide(candidate)
        if not renames:
            return
        self.package.touch("xl/workbook.xml")

        def rewrite(text):
            for old, new in renames.items():
                quoted = old.replace("'", "''")
                text = text.replace(f"'{quoted}'!", f"'{new}'!")
                text = re.sub(rf"(?<![\w'\]]){re.escape(old)}!", lambda _: f"'{new}'!", text)
            return text

        for part in self.package.xml_names():
            root = self.package.xml(part)
            if root is None:
                continue
            for node in root.iter():
                if not isinstance(node.tag, str):
                    continue
                if local(node) in ("f", "definedName", "formula", "formula1", "formula2",
                                   "TitlesOfParts", "lpstr") and node.text:
                    new = renames.get(node.text, rewrite(node.text))
                    if new != node.text:
                        node.text = new
                        self.package.touch(part)
                for key in ("location", "sheet"):
                    value = node.get(key)
                    if value:
                        new = renames.get(value, rewrite(value))
                        if new != value:
                            node.set(key, new)
                            self.package.touch(part)

    def _sweep(self, sweeper):
        """수식 글자, 유효성 목록, 정의된 이름 등 남은 곳을 모두 바꿉니다."""
        shared_index = lambda e: local(e) == "v" and e.getparent() is not None \
            and e.getparent().get("t") == "s"
        for part in self.package.xml_names():
            root = self.package.xml(part)
            if root is None:
                continue
            if part.endswith(".rels"):
                for node in root:
                    target = node.get("Target", "")
                    if node.get("TargetMode") == "External" \
                            and sweeper.find(unquote(target)):
                        node.set("Target", "mailto:removed@example.com")
                        self.package.touch(part)
                continue
            if sweep_tree(root, sweeper, skip=shared_index):
                self.package.touch(part)

    @staticmethod
    def _make_unique(name, taken):
        """엑셀은 대소문자를 가리지 않고 이름이 겹치면 안 됩니다."""
        candidate, number = name, 1
        while candidate.lower() in taken:
            number += 1
            candidate = f"{name}{number}"
        taken.add(candidate.lower())
        return candidate

    def _normalize_pivot_items(self, by_unit, sweeper):
        """피벗 항목은 형식 규칙이 엄격합니다. 개인정보가 있던 열은 모두 글자 항목으로 바꾸고,
        항목이 없는 열의 최솟값·최댓값(원문일 수 있음)은 지웁니다."""
        detected = {self.targets[uid][1].parts[0][0] for uid in by_unit
                    if isinstance(self.targets[uid][1], Segments)}
        for part in self.package.xml_names():
            if not part.startswith("xl/pivotCache/"):
                continue
            root = self.package.xml(part)
            for holder in (iter_local(root, "sharedItems") if root is not None else []):
                items = list(holder)
                if not items:
                    if holder.attrib:
                        holder.attrib.clear()
                        self.package.touch(part)
                    continue
                if not any(item in detected or sweeper.find(item.get("v", ""))
                           for item in items):
                    continue
                for item in items:
                    if local(item) == "m":      # 빈 항목
                        continue
                    item.tag = sibling_tag(item, "s")
                    item.set("v", re.sub(r"T00:00:00$", "", item.get("v", "")))
                count = holder.get("count")
                holder.attrib.clear()
                if count:
                    holder.set("count", count)
                if any(local(item) == "m" for item in items):
                    holder.set("containsBlank", "1")
                self.package.touch(part)

    def _unique_pivot_items(self):
        for part in self.package.xml_names():
            if not part.startswith("xl/pivotCache/"):
                continue
            root = self.package.xml(part)
            for holder in (iter_local(root, "sharedItems", "groupItems")
                           if root is not None else []):
                taken = set()
                for item in children(holder, "s"):
                    old = item.get("v", "")
                    new = self._make_unique(old, taken)
                    if new != old:
                        item.set("v", new)
                        self.package.touch(part)

    def _match_table_headers(self):
        """표의 열 이름은 겹치지 않아야 하고 머리글 칸의 글자와 같아야 합니다."""
        shared = self.package.xml("xl/sharedStrings.xml")
        items = children(shared, "si") if shared is not None else []
        for sheet_part in self.sheet_names:
            for table_part in self._relations(sheet_part).values():
                root = self.package.xml(table_part) if "/tables/" in table_part else None
                if root is None or root.get("headerRowCount") == "0":
                    continue
                first = _parse_ref(root.get("ref", ""))
                if not first:
                    continue
                sheet = self.package.xml(sheet_part)
                cells = {c.get("r"): c for c in iter_local(sheet, "c")}
                taken = set()
                for offset, column in enumerate(iter_local(root, "tableColumn")):
                    cell = cells.get(_ref_name(first[0], first[1] + offset))
                    if cell is None:
                        continue
                    current = self._cell_text(cell, items)
                    new = self._make_unique(current or column.get("name", ""), taken)
                    if new != column.get("name"):
                        column.set("name", new)
                        self.package.touch(table_part)
                    if new != current:
                        self._set_inline(cell, new)
                        self.package.touch(sheet_part)

    @staticmethod
    def _cell_text(cell, shared_items):
        value = child(cell, "v")
        if cell.get("t") == "s" and value is not None:
            index = int(value.text)
            holder = shared_items[index] if index < len(shared_items) else None
        elif cell.get("t") == "inlineStr":
            holder = child(cell, "is")
        else:
            return value.text if value is not None else ""
        if holder is None:
            return ""
        return "".join(t.text or "" for t in _text_nodes(holder))

    @staticmethod
    def _set_inline(cell, text):
        for node in list(cell):
            if local(node) in ("v", "is", "f"):
                cell.remove(node)
        cell.set("t", "inlineStr")
        holder = cell.makeelement(sibling_tag(cell, "is"), {})
        node = holder.makeelement(sibling_tag(cell, "t"), {})
        node.text = text
        holder.append(node)
        cell.insert(0, holder)

    def _remove_thumbnail(self):
        thumbnails = [n for n in self.package.names if n.startswith("docProps/thumbnail")]
        if not thumbnails:
            return
        for name in thumbnails:
            self.package.remove(name)
        root = self.package.xml("_rels/.rels")
        for node in list(root if root is not None else []):
            if "thumbnail" in node.get("Target", ""):
                root.remove(node)
                self.package.touch("_rels/.rels")

    def save(self, out_path):
        self.package.save(out_path)

    @classmethod
    def strings(cls, path, options):
        package = Package(path)
        for name in package.xml_names():
            root = package.xml(name)
            if root is None:
                yield package.data[name].decode("utf-8", "ignore")
                continue
            if name.endswith(".rels"):
                yield from (unquote(node.get("Target", "")) for node in root)
                continue
            yield from tree_strings(root)
        reader = cls(path, options)
        yield from (unit.text for unit in reader.extract().units.values())
