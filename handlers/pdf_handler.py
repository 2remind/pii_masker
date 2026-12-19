"""PDF: 글자 좌표를 찾아 영구 삭제(redaction)합니다. 가명·부분 가리기는 지원하지 않습니다."""
import inspect
import re

import pymupdf
from PIL import Image

from core.detectors.context import headerish, is_header
from core.model import Cell, Document, TextUnit, type_label
from handlers import ocr, scan
from handlers.base import BaseHandler, HandlerError

_GAP = 2.5      # 글자 크기의 이 배수보다 벌어지면 다른 덩어리로 봅니다.
# PyMuPDF 2.x 의 AI 배치 분석은 테두리 없는 명단을 표로 잘못 묶어 이름이 남습니다. 선 기준으로만 찾습니다.
_TABLE_OPTIONS = {"use_layout": False} \
    if "use_layout" in inspect.signature(pymupdf.table.find_tables).parameters else {}
NO_OCR = ("이 PC에 한국어 문자 인식이 없어 스캔 쪽을 처리할 수 없습니다. "
          "Windows 설정 → 시간 및 언어 → 언어 → 한국어 → 언어 옵션 → 광학 문자 인식을 설치하세요.")
NOT_CONFIRMED = "스캔 쪽은 확인 화면에서 확인해야 저장할 수 있습니다."
_DARK = 64      # 지운 자리 검사: 이보다 어두우면 채움 색으로 봅니다.


def _lines(page):
    """한 줄씩 [(글자, 상자, 크기)] 목록."""
    result = []
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    for block in page.get_text("rawdict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            chars = [(c["c"], pymupdf.Rect(c["bbox"]), span["size"])
                     for span in line["spans"] for c in span["chars"]]
            if chars:
                result.append(chars)
    return result


def _join(lines):
    """글자 목록을 (글자열, 글자별 상자) 로. 줄 사이에는 줄바꿈을 넣습니다."""
    text, boxes = [], []
    for number, chars in enumerate(lines):
        if number:
            text.append("\n")
            boxes.append(None)
        previous = None
        for char, box, size in chars:
            if box is None:         # 열을 모을 때 넣은 빈칸
                text.append(char)
                boxes.append(None)
                previous = None
                continue
            if previous is not None:
                gap = box.x0 - previous.x1
                if gap > size * 0.3 and char != " " and text[-1] != " ":
                    spaces = 3 if gap > size * 1.5 else 1
                    text += [" "] * spaces
                    boxes += [None] * spaces
            text.append(char)
            boxes.append(box)
            previous = box
    return "".join(text), boxes


def _split_wide(chars):
    """간격이 크게 벌어진 곳에서 한 줄을 나눕니다."""
    pieces, current = [], []
    for item in chars:
        if item[0].strip() and current:
            last = next((c for c in reversed(current) if c[0].strip()), None)
            if last and item[1].x0 - last[1].x1 > item[2] * _GAP:
                pieces.append(current)
                current = []
        current.append(item)
    pieces.append(current)
    return [p for p in pieces if "".join(c[0] for c in p).strip()]


def _tokens(chars):
    """빈칸 없이 이어진 글자 묶음의 (시작, 끝) 목록. 빈칸은 따로 하나씩."""
    start = 0
    for index in range(1, len(chars) + 1):
        if index < len(chars):
            before, after = chars[index - 1], chars[index]
            if before[0].strip() and after[0].strip() \
                    and after[1].x0 - before[1].x1 <= after[2] * 0.3:
                continue
        yield start, index
        start = index


def _rows(pieces):
    """덩어리들을 같은 높이끼리 [(가운데 높이, [덩어리 (왼쪽부터)])] 로 묶습니다."""
    center = lambda p: (p[0][1].y0 + p[0][1].y1) / 2
    rows = []
    for piece in sorted(pieces, key=center):
        if not rows or abs(center(piece) - rows[-1][0]) > piece[0][2] * 0.5:
            rows.append((center(piece), []))
        rows[-1][1].append(piece)
    return [(y, sorted(row, key=lambda p: p[0][1].x0)) for y, row in rows]


def _text(piece):
    return _join([piece])[0].strip()


def _tabular(rows, index):
    """항목명을 몰라도 명단의 머리글로 볼 줄: 짧은 낱말 3칸 이상이고
    바로 아래 3줄 이상이 비슷한 칸 수로 이어집니다."""
    row = rows[index][1]
    texts = [_text(piece) for piece in row]
    if len(row) < 3 or len(rows) < index + 4 or any(
            len(t) > 10 or any(c.isdigit() for c in t) for t in texts):
        return False
    previous, size = rows[index][0], row[0][0][2]
    for center, below in rows[index + 1:index + 4]:
        if len(below) < len(row) - 1 or center - previous > size * 3:
            return False
        previous = center
    return True


def _header_columns(rows, index, by_shape=False):
    """머리글 줄이면 (머리글 칸의 (왼쪽, 오른쪽) 목록, 머리글 폭), 아니면 None.
    by_shape: 아는 항목명이 없어도 모양이 명단이면 인정합니다."""
    row = rows[index][1]
    if len(row) < 2:
        return None
    texts = [_text(piece) for piece in row]
    spans = [_span(piece) for piece in row]

    def below(i):
        if index + 1 >= len(rows):
            return None
        left, right = spans[i]
        return next((_text(piece) for piece in rows[index + 1][1]
                     if min(right, _span(piece)[1]) > max(left, _span(piece)[0])), None)

    if not is_header(texts, lambda i: texts[i + 1] if i + 1 < len(texts) else None, below) \
            and not (by_shape and _tabular(rows, index)):
        return None
    return spans, spans[-1][1] - spans[0][0]


def _span(chars):
    """빈칸을 뺀 글자의 (왼쪽, 오른쪽)."""
    boxes = [c[1] for c in chars if c[0].strip()]
    return min(b.x0 for b in boxes), max(b.x1 for b in boxes)


def _clusters(intervals):
    """겹치거나 거의 붙은 구간을 합칩니다. 모든 줄에 공통으로 남는 틈이 열의 경계입니다."""
    result = []
    for left, right in sorted(intervals):
        if result and left - result[-1][1] <= 1.0:
            result[-1][1] = max(result[-1][1], right)
        else:
            result.append([left, right])
    return result


def _assign_columns(rows, headers):
    """줄마다 {열 번호: 글자들}. rows: [[글자, …]], headers: 머리글의 (왼쪽, 오른쪽) 목록.
    값이 모여 있는 덩어리를 겹치는 머리글에 맞추고, 겹치지 않으면 왼쪽부터의 순서로
    비어 있는 열에 맞춥니다. (오른쪽 맞춤 번호·날짜가 옆 열로 넘어가지 않게)"""
    tokens = [[(chars[a:b], _span(chars[a:b])) for a, b in _tokens(chars)
               if any(c[0].strip() for c in chars[a:b])] for chars in rows]
    clusters = _clusters([span for row in tokens for _, span in row])
    overlaps = [[i for i, (left, right) in enumerate(headers)
                 if min(right, b) - max(left, a) > 0.5] for a, b in clusters]
    bounds = [(headers[i][1] + headers[i + 1][0]) / 2 for i in range(len(headers) - 1)]
    chosen = [o[0] if len(o) == 1 else None for o in overlaps]
    claimed = {c for c in chosen if c is not None}
    for index, (left, right) in enumerate(clusters):
        if overlaps[index]:
            continue
        low = next((c for c in reversed(chosen[:index]) if c is not None), -1)
        high = next((o[0] for o in overlaps[index + 1:] if o), len(headers))
        free = [i for i in range(low + 1, high) if i not in claimed]
        if free:
            middle = (left + right) / 2
            chosen[index] = min(free, key=lambda i: abs(sum(headers[i]) / 2 - middle))
            claimed.add(chosen[index])
        else:
            chosen[index] = max(low, 0)
    result = []
    for row in tokens:
        columns = {}
        for chars, (left, right) in row:
            middle = (left + right) / 2
            index = next(i for i, (a, b) in enumerate(clusters) if a <= middle <= b)
            column = chosen[index]
            if column is None:      # 두 머리글에 걸친 덩어리는 가운데 위치로 나눕니다.
                column = sum(middle >= bound for bound in bounds)
            target = columns.setdefault(column, [])
            if target:
                target.append((" ", None, chars[0][2]))
            target.extend(chars)
        result.append(columns)
    return result


def _same_layout(row, edges):
    """앞 쪽 표와 같은 자리에 맞춰 쓴 줄인지."""
    lefts, rights = edges
    if len(row) < 2:
        return False
    matched = 0
    for piece in row:
        left, right = _span(piece)
        matched += any(abs(left - x) <= 3 for x in lefts) or \
            any(abs(right - x) <= 3 for x in rights)
    return matched >= len(row) * 0.6


def _edges(values):
    result = []
    for value in sorted(values):
        if not result or value - result[-1] > 2:
            result.append(value)
    return result


def _index(edges, value):
    return min(range(len(edges)), key=lambda i: abs(edges[i] - value))


class PdfHandler(BaseHandler):
    format_name = "PDF"
    allowed_methods = ("mask",)
    use_ocr = True          # False 면 스캔 쪽을 읽지 않습니다. (결과 파일의 글자 검사용)

    def __init__(self, path, options):
        super().__init__(path, options)
        self.ocr_progress = None    # (읽은 스캔 쪽 수, 전체 스캔 쪽 수)

    def extract(self):
        try:
            self.pdf = pymupdf.open(self.path)
        except Exception:
            raise HandlerError("손상되었거나 PDF 가 아닌 파일입니다.")
        if self.pdf.needs_pass:
            raise HandlerError("암호가 걸린 PDF는 처리할 수 없습니다.")
        if self.pdf.is_form_pdf:
            self.pdf.bake(annots=False, widgets=True)
            self.warn("입력 양식의 값은 일반 글자로 바꿨습니다.")
        self.document = Document()
        self.boxes = {}         # unit id -> (쪽 번호, 글자별 상자)
        self.rotations = []
        self.list_carry = None      # 다음 쪽으로 이어질 수 있는 테두리 없는 명단
        self.table_carry = None     # 〃 테두리 있는 표의 머리글
        removed_notes = False
        self.scan_pages = {}        # 쪽 번호 -> ocr.ScanPage
        self.invisible = set()      # 결과에서 글자층을 지울 쪽
        self.confirmed = None       # 확인 화면에서 확정한 상자
        scans = [n for n, page in enumerate(self.pdf) if scan.is_scan_page(page)]             if self.use_ocr else []
        if scans:
            if not ocr.available():
                raise HandlerError(NO_OCR)
            self.warn(f"스캔 쪽 {len(scans)}개는 글자 인식으로 처리했습니다.")
        for number, page in enumerate(self.pdf):
            self.check_cancel()
            self.rotations.append(page.rotation)
            page.set_rotation(0)
            for annot in list(page.annots()):
                page.delete_annot(annot)
                removed_notes = True
            if number in scans:
                self._read_scan(number, page)
                if self.ocr_progress:
                    self.ocr_progress(len(self.scan_pages), len(scans))
            else:
                self._read_page(number, page)
        if removed_notes:
            self.warn("주석·메모·첨부 주석을 삭제했습니다.")
        return self.document

    def _add(self, uid, location, number, lines):
        text, boxes = _join(lines)
        if text.strip():
            self.document.add_unit(TextUnit(uid, text, location))
            self.boxes[uid] = (number, boxes)
            return True
        return False

    def _read_scan(self, number, page):
        """스캔 쪽: 표 분석 없이 OCR 줄을 표 밖 글자와 같은 방식으로 읽습니다."""
        self.scan_pages[number] = result = ocr.read_page(page, self.rotations[number])
        if scan.has_text(page):
            self.invisible.add(number)
        self.table_carry = None
        pieces = [piece for chars in result.lines for piece in _split_wide(chars)]
        self._read_outside(number, f"{number + 1}쪽(스캔)", pieces)

    def is_scan_unit(self, unit_id):
        return self.boxes[unit_id][0] in self.scan_pages

    def _read_page(self, number, page):
        lines = _lines(page)
        label = f"{number + 1}쪽"
        if not lines:
            self.list_carry = self.table_carry = None
            if page.get_images():
                self.warn(f"{label}: 글자 정보가 없는 스캔 쪽이라 처리하지 못했습니다.")
            return
        if page.get_images():
            self.warn("그림 안의 글자·사진은 처리하지 않았습니다.")
        try:
            tables = page.find_tables(**_TABLE_OPTIONS).tables
        except Exception:
            tables = []
            self.warn(f"{label}: 표 구조를 분석하지 못했습니다.")
        used = set()
        # 칸마다 다시 만들면 명단에서 느려지므로 묶음의 가운데 점은 한 번만 구합니다.
        spots = []
        for line_number, chars in enumerate(lines) if tables else ():
            for start, end in _tokens(chars):
                first = chars[start][1]
                center = (first.tl + first.br) / 2
                spots.append((line_number, start, end, center, center.x, center.y))
        for table_number, table in enumerate(tables, 1):
            rectangles = [pymupdf.Rect(c) for row in table.rows for c in row.cells if c]
            xs = _edges([r.x0 for r in rectangles] + [r.x1 for r in rectangles])
            ys = _edges([r.y0 for r in rectangles] + [r.y1 for r in rectangles])
            cells = []
            for index, rect in enumerate(rectangles):
                inside = {}             # 줄 번호 -> 글자
                left, top = rect.x0 - 1, rect.y0 - 1
                right, bottom = rect.x1 + 1, rect.y1 + 1
                # 칸을 넘친 글자가 잘리지 않도록, 이어진 묶음은 첫 글자의 칸에 넣습니다.
                for line_number, start, end, center, x, y in spots:
                    if left <= x <= right and top <= y <= bottom \
                            and (line_number, start) not in used and center in rect:
                        inside.setdefault(line_number, []).extend(lines[line_number][start:end])
                        used.update((line_number, i) for i in range(start, end))
                inside = list(inside.values())
                uid = f"{number}t{table_number}c{index}"
                row, col = _index(ys, rect.y0), _index(xs, rect.x0)
                present = self._add(uid, f"{label} 표{table_number}", number, inside)
                cells.append(Cell(row, col, [uid] if present else [],
                                  max(_index(ys, rect.y1) - row, 1),
                                  max(_index(xs, rect.x1) - col, 1)))
            if table_number == 1:
                cells = self._continue_table(cells, xs)
            self.document.add_grid(f"{label} 표{table_number}", cells)
            self._remember_header(cells, xs)
        if not tables:
            self.table_carry = None
        pieces = []
        for line_number, chars in enumerate(lines):
            rest = [c for position, c in enumerate(chars) if (line_number, position) not in used]
            pieces += _split_wide(rest)
        self._read_outside(number, label, pieces)

    def _read_outside(self, number, label, pieces):
        """표 밖의 글자. 같은 높이끼리 묶어 '라벨의 오른쪽' 규칙을 적용하고,
        머리글 아래로 열을 맞춘 명단은 '열' 규칙을 위한 표를 하나 더 만듭니다.
        (같은 글자가 두 번 잡히면 dedupe 에서 하나로 정리합니다.)"""
        rows = _rows(pieces)
        cells = []
        for row_number, (_, row) in enumerate(rows):
            for column, piece in enumerate(row):
                uid = f"{number}l{row_number}_{column}"
                if self._add(uid, label, number, [piece]):
                    cells.append(Cell(row_number, column, [uid]))
        self.document.add_grid(label, cells, vertical=False)
        self._read_lists(number, label, rows)

    def _read_lists(self, number, label, rows):
        carry, self.list_carry = self.list_carry, None
        count, index = 0, 0
        while index < len(rows):
            header = _header_columns(rows, index, by_shape=True)
            if header:
                spans, width = header
                head_cells = []
                for column, piece in enumerate(rows[index][1]):
                    uid = f"{number}c{count}h{column}"
                    if self._add(uid, f"{label} 명단", number, [piece]):
                        head_cells.append(Cell(0, column, [uid]))
                edges = ([], [])
                start = index + 1
                previous = rows[index][0]
            elif carry and index < 3 and _same_layout(rows[index][1], carry[3]):
                head_cells, spans, width, edges = carry     # 앞 쪽의 머리글을 이어 씁니다.
                carry = None
                start = index
                previous = rows[index][0]
            else:
                index += 1
                continue
            end = start
            while end < len(rows):
                center, row = rows[end]
                if (center - previous > row[0][0][2] * 3 or _header_columns(rows, end)
                        or (len(row) == 1 and row[0][-1][1].x1 - row[0][0][1].x0 > width * 0.6)):
                    break
                previous, end = center, end + 1
            body = rows[start:end]
            cells = list(head_cells)
            assigned = _assign_columns([[c for piece in row for c in piece]
                                        for _, row in body], spans)
            for line, columns in enumerate(assigned, 1):
                for column, chars in sorted(columns.items()):
                    uid = f"{number}c{count}r{line}k{column}"
                    if self._add(uid, f"{label} 명단", number, [chars]):
                        cells.append(Cell(line, column, [uid]))
            self.document.add_grid(f"{label} 명단{count + 1}", cells)
            if end >= len(rows) - 2:        # 쪽 끝까지 이어진 명단 (쪽 번호 줄 정도는 허용)
                lefts = edges[0] + [_span(p)[0] for _, row in body for p in row]
                rights = edges[1] + [_span(p)[1] for _, row in body for p in row]
                self.list_carry = (head_cells, spans, width, (lefts, rights))
            count, index = count + 1, max(end, index + 1)

    def _continue_table(self, cells, xs):
        """머리글 없이 시작하는 표가 앞 쪽 표와 열 위치가 같으면 머리글을 이어 붙입니다."""
        if not self.table_carry or not cells:
            return cells
        head, old = self.table_carry
        first = [self.document.units[u].text for c in cells if c.row == 0 for u in c.unit_ids]
        same = len(old) == len(xs) and all(abs(a - b) <= 3 for a, b in zip(old, xs))
        if not same or headerish(first):
            return cells
        return head + [Cell(c.row + 1, c.col, c.unit_ids, c.rowspan, c.colspan) for c in cells]

    def _remember_header(self, cells, xs):
        head = [c for c in cells if c.row == 0]
        texts = [self.document.units[u].text for c in head for u in c.unit_ids]
        self.table_carry = (head, xs) if headerish(texts) else None

    def dedupe(self, detections):
        """같은 글자를 가리키는 탐지는 가장 긴 것 하나만 남깁니다."""
        def places(d):
            number, boxes = self.boxes[d.unit_id]
            return {(number, round(b.x0, 1), round(b.y0, 1))
                    for b in boxes[d.start:d.end] if b is not None}

        covered = {True: set(), False: set()}
        keep = set()
        for d in sorted(detections, key=lambda d: (not d.selected, -len(places(d)),
                                                   -d.confidence)):
            here = places(d)
            if here <= covered[True] or here <= covered[d.selected]:
                continue
            covered[d.selected] |= here
            keep.add(id(d))
        return [d for d in detections if id(d) in keep]

    # ───────────────────────── 스캔 쪽 ─────────────────────────
    def _scan_rects(self, scan_page, chars):
        """OCR 글자 상자 → 여백을 넣고 회전 0 쪽 좌표로 옮긴 가림 사각형."""
        return [scan_page.to_page(ocr.pad(r)) for r in self._merge(chars)]

    def _scan_hits(self, scan_page, sweeper):
        """OCR 줄에서 다시 찾은 원문의 (사각형, 유형) 목록."""
        for line in scan_page.lines:
            text, chars = _join([line])
            for start, end, type_ in sweeper.find(text):
                yield self._scan_rects(scan_page, chars[start:end]), type_

    def propose_boxes(self, detections, sweeper):
        """스캔 쪽에서 가릴 곳으로 제안하는 상자: 탐지 결과와 다시 검색한 결과."""
        boxes = []
        for d in detections:
            if not d.selected or not self.is_scan_unit(d.unit_id):
                continue
            number, chars = self.boxes[d.unit_id]
            boxes += [scan.ScanBox(number, rect, source="detected", type=d.type, detection=d)
                      for rect in self._scan_rects(self.scan_pages[number], chars[d.start:d.end])]
        for number, scan_page in sorted(self.scan_pages.items()):
            for rects, type_ in self._scan_hits(scan_page, sweeper):
                for rect in rects:
                    if not any(b.page == number and rect in b.rect + (-1, -1, 1, 1)
                               for b in boxes):
                        boxes.append(scan.ScanBox(number, rect, source="swept", type=type_))
        return boxes

    def _renderer(self, number):
        def image(zoom):
            page = self.pdf[number]
            page.set_rotation(self.rotations[number])
            try:
                pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
            finally:
                page.set_rotation(0)
            return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        return image

    def scan_views(self, boxes):
        """확인 화면에 넘길 스캔 쪽 목록."""
        return [scan.ScanView(number, self.rotations[number],
                              (self.pdf[number].rect.width, self.pdf[number].rect.height),
                              [b for b in boxes if b.page == number], self._renderer(number))
                for number in sorted(self.scan_pages)]

    def confirm(self, boxes, detections):
        """확인 화면의 결과. 상자가 모두 꺼진 탐지는 처리 대상에서 뺍니다."""
        self.confirmed = boxes
        for d in detections:
            own = [b.on for b in boxes if b.detection is d]
            if own:
                d.selected = any(own)

    @staticmethod
    def _erased(doc, page, rect):
        """그 자리가 채움 색으로 보이고, 아래 그림의 점도 지워졌는지."""
        inner = rect + (1, 1, -1, -1)
        if inner.is_empty:
            inner = pymupdf.Rect(rect)
        inner &= page.rect
        if inner.is_empty:
            return True
        pix = page.get_pixmap(dpi=ocr.OCR_DPI, colorspace=pymupdf.csGRAY, clip=inner)
        if sum(v < _DARK for v in pix.samples) < len(pix.samples) * 0.98:
            return False
        for info in page.get_image_info(xrefs=True):
            matrix = pymupdf.Matrix(info["transform"])
            covered = inner & pymupdf.Rect(info["bbox"])
            if not info["xref"] or not matrix.is_rectilinear or covered.is_empty:
                continue
            unit = covered * ~matrix
            image = pymupdf.Pixmap(doc, info["xref"])
            # 경계의 한 점씩은 보간 때문에 빼고 봅니다.
            area = pymupdf.IRect(int(unit.x0 * image.width) + 1, int(unit.y0 * image.height) + 1,
                                 int(unit.x1 * image.width), int(unit.y1 * image.height))
            area &= image.irect
            if area.is_empty:
                continue
            samples, n = image.samples, image.n
            rows = b"".join(samples[y * image.stride + area.x0 * n:y * image.stride + area.x1 * n]
                            for y in range(area.y0, area.y1))
            if any(max(rows[k::n]) - min(rows[k::n]) > 8 for k in range(n)):
                return False
        return True

    def verify(self, path, sweeper):
        """저장한 파일의 스캔 쪽 검사. 문제 문구에는 원문을 넣지 않습니다."""
        if not self.scan_pages:
            return []
        problems, left = [], {}
        confirmed = self.confirmed or []
        with pymupdf.open(path) as doc:
            for number in sorted(self.scan_pages):
                page = doc[number]
                page.set_rotation(0)
                if scan.has_text(page):
                    problems.append("스캔 쪽에 글자층이 남아 있습니다.")
                here = [b for b in confirmed if b.page == number]
                if not all(self._erased(doc, page, b.rect) for b in here if b.on):
                    problems.append("가린 자리가 지워지지 않았습니다.")
                off = [b.rect for b in here if not b.on]
                again = ocr.read_page(page, self.rotations[number])
                for rects, type_ in self._scan_hits(again, sweeper):
                    if not any(r.intersects(o) for r in rects for o in off):
                        left[type_] = left.get(type_, 0) + 1
        if left:
            summary = ", ".join(f"{type_label(t)} {n}곳" for t, n in left.items())
            problems.append(f"잔존 검사에서 원문이 남아 있어 저장하지 않았습니다. ({summary})")
        return list(dict.fromkeys(problems))

    # ───────────────────────── 쓰기 ─────────────────────────
    @staticmethod
    def _merge(boxes):
        """이어진 글자 상자를 줄마다 하나의 사각형으로."""
        result = []
        for box in boxes:
            if box is None:
                continue
            if result and abs(result[-1].y0 - box.y0) < 1 and box.x0 - result[-1].x1 < box.height:
                result[-1] |= box
            else:
                result.append(pymupdf.Rect(box))
        return result

    @classmethod
    def _rectangles(cls, boxes):
        """글자 PDF 의 가림 사각형. 위아래·이웃 글자가 함께 지워지지 않도록 살짝 줄입니다."""
        return [pymupdf.Rect(r.x0 + 0.5, r.y0 + r.height * 0.15,
                             r.x1 - 0.5, r.y1 - r.height * 0.15) for r in cls._merge(boxes)]

    @staticmethod
    def _add_new(rectangles, more):
        """이미 지우기로 한 사각형 안(0.5pt 여유)에 드는 것은 더하지 않습니다."""
        for rect in more:
            x0, y0, x1, y1 = rect
            if not any(o.x0 - 0.5 <= x0 and o.y0 - 0.5 <= y0 and x1 <= o.x1 + 0.5
                       and y1 <= o.y1 + 0.5 for o in rectangles):
                rectangles.append(rect)

    def apply(self, detections, sweeper):
        if self.scan_pages and self.confirmed is None:
            raise HandlerError(NOT_CONFIRMED)
        pages = {}
        for d in detections:
            if d.selected and not self.is_scan_unit(d.unit_id):
                number, boxes = self.boxes[d.unit_id]
                self._add_new(pages.setdefault(number, []),
                              self._rectangles(boxes[d.start:d.end]))
        # 표·줄로 나누는 과정에서 놓친 같은 글자도 찾습니다.
        for number, page in enumerate(self.pdf):
            self.check_cancel()
            if number in self.scan_pages:
                continue
            for chars in _lines(page):
                text, boxes = _join([chars])
                for start, end, _ in sweeper.find(text):
                    self._add_new(pages.setdefault(number, []),
                                  self._rectangles(boxes[start:end]))
        # 스캔 쪽은 확인 화면에 켜져 있던 상자만 그대로 지웁니다.
        for box in self.confirmed or []:
            if box.on:
                pages.setdefault(box.page, []).append(box.rect)
        for number in self.invisible:
            scan.remove_text(self.pdf[number])
        for number, rectangles in pages.items():
            self.check_cancel()
            page = self.pdf[number]
            for rect in rectangles:
                if not rect.is_empty:
                    page.add_redact_annot(rect, fill=(0, 0, 0))
            # 스캔 쪽은 상자에 닿은 선 그림(서명 등)도 지웁니다. 덮기만 하면 떼어 낼 수 있습니다.
            graphics = pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED                 if number in self.scan_pages else pymupdf.PDF_REDACT_LINE_ART_NONE
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS, graphics=graphics)
        self._clean_hidden(sweeper)

    def _clean_hidden(self, sweeper):
        for number, page in enumerate(self.pdf):
            for link in page.get_links():
                if sweeper.find(str(link.get("uri", "")) + " " + str(link.get("file", ""))) \
                        or str(link.get("uri", "")).lower().startswith(("mailto:", "tel:")):
                    page.delete_link(link)
            page.set_rotation(self.rotations[number])
        toc = self.pdf.get_toc(simple=True)
        if toc:
            self.pdf.set_toc([[level, sweeper.text(title) or "-", page]
                              for level, title, page in toc])
        for name in list(self.pdf.embfile_names()):
            self.pdf.embfile_del(name)
            self.warn("첨부 파일을 삭제했습니다.")
        clean = self.options.clean_doc_info
        self.pdf.scrub(attached_files=True, clean_pages=False, embedded_files=True,
                       hidden_text=False, javascript=True, metadata=clean,
                       redactions=False, remove_links=False, reset_fields=False,
                       reset_responses=False, thumbnails=True, xml_metadata=clean)
        if clean:
            self.pdf.set_metadata({})
            self.pdf.del_xml_metadata()
        else:
            self.pdf.set_metadata({k: sweeper.text(v) if isinstance(v, str) else v
                                   for k, v in self.pdf.metadata.items()
                                   if k not in ("format", "encryption")})
            self.pdf.del_xml_metadata()
        # 접근성 태그에는 원문 글자(대체 텍스트)가 남을 수 있습니다.
        catalog = self.pdf.pdf_catalog()
        for key in ("StructTreeRoot", "MarkInfo"):
            if self.pdf.xref_get_key(catalog, key)[0] != "null":
                self.pdf.xref_set_key(catalog, key, "null")

    def save(self, out_path):
        self.pdf.save(out_path, garbage=4, deflate=True, clean=True)

    @classmethod
    def strings(cls, path, options):
        reader = cls(path, options)
        reader.use_ocr = False
        try:
            document = reader.extract()
            yield from (unit.text for unit in document.units.values())
            for page in reader.pdf:
                yield from (_join([chars])[0] for chars in _lines(page))
                yield from (str(link.get("uri", "")) for link in page.get_links())
            yield from (title for _, title, _ in reader.pdf.get_toc(simple=True))
            yield from (str(v) for v in reader.pdf.metadata.values() if v)
        finally:
            reader.close()

    def close(self):
        if getattr(self, "pdf", None) is not None and not self.pdf.is_closed:
            self.pdf.close()
