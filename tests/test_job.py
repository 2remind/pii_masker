import os
import subprocess
import sys

import openpyxl
import pymupdf
import pytest

import factory
from core import pipeline
from core.job import BatchJob, list_review
from core.model import Options
from core.report import write_report
from handlers.pdf_handler import PdfHandler
from handlers.xlsx_handler import XlsxHandler


def book(tmp_path, name, rows=(("성명", "홍길동"),)):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(tmp_path / name)
    return str(tmp_path / name)


def out(tmp_path):
    return str(tmp_path / "out")


def temporaries(tmp_path):
    folder = tmp_path / "out"
    return [p.name for p in folder.glob("~작업중*")] if folder.exists() else []


def recorder(events):
    def progress(stage, done, total, path, result):
        if result is None:
            events.append((stage, os.path.basename(path)))
    return progress


def test_every_file_is_analysed_before_review_and_saved_after(tmp_path):
    events = []

    def review(jobs, number):
        events.append(("review", [os.path.basename(j.result.path) for j in jobs], number))
        return True

    paths = [book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx")]
    results, _ = BatchJob(paths, Options(), out(tmp_path), progress=recorder(events),
                          review=review).run()
    assert events == [("find", "a.xlsx"), ("find", "b.xlsx"),
                      ("review", ["a.xlsx", "b.xlsx"], 0),
                      ("save", "a.xlsx"), ("save", "b.xlsx")]
    assert [r.status for r in results] == ["완료", "완료"]


def test_large_work_is_split_by_unit_limit(tmp_path):
    numbers = []
    paths = [book(tmp_path, f"{n}.xlsx") for n in "abc"]     # 파일마다 덩어리 2개
    results, _ = BatchJob(paths, Options(), out(tmp_path), unit_limit=3,
                          review=lambda jobs, n: numbers.append((n, len(jobs))) or True).run()
    assert numbers == [(1, 2), (2, 1)]
    assert [r.path for r in results] == paths and all(r.output for r in results)


def test_share_names_is_never_split(tmp_path):
    numbers = []
    paths = [book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx", [["홍길동이 왔다"]])]
    results, _ = BatchJob(paths, Options(share_names=True), out(tmp_path), unit_limit=0,
                          review=lambda jobs, n: numbers.append(n) or True).run()
    assert numbers == [0]
    assert results[1].count == 1


def test_skipped_file_is_not_saved(tmp_path):
    def review(jobs, number):
        jobs[0].skipped = True
        return True

    results, _ = BatchJob([book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx")], Options(),
                          out(tmp_path), review=review).run()
    assert [r.status for r in results] == ["건너뜀", "완료"]
    assert os.listdir(out(tmp_path)) == ["b_비식별.xlsx"]


def test_review_returning_false_cancels_everything(tmp_path):
    paths = [book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx")]
    results, _ = BatchJob(paths, Options(), out(tmp_path), review=lambda j, n: False).run()
    assert [r.status for r in results] == ["취소", "취소"]
    assert not os.path.exists(out(tmp_path)) or not os.listdir(out(tmp_path))


@pytest.mark.parametrize("step", ["extract", "detect", "apply", "save", "strings"])
def test_cancel_at_any_step_leaves_no_temporary_file(tmp_path, monkeypatch, step):
    paths = [book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx")]
    batch = BatchJob(paths, Options(), out(tmp_path), unit_limit=0)
    second = []

    def after_second(function):
        def wrapped(*args, **kwargs):
            if second:
                batch.cancel()
            return function(*args, **kwargs)
        return wrapped

    batch.progress = lambda stage, done, total, path, result: \
        second.append(1) if (stage, done, result) == ("find", 1, None) else None
    if step == "detect":
        monkeypatch.setattr(pipeline, "detect", after_second(pipeline.detect))
    elif step == "strings":
        original = XlsxHandler.strings.__func__
        monkeypatch.setattr(XlsxHandler, "strings", classmethod(after_second(original)))
    else:
        monkeypatch.setattr(XlsxHandler, step, after_second(getattr(XlsxHandler, step)))
    results, _ = batch.run()
    assert [r.status for r in results] == ["완료", "취소"]
    assert temporaries(tmp_path) == []
    assert os.listdir(out(tmp_path)) == ["a_비식별.xlsx"]


def test_pdf_cancel_is_checked_between_pages(tmp_path, monkeypatch):
    path = str(tmp_path / "a.pdf")
    with pymupdf.open() as doc:
        for _ in range(3):
            factory.pdf_text(doc.new_page(), 72, 100, "성명: 홍길동")
        doc.save(path)
    read = []
    batch = BatchJob([path], Options(), out(tmp_path))
    original = PdfHandler._read_page

    def read_page(self, number, page):
        read.append(number)
        if number == 1:
            batch.cancel()
        return original(self, number, page)

    monkeypatch.setattr(PdfHandler, "_read_page", read_page)
    results, _ = batch.run()
    assert read == [0, 1] and results[0].status == "취소"


def test_leftovers_are_cleaned_when_work_starts(tmp_path):
    os.makedirs(out(tmp_path))
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    left = tmp_path / "out" / f"~작업중_{process.pid}.xlsx"
    left.write_bytes(b"x")
    BatchJob([book(tmp_path, "a.xlsx")], Options(), out(tmp_path)).run()
    assert not left.exists()


def test_failure_after_review_affects_only_that_file(tmp_path, monkeypatch):
    original = XlsxHandler.save

    def save(self, path):
        if self.path.endswith("a.xlsx"):
            raise PermissionError
        return original(self, path)

    monkeypatch.setattr(XlsxHandler, "save", save)
    results, _ = BatchJob([book(tmp_path, "a.xlsx"), book(tmp_path, "b.xlsx")], Options(),
                          out(tmp_path), review=lambda j, n: True).run()
    assert [r.status for r in results] == ["실패", "완료"]
    assert temporaries(tmp_path) == []


def test_all_files_failing_skips_review(tmp_path):
    for name in ("a.xlsx", "b.pdf"):
        (tmp_path / name).write_bytes(b"broken")
    asked = []
    results, _ = BatchJob([str(tmp_path / "a.xlsx"), str(tmp_path / "b.pdf")], Options(),
                          out(tmp_path), review=lambda j, n: asked.append(1) or True).run()
    assert asked == []
    assert [r.status for r in results] == ["실패", "실패"] and all(r.warnings for r in results)


def test_nothing_to_list_does_not_ask(tmp_path):
    asked = []
    results, _ = BatchJob([book(tmp_path, "a.xlsx", [["안내"]])], Options(), out(tmp_path),
                          review=list_review(lambda r, n: asked.append(1))).run()
    assert asked == [] and results[0].output


def test_remaining_candidates_are_counted(tmp_path):
    path = book(tmp_path, "a.xlsx", [["성명", "홍길동"], ["", ""], ["김하준"], ["박지호"]])
    results, _ = BatchJob([path], Options(), out(tmp_path)).run()
    assert results[0].candidates == 2 and results[0].status == "완료"
    report = openpyxl.load_workbook(write_report(results, out(tmp_path)))
    assert report["요약"]["D2"].value == "가리지 않은 후보 2개"


def test_core_and_handlers_do_not_import_tkinter():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = "import sys, core.job; sys.exit(any('tkinter' in m for m in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code], cwd=root).returncode == 0
