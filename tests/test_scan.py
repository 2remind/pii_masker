"""스캔 쪽 판별·읽기·가리기 시험. 모든 값은 가상 데이터입니다."""
import pymupdf
import pytest

import factory
from core.model import Options
from handlers import ocr, scan
from handlers.base import HandlerError
from handlers.pdf_handler import PdfHandler
from helpers import needs_ocr


def test_image_only_page_is_scan(tmp_path):
    with pymupdf.open(factory.make_scan_pdf(tmp_path / "s.pdf")) as doc:
        assert scan.is_scan_page(doc[0]) and scan.is_scan_page(doc[1])


def test_text_page_with_small_image_is_not_scan(tmp_path):
    with pymupdf.open(factory.make_pdf(tmp_path / "t.pdf")) as doc:
        assert not scan.is_scan_page(doc[0])


def test_searchable_scan_is_scan_and_text_is_removed(tmp_path):
    with pymupdf.open(factory.make_scan_pdf(tmp_path / "s.pdf", searchable=True)) as doc:
        page = doc[0]
        assert scan.has_text(page) and scan.is_scan_page(page)
        scan.remove_text(page)
        assert page.get_text().strip() == "" and page.get_images()


def test_full_image_with_visible_text_is_not_scan(tmp_path):
    with pymupdf.open(factory.make_scan_pdf(tmp_path / "s.pdf")) as doc:
        factory.pdf_text(doc[0], 72, 800, "쪽 번호 1")
        assert not scan.is_scan_page(doc[0])


def test_view_matrix_rotation_90():
    m = scan.view_matrix((100, 200), 90, 1.0)
    close = lambda p, q: abs(p.x - q[0]) < 1e-6 and abs(p.y - q[1]) < 1e-6
    assert close(pymupdf.Point(0, 0) * m, (200, 0))
    assert close(pymupdf.Point(100, 200) * m, (0, 100))
    assert close(pymupdf.Point(200, 0) * ~m, (0, 0))


@needs_ocr
def test_scan_page_units_are_read(tmp_path):
    handler = PdfHandler(str(factory.make_scan_pdf(tmp_path / "s.pdf")), Options())
    calls = []
    handler.ocr_progress = lambda done, total: calls.append((done, total))
    try:
        document = handler.extract()
        assert calls == [(1, 2), (2, 2)]
        texts = " ".join(u.text for u in document.units.values())
        assert factory.NAME1 in texts and factory.PHONE.replace("-", "")[-4:] in texts
        assert set(handler.scan_pages) == {0, 1}
        assert all(u.location.startswith(("1쪽(스캔)", "2쪽(스캔)"))
                   for u in document.units.values())
        assert all(handler.is_scan_unit(uid) for uid in document.units)
        assert "스캔 쪽 2개는 글자 인식으로 처리했습니다." in handler.warnings
        assert not any("그림 안의 글자" in w for w in handler.warnings)
    finally:
        handler.close()


def test_missing_ocr_fails_scan_file(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "available", lambda: False)
    handler = PdfHandler(str(factory.make_scan_pdf(tmp_path / "s.pdf")), Options())
    with pytest.raises(HandlerError, match="한국어 문자 인식이 없어"):
        handler.extract()
    handler.close()


def test_strings_does_not_ocr(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "read_page", lambda page: pytest.fail("OCR 호출됨"))
    list(PdfHandler.strings(str(factory.make_scan_pdf(tmp_path / "s.pdf")), Options()))
