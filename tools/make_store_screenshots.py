"""README 화면 사진으로 스토어용 화면 사진(1920x1080)을 images/store/ 에 만든다.

창 화면은 늘이지 않고 바탕 위에 그대로 올린다. 화면의 자료는 가상 데이터다.
사용: python tools/make_store_screenshots.py  (Pillow 필요)
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIZE = (1920, 1080)
BG = (31, 42, 68)


def main():
    out = ROOT / "images" / "store"
    out.mkdir(parents=True, exist_ok=True)
    for source, name in (("screenshot.png", "1-main.png"), ("review.png", "2-review.png")):
        with Image.open(ROOT / "images" / source) as shot:
            window = shot.convert("RGBA")
        if window.width > SIZE[0] or window.height > SIZE[1]:
            raise SystemExit(f"{source} 가 {SIZE} 보다 큽니다: {window.size}")
        canvas = Image.new("RGB", SIZE, BG)
        canvas.paste(window, ((SIZE[0] - window.width) // 2, (SIZE[1] - window.height) // 2), window)
        canvas.save(out / name)
        print("wrote", out / name, "from", window.size)


if __name__ == "__main__":
    main()
