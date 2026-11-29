"""재현율 채점 방식 자체를 확인합니다. 채점이 틀리면 측정값을 믿을 수 없습니다."""
import openpyxl
import pymupdf
from openpyxl.comments import Comment

import factory
from evaluation.extract import extract
from evaluation.scoring import Item, classify, probes_for, score, validate


def item(value, type_="name", group="labeled", **kwargs):
    return Item(value, type_, group, probes_for(type_, value, **kwargs))


def removed(results):
    return [(r.item.value, r.item.group, r.removed) for r in results]


def test_probes_keep_the_identifying_part():
    assert probes_for("rrn", "900101-1234567") == ("1234567",)
    assert probes_for("phone", "010-0123-4567") == ("0123-4567",)
    assert probes_for("phone", "01001234567") == ("01234567",)
    assert probes_for("email", "abc12@school.example.kr") == ("abc12@",)
    assert probes_for("name", "홍 길 동") == ("홍길동",)
    assert probes_for("address", "충북 청주시 가람로 12", detail=("가람로 12",)) == ("가람로12",)


def test_value_split_by_spaces_is_still_found():
    assert removed(score([item("홍길동")], ["성명: 홍 길 동"])) == [("홍길동", "labeled", False)]


def test_text_of_neighbouring_units_is_not_joined():
    assert removed(score([item("홍길동")], ["홍", "길동"])) == [("홍길동", "labeled", True)]


def test_partly_masked_address_counts_as_leak():
    address = item("충북 청주시 가람로 12", "address", detail=("가람로 12",))
    assert not score([address], ["■■ ■■■ 가람로 12"])[0].removed
    assert score([address], ["충북 청주시 ■■■ ■■"])[0].removed


def test_remaining_copies_are_charged_to_the_hardest_group():
    items = [item("홍길동", group="labeled"), item("홍길동", group="repeat"),
             item("홍길동", group="body_bare")]
    results = {r.item.group: r.removed for r in score(items, ["■■■", "■■■", "홍길동"])}
    assert results == {"labeled": True, "repeat": True, "body_bare": False}


def test_validate_reports_answer_key_mistakes():
    items = [item("홍길동"), item("김가온")]
    assert validate(items, ["홍길동", "김가온"]) == []
    assert len(validate(items, ["홍길동", "홍길동"])) == 2


def test_classify_false_positives():
    items = [item("홍길동"), item("충북 청주시 가람로 12", "address", detail=("가람로 12",))]
    neutral = ["043-000-0000"]
    assert classify("홍 길 동", items, neutral) == "correct"
    assert classify("가람로 12", items, neutral) == "correct"
    assert classify("043-000-0000", items, neutral) == "neutral"
    assert classify("교육과정", items, neutral) == "false"


def test_extract_reads_hidden_excel_places(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["가", 1012345678])
    ws["C1"] = __import__("datetime").datetime(1990, 1, 2)
    ws["A1"].comment = Comment("메모글", "작성")
    ws.oddHeader.left.text = "머리글"
    wb.save(tmp_path / "a.xlsx")
    units = extract(str(tmp_path / "a.xlsx"))
    for expected in ("가", "1012345678", "1990-01-02", "메모글", "머리글"):
        assert any(expected in unit for unit in units), expected


def test_extract_joins_split_hwpx_runs_and_reads_pdf(tmp_path):
    factory.make_hwpx(tmp_path / "a.hwpx", body=factory.para("홍", "길동"))
    assert "홍길동" in extract(str(tmp_path / "a.hwpx"))
    doc = pymupdf.open()
    factory.pdf_text(doc.new_page(), 72, 72, "홍길동")
    doc.save(tmp_path / "a.pdf")
    assert any("홍길동" in unit for unit in extract(str(tmp_path / "a.pdf")))
