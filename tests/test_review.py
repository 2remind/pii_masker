import openpyxl
import pytest

import factory
from core.model import Options
from core.pipeline import _analyze, _finish
from core.replacer import Replacer
from core.review import AUTO, MAYBE, ORG, build_reviews, confirm


def book(tmp_path, rows, shared=False):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    path = str(tmp_path / "a.xlsx")
    wb.save(path)
    if shared:
        factory.to_shared_strings(path)
    return path


@pytest.fixture
def review_of():
    jobs = []

    def make(path, options=None):
        job = _analyze(path, options or Options())
        assert job.handler, job.result.warnings
        jobs.append(job)
        return build_reviews([job])[0]

    yield make
    for job in jobs:
        if job.handler:
            job.handler.close()


def group(review, value, zone=None):
    return next(g for g in review.groups if g.value == value and zone in (None, g.zone))


def test_candidates_start_off_and_automatic_values_start_on(tmp_path, review_of):
    review = review_of(book(tmp_path, [["성명", "홍길동"], ["", ""], ["김하준"]]))
    candidate, automatic = group(review, "김하준"), group(review, "홍길동")
    assert (candidate.zone, candidate.state) == (MAYBE, False)
    assert (automatic.zone, automatic.state) == (AUTO, True)
    assert review.label == "확인 1"


def test_shared_string_counts_every_cell(tmp_path, review_of):
    rows = [["성명"]] + [["홍길동"]] * 5
    review = review_of(book(tmp_path, rows, shared=True))
    found = group(review, "홍길동")
    assert len(found.spots) == 1 and found.count == 5
    assert found.spots[0].places == [f"Sheet!A{n}" for n in range(2, 7)]


def test_candidate_places_found_by_searching_again_are_listed(tmp_path, review_of):
    review = review_of(book(tmp_path, [["김하준"], ["김하준이랑 갔다"]]))
    found = group(review, "김하준", MAYBE)
    assert len(found.spots) == 2 and found.state is False


def test_place_that_will_be_swept_is_turned_on(tmp_path, review_of):
    review = review_of(book(tmp_path, [["성명", "홍길동"], ["홍길동이랑 갔다"]]))
    found = group(review, "홍길동")
    assert found.zone == AUTO and found.state is True and len(found.spots) == 2
    assert review.zone(MAYBE) == []


def test_organisation_phone_has_its_own_zone(tmp_path, review_of):
    path = book(tmp_path, [["연락처", "043-290-2000"], ["○○학교 043-290-2000"]])
    review = review_of(path, Options(exclude_org=True))
    assert [g.zone for g in review.groups] == [AUTO, ORG]
    assert review.zone(ORG)[0].state is False
    assert review.label == "확인 0"


def test_scan_detections_are_not_listed(tmp_path, review_of):
    from helpers import needs_ocr
    if needs_ocr.args[0]:
        pytest.skip("한국어 OCR 없음")
    review = review_of(str(factory.make_scan_pdf(tmp_path / "s.pdf")))
    assert review.groups == [] and review.label == "스캔"


def test_text_candidates_of_a_scan_file_start_on(tmp_path, review_of):
    from helpers import needs_ocr
    if needs_ocr.args[0]:
        pytest.skip("한국어 OCR 없음")
    scan = factory.make_scan_pdf(tmp_path / "s.pdf")
    import pymupdf
    with pymupdf.open(scan) as doc:
        page = doc.new_page()
        factory.pdf_text(page, 72, 100, "김하준")
        doc.save(tmp_path / "mixed.pdf")
    review = review_of(str(tmp_path / "mixed.pdf"))
    found = group(review, "김하준")
    assert found.zone == MAYBE and found.state is True


def test_context_shows_label_then_value(tmp_path, review_of):
    review = review_of(book(tmp_path, [["성명", "홍길동"]]))
    spot = group(review, "홍길동").spots[0]
    assert review.context_text(spot, False) == "성명 | 홍○동"
    assert review.context_text(spot, True) == "성명 | 홍길동"


def test_context_uses_column_header_when_label_is_unknown(tmp_path, review_of):
    rows = [["2026년 점검표"], [], ["점검일", "점검 확인"]]
    rows += [[f"3/{n}", name] for n, name in enumerate(
        ["김하준", "이서연", "박지호", "최예은", "정도윤", "강하은", "조시우", "윤지아"], 1)]
    review = review_of(book(tmp_path, rows))
    spot = group(review, "김하준").spots[0]
    assert review.context_text(spot, False).startswith("점검 확인 | ")


def test_context_hides_other_detected_values(tmp_path, review_of):
    review = review_of(book(tmp_path, [["성명: 홍길동 010-1234-5678"]]))
    spot = group(review, "홍길동").spots[0]
    text = review.context_text(spot, False)
    assert "010-****-56" in text and "1234" not in text and "홍길동" not in text


def test_context_is_cut_to_twelve_letters(tmp_path, review_of):
    before, after = "가" * 20, "나" * 20
    review = review_of(book(tmp_path, [[f"{before} 성명: 홍길동 / {after}"]]))
    spot = group(review, "홍길동").spots[0]
    text = review.context_text(spot, True)
    head, _, tail = text.partition("홍길동")
    assert head.startswith("…") and len(head) == 13
    assert tail.endswith("…") and len(tail) == 13


def test_confirm_marks_every_listed_place(tmp_path, review_of):
    review = review_of(book(tmp_path, [["성명", "홍길동"], ["김하준"]]))
    confirm([review])
    assert all(s.detection.decided for g in review.groups for s in g.spots)


# ───────────── 고른 대로 저장 ─────────────
def save(job, tmp_path):
    _finish(job, Replacer(job.options), str(tmp_path / "out"), "_비식별")
    assert job.result.output, job.result.warnings
    return job.result.output


def choose(review_of, path, on):
    review = review_of(path)
    for item in review.groups:
        if item.value in on:
            item.set(on[item.value])
    confirm([review])
    return review.job


def test_chosen_values_are_saved_in_xlsx(tmp_path, review_of):
    path = book(tmp_path, [["성명", "김민수"], ["", ""], ["김하준"], ["성명", "김민"]], shared=True)
    job = choose(review_of, path, {"김민수": False, "김하준": True, "김민": True})
    text = factory.zip_text(save(job, tmp_path))
    assert "김민수" in text and "김하준" not in text
    ws = openpyxl.load_workbook(job.result.output).active
    assert ws["B4"].value == "■■"


def test_chosen_values_are_saved_in_hwpx(tmp_path, review_of):
    body = (factory.table([["성명", "김민수"], ["성명", "김민"]]) + factory.para("김하준"))
    job = choose(review_of, str(factory.make_hwpx(tmp_path / "a.hwpx", body=body)),
                 {"김민수": False, "김하준": True, "김민": True})
    text = factory.zip_text(save(job, tmp_path))
    assert "김민수" in text and "김하준" not in text
    assert "<hp:t>■■</hp:t>" in text


def test_chosen_values_are_saved_in_pdf(tmp_path, review_of):
    import pymupdf
    path = str(tmp_path / "a.pdf")
    with pymupdf.open(factory.make_pdf(tmp_path / "source.pdf")) as doc:
        doc.delete_page(1)          # 둘째 쪽은 스캔 쪽
        doc.save(path)
    job = choose(review_of, path, {factory.NAME1: False})
    with pymupdf.open(save(job, tmp_path)) as doc:
        text = "".join(page.get_text() for page in doc)
    assert factory.NAME1 in text and factory.PHONE not in text
