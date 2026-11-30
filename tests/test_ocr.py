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


def _joined(words):
    return pdf_handler._join(ocr.to_lines(ocr.OcrResult(0.0, [words]), scale=1.0))[0]


def test_to_lines_joins_digits_read_one_by_one():
    # 높이 20 → 글자 크기 23. 숫자 사이 틈 15(0.65), 붙임표 옆 틈 21(0.91)
    words = [("0", 0, 0, 12, 20), ("1", 27, 0, 39, 20), ("0", 54, 0, 66, 20),
             ("-", 87, 0, 91, 20), ("1", 112, 0, 124, 20)]
    assert _joined(words) == "010-1"


def test_to_lines_keeps_separate_columns_and_korean_words_apart():
    numbers = [("12", 0, 0, 24, 20), ("34", 60, 0, 84, 20)]          # 틈 36 (1.57)
    korean = [("접수", 0, 0, 40, 20), ("완료", 55, 0, 95, 20)]         # 틈 15 (0.65)
    assert _joined(numbers).split() == ["12", "34"]
    assert _joined(korean) == "접수 완료"
