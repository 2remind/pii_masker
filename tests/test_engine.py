from core.detectors.propagate import search_patterns
from core.engine import detect
from core.model import Options
from helpers import found, originals, table_doc, text_doc


def test_confirmed_name_is_searched_everywhere():
    doc = table_doc([["성명", "홍길동"]], extra=["홍길동은 성실한 학생임", "홍 길 동 귀하"])
    result = [d for d in detect(doc, Options()) if d.selected and d.type == "name"]
    assert {d.unit_id for d in result} == {"r0c1", "x0", "x1"}


def test_names_shared_from_other_files():
    doc = text_doc("홍길동에게 안내")
    assert originals(doc, "name") == []
    assert ("name", "홍길동") in found(doc, extra_names={"홍길동"})


def test_given_name_only_is_optional():
    doc = table_doc([["성명", "홍길동"]], extra=["길동이 왔다"])
    assert "길동" not in originals(doc, "name")
    assert "길동" in originals(doc, "name", Options(given_name_only=True))


def test_label_found_number_is_searched_everywhere():
    doc = table_doc([["계좌번호", "301-0123-4567-81"]], extra=["입금 301-0123-4567-81 확인"])
    units = {d.unit_id for d in detect(doc, Options()) if d.selected and d.type == "account"}
    assert units == {"r0c1", "x0"}


def test_honorific_names():
    doc = text_doc("김가온 학생과 이도윤씨, 박서준 주무관이 참석")
    assert originals(doc, "name") == ["김가온", "박서준", "이도윤"]


def test_common_words_before_honorific_are_ignored():
    doc = text_doc("고객님, 선생님, 담임선생님, 학부모님, 신청 학생, 지원 학생, 전학생")
    assert originals(doc, "name") == []


def test_bare_name_candidate_only_in_aggressive_level():
    doc = text_doc("참석자 명단에는 한서윤 외")
    assert "한서윤" not in originals(doc, "name")
    assert "한서윤" in originals(doc, "name", Options(level="aggressive"))


def test_low_confidence_kept_for_review():
    doc = text_doc("시행일 1990-01-01")
    low = [d for d in detect(doc, Options()) if d.type == "birth"]
    assert low and not low[0].selected


def test_conservative_level_skips_medium():
    doc = text_doc("김가온 학생")
    assert originals(doc, "name", Options(level="conservative")) == []


def test_user_dictionary():
    options = Options(add_words=["가온초등학교"], exclude_words=["043-290-2000", "홍길동"])
    doc = text_doc("가온초등학교 대표 043-290-2000, 성명: 홍길동")
    result = found(doc, options)
    assert result == {("custom", "가온초등학교")}


def test_org_information_exclusion():
    doc = table_doc([["기관주소", "충청북도 청주시 서원구 청남로 1929"]],
                    extra=["○○교육청 043-290-2000"])
    assert originals(doc, "address") and originals(doc, "phone")
    options = Options(exclude_org=True)
    assert originals(doc, "address", options) == []
    assert originals(doc, "phone", options) == []


def test_overlaps_are_merged():
    doc = text_doc("주소: 충청북도 청주시 상당구 상당로 82")
    spans = [(d.start, d.end) for d in detect(doc, Options()) if d.selected]
    assert len(spans) == 1


def test_words_with_particles_after_labels_are_not_names():
    doc = text_doc("참석자 명단은 별도 송부하고, 작성자 서명이 필요합니다.")
    assert originals(doc, "name") == []


def test_research_keeps_boundaries_when_many_names_are_combined():
    names = ["홍길동", "탁현", "남궁민수", "남궁민", "John Smith"]
    doc = text_doc("홍 길 동, 우탁현, 탁현은, 남궁민수와 남궁민이, John Smith, John Smithson",
                   "번호 301-0123-4567-81, 9301-0123-4567-812")
    result = {(d.unit_id, d.original) for d in detect(doc, Options(), extra_names=names)
              if d.selected and d.type == "name"}
    assert result == {("p0", o) for o in ("홍 길 동", "탁현", "남궁민수", "남궁민", "John Smith")}
    assert sum(d.original == "탁현" for d in detect(doc, Options(), extra_names=names)) == 1


def test_research_uses_few_patterns_for_large_rosters():
    # 이름마다 따로 찾으면 수천 명 명단에서 처리 시간이 몇 분씩 걸립니다.
    names = [a + b + c for a in "김이박최정" for b in "민서지하도" for c in "준윤서연우아원현"]
    numbers = [("phone", f"010-1234-{i:04d}") for i in range(200)]
    assert len(search_patterns(names, numbers)) <= 4
    assert search_patterns([], []) == []


def test_label_found_id_number_is_searched_again():
    options = Options()
    options.enabled |= {"idnum"}
    doc = table_doc([["학번", "20261234"]], extra=["20261234 학생"])
    units = {d.unit_id for d in detect(doc, options) if d.selected}
    assert units == {"r0c1", "x0"}


def test_organisation_detections_are_marked():
    doc = text_doc("○○학교 043-290-2000", "연락처: 010-1234-5678")
    flags = {x.original: x.organisation for x in detect(doc, Options(exclude_org=True))}
    assert flags == {"043-290-2000": True, "010-1234-5678": False}
