"""스캔 쪽 판별, 가림 상자 자료형, 화면 좌표 계산."""
from collections.abc import Callable
from dataclasses import dataclass

import pymupdf
from PIL import Image

SCAN_COVER = 0.5        # 그림이 쪽 넓이의 이 비율 이상을 덮어야 스캔 쪽으로 봅니다.


def has_text(page: pymupdf.Page) -> bool:
    return bool(page.get_texttrace())


def is_scan_page(page: pymupdf.Page) -> bool:
    """그림이 있고, 글자가 없거나 모두 보이지 않으며, 큰 그림이 쪽을 덮으면 True."""
    images = page.get_image_info()
    if not images:
        return False
    spans = page.get_texttrace()
    if not spans:
        return True
    if any(span.get("type") != 3 for span in spans):    # 3: 보이지 않는 글자
        return False
    area = page.rect.width * page.rect.height
    biggest = max(pymupdf.Rect(i["bbox"]).get_area() for i in images)
    return biggest >= area * SCAN_COVER


def remove_text(page: pymupdf.Page) -> None:
    """그림과 선은 두고 글자만 지웁니다."""
    page.add_redact_annot(page.rect, fill=False)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                          graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)


@dataclass
class ScanBox:
    page: int
    rect: pymupdf.Rect
    on: bool = True
    source: str = "detected"        # detected, swept, manual 중 하나
    type: str = ""
    detection: object = None


@dataclass
class ScanView:
    page: int
    rotation: int
    size: tuple[float, float]       # 회전 0 쪽의 너비, 높이 (pt)
    boxes: list[ScanBox]
    image: Callable[[float], Image.Image]   # 원래 회전대로 그린 쪽 그림. 호출할 때 그립니다.


def view_matrix(size: tuple[float, float], rotation: int, zoom: float) -> pymupdf.Matrix:
    """회전 0 쪽 좌표(pt)를 화면 그림 점으로. 되돌릴 때는 ~matrix."""
    w, h = size
    turn = {0: (1, 0, 0, 1, 0, 0), 90: (0, 1, -1, 0, h, 0),
            180: (-1, 0, 0, -1, w, h), 270: (0, -1, 1, 0, 0, w)}[rotation % 360]
    return pymupdf.Matrix(*turn) * pymupdf.Matrix(zoom, zoom)
