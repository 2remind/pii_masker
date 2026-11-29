"""2단계: 라벨(문맥) 탐지 — 같은 칸 안 / 라벨의 오른쪽 칸 / 머리글 행 아래 열."""
import re
from functools import lru_cache

from core import data
from core.detectors.values import find_values, is_plain_name
from core.model import HIGH, MEDIUM, Detection
from core.normalize import compact, normalize_label
from core.patterns_util import parse_date, plausible_birth

TOTAL_WORDS = {"계", "합계", "소계", "총계"}
_DATE_HEADER = ("일", "날짜", "기간", "일시")
_COMMON_SURNAME = 9     # surnames.txt 의 상대 빈도가 이 이상인 흔한 성


# ───────────── 라벨 판별 ─────────────
@lru_cache(maxsize=20000)
def cell_label(text):
    """칸 글자 전체가 항목명이면 (유형, 정규화한 라벨), 아니면 None."""
    if len(text) > 60:
        return None
    label = normalize_label(text)
    if not label or len(label) > 15:
        return None
    types = data.label_types()
    if label in types:
        return types[label], label
    exact_only = data.label_set("exact_only")
    for word in sorted(types, key=len, reverse=True):
        if len(word) < 2 or word in exact_only or not label.endswith(word):
            continue
        prefix = label[:-len(word)]
        if len(prefix) > 8:
            continue
        if types[word] == "name" and prefix.endswith(tuple(data.label_set("name_prefix_exclude"))):
            return None
        return types[word], label
    return None


def is_weak(label):
    """교사·팀장처럼 항목명으로도, 칸의 값으로도 쓰이는 직위·역할 낱말."""
    return label in data.label_set("weak_name_labels")


def _value_mode(label, mode):
    """직위·역할 항목명(교사, 팀장 …)의 값은 더 엄격하게 봅니다."""
    if not is_weak(label):
        return mode
    return "weak_soft" if mode == "soft" else "weak"


def _is_header_word(text):
    return normalize_label(text) in data.label_set("header_words")


def headerish(texts):
    """항목명이 있고 대부분이 머리글 낱말인 줄인지. (PDF 처리기에서도 씁니다)"""
    labels = [cell_label(t) for t in texts if cell_label(t)]
    words = [t for t in texts if cell_label(t) or _is_header_word(t)]
    if not labels or len(words) / len(texts) < 0.6:
        return False
    return not all(is_weak(label) for _, label in labels) or not any(map(_is_person_cell, texts))


def _is_person_cell(text):
    return is_plain_name(text.strip()) and not cell_label(text) and not _is_header_word(text)


# ───────────── ① 같은 칸·문단 안: '라벨: 값' ─────────────
def _spaced(word):
    parts = [re.escape(c) for c in word if c not in " .-"]
    if word.isascii():
        return r"[ .\-]?".join(parts)
    return r"[ 　·]{0,12}".join(parts)


@lru_cache(maxsize=None)
def _inline_pattern():
    words = sorted({w for group in data.labels()["labels"].values() for w in group},
                   key=len, reverse=True)
    alternation = "|".join(_spaced(w) for w in words)
    return re.compile(
        rf"(?<![가-힣A-Za-z])(?P<label>{alternation})"
        r"(?:\s*[\(\[][^\)\]\n]{0,15}[\)\]])?[ \t]*\*?[ \t]*"
        r"(?P<delim>[:：]|(?<=[ \t\*]))[ \t　]*",
        re.IGNORECASE)


def _inline(unit):
    matches = list(_inline_pattern().finditer(unit.text))
    for index, match in enumerate(matches):
        label = normalize_label(match.group("label"))
        type_ = data.label_types().get(label)
        if not type_:
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(unit.text)
        segment = unit.text[start:max(start, end)]
        if type_ == "name":
            stop = r"[|;\n\t]| {3,}"
        elif type_ == "address":
            stop = r"[|;\n\t]| {3,}"
        else:
            stop = r"[|;\n\t,]| {3,}"
        segment = re.split(stop, segment)[0]
        mode = "inline" if match.group("delim") else "soft"
        if mode == "soft" and label in data.label_set("colon_only"):
            continue
        for s, e, confidence in find_values(type_, segment, _value_mode(label, mode)):
            yield Detection(unit.id, start + s, start + e, type_, confidence,
                            f"라벨({label})", unit.text[start + s:start + e]), label


# ───────────── 표 ─────────────
class _Table:
    def __init__(self, doc, grid):
        self.doc, self.grid = doc, grid
        self.at, self.rows, self.texts, self.parts = {}, {}, {}, {}
        for cell in grid.cells:
            offset, parts = 0, []
            for uid in cell.unit_ids:
                text = doc.units[uid].text
                parts.append((offset, offset + len(text), uid))
                offset += len(text) + 1
            self.parts[id(cell)] = parts
            self.texts[id(cell)] = "\n".join(doc.units[u].text for u in cell.unit_ids)
            self.rows.setdefault(cell.row, []).append(cell)
            for r in range(cell.row, cell.row + min(cell.rowspan, 200)):
                for c in range(cell.col, cell.col + min(cell.colspan, 200)):
                    self.at[(r, c)] = cell
        for cells in self.rows.values():
            cells.sort(key=lambda c: c.col)

    def text(self, cell):
        return self.texts[id(cell)]

    def label(self, cell):
        return cell_label(self.text(cell))

    def filled(self, row):
        return [c for c in self.rows.get(row, []) if self.text(c).strip()]

    def detections(self, cell, type_, label, minimum=1):
        mode = _value_mode(label, "cell")
        for s, e, confidence in find_values(type_, self.text(cell), mode):
            if confidence < minimum:
                continue
            for offset, stop, uid in self.parts[id(cell)]:
                a, b = max(s, offset), min(e, stop)
                if a < b:
                    original = self.doc.units[uid].text[a - offset:b - offset]
                    yield Detection(uid, a - offset, b - offset, type_, confidence,
                                    f"표 라벨({label})", original), label

    def right_of(self, cell):
        return self.at.get((cell.row, cell.col + cell.colspan))

    def is_header_row(self, row):
        filled = self.filled(row)
        labelled = [c for c in filled if self.label(c)]
        if not labelled or len(filled) < 2:
            return False
        for cell in labelled:
            neighbor = self.right_of(cell)
            if neighbor is None or self.label(neighbor) or _is_header_word(self.text(neighbor)):
                continue
            if any(self.detections(neighbor, *self.label(cell), minimum=HIGH)):
                return False
        texts = [self.text(c) for c in filled]
        strong = [c for c in labelled if not is_weak(self.label(c)[1])]
        if not strong:
            # 직위 낱말만 있는 줄은 데이터 줄일 수 있어 머리글 모양일 때만 인정합니다.
            return headerish(texts)
        if len(labelled) >= 2 or headerish(texts):
            return True
        if len(filled) >= 3:
            cell = strong[0]
            below = self.at.get((cell.row + cell.rowspan, cell.col))
            return below is not None and any(
                self.detections(below, *self.label(cell), minimum=HIGH))
        return False


def _horizontal(table, cell, type_, label):
    """② 라벨의 오른쪽 칸 (빈 칸은 최대 2칸 건너뜀). 비어 있으면 아래 칸."""
    col = cell.col + cell.colspan
    for _ in range(3):
        neighbor = table.at.get((cell.row, col))
        if neighbor is None:
            break
        text = table.text(neighbor)
        if text.strip():
            if table.label(neighbor) or _is_header_word(text):
                return
            for found, name in table.detections(neighbor, type_, label):
                # 직위 낱말은 값 칸일 수도 있어, 오른쪽 칸은 세 글자 이상만 이름으로 봅니다.
                if not is_weak(label) or len(compact(found.original)) >= 3:
                    yield found, name
            return
        col = neighbor.col + neighbor.colspan
    if not table.grid.vertical:
        return
    below = table.at.get((cell.row + cell.rowspan, cell.col))
    if below is not None and not table.label(below):
        yield from table.detections(below, type_, label, minimum=HIGH)


def _column(table, header, headers):
    """머리글 칸 아래의 칸들. 빈 줄 3개, 합계 줄, 새 머리글, 구역 제목에서 멈춥니다."""
    last = max(table.rows)
    blanks, seen = 0, set()
    row = header.row + header.rowspan
    while row <= last and blanks < 3:
        filled = table.filled(row)
        if not filled:
            blanks += 1
            row += 1
            continue
        blanks = 0
        if row in headers or any(compact(table.text(c)) in TOTAL_WORDS for c in filled):
            break
        # 한 칸만 가로로 길게 병합된 줄은 다음 구역의 제목입니다. ('임용사항' 등)
        if len(filled) == 1 and filled[0].colspan >= 2 and filled[0].colspan > header.colspan:
            break
        below = {id(table.at[(row, c)]): table.at[(row, c)]
                 for c in range(header.col, header.col + header.colspan) if (row, c) in table.at}
        if any(table.label(c) and not is_weak(table.label(c)[1]) for c in below.values()):
            break
        for key, target in below.items():
            if key not in seen:
                seen.add(key)
                yield target
        row += 1


def _looks_like_person(text):
    word = text.strip()
    return (len(word) == 3 and data.surnames().get(word[0], 0) >= _COMMON_SURNAME
            and bool(re.fullmatch(r"[가-힣]{3}", word))
            and word not in data.common_words() and word not in data.stopwords())


def _vertical(table, header_row, headers):
    """③ 머리글 행 아래 열 전체. 항목명을 모르는 열도 대부분이 사람 이름이면 처리합니다."""
    for cell in table.filled(header_row):
        if table.label(cell):
            type_, label = table.label(cell)
            for target in _column(table, cell, headers):
                yield from table.detections(target, type_, label)
            continue
        values = [c for c in _column(table, cell, headers) if table.text(c).strip()]
        people = [c for c in values if _looks_like_person(table.text(c))]
        distinct = {table.text(c).strip() for c in people}
        if len(people) >= 3 and len(people) >= len(values) * 0.8 \
                and len(distinct) >= len(people) * 0.8:
            for target in people:
                for found, _ in table.detections(target, "name", ""):
                    found.confidence, found.reason = MEDIUM, "이름이 모인 열"
                    yield found, ""


def _same_row_births(table, headers, named_units):
    """이름과 같은 행에 있는 날짜는 생년월일로 판단 (다른 날짜 열은 제외)."""
    for row, cells in table.rows.items():
        if not any(u in named_units for c in cells for u in c.unit_ids):
            continue
        above = [h for h in headers if h < row]
        for cell in cells:
            text = table.text(cell).strip()
            if len(cell.unit_ids) != 1 or not plausible_birth(parse_date(text), min_age=3):
                continue
            if above:
                header = table.at.get((max(above), cell.col))
                title = compact(table.text(header)) if header else ""
                if any(word in title for word in _DATE_HEADER):
                    continue
            uid = cell.unit_ids[0]
            start = table.doc.units[uid].text.index(text)
            yield Detection(uid, start, start + len(text), "birth", MEDIUM,
                            "이름과 같은 행", text), ""


def detect_context(doc):
    """(Detection, 라벨) 목록."""
    results = []
    for unit in doc.units.values():
        results.extend(_inline(unit))
    tables = []
    for grid in doc.grids:
        if not grid.cells:
            continue
        table = _Table(doc, grid)
        headers = ({r for r in table.rows if table.is_header_row(r)}
                   if grid.vertical else set())
        tables.append((table, headers))
        for row in sorted(table.rows):
            if row in headers:
                results.extend(_vertical(table, row, headers))
                continue
            for cell in table.filled(row):
                found = table.label(cell)
                if found:
                    results.extend(_horizontal(table, cell, *found))
    named = {d.unit_id for d, _ in results if d.type == "name" and d.confidence >= MEDIUM}
    for table, headers in tables:
        if table.grid.vertical:
            results.extend(_same_row_births(table, headers, named))
    return results
