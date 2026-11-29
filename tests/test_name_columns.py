"""항목명을 몰라도 열의 내용으로 성명 열을 판단합니다. PDF 머리글 판정도 표와 같게 합니다."""
import pymupdf
import pytest

import factory
from core.model import Options
from core.pipeline import process_files
from helpers import originals, table_doc

PEOPLE = ["김가온", "이도윤", "박서준", "최민지", "정하늘", "한지우"]


def roster(header, values, extra_headers=("번호", "비고")):
    """[번호, header, 비고] 표."""
    first, last = extra_headers
    return table_doc([[first, header, last]]
                     + [[str(i), value, ""] for i, value in enumerate(values, 1)])


# ───────────── 항목명을 모르는 열 ─────────────
def test_table_without_any_known_label():
    doc = table_doc([["대출일", "도서명", "빌려간 분", "여부"]]
                    + [[f"3. {i}.", "어린 왕자", name, "반납"] for i, name in enumerate(PEOPLE)])
    assert originals(doc, "name") == sorted(PEOPLE)


def test_rare_single_compound_and_foreign_names_in_a_name_column():
    values = ["김가온", "이도윤", "박서준", "최민지", "정솔", "남궁민수", "뇌승율", "응우옌 티 흐엉",
              "Emily Carter"]
    assert originals(roster("봉사 도우미", values), "name") == sorted(values)


def test_column_with_many_less_common_surnames():
    # 흔한 성이 일부만 있어도 사람 이름 모양이 대부분이면 성명 열입니다.
    values = ["김가온", "이도윤", "박서준", "남도현", "하지민", "성유나", "곽태민"]
    assert originals(roster("맡은 이", values), "name") == sorted(values)


def test_column_without_header_row():
    doc = table_doc([[str(i), name, "참석"] for i, name in enumerate(PEOPLE, 1)])
    assert originals(doc, "name") == sorted(PEOPLE)


def test_repeating_staff_column():
    values = ["김가온", "이도윤", "박서준"] * 4
    assert originals(roster("차량 선생", values), "name") == sorted(set(values))


# ───────────── 사람이 아닌 열은 그대로 ─────────────
@pytest.mark.parametrize("header,values", [
    ("도서명", ["정원의 하루", "한국사", "우주선", "이야기", "마당극", "신세계"]),
    ("품목", ["복사용지", "이동식", "마스크", "교과서", "안전모", "전지가위"]),
    ("상태", ["양호", "주의", "정상", "고장", "수리", "양호"]),
    ("구분", ["장려상", "우수상", "개근상", "봉사상", "공로상", "표창장"]),
    ("할 일", ["안전점검", "서류정리", "시설보수", "장부기록", "회의준비", "환경미화"]),
    ("부서", ["총무과", "행정과", "재정과", "시설과", "교육과", "기획과"]),
    ("동네", ["오송읍", "사직동", "복대동", "금천동", "용암동", "성화동"]),
    ("반 이름", ["장미반", "백합반", "국화반", "민들레", "진달래", "해바라기"]),
    ("준비물", ["색연필", "도화지", "수채물감", "가위", "풀", "색종이"]),
    ("신청 과목", ["정보", "국어", "한문", "음악", "미술", "체육"]),
    ("점심 반찬", ["김치전", "배추국", "조림", "장조림", "오이무침", "백김치"]),
])
def test_non_person_columns_are_left_alone(header, values):
    assert originals(roster(header, values), "name") == []


def test_short_column_is_not_judged_by_content():
    assert originals(roster("맡은 이", ["김가온", "이도윤"]), "name") == []


# ───────────── PDF 머리글 판정 ─────────────
def _pdf(tmp_path, header, rows, xs):
    doc = pymupdf.open()
    page = doc.new_page()
    for r, row in enumerate([header] + rows):
        for x, text in zip(xs, row):
            factory.pdf_text(page, x, 90 + r * 20, text)
    source = tmp_path / "a.pdf"
    doc.save(source)
    doc.close()
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    with pymupdf.open(results[0].output) as out:
        return out[0].get_text()


def test_pdf_header_with_two_known_labels_among_unknown_words(tmp_path):
    rows = [[f"3. {i}.", "정솔", "남궁민수", "진로"] for i in range(1, 3)]
    rows[1][1], rows[1][2] = "서하온", "황보다온"
    text = _pdf(tmp_path, ["접수일", "학생", "학부모", "상담 주제"], rows, [50, 140, 260, 400])
    for original in ("정솔", "남궁민수", "서하온", "황보다온"):
        assert original not in text, original
    assert "상담 주제" in text and "진로" in text


def test_pdf_list_without_any_known_label(tmp_path):
    rows = [["어린 왕자", name, "반납"] for name in PEOPLE]
    text = _pdf(tmp_path, ["도서명", "빌려간 분", "여부"], rows, [60, 220, 380])
    for name in PEOPLE:
        assert name not in text, name
    assert text.count("어린 왕자") == 6


def test_pdf_prose_is_not_read_as_a_table(tmp_path):
    doc = pymupdf.open()
    page = doc.new_page()
    lines = ["안내 말씀", "정해진 기간 안에 신청하여 주시기 바랍니다.", "이번 행사는 강당에서 진행합니다.",
             "문의 사항은 행정실로 연락하시기 바랍니다.", "전년도 자료를 참고하여 주십시오."]
    for i, line in enumerate(lines):
        factory.pdf_text(page, 60, 90 + i * 20, line)
    source = tmp_path / "b.pdf"
    doc.save(source)
    doc.close()
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out2"))
    assert results[0].count == 0


@pytest.mark.parametrize("title", ["봉사자", "인솔자", "강사명", "전달자"])
def test_name_shaped_column_title_is_not_masked(title):
    found_names = originals(roster(title, PEOPLE), "name")
    assert title not in found_names and set(PEOPLE) <= set(found_names)


def test_column_judgement_stops_at_total_and_long_gap():
    doc = table_doc([["번호", "맡은 이"], ["1", "김가온"], ["2", "이도윤"], ["3", "박서준"],
                     ["합계", "삼명"], ["", "박총무"]])
    assert originals(doc, "name") == ["김가온", "박서준", "이도윤"]


def test_item_value_in_a_short_form_column_is_not_a_name():
    # 서식의 값 열에는 이름과 물품·증명서 이름이 섞여 있습니다.
    doc = table_doc([["신고인", "최소희", "연락처", "010-1234-5678"],
                     ["습득자", "유현윤", "습득 장소", "본관 2층"],
                     ["물품", "검은색 필통", "습득 일시", "2027. 4. 2."],
                     ["인계 받은 사람", "최나우", "보관 장소", "교무실"]])
    assert "검은색 필통" not in originals(doc, "name")
