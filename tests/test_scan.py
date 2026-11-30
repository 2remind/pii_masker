import pymupdf

import factory
from handlers import scan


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
