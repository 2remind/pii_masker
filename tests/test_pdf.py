import os

import pymupdf
import pytest

import factory
from core.model import Options
from core.pipeline import process_files
from helpers import accept_all, needs_ocr


def run(tmp_path, options=None, rotation=0):
    source = factory.make_pdf(tmp_path / "신청서.pdf", rotation)
    results, _ = process_files([str(source)], options or Options(), str(tmp_path / "out"),
                               page_review=accept_all)
    return results[0]


@needs_ocr
@pytest.mark.parametrize("rotation", [0, 90])
def test_text_is_permanently_removed(tmp_path, rotation):
    result = run(tmp_path, rotation=rotation)
    assert result.status == "경고", result.warnings
    with pymupdf.open(result.output) as doc:
        text = "".join(page.get_text() for page in doc)
        for original in [factory.NAME1, factory.NAME2, factory.RRN, factory.PHONE, factory.EMAIL]:
            assert original not in text, original
        for kept in ["학생 상담 신청서", "성명", "연락처", "상담을 신청합니다", "접수 완료", "교육과정", "보호자"]:
            assert kept in text, kept
        assert doc[0].rotation == rotation


@needs_ocr
def test_hidden_places_are_cleaned(tmp_path):
    result = run(tmp_path)
    with pymupdf.open(result.output) as doc:
        assert not doc.metadata["author"] and not doc.metadata["title"]
        assert doc.embfile_count() == 0
        assert not list(doc[0].annots())
        assert not doc[0].get_links()
        assert all(factory.NAME1 not in title for _, title, _ in doc.get_toc())


@needs_ocr
def test_scanned_page_is_reported(tmp_path):
    result = run(tmp_path)
    assert "스캔 쪽 1개는 글자 인식으로 처리했습니다." in result.warnings


@needs_ocr
def test_pdf_always_masks(tmp_path):
    result = run(tmp_path, Options(methods={"name": "pseudo", "phone": "partial"}))
    assert result.items and {item.method for item in result.items} == {"mask"}


def test_encrypted_pdf_is_rejected(tmp_path):
    source = tmp_path / "lock.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(source, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="pw")
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    assert results[0].status == "실패" and any("암호" in w for w in results[0].warnings)


def make_roster(path):
    """테두리 없이 열만 맞춘 명단 (머리글 왼쪽 맞춤, 숫자는 오른쪽에 치우침)."""
    doc = pymupdf.open()
    page = doc.new_page()
    factory.pdf_text(page, 72, 60, "연수 대상자 명단", 16)
    columns = [72, 130, 220, 370, 470]
    rows = [["연번", "성명", "생년월일", "소속", "비고"],
            ["1", factory.NAME1, "1990-01-01", "총무과", "해당없음"],
            ["2", factory.NAME2, "1988-05-05", "행정과", ""],
            ["3", "탁현", "1979-03-02", "총무과", ""]]
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            if text:
                factory.pdf_text(page, columns[c] + (4 if r and c == 2 else 0), 90 + r * 20, text)
    factory.pdf_text(page, 72, 300, "위 대상자는 기한 안에 신청서를 제출하여 주시기 바랍니다.")
    doc.save(path)
    doc.close()
    return path


def test_borderless_roster_columns_are_detected(tmp_path):
    source = make_roster(tmp_path / "명단.pdf")
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    with pymupdf.open(results[0].output) as doc:
        text = doc[0].get_text()
    for original in [factory.NAME1, factory.NAME2, "탁현",
                     "1990-01-01", "1988-05-05", "1979-03-02"]:
        assert original not in text, original
    for kept in ["연수 대상자 명단", "성명", "생년월일", "총무과", "행정과", "해당없음",
                 "신청서를 제출하여"]:
        assert kept in text, kept
    assert results[0].count == 6, [i.type for i in results[0].items]


def test_wide_left_aligned_column_keeps_whole_address(tmp_path):
    # 머리글보다 훨씬 넓은 주소 열도 중간에서 잘리면 안 됩니다.
    doc = pymupdf.open()
    page = doc.new_page()
    for x, text in ((72, "성명"), (140, "연락처"), (270, "주소"), (520, "점수")):
        factory.pdf_text(page, x, 90, text)
    factory.pdf_text(page, 72, 110, factory.NAME1)
    factory.pdf_text(page, 140, 110, factory.PHONE, 9)
    factory.pdf_text(page, 270, 110, factory.ADDRESS, 9)
    factory.pdf_text(page, 525, 110, "95")
    source = tmp_path / "wide.pdf"
    doc.save(source)
    doc.close()
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    with pymupdf.open(results[0].output) as out:
        text = out[0].get_text()
    for original in (factory.NAME1, factory.PHONE, "상당로", "82", "상당구"):
        assert original not in text, original
    assert "95" in text and results[0].count == 3


def test_same_spot_is_redacted_once(tmp_path, monkeypatch):
    # 표 안 글자는 탐지와 다시 찾기에서 두 번 잡힙니다.
    calls = []
    original = pymupdf.Page.add_redact_annot

    def record(page, rect, **kw):
        calls.append((page.number, tuple(rect)))
        return original(page, rect, **kw)

    monkeypatch.setattr(pymupdf.Page, "add_redact_annot", record)
    source = os.path.join(os.path.dirname(__file__), "fixtures", "corpus",
                          "pdf09_excel_contacts.pdf")
    results, _ = process_files([source], Options(), str(tmp_path))
    assert results[0].status != "실패", results[0].warnings
    assert len(calls) == 90         # v1.1.0: 180
