import pytest

from core.model import Options
from helpers import found, originals, table_doc, text_doc


def test_inline_multiple_labels():
    doc = text_doc("성명: 홍길동   생년월일: 1990. 1. 1.   연락처 010-1234-5678")
    result = found(doc)
    assert ("name", "홍길동") in result
    assert ("birth", "1990. 1. 1.") in result
    assert ("phone", "010-1234-5678") in result


@pytest.mark.parametrize("text,name", [
    ("성 명 : 홍 길 동", "홍 길 동"),
    ("성명: 홍길동 (인)", "홍길동"),
    ("신청인 홍길동", "홍길동"),
    ("보호자: 남궁민수", "남궁민수"),
    ("이름: John Smith", "John Smith"),
])
def test_inline_name_variants(text, name):
    assert originals(text_doc(text), "name") == [name]


@pytest.mark.parametrize("text", [
    "성명: 해당없음", "성명: 미정", "성명: (서명)", "성명: -", "담당자 정보",
    "본인 확인", "신청인은 다음 서류를 제출합니다.", "성명:",
])
def test_inline_non_names_are_ignored(text):
    assert originals(text_doc(text), "name") == []


def test_form_layout_right_cell():
    doc = table_doc([
        ["성 명", "홍길동", "생년월일", "1990.01.01"],
        ["주 소", "충청북도 청주시 상당구 상당로 82", None, None],
        ["계좌번호", "301-0123-4567-81", "예금주", "홍길동"],
    ])
    result = found(doc)
    assert ("name", "홍길동") in result
    assert ("birth", "1990.01.01") in result
    assert ("address", "충청북도 청주시 상당구 상당로 82") in result
    assert ("account", "301-0123-4567-81") in result
    assert not any(o in ("생년월일", "예금주", "주 소") for _, o in result)


def test_right_cell_skips_empty_cells():
    doc = table_doc([["성명", "", "", "김가온"]])
    assert originals(doc, "name") == ["김가온"]


def test_value_below_label_when_right_is_empty():
    doc = table_doc([["성명", ""], ["김가온", ""]])
    assert originals(doc, "name") == ["김가온"]


def test_merged_label_cell():
    from core.model import Cell, TextUnit, Document
    doc = Document()
    doc.add_unit(TextUnit("a", "성명", "a"))
    doc.add_unit(TextUnit("b", "김가온", "b"))
    doc.add_grid("표", [Cell(0, 0, ["a"], colspan=3), Cell(0, 3, ["b"])])
    assert originals(doc, "name") == ["김가온"]


def test_header_row_covers_column_until_total_row():
    doc = table_doc([
        ["연번", "성명", "생년월일", "연락처"],
        ["1", "홍길동", "1990-01-01", "010-1234-5678"],
        ["2", "김철수", "880505", "1098765432"],
        ["", "", "", ""],
        ["3", "탁현", "1979. 3. 2.", ""],
        ["합계", "삼명", "", ""],
        ["", "박총무", "", ""],
    ])
    assert originals(doc, "name") == ["김철수", "탁현", "홍길동"]
    assert originals(doc, "birth") == ["1979. 3. 2.", "1990-01-01", "880505"]
    assert originals(doc, "phone") == ["010-1234-5678", "1098765432"]


def test_header_with_single_label_among_header_words():
    doc = table_doc([["연번", "성명", "소속", "비고"], ["1", "홍길동", "총무과", ""]])
    assert originals(doc, "name") == ["홍길동"]


def test_header_stops_after_three_blank_rows():
    doc = table_doc([["연번", "성명"], ["1", "홍길동"], ["", ""], ["", ""], ["", ""],
                     ["", "박총무"]])
    assert originals(doc, "name") == ["홍길동"]


def test_same_row_date_next_to_name_is_birth():
    doc = table_doc([["성명", "홍길동", "1990-01-01"]])
    assert originals(doc, "birth") == ["1990-01-01"]


def test_other_date_column_is_not_birth():
    doc = table_doc([["연번", "성명", "임용일"], ["1", "홍길동", "2010-03-01"]])
    assert originals(doc, "birth") == []


def test_labels_for_optional_types():
    options = Options()
    options.enabled |= {"idnum", "quasi"}
    doc = table_doc([["학번", "20261234", "나이", "17"]])
    assert originals(doc, "idnum", options) == ["20261234"]
    assert originals(doc, "quasi", options) == ["17"]
    assert originals(doc, "idnum") == []


def test_label_required_types():
    doc = text_doc("여권번호: M12345678")
    assert originals(doc, "passport") == ["M12345678"]
