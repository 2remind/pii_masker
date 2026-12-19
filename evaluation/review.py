"""검토 화면을 썼을 때의 재현율. 후보 중 정답만 켜는 '올바른 검토자'를 흉내 냅니다.

    python -m evaluation.review     # 세 세트 → docs/recall_review_result.md
"""
import os
import statistics
import sys
import tempfile

from core.job import BatchJob, list_review
from core.model import Options
from core.pipeline import FAILED, process_files
from core.review import MAYBE
from evaluation.corpus import ANSWERS, ROOT, SETS, check, read_answers
from evaluation.extract import extract
from evaluation.measure import rate
from evaluation.scoring import classify, score

REPORT = "recall_review_result.md"
NAMES = {"corpus": "개발용", "holdout": "1차 검증용", "holdout2": "2차 검증용"}


def run_document(path, items, neutral, out_dir):
    """(검토 전 채점, 검토 후 채점, 후보 묶음 수, 검토 후 상태)"""
    plain, _ = process_files([path], Options(), os.path.join(out_dir, "before"))
    shown = []

    def ask(reviews, number):
        for review in reviews:
            candidates = review.zone(MAYBE)
            shown.append(len(candidates))
            for group in candidates:
                if classify(group.value, items, neutral) == "correct":
                    group.set(True)
        return True

    reviewed, _ = BatchJob([path], Options(), os.path.join(out_dir, "after"),
                           review=list_review(ask)).run()
    # 저장에 실패하면 아무것도 비식별화되지 않은 것으로 봅니다.
    before = score(items, extract(plain[0].output or path))
    after = score(items, extract(reviewed[0].output or path))
    return before, after, sum(shown), reviewed[0]


def measure(folder):
    documents = read_answers(os.path.join(folder, ANSWERS))
    out = tempfile.mkdtemp()
    return [(name, *run_document(os.path.join(folder, name), items, neutral,
                                 os.path.join(out, str(index))))
            for index, (name, (items, neutral)) in enumerate(sorted(documents.items()))]


def report(runs):
    rows, failed, missed = [], [], []
    for key, documents in runs.items():
        before = [r for d in documents for r in d[1]]
        after = [r for d in documents for r in d[2]]
        counts = [d[3] for d in documents]
        rows.append([NAMES[key], len(documents),
                     rate(sum(r.removed for r in before), len(before)),
                     rate(sum(r.removed for r in after), len(after)),
                     f"{statistics.median(counts):g} / {max(counts)}"])
        failed += [[NAMES[key], d[0], " / ".join(d[4].warnings)]
                   for d in documents if d[4].status == FAILED]
        if key == "holdout2":
            missed = [[d[0], r.item.type, r.item.group, r.item.note, r.item.value]
                      for d in documents for r in d[2] if not r.removed]

    def table(header, body):
        lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        lines += ["| " + " | ".join(str(c).replace("\n", " ").replace("|", "/")
                                    for c in row) + " |" for row in body]
        return "\n".join(lines)

    text = ["# 검토 화면을 썼을 때의 재현율 (자동 생성)", "",
            "`python -m evaluation.review` 가 만든 파일입니다. 표준 설정, 모두 가상 데이터입니다.",
            "'올바른 검토자'는 '확인 필요' 묶음 중 개인정보인 것만 켜고 나머지는 그대로 둡니다. "
            "실제 사람의 검토는 이보다 나쁠 수 있습니다.", "",
            table(["문서 세트", "문서", "검토 전", "검토 후", "파일당 후보 묶음 (중앙값 / 최대)"], rows),
            "", "## 저장에 실패한 문서", "",
            table(["세트", "문서", "안내"], failed) if failed else "없음", "",
            f"## 2차 검증용에서 검토 후에도 놓친 항목 ({len(missed)}건)", "",
            table(["문서", "유형", "구분", "서식 위치", "값(가상)"], missed)]
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    runs = {}
    for name in NAMES:
        folder = SETS[name][0]
        problems = check(folder)
        if problems:
            sys.exit(f"정답 표와 원본이 다릅니다: {problems}")
        runs[name] = measure(folder)
    content = report(runs)
    with open(os.path.join(ROOT, "docs", REPORT), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(content)
