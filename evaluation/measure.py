"""가상 서식을 비식별화하고 정답 표와 비교합니다.

    python -m evaluation.corpus             # 먼저 문서 만들기 (이미 있으면 생략)
    python -m evaluation.measure            # 개발용 → docs/recall_result.md
    python -m evaluation.measure holdout    # 검증용 → docs/recall_holdout_result.md
"""
import os
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass

from core.model import TYPES, Options
from core.pipeline import _analyze, process_files
from evaluation.corpus import ANSWERS, ROOT, SETS, check, read_answers
from evaluation.extract import extract
from evaluation.scoring import classify, normalize, score

REPORTS = {"corpus": "recall_result.md", "holdout": "recall_holdout_result.md",
           "holdout2": "recall_holdout2_result.md"}
GROUPS = {"format": "형식 항목(번호·이메일)", "labeled": "항목명이 있는 값",
          "repeat": "확인된 이름의 반복", "body_title": "본문 이름 (호칭·직위 있음)",
          "body_bare": "본문 이름 (호칭 없음)"}
VARIANTS = {"common": "일반(3자)", "single": "외자(2자)", "compound": "복성(4자)",
            "rare": "사전에 없는 성", "foreign": "외국인·영문", "spaced": "띄어 쓴 이름"}
FORMATS = {"xlsx": "엑셀", "hwpx": "한글", "pdf": "PDF"}


@dataclass
class DocResult:
    filename: str
    status: str
    warnings: list
    results: list           # scoring.Result
    candidates: set         # 놓쳤지만 검토 화면 후보로는 나온 값
    false_positives: list   # [(유형, 글자)]
    correct: int
    neutral: int


def run_document(path, items, neutral, options, out_dir):
    job = _analyze(path, options)
    detections = job.detections
    if job.handler:
        job.handler.close()
    processed, _ = process_files([path], options, out_dir)
    outcome = processed[0]
    # 저장에 실패하면 아무것도 비식별화되지 않은 것으로 봅니다.
    results = score(items, extract(outcome.output or path))

    pending = [normalize(d.original) for d in detections if not d.selected]
    candidates = {r.item.value for r in results if not r.removed and any(
        probe in text for probe in r.item.probes for text in pending)}
    false_positives, correct, public = [], 0, 0
    for d in detections:
        if not d.selected:
            continue
        kind = classify(d.original, items, neutral)
        if kind == "correct":
            correct += 1
        elif kind == "neutral":
            public += 1
        else:
            false_positives.append((d.type, d.original))
    return DocResult(os.path.basename(path), outcome.status, outcome.warnings, results,
                     candidates, false_positives, correct, public)


def measure(folder, level):
    documents = read_answers(os.path.join(folder, ANSWERS))
    out = tempfile.mkdtemp()
    return [run_document(os.path.join(folder, name), items, neutral, Options(level=level),
                         os.path.join(out, str(index)))
            for index, (name, (items, neutral)) in enumerate(sorted(documents.items()))]


def rate(found, total):
    return f"{found / total:.1%} ({found}/{total})" if total else "-"


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def _recall(docs, keep):
    chosen = [r for d in docs for r in d.results if keep(d, r.item)]
    return rate(sum(r.removed for r in chosen), len(chosen))


def report(runs):
    standard, aggressive = runs["standard"], runs["aggressive"]
    both = (standard, aggressive)
    head = ["표준(기본)", "적극적"]
    text = ["# 재현율 측정 결과 (자동 생성)", "",
            "`python -m evaluation.measure` 가 만든 파일입니다. 해석은 [recall.md](recall.md)를 보세요.", "",
            f"- 문서 {len(standard)}개, 정답 {sum(len(d.results) for d in standard)}건 (모두 가상 데이터)",
            "- 재현율: 정답 가운데 결과 파일에서 알아볼 수 없게 된 비율", ""]

    def section(title, rows):
        text.extend([f"## {title}", "", _table(["구분"] + head, rows)])

    plan = [("주민등록번호·전화·이메일 (목표 99%)",
             lambda d, i: i.type in ("rrn", "phone", "email")),
            ("항목명이 있는 값 (목표 95%)", lambda d, i: i.group == "labeled"),
            ("본문 이름 (목표 미정)", lambda d, i: i.group in ("body_title", "body_bare")),
            ("전체", lambda d, i: True)]
    section("계획서 품질 목표", [[n] + [_recall(r, k) for r in both] for n, k in plan])
    section("구분별", [[label] + [_recall(r, lambda d, i, g=g: i.group == g) for r in both]
                    for g, label in GROUPS.items()])
    section("유형별", [[label] + [_recall(r, lambda d, i, t=t: i.type == t) for r in both]
                    for t, (label, _) in TYPES.items()
                    if any(i.item.type == t for d in standard for i in d.results)])
    section("파일 형식별", [[label] + [_recall(
        r, lambda d, i, f=f: d.filename.endswith(f)) for r in both]
        for f, label in FORMATS.items()])
    section("성명 표기별", [[label] + [_recall(
        r, lambda d, i, v=v: i.type == "name" and i.variant == v) for r in both]
        for v, label in VARIANTS.items()])
    section("문서별", [[a.filename] + [_recall([x], lambda d, i: True) for x in (a, b)]
                    for a, b in zip(standard, aggressive)])

    rows = []
    for docs in both:
        correct = sum(d.correct for d in docs)
        wrong = sum(len(d.false_positives) for d in docs)
        rows.append((rate(correct, correct + wrong), wrong))
    section("과잉 탐지", [["탐지 중 개인정보인 비율", rows[0][0], rows[1][0]],
                       ["개인정보가 아닌데 처리한 건수", rows[0][1], rows[1][1]]])

    for docs, name in zip(both, head):
        wrong = Counter(fp for d in docs for fp in d.false_positives)
        if wrong:
            text.extend([f"### 과잉 탐지 목록 — {name} (많은 순 40개)", "", _table(
                ["유형", "글자", "횟수"],
                [[t, s.replace("\n", " ").replace("|", "/"), n]
                 for (t, s), n in wrong.most_common(40)])])

    missed = [[d.filename, r.item.type, GROUPS[r.item.group], VARIANTS.get(r.item.variant, ""),
               r.item.note, r.item.value, "예" if r.item.value in d.candidates else ""]
              for d in standard for r in d.results if not r.removed]
    text.extend([f"## 놓친 항목 — 표준 ({len(missed)}건)", "", _table(
        ["문서", "유형", "구분", "표기", "서식 위치", "값(가상)", "검토 후보"], missed)])

    troubled = [[d.filename, d.status, " / ".join(d.warnings)]
                for d in standard if d.status == "실패"]
    text.extend(["## 저장에 실패한 문서 — 표준", "",
                 _table(["문서", "상태", "안내"], troubled) if troubled else "없음\n"])
    return "\n".join(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    name = sys.argv[1] if len(sys.argv) > 1 else "corpus"
    folder = SETS[name][0]
    problems = check(folder)
    if problems:
        sys.exit(f"정답 표와 원본이 다릅니다: {problems}")
    runs = {level: measure(folder, level) for level in ("standard", "aggressive")}
    content = report(runs)
    with open(os.path.join(ROOT, "docs", REPORTS[name]), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(content)
    print(content[:content.index("## 문서별")])
