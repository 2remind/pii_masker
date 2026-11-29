"""재현율 측정(docs/recall.md)에서 확인한 누락·과잉 탐지 원인의 재발 방지 시험."""
import pymupdf
import pytest

import factory
from core.model import Cell, Document, Options, TextUnit
from core.pipeline import process_files
from helpers import found, originals, table_doc, text_doc

NAMES = ["홍길동", "김가온", "이도윤", "박서준", "최민지", "정하늘"]
GUARDIANS = ["강태오", "조은결", "윤지호", "장수아", "임도현", "한예린"]
DATES = ["2013-07-12", "2015-10-19", "2013-11-10", "2011-12-16", "2017-06-22", "2008-03-21"]


# ───────────── A·B. 테두리 없는 PDF ─────────────
def _right(page, edge, y, text, size=10):
    width = pymupdf.get_text_length(text, fontname="korea", fontsize=size)
    factory.pdf_text(page, edge - width, y, text, size)


def _masked_text(tmp_path, document):
    source = tmp_path / "a.pdf"
    document.save(source)
    document.close()
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    assert results[0].output, results[0].warnings
    with pymupdf.open(results[0].output) as out:
        return [page.get_text() for page in out]


def _student_rows(page, top, first, count, header):
    if header:
        for x, text in ((40, "순"), (80, "학생명"), (150, "생년월일"), (290, "보호자명"),
                        (370, "비고")):
            factory.pdf_text(page, x, top, text)
        top += 20
    for i in range(first, first + count):
        y = top + 20 * (i - first)
        _right(page, 77, y, str(i + 1))             # 오른쪽 맞춤 번호가 이름에 바짝 붙음
        factory.pdf_text(page, 80, y, NAMES[i])
        _right(page, 287, y, DATES[i])              # 오른쪽 맞춤 날짜가 다음 열 가까이
        factory.pdf_text(page, 290, y, GUARDIANS[i])
        factory.pdf_text(page, 370, y, "해당없음")


def test_right_aligned_values_stay_in_their_own_columns(tmp_path):
    doc = pymupdf.open()
    _student_rows(doc.new_page(), 90, 0, 6, header=True)
    text = _masked_text(tmp_path, doc)[0]
    for original in NAMES + GUARDIANS + DATES:
        assert original not in text, original
    for kept in ("순", "학생명", "해당없음", "1\n", "6\n"):
        assert kept in text, kept


def test_header_carries_over_to_next_page(tmp_path):
    doc = pymupdf.open()
    _student_rows(doc.new_page(), 760, 0, 2, header=True)
    page = doc.new_page()
    _student_rows(page, 60, 2, 4, header=False)
    text = _masked_text(tmp_path, doc)[1]
    for original in NAMES[2:] + GUARDIANS[2:] + DATES[2:]:
        assert original not in text, original


def test_header_is_not_carried_to_a_different_layout(tmp_path):
    doc = pymupdf.open()
    _student_rows(doc.new_page(), 760, 0, 2, header=True)
    page = doc.new_page()
    for row, words in enumerate((("가구", "구입비", "정산서"), ("조명", "설치비", "내역서"))):
        for x, word in zip((60, 230, 440), words):
            factory.pdf_text(page, x, 60 + row * 20, word)
    text = _masked_text(tmp_path, doc)[1]
    for kept in ("구입비", "정산서", "설치비", "내역서"):
        assert kept in text, kept


def test_bordered_table_without_header_on_next_page(tmp_path):
    xs = [50, 90, 200, 320]
    doc = pymupdf.open()
    for number, rows in enumerate(([["번호", "성명", "소속"], ["1", NAMES[0], "총무과"]],
                                   [["2", NAMES[1], "행정과"], ["3", NAMES[2], "총무과"]])):
        page = doc.new_page()
        top = 90
        for r in range(len(rows) + 1):
            page.draw_line((xs[0], top + 25 * r), (xs[-1], top + 25 * r))
        for x in xs:
            page.draw_line((x, top), (x, top + 25 * len(rows)))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                factory.pdf_text(page, xs[c] + 5, top + 25 * r + 17, value)
    pages = _masked_text(tmp_path, doc)
    assert NAMES[1] not in pages[1] and NAMES[2] not in pages[1]
    assert "행정과" in pages[1]


# ───────────── C. 사전에 없던 항목명·직위 ─────────────
@pytest.mark.parametrize("header", ["당직자", "수령자", "처리 담당", "대상 학생", "담임", "상담자",
                                    "동행자", "인솔 교사"])
def test_role_headers_cover_the_column(header):
    doc = table_doc([["연번", header, "비고"], ["1", "김가온", ""], ["2", "이도윤", ""]])
    assert originals(doc, "name") == ["김가온", "이도윤"]


def test_role_label_cells_in_forms():
    doc = table_doc([["교장", "심가온", "010-1234-5678"], ["주무관", "김준서", "팀장", "박서연"]])
    assert originals(doc, "name") == ["김준서", "박서연", "심가온"]


@pytest.mark.parametrize("text,names", [
    ("주무관 차서훈    팀장 송세훈    과장 전결", ["송세훈", "차서훈"]),
    ("교감 오동현 / 교무부장 박영은", ["박영은", "오동현"]),
    ("작성: 유소안", ["유소안"]),
    ("청구인 대표: 김소연", ["김소연"]),
])
def test_role_before_name_in_text(text, names):
    assert originals(text_doc(text), "name") == names


@pytest.mark.parametrize("text", [
    "교사 연수를 실시합니다.", "학생 지도에 힘써 주시기 바랍니다.", "담당 업무분장 안내",
    "교사: 배치 현황", "학생: 전원 참석", "팀장 회의 결과 보고", "과장 전결 사항",
    "위원 위촉 계획", "강사 수당 지급 기준", "원장 직무대리 지정",
])
def test_role_words_in_ordinary_text_are_not_names(text):
    assert originals(text_doc(text), "name") == []


def test_role_cells_ignore_non_person_values():
    doc = table_doc([["담당", "총무과"], ["교사", "정원 외"], ["학생", "전체"]])
    assert originals(doc, "name") == []


def test_unknown_column_full_of_names_is_detected():
    doc = table_doc([["연번", "성명", "현장 책임"], ["1", "김가온", "이도윤"],
                     ["2", "박서준", "최민지"], ["3", "정하늘", "한지우"]])
    assert {"이도윤", "최민지", "한지우"} <= set(originals(doc, "name"))


def test_unknown_column_of_other_words_is_left_alone():
    doc = table_doc([["연번", "성명", "품목"], ["1", "김가온", "복사용지"],
                     ["2", "박서준", "이동식"], ["3", "정하늘", "복사용지"],
                     ["4", "한지우", "마스크"]])
    assert sorted(originals(doc, "name")) == ["김가온", "박서준", "정하늘", "한지우"]


# ───────────── D. 넓게 띄운 항목명 ─────────────
@pytest.mark.parametrize("text,name", [
    ("성    명: 홍길동", "홍길동"), ("성      명 :  홍 길 동", "홍 길 동"),
    ("(을) 성          명: 김가온", "김가온"),
])
def test_widely_spaced_labels(text, name):
    assert originals(text_doc(text), "name") == [name]


# ───────────── E. 한글로 쓴 외국인 이름 ─────────────
@pytest.mark.parametrize("name", ["응우옌 티 흐엉", "알탄 체첵", "사토 유키", "아리프 라흐만"])
def test_foreign_names_in_hangul_next_to_name_label(name):
    assert originals(table_doc([["성명", name]]), "name") == [name]
    assert originals(text_doc(f"성명: {name}"), "name") == [name]
    doc = table_doc([["성명", name]], extra=[f"{name} 학생 참석"])
    assert {d for _, d in found(doc)} == {name}


@pytest.mark.parametrize("value", ["해당 사항 없음", "추후 통보 예정", "관련 서류 첨부",
                                   "별도 안내 예정", "총무과 행정실"])
def test_phrases_next_to_name_label_are_not_names(value):
    assert originals(table_doc([["성명", value]]), "name") == []


# ───────────── 과잉 탐지 ─────────────
def test_column_rule_stops_at_a_merged_section_title():
    doc = Document()
    rows = [["관계", "성명", "생년월일"], ["배우자", "홍길동", "1990.01.01."], None,
            ["임용일자", "발령사항", "발령청"], ["2015.03.01.", "신규임용", "교육감"]]
    cells = []
    for r, row in enumerate(rows):
        for c, value in enumerate(row or ["임용사항"]):
            uid = f"r{r}c{c}"
            doc.add_unit(TextUnit(uid, value, uid))
            cells.append(Cell(r, c, [uid], colspan=1 if row else 3))
    doc.add_grid("표", cells)
    assert found(doc) == {("name", "홍길동"), ("birth", "1990.01.01.")}


def test_school_principal_title_is_not_a_name():
    assert originals(text_doc("가온중학교장 귀하", "나래고등학교장 직인"), "name") == []
    assert originals(text_doc("김정원 교장 참석"), "name") == ["김정원"]


def test_role_words_as_values_do_not_break_a_roster():
    # 직위·담당 칸의 '교사'·'담임' 때문에 데이터 줄을 머리글로 보면 이름 열이 끊깁니다.
    doc = table_doc([["연번", "성명", "직위", "담당"], ["1", "김가온", "교사", "담임"],
                     ["2", "이도윤", "교사", "담임"], ["3", "박서준", "교사", "담임"]])
    assert originals(doc, "name") == ["김가온", "박서준", "이도윤"]
    doc = table_doc([["성명", "구분", "역할"], ["김가온", "교사", "담임"],
                     ["이도윤", "학생", "위원"]])
    assert originals(doc, "name") == ["김가온", "이도윤"]


def test_role_value_cell_does_not_turn_the_next_cell_into_a_name():
    doc = table_doc([["자", "학생", "동거"], ["모", "교사", "비동거"]])
    assert "동거" not in originals(doc, "name")


def test_excel_header_codes_do_not_hide_labels(tmp_path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.active.append(["내용"])
    wb.active.oddHeader.right.text = "작성: 유소안"
    wb.active.oddHeader.right.size = 9
    wb.active.oddFooter.left.text = "담당자 : 김가온"
    wb.save(tmp_path / "h.xlsx")
    results, _ = process_files([str(tmp_path / "h.xlsx")], Options(), str(tmp_path / "out"))
    out = openpyxl.load_workbook(results[0].output).active
    assert out.oddHeader.right.text == "작성: ■■■" and out.oddHeader.right.size == 9
    assert out.oddFooter.left.text == "담당자 : ■■■"
