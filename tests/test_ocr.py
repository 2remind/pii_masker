"""OCR 읽기와 좌표 변환 시험. 모든 값은 가상 데이터입니다."""
import pymupdf

import factory
from handlers import ocr, pdf_handler
from helpers import needs_ocr


def test_fix_digits_keeps_length():
    assert ocr.fix_digits("2016,03·10.") == "2016.03.10."
    assert ocr.fix_digits("성명, 홍길동") == "성명, 홍길동"


def test_to_lines_joins_split_syllables_and_scales():
    result = ocr.OcrResult(0.0, [[("홍", 100, 50, 130, 80), ("길동", 132, 50, 190, 80),
                                  ("010-1234-5678", 300, 52, 500, 82)]])
    lines = ocr.to_lines(result, scale=0.5)
    text, boxes = pdf_handler._join(lines)
    assert text.replace(" ", "") == "홍길동010-1234-5678"
    assert "홍길동" in text                       # 좁은 틈은 붙임
    assert boxes[0].x0 == 50 and boxes[0].y0 <= 25 and boxes[0].y1 >= 41


def test_to_page_rotates_clockwise_about_center():
    page = ocr.ScanPage(0, 90.0, (100.0, 100.0), [])
    rect = page.to_page(pymupdf.Rect(110, 99, 112, 101))
    assert rect.contains(pymupdf.Point(100, 111))


def test_pad_values():
    assert ocr.pad(pymupdf.Rect(10, 100, 20, 110)) == pymupdf.Rect(9, 98.8, 21, 111.2)


@needs_ocr
def test_recognize_reads_korean(tmp_path):
    source = factory.make_pdf(tmp_path / "a.pdf")
    with pymupdf.open(source) as doc:
        scan = ocr.read_page(doc[0])
    text = "".join(c for line in scan.lines for c, _, _ in line)
    assert factory.NAME1 in text and "상담" in text
