"""pii_masker.ico 와 images/icon.png 생성: 글줄 일부를 검게 가린 문서를 그린 단순한 아이콘.
사용: python tools/make_icon.py  (Pillow 필요)"""
import os

from PIL import Image, ImageDraw

SIZES = [16, 24, 32, 48, 64, 128, 256]
BASE = 1024  # 크게 그린 뒤 줄여 가장자리를 부드럽게 한다.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def draw_base():
    img = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([32, 32, 992, 992], radius=200, fill=(31, 42, 68, 255))
    d.rounded_rectangle([220, 140, 804, 884], radius=50, fill=(255, 255, 255, 255))
    for top, split in ((250, 470), (430, 400), (610, 540)):
        d.rounded_rectangle([300, top, split, top + 90], radius=30, fill=(150, 175, 210, 255))
        d.rounded_rectangle([split + 40, top, 724, top + 90], radius=20, fill=(20, 20, 24, 255))
    d.rounded_rectangle([300, 770, 620, 815], radius=22, fill=(150, 175, 210, 255))
    return img


def main():
    base = draw_base()
    frames = [base.resize((s, s), Image.LANCZOS) for s in SIZES]
    frames[-1].save(os.path.join(ROOT, "pii_masker.ico"), format="ICO",
                    sizes=[(s, s) for s in SIZES], append_images=frames[:-1])
    base.save(os.path.join(ROOT, "images", "icon.png"))  # 스토어(MSIX) 아이콘의 원본


if __name__ == "__main__":
    main()
