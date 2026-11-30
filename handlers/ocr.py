"""Windows 내장 OCR 로 스캔 쪽을 읽고, 글자 좌표를 PDF 좌표로 바꿉니다."""
import asyncio
import math
import re
import statistics
from dataclasses import dataclass, field

import pymupdf
from PIL import Image

OCR_DPI = 150
JOIN_GAP = 0.28         # 낱말 사이 틈이 글자 크기의 이 비율보다 좁으면 붙입니다.
DIGIT_GAP = 0.75        # 숫자끼리는 한 글자씩 끊겨 읽혀 더 넓은 틈도 붙입니다.
MARK_GAP = 1.0          # 〃 숫자와 붙임표·점 사이 (폭이 좁아 틈이 더 넓습니다)
PAD_X = 1.0             # 가림 상자를 좌우로 넓히는 양 (pt)
PAD_Y = 0.12            # 가림 상자를 위아래로 넓히는 양 (높이의 비율)

Word = tuple[str, float, float, float, float]      # 글자, x0, y0, x1, y1 (그림 점)

_engine = None
_available = None


@dataclass
class OcrResult:
    angle: float
    lines: list[list[Word]]


def _get_engine():
    global _engine
    if _engine is None:
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine
        _engine = OcrEngine.try_create_from_language(Language("ko"))
    return _engine


def available() -> bool:
    """winrt 를 불러올 수 있고 한국어 인식기가 있으면 True. 결과는 기억해 둡니다."""
    global _available
    if _available is None:
        try:
            _available = _get_engine() is not None
        except Exception:
            _available = False
    return _available


def render(page: pymupdf.Page, dpi: int = OCR_DPI) -> Image.Image:
    pix = page.get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def recognize(image: Image.Image) -> OcrResult:
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter
    writer = DataWriter()
    writer.write_bytes(image.convert("RGBA").tobytes("raw", "BGRA"))
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        writer.detach_buffer(), BitmapPixelFormat.BGRA8, image.width, image.height)

    async def run():
        return await _get_engine().recognize_async(bitmap)

    result = asyncio.run(run())
    lines = []
    for line in result.lines:
        words = []
        for word in line.words:
            r = word.bounding_rect
            words.append((word.text, r.x, r.y, r.x + r.width, r.y + r.height))
        lines.append(words)
    return OcrResult(result.text_angle or 0.0, lines)


def fix_digits(text: str) -> str:
    """숫자 사이의 , · ㆍ 를 . 로 바꿉니다. 길이는 그대로입니다."""
    return re.sub(r"(?<=\d)[,·ㆍ](?=\d)", ".", text)


def _join_gap(before: str, after: str) -> float:
    """두 낱말을 붙여 읽을 최대 틈 (글자 크기의 비율)."""
    pair = before[-1] + after[0]
    if all(c.isdigit() for c in pair):
        return DIGIT_GAP
    if any(c.isdigit() for c in pair) and any(c in "-.,·ㆍ" for c in pair):
        return MARK_GAP
    return JOIN_GAP


def to_lines(result: OcrResult, scale: float) -> list[list[tuple[str, pymupdf.Rect, float]]]:
    """OCR 결과를 pdf_handler 의 글자 목록과 같은 모양으로. 좌표는 OCR 좌표계 pt."""
    lines = []
    for words in result.lines:
        words = sorted(words, key=lambda w: w[1])
        if not words:
            continue
        top = min(w[2] for w in words) * scale
        bottom = max(w[4] for w in words) * scale
        size = statistics.median(w[4] - w[2] for w in words) * scale * 1.15
        top = min(top, bottom - size * 0.8)
        texts, spans = [], []
        for index, (text, x0, _, x1, _) in enumerate(words):
            x0, x1 = x0 * scale, x1 * scale
            if index + 1 < len(words):
                following = words[index + 1][1] * scale
                gap = _join_gap(text, words[index + 1][0])
                if following - x1 < size * gap:             # 음절마다 끊긴 낱말은 붙입니다.
                    x1 = following
            step = (x1 - x0) / max(len(text), 1)
            for position in range(len(text)):
                spans.append((x0 + step * position, x0 + step * (position + 1)))
            texts.append(text)
        fixed = fix_digits("".join(texts))
        line = [(char, pymupdf.Rect(a, top, b, bottom), size)
                for char, (a, b) in zip(fixed, spans)]
        if line:
            lines.append(line)
    return lines


@dataclass
class ScanPage:
    number: int
    angle: float
    center: tuple[float, float]
    lines: list
    matrix: pymupdf.Matrix = field(default_factory=lambda: pymupdf.Matrix(1, 1))  # 읽은 방향 → 회전 0

    def to_page(self, rect: pymupdf.Rect) -> pymupdf.Rect:
        """OCR 좌표의 상자를 기울기만큼 시계 방향으로 돌리고 회전 0 쪽 좌표의 사각형으로."""
        theta = math.radians(self.angle)
        cos, sin = math.cos(theta), math.sin(theta)
        cx, cy = self.center
        points = [(cx + (x - cx) * cos - (y - cy) * sin, cy + (x - cx) * sin + (y - cy) * cos)
                  for x in (rect.x0, rect.x1) for y in (rect.y0, rect.y1)]
        upright = pymupdf.Rect(min(p[0] for p in points), min(p[1] for p in points),
                               max(p[0] for p in points), max(p[1] for p in points))
        return upright * self.matrix


def read_page(page: pymupdf.Page, rotation: int = 0) -> ScanPage:
    """회전 0 상태의 쪽을 받아 읽습니다. rotation(원래 쪽 회전)이 있으면 보이는 방향과
    저장된 방향을 모두 읽어 더 많이 읽힌 쪽을 씁니다. 끝나면 쪽 회전은 0 입니다."""
    best = None
    for turn in dict.fromkeys((rotation % 360, 0)):
        page.set_rotation(turn)
        result = recognize(render(page))
        score = sum(len(word[0]) ** 2 for line in result.lines for word in line)
        if best is None or score > best[0]:
            center = (page.rect.width / 2, page.rect.height / 2)
            best = score, result, center, pymupdf.Matrix(page.derotation_matrix)
    page.set_rotation(0)
    _, result, center, matrix = best
    return ScanPage(page.number, result.angle, center, to_lines(result, 72 / OCR_DPI), matrix)


def pad(rect: pymupdf.Rect) -> pymupdf.Rect:
    """가림 상자를 좌우 PAD_X, 위아래 높이의 PAD_Y 만큼 넓힙니다."""
    height = rect.height
    return pymupdf.Rect(rect.x0 - PAD_X, rect.y0 - height * PAD_Y,
                        rect.x1 + PAD_X, rect.y1 + height * PAD_Y)
