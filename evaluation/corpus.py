"""가상 서식과 정답 표를 만듭니다.

    python -m evaluation.corpus            # 개발용: tests/fixtures/corpus
    python -m evaluation.corpus holdout    # 1차 검증용: tests/fixtures/holdout
    python -m evaluation.corpus holdout2   # 2차 검증용: tests/fixtures/holdout2
"""
import csv
import os
import shutil
import sys
import tempfile

from evaluation import forms_hwpx, forms_pdf, forms_xlsx, holdout, holdout2
from evaluation.extract import extract
from evaluation.people import People
from evaluation.plant import Sheet
from evaluation.scoring import Item, validate
from evaluation.writers import excel_to_pdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_DIR = os.path.join(ROOT, "tests", "fixtures", "corpus")
ANSWERS = "정답표.csv"
_COLUMNS = ["문서", "유형", "구분", "이름 변형", "서식 위치", "값", "확인 글자"]
NEUTRAL = "neutral"
SEED = 20261129
HOLDOUT_DIR = os.path.join(ROOT, "tests", "fixtures", "holdout")
HOLDOUT2_DIR = os.path.join(ROOT, "tests", "fixtures", "holdout2")
FORMS = (forms_xlsx.FORMS, forms_hwpx.FORMS, forms_pdf.DRAWN, forms_pdf.EXPORTED)
# 이름: (폴더, 난수 씨앗, 서식)
SETS = {"corpus": (CORPUS_DIR, SEED, FORMS),
        "holdout": (HOLDOUT_DIR, holdout.SEED, holdout.FORMS),
        "holdout2": (HOLDOUT2_DIR, holdout2.SEED, holdout2.FORMS)}


def build(folder, seed=SEED, with_excel=True, forms=FORMS):
    """문서와 정답 표를 만들고 [Sheet] 를 돌려줍니다."""
    os.makedirs(folder, exist_ok=True)
    people = People(seed)
    sheets, exports = [], []
    work = tempfile.mkdtemp()

    def make(form, filename, path):
        sheet = Sheet(people, filename)
        form(sheet, path)
        sheets.append(sheet)

    excel_forms, hwpx_forms, drawn, exported = forms
    for extension, group in ((".xlsx", excel_forms), (".hwpx", hwpx_forms), (".pdf", drawn)):
        for number, form in enumerate(group, 1):
            filename = f"{extension[1:]}{number:02d}_{form.__name__}{extension}"
            make(form, filename, os.path.join(folder, filename))
    if with_excel:
        for number, form in enumerate(exported, len(drawn) + 1):
            filename = f"pdf{number:02d}_{form.__name__}.pdf"
            source = os.path.join(work, f"{form.__name__}.xlsx")
            make(form, filename, source)
            exports.append((source, os.path.join(folder, filename)))
        excel_to_pdf(exports)
    shutil.rmtree(work, ignore_errors=True)
    write_answers(sheets, os.path.join(folder, ANSWERS))
    return sheets


def write_answers(sheets, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(_COLUMNS)
        for sheet in sheets:
            for i in sheet.items:
                writer.writerow([sheet.filename, i.type, i.group, i.variant, i.note, i.value,
                                 "|".join(i.probes)])
            for value in sheet.neutral:
                writer.writerow([sheet.filename, "", NEUTRAL, "", "", value, ""])


def read_answers(path):
    """{파일 이름: (정답 항목 목록, 중립 값 목록)}"""
    documents = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            items, neutral = documents.setdefault(row["문서"], ([], []))
            if row["구분"] == NEUTRAL:
                neutral.append(row["값"])
            else:
                items.append(Item(row["값"], row["유형"], row["구분"],
                                  tuple(row["확인 글자"].split("|")), row["이름 변형"],
                                  row["서식 위치"]))
    return documents


def check(folder):
    """정답 표가 원본 문서와 맞는지. {파일: 문제 목록}"""
    problems = {}
    for filename, (items, _) in read_answers(os.path.join(folder, ANSWERS)).items():
        found = validate(items, extract(os.path.join(folder, filename)))
        if found:
            problems[filename] = found
    return problems


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    folder, seed, forms = SETS[sys.argv[1] if len(sys.argv) > 1 else "corpus"]
    sheets = build(folder, seed, forms=forms)
    print(f"문서 {len(sheets)}개, 정답 {sum(len(s.items) for s in sheets)}건")
    problems = check(folder)
    for filename, found in problems.items():
        print(filename, found[:8])
    sys.exit(1 if problems else 0)
