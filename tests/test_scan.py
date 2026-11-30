"""스캔 쪽 판별·읽기·가리기 시험. 모든 값은 가상 데이터입니다."""
import pymupdf
import pytest

import factory
from core.engine import detect
from core.model import Options
from core.replacer import Replacer
from core.sweep import Sweeper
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


# ───────────── 상자 제안·확정·지우기·검사 ─────────────
def prepared(path):
    options = Options(level="aggressive")
    handler = PdfHandler(str(path), options)
    document = handler.extract()
    detections = handler.dedupe(detect(document, options, extra_names=handler.extra_names))
    replacer = Replacer(options)
    replacer.assign([d for d in detections if d.selected], handler.allowed_methods)
    sweeper = Sweeper(detections, replacer, options, handler.extra_names)
    sweeper.allowed = handler.allowed_methods
    return handler, detections, sweeper, handler.propose_boxes(detections, sweeper)


def save(tmp_path, handler, detections, sweeper, boxes):
    out = str(tmp_path / "out.pdf")
    handler.confirm(boxes, detections)
    handler.apply(detections, sweeper)
    handler.save(out)
    return out


def dark(path, number, rect):
    """회전 0 쪽의 그 영역에서 어두운 점의 비율."""
    with pymupdf.open(path) as doc:
        page = doc[number]
        page.set_rotation(0)
        pix = page.get_pixmap(dpi=150, colorspace=pymupdf.csGRAY,
                              clip=rect + (0.5, 0.5, -0.5, -0.5))
    return sum(v < 64 for v in pix.samples) / len(pix.samples)


@needs_ocr
def test_confirmed_boxes_are_erased(tmp_path):
    source = factory.make_scan_pdf(tmp_path / "s.pdf")
    handler, detections, sweeper, boxes = prepared(source)
    assert any(b.type == "name" for b in boxes) and any(b.type == "phone" for b in boxes)
    assert all(dark(source, b.page, b.rect) < 0.5 for b in boxes)
    out = save(tmp_path, handler, detections, sweeper, boxes)
    assert all(dark(out, b.page, b.rect) > 0.98 for b in boxes)
    assert handler.verify(out, sweeper) == []
    handler.close()


@needs_ocr
def test_image_pixels_are_removed_not_just_covered(tmp_path):
    handler, detections, sweeper, boxes = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    out = save(tmp_path, handler, detections, sweeper, boxes)
    with pymupdf.open(out) as doc:
        info = doc[0].get_image_info(xrefs=True)[0]
        image = pymupdf.Pixmap(doc, info["xref"])
    to_unit = ~pymupdf.Matrix(info["transform"])
    for box in (b for b in boxes if b.page == 0):
        inner = (box.rect + (1, 1, -1, -1)) * to_unit
        values = {image.pixel(x, y)[0]
                  for x in range(int(inner.x0 * image.width) + 1, int(inner.x1 * image.width))
                  for y in range(int(inner.y0 * image.height) + 1, int(inner.y1 * image.height))}
        assert values and max(values) - min(values) <= 8, box.type
    handler.close()


@needs_ocr
def test_box_turned_off_is_not_erased(tmp_path):
    handler, detections, sweeper, boxes = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    off = next(b for b in boxes if b.detection and b.detection.original == factory.NAME2)
    off.on = False
    out = save(tmp_path, handler, detections, sweeper, boxes)
    assert dark(out, off.page, off.rect) < 0.5 and off.detection.selected is False
    handler.close()


@needs_ocr
def test_verify_ignores_boxes_turned_off(tmp_path):
    handler, detections, sweeper, boxes = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    for box in boxes:
        if box.type == "name":
            box.on = False
    out = save(tmp_path, handler, detections, sweeper, boxes)
    assert handler.verify(out, sweeper) == []
    handler.close()


@needs_ocr
def test_verify_reports_unerased_box(tmp_path):
    handler, detections, sweeper, boxes = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    out = save(tmp_path, handler, detections, sweeper, boxes)
    handler.confirmed = boxes + [scan.ScanBox(0, pymupdf.Rect(100, 600, 200, 650),
                                              source="manual")]
    assert "가린 자리가 지워지지 않았습니다." in handler.verify(out, sweeper)
    handler.close()


@needs_ocr
def test_verify_reports_cover_over_remaining_image(tmp_path):
    source = factory.make_scan_pdf(tmp_path / "s.pdf")
    handler, _, sweeper, boxes = prepared(source)
    covered = str(tmp_path / "covered.pdf")
    with pymupdf.open(source) as doc:       # 검은 사각형만 덮은 결과를 흉내 냅니다.
        for box in boxes:
            doc[box.page].draw_rect(box.rect, color=(0, 0, 0), fill=(0, 0, 0))
        doc.save(covered)
    handler.confirmed = boxes
    assert "가린 자리가 지워지지 않았습니다." in handler.verify(covered, sweeper)
    handler.close()


@needs_ocr
def test_verify_reports_readable_original(tmp_path):
    source = factory.make_scan_pdf(tmp_path / "s.pdf")
    handler, _, sweeper, _ = prepared(source)
    handler.confirmed = []
    problems = handler.verify(str(source), sweeper)
    assert any(p.startswith("잔존 검사에서 원문이 남아") and "성명" in p for p in problems)
    assert not any(factory.NAME1 in p for p in problems)
    handler.close()


@needs_ocr
def test_blank_scan_page_manual_box(tmp_path):
    handler, detections, sweeper, boxes = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    assert not [b for b in boxes if b.page == 1]
    assert [v.page for v in handler.scan_views(boxes)] == [0, 1]
    manual = scan.ScanBox(1, pymupdf.Rect(100, 100, 200, 150), source="manual")
    out = save(tmp_path, handler, detections, sweeper, boxes + [manual])
    assert dark(out, 1, manual.rect) > 0.98
    assert handler.verify(out, sweeper) == []
    handler.close()


@needs_ocr
def test_misaligned_invisible_text_is_removed(tmp_path):
    source = factory.make_scan_pdf(tmp_path / "s.pdf", searchable=True, misaligned=True)
    handler, detections, sweeper, boxes = prepared(source)
    out = save(tmp_path, handler, detections, sweeper, boxes)
    with pymupdf.open(out) as doc:
        assert doc[0].get_text().strip() == ""
    assert handler.verify(out, sweeper) == []
    handler.close()


@needs_ocr
@pytest.mark.parametrize("make", [
    lambda path: factory.make_scan_pdf(path, rotation=90),
    factory.make_sideways_scan_pdf,
], ids=["shown_sideways", "stored_sideways"])
def test_rotated_scan_redacts_right_place(tmp_path, make):
    source = make(tmp_path / "s.pdf")
    handler, detections, sweeper, boxes = prepared(source)
    names = [b for b in boxes if b.type == "name"]
    assert names and all(0.03 < dark(source, b.page, b.rect) < 0.6 for b in names)
    view = handler.scan_views(boxes)[0]
    shown = view.image(1.0).size
    assert view.rotation == 90 and shown == (round(view.size[1]), round(view.size[0]))
    out = save(tmp_path, handler, detections, sweeper, boxes)
    assert all(dark(out, b.page, b.rect) > 0.98 for b in names)
    assert handler.verify(out, sweeper) == []
    with pymupdf.open(out) as doc:
        assert doc[0].rotation == 90
    handler.close()


@needs_ocr
def test_apply_without_confirmation_fails(tmp_path):
    handler, detections, sweeper, _ = prepared(factory.make_scan_pdf(tmp_path / "s.pdf"))
    with pytest.raises(HandlerError, match="확인 화면에서 확인해야"):
        handler.apply(detections, sweeper)
    handler.close()
