"""가상 서식 PDF 를 스캔본으로 바꿔, 자동으로 제안하는 상자가 개인정보를 얼마나 덮는지 잽니다.

    python -m evaluation.scan      # → docs/recall_scan_result.md (약 5~10분, 한국어 OCR 필요)

확인 화면에서 제안된 상자를 그대로 확정했다고 보고, 원본에서 개인정보가 있던 자리의
잉크(어두운 점)가 상자에 덮였는지 셉니다.
"""
import hashlib
import io
import math
import os
import sys
import tempfile
from collections import Counter, defaultdict

import numpy as np
import pymupdf
from PIL import Image, ImageFilter

from core.model import TYPES, Options
from core.pipeline import process_files
from evaluation.corpus import ANSWERS, ROOT, SETS, read_answers
from evaluation.scoring import HARDEST_FIRST
from handlers import ocr

# 이름: (해상도, 기울기(도), 흐림, 잡음, JPEG 품질)
CONDITIONS = {"good": (300, 0.0, 0.0, 0, 92),
              "straight": (200, 0.0, 0.4, 8, 75),
              "normal": (200, 0.7, 0.4, 8, 75),
              "poor": (150, 1.2, 0.6, 12, 55)}
LABELS = {"good": "깨끗함", "straight": "보통 (바르게)", "normal": "보통 (약간 기움)",
          "poor": "낮은 품질"}
# 시험(2026-11-30) 때의 자동 가림률. 이보다 낮아지면 실패로 알립니다.
BASELINE = {"good": 88.6, "straight": 91.5, "normal": 91.5, "poor": 88.0}
COVERED = 0.9           # 글자 잉크의 이 비율 이상이 덮여야 가린 것으로 봅니다.
REPORT = "recall_scan_result.md"


def accept_all(path, views):
    return [box for view in views for box in view.boxes]


def make_scan(source, target, condition):
    """글자 PDF 를 그림만 있는 PDF 로. 쪽별 (그림, (기울기, 가운데 x, 가운데 y))를 돌려줍니다."""
    dpi, skew, blur, noise, quality = CONDITIONS[condition]
    rng = np.random.default_rng(int(hashlib.sha1(
        (os.path.basename(source) + condition).encode()).hexdigest()[:8], 16))
    pages = []
    with pymupdf.open(source) as document, pymupdf.open() as out:
        for number, page in enumerate(document):
            image = ocr.render(page, dpi).convert("L")
            angle = skew * (1 if number % 2 == 0 else -1)
            if angle:       # 양수 = 시계 방향
                image = image.rotate(-angle, resample=Image.BICUBIC, fillcolor=255)
            if blur:
                image = image.filter(ImageFilter.GaussianBlur(blur))
            if noise:
                array = np.asarray(image, dtype=np.float32) \
                    + rng.normal(0, noise, image.size[::-1])
                image = Image.fromarray(np.clip(array, 0, 255).astype(np.uint8))
            buffer = io.BytesIO()
            image.save(buffer, "JPEG", quality=quality)
            new = out.new_page(width=page.rect.width, height=page.rect.height)
            new.insert_image(new.rect, stream=buffer.getvalue())
            pages.append((np.asarray(Image.open(io.BytesIO(buffer.getvalue()))),
                          (angle, page.rect.width / 2, page.rect.height / 2), page.rect.width))
        out.save(target)
    return pages


def truth_places(source, probes):
    """원본(글자 PDF)에서 확인 글자의 위치: {확인 글자: [(쪽, [글자 상자])]}"""
    places = defaultdict(list)
    flags = pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    with pymupdf.open(source) as document:
        for number, page in enumerate(document):
            chars = [(c["c"], pymupdf.Rect(c["bbox"]))
                     for b in page.get_text("rawdict", flags=flags)["blocks"]
                     for line in b.get("lines", []) for s in line["spans"] for c in s["chars"]
                     if c["c"].strip()]
            text = "".join(c[0] for c in chars)
            for probe in probes:
                start = text.find(probe)
                while start >= 0:
                    places[probe].append((number, [b for _, b in chars[start:start + len(probe)]]))
                    start = text.find(probe, start + 1)
    return places


def mask_of(shape, rects, width):
    scale = shape[1] / width
    mask = np.zeros(shape, bool)
    for r in rects:
        mask[max(int(r.y0 * scale), 0):max(int(math.ceil(r.y1 * scale)), 0),
             max(int(r.x0 * scale), 0):max(int(math.ceil(r.x1 * scale)), 0)] = True
    return mask


def coverage(image, angle, mask, box, width):
    """글자 상자 안의 잉크 가운데 상자에 덮인 비율. 스캔본의 기울기를 따라 옮겨 봅니다."""
    scale = image.shape[1] / width
    t, cx, cy = angle
    step = 0.5 / scale
    x, y = np.meshgrid(np.arange(box.x0 + step, box.x1, step),
                       np.arange(box.y0 + step, box.y1, step))
    c, n = math.cos(math.radians(t)), math.sin(math.radians(t))
    ix = ((cx + (x - cx) * c - (y - cy) * n) * scale).astype(int).clip(0, image.shape[1] - 1)
    iy = ((cy + (x - cx) * n + (y - cy) * c) * scale).astype(int).clip(0, image.shape[0] - 1)
    ink = image[iy, ix] < 128
    return mask[iy, ix][ink].mean() if ink.any() else 1.0


def judge(items, uncovered):
    """score() 와 같은 방식: 남은 횟수만큼 어려운 항목부터 놓친 것으로. [(항목, 가렸는지)]"""
    groups = {}
    for item in items:
        groups.setdefault(item.probes, []).append(item)
    results = []
    for probes, same in groups.items():
        remaining = max(uncovered.get(p, 0) for p in probes)
        for item in sorted(same, key=lambda i: HARDEST_FIRST.index(i.group)):
            results.append((item, remaining <= 0))
            remaining -= 1
    return results


def run_document(source, items, condition, work):
    """(판정 목록, 저장 결과)."""
    scan = os.path.join(work, os.path.basename(source))
    pages = make_scan(source, scan, condition)
    confirmed = []

    def review(path, views):
        confirmed.extend(accept_all(path, views))
        return confirmed

    results, _ = process_files([scan], Options(level="aggressive"),
                               os.path.join(work, "out"), page_review=review)
    masks = [mask_of(image.shape, [b.rect for b in confirmed if b.page == number], width)
             for number, (image, _, width) in enumerate(pages)]
    uncovered = {}
    for probe, found in truth_places(source, {p for i in items for p in i.probes}).items():
        uncovered[probe] = sum(
            min(coverage(pages[n][0], pages[n][1], masks[n], box, pages[n][2])
                for box in boxes) < COVERED
            for n, boxes in found)
    return judge(items, uncovered), results[0]


def documents():
    for name in SETS:
        folder = SETS[name][0]
        for filename, (items, _) in sorted(read_answers(os.path.join(folder, ANSWERS)).items()):
            if filename.endswith(".pdf"):
                yield f"{name}/{filename}", os.path.join(folder, filename), items


def _rate(values):
    return 100 * sum(values) / len(values) if values else 0.0


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def report(runs):
    """runs: {조건: [(문서, 판정 목록, 저장 결과)]}"""
    heads = [LABELS[c] for c in runs]
    judged = {c: [pair for _, pairs, _ in rows for pair in pairs] for c, rows in runs.items()}
    first = next(iter(judged.values()))
    text = ["# 스캔본 자동 가림 측정 결과 (자동 생성)", "",
            "`python -m evaluation.scan` 이 만든 파일입니다. 해석은 [recall.md](recall.md)를 보세요.", "",
            f"- 문서 {len(next(iter(runs.values())))}개, 정답 {len(first)}건 (모두 가상 데이터)",
            "- 가림률: 원본에서 개인정보가 있던 자리의 잉크 90% 이상이 제안 상자에 덮인 비율 (적극적 탐지)",
            ""]

    def section(title, header, rows):
        text.extend([f"## {title}", "", _table(header, rows)])

    section("전체", ["구분"] + heads,
            [["자동 가림률"] + [f"{_rate([ok for _, ok in judged[c]]):.1f}%" for c in runs],
             ["회귀 기준"] + [f"{BASELINE[c]:.1f}%" for c in runs]])
    section("유형별", ["유형"] + heads, [
        [label] + [f"{_rate([ok for i, ok in judged[c] if i.type == t]):.1f}%" for c in runs]
        for t, (label, _) in TYPES.items() if any(i.type == t for i, _ in first)])
    section("저장 결과", ["구분"] + heads, [
        ["저장"] + [sum(bool(r.output) for _, _, r in runs[c]) for c in runs],
        ["저장 못 함"] + [sum(not r.output for _, _, r in runs[c]) for c in runs]])
    reasons = Counter((LABELS[c], r.warnings[-1] if r.warnings else r.status)
                      for c, rows in runs.items() for _, _, r in rows if not r.output)
    text.extend(["## 저장하지 못한 이유", "", _table(
        ["조건", "이유", "문서 수"], [[c, why, n] for (c, why), n in sorted(reasons.items())])
        if reasons else "없음\n"])
    return "\n".join(text)


def main():
    if not ocr.available():
        sys.exit("한국어 문자 인식이 없어 측정할 수 없습니다.")
    runs = {}
    for condition in CONDITIONS:
        runs[condition] = []
        for name, source, items in documents():
            with tempfile.TemporaryDirectory() as work:
                pairs, result = run_document(source, items, condition, work)
            runs[condition].append((name, pairs, result))
            print(condition, name, flush=True)
    content = report(runs)
    with open(os.path.join(ROOT, "docs", REPORT), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(content)
    low = [c for c in runs
           if round(_rate([ok for _, pairs, _ in runs[c] for _, ok in pairs]), 1) < BASELINE[c]]
    if low:
        sys.exit(f"회귀 기준보다 낮습니다: {', '.join(LABELS[c] for c in low)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
