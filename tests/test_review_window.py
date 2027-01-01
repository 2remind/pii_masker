"""검토 창. (화면이 없는 환경에서는 건너뜀)"""
import os
import time
import tkinter

import openpyxl
import pytest

import factory
from core.model import Options
from core.pipeline import _analyze
from core.review import MAYBE, FileReview, Group, Spot, build_reviews
from helpers import needs_ocr
from ui import app as app_module
from ui import review_window
from ui.review_window import ReviewWindow


def book(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    path.parent.mkdir(exist_ok=True)
    wb.save(path)
    return str(path)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    folder = tmp_path_factory.mktemp("review_ui")
    try:
        app = app_module.App(config_path=str(folder / "config.json"), startup=False)
    except tkinter.TclError as error:
        pytest.skip(f"화면을 만들 수 없습니다: {error}")
    app.withdraw()
    yield app
    app.destroy()


@pytest.fixture
def open_window(app):
    jobs, windows = [], []

    def make(*paths, options=None, number=0):
        made = [_analyze(p, options or Options()) for p in paths]
        jobs.extend(made)
        answers = []
        window = ReviewWindow(app, build_reviews(made), number, answers.append)
        window.answers = answers
        windows.append(window)
        app.update()
        return window

    yield make
    for window in windows:
        if window.winfo_exists():
            window.destroy()
    for job in jobs:
        if job.handler:
            job.handler.close()


def texts(window):
    """목록의 모든 글자."""
    found, stack = [], list(window.tree.get_children())
    while stack:
        row = stack.pop()
        found.append(window.tree.item(row, "text"))
        found += [str(v) for v in window.tree.item(row, "values")]
        stack += window.tree.get_children(row)
    return " ".join(found)


def rows(window, zone):
    return window.tree.get_children(f"z:{zone}")


def sample(tmp_path, name="a.xlsx"):
    return book(tmp_path / name, [["성명", "홍길동"], ["", ""], ["김하준"], ["박지호"]])


def test_first_file_with_candidates_is_selected(open_window, tmp_path):
    window = open_window(book(tmp_path / "none.xlsx", [["안내"]]), sample(tmp_path))
    assert window.current == 1
    assert window.files.item("0", "values")[0] == "없음"
    assert window.files.item("1", "values")[0] == "확인 2"


def test_zones_are_listed_candidates_first(open_window, tmp_path):
    path = book(tmp_path / "a.xlsx", [["연락처", "043-290-2000"], ["○○학교 043-290-2000"],
                                      [""], ["김하준"]])
    window = open_window(path, options=Options(exclude_org=True), number=2)
    assert [window.tree.item(r, "text") for r in window.tree.get_children()] == [
        "확인 필요 1", "자동으로 바꿈 1", "남기기로 한 기관 정보 1"]
    assert not window.tree.item("z:org", "open")
    assert "2번째 묶음" in window.title()


def test_toggling_group_and_single_place(open_window, tmp_path):
    window = open_window(book(tmp_path / "a.xlsx", [["김하준"], ["김하준이랑 갔다"]]))
    row = rows(window, "maybe")[0]
    assert window.tree.item(row, "text").startswith("☐")
    window.toggle(row)
    assert window.tree.item(row, "text").startswith("☑")
    window.expand(row)
    child = window.tree.get_children(row)[0]
    window.toggle(child)
    assert window.tree.item(row, "text").startswith("◪")
    assert window.notice.cget("text") == review_window.PARTIAL_NOTICE
    window.toggle(row)
    assert window.tree.item(row, "text").startswith("☑")
    assert window.notice.cget("text") == ""
    window.toggle("z:maybe")
    assert window.tree.item(row, "text").startswith("☐")


def test_shared_string_places_toggle_together(open_window, tmp_path):
    path = book(tmp_path / "a.xlsx", [["성명"], ["홍길동"], ["홍길동"]])
    factory.to_shared_strings(path)
    window = open_window(path)
    row = rows(window, "auto")[0]
    assert window.tree.item(row, "values")[2] == "2곳"
    window.expand(row)
    assert len(window.tree.get_children(row)) == 1
    assert "Sheet!A2, Sheet!A3" in window.tree.item(window.tree.get_children(row)[0], "text")


def test_originals_are_hidden_until_revealed(open_window, tmp_path):
    window = open_window(sample(tmp_path))
    assert not any(name in texts(window) for name in ("홍길동", "김하준", "박지호"))
    window.reveal.set(True)
    window._fill()
    assert "홍길동" in texts(window)


def test_unvisited_candidates_ask_before_saving(open_window, tmp_path, monkeypatch):
    window = open_window(sample(tmp_path), sample(tmp_path, "b.xlsx"))
    asked = []
    monkeypatch.setattr(review_window.messagebox, "askyesno",
                        lambda title, text, **k: asked.append(text) or False)
    window.accept()
    assert "확인하지 않은 파일 1개에 후보 2개" in asked[0]
    assert window.winfo_exists() and window.answers == []
    window.select_file(1)
    window.accept()
    assert len(asked) == 1 and window.answers == [True]


def test_skip_file_can_be_undone(open_window, tmp_path):
    window = open_window(sample(tmp_path))
    window.skip_file()
    assert window.files.item("0", "values")[0] == "건너뜀" and window.reviews[0].job.skipped
    window.skip_file()
    assert window.files.item("0", "values")[0] == "확인 2"


def test_empty_file_shows_a_message(open_window, tmp_path):
    window = open_window(book(tmp_path / "a.xlsx", [["안내"]]))
    assert window.message.cget("text") == review_window.NOTHING


@needs_ocr
def test_scan_only_file_shows_a_message(open_window, tmp_path):
    window = open_window(str(factory.make_scan_pdf(tmp_path / "s.pdf")))
    assert window.message.cget("text") == "스캔 쪽은 다음 단계에서 쪽 그림으로 확인합니다."


def test_cancel_asks_then_finishes_false(open_window, tmp_path, monkeypatch):
    window = open_window(sample(tmp_path))
    answers = iter([False, True])
    monkeypatch.setattr(review_window.messagebox, "askyesno", lambda *a, **k: next(answers))
    window.cancel()
    assert window.winfo_exists()
    window.cancel()
    assert window.answers == [False]


def test_same_name_files_in_different_folders(open_window, tmp_path):
    window = open_window(sample(tmp_path / "x"), sample(tmp_path / "y"))
    names = [window.files.item(str(i), "text") for i in range(2)]
    assert names == ["a.xlsx — x", "a.xlsx — y"]


def test_ten_thousand_values_open_quickly(app, tmp_path):
    path = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    job = _analyze(path, Options())
    review = build_reviews([job])[0]
    detection = review.groups[0].spots[0].detection
    review.groups = [Group(MAYBE, "name", detection.original, [Spot(detection, ["Sheet!B1"])])
                     for _ in range(10_000)]
    start = time.time()
    window = ReviewWindow(app, [review], 0, lambda result: None)
    window.update()
    elapsed = time.time() - start
    window.destroy()
    job.handler.close()
    assert elapsed < 3, elapsed


def test_review_to_saved_file(app, tmp_path):
    app.clear_files()
    app.out_dir.set("")
    app.options_panel.review_var.set(True)
    app.add_files([book(tmp_path / "a.xlsx",
                        [["성명", "홍길동"], ["", ""], ["김하준"], ["박지호"]])])

    def choose():
        window = app.review_window
        if window is None:
            app.after(50, choose)
            return
        window.toggle(rows(window, "maybe")[0])
        window.accept()

    app.after(50, choose)
    app.start()
    end = time.time() + 15
    while app.running and time.time() < end:
        app.update()
        time.sleep(0.02)
    assert not app.running
    ws = openpyxl.load_workbook(tmp_path / "Moon 가명화 결과" / "a_비식별.xlsx").active
    assert (ws["B1"].value, ws["A3"].value, ws["A4"].value) == ("■■■", "■■■", "박지호")
