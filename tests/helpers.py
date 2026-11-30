"""시험용 도우미. 모든 값은 가상 데이터입니다."""
import pytest

from core.engine import detect
from core.model import Cell, Document, Options, TextUnit
from handlers import ocr

needs_ocr = pytest.mark.skipif(not ocr.available(), reason="한국어 OCR 없음")


def text_doc(*texts):
    doc = Document()
    for i, text in enumerate(texts):
        doc.add_unit(TextUnit(f"p{i}", text, f"{i + 1}문단"))
    return doc


def table_doc(rows, extra=()):
    """rows: 문자열의 2차원 목록. None 은 칸 없음."""
    doc = Document()
    cells = []
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            if text is None:
                continue
            uid = f"r{r}c{c}"
            doc.add_unit(TextUnit(uid, text, uid))
            cells.append(Cell(r, c, [uid]))
    doc.add_grid("표", cells)
    for i, text in enumerate(extra):
        doc.add_unit(TextUnit(f"x{i}", text, f"본문{i + 1}"))
    return doc


def found(doc, options=None, **kwargs):
    """처리 대상으로 선택된 (유형, 원문) 집합."""
    result = detect(doc, options or Options(), **kwargs)
    return {(d.type, d.original) for d in result if d.selected}


def originals(doc, type_, options=None):
    return sorted(o for t, o in found(doc, options) if t == type_)


def accept_all(path, views):
    """확인 화면에서 제안된 상자를 그대로 확정한 것으로."""
    return [box for view in views for box in view.boxes]
