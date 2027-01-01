"""화면을 실제로 만들어 파일 추가 → 처리까지 확인합니다. (화면이 없는 환경에서는 건너뜀)"""
import gc
import os
import subprocess
import sys
import time
import tkinter

import openpyxl
import pymupdf
import pytest
from PIL import Image

import factory
from core.settings import load_settings
from handlers import scan
from helpers import needs_ocr
from ui import app as app_module
from ui.scan_review import ScanReviewWindow


def book(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return str(path)


@pytest.fixture(scope="module")
def shared_app(tmp_path_factory):
    folder = tmp_path_factory.mktemp("ui")
    try:
        app = app_module.App(config_path=str(folder / "config.json"), startup=False)
    except tkinter.TclError as error:
        pytest.skip(f"화면을 만들 수 없습니다: {error}")
    app.withdraw()
    yield app
    app.destroy()


@pytest.fixture
def app(shared_app):
    shared_app.clear_files()
    shared_app.out_dir.set("")
    shared_app.options_panel.review_var.set(False)
    return shared_app


def wait(app, seconds=15):
    end = time.time() + seconds
    app.update()
    while app.running and time.time() < end:
        app.update()
        time.sleep(0.02)
    app.update()
    assert not app.running


def test_only_supported_files_are_added_once(app, tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    (tmp_path / "b.hwp").write_bytes(b"x")
    skipped = app.add_files([source, str(tmp_path / "b.hwp"), source])
    assert app.files == [os.path.abspath(source)]
    assert skipped == ["b.hwp"]


def test_folder_drop_adds_supported_files(app, tmp_path):
    book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    (tmp_path / "메모.txt").write_text("x", encoding="utf-8")
    app.add_files([str(tmp_path)])
    assert [os.path.basename(p) for p in app.files] == ["a.xlsx"]


def test_processing_updates_list_and_saves_result(app, tmp_path):
    app.add_files([book(tmp_path / "a.xlsx", [["성명", "홍길동"]])])
    app.start()
    wait(app)
    values = app.tree.item(app.tree.get_children()[0], "values")
    assert values[2] == "완료" and values[3] == "1건"
    out = os.path.join(str(tmp_path), "Moon 가명화 결과")
    assert app.out_dir.get() == os.path.normpath(out)
    assert "a_비식별.xlsx" in os.listdir(out)
    assert any(name.startswith("비식별화_결과_") for name in os.listdir(out))
    assert load_settings(app.config_path).out_dir == os.path.normpath(out)


def test_options_reflect_widgets(app):
    app.options_panel.type_vars["name"].set(False)
    app.options_panel.method_vars["phone"].set("부분 가리기")
    app.options_panel.level_var.set("conservative")
    options = app.collect_settings().options
    assert "name" not in options.enabled and options.methods["phone"] == "partial"
    assert options.level == "conservative"
    app.options_panel.type_vars["name"].set(True)
    app.options_panel.method_vars["phone"].set("가리기")
    app.options_panel.level_var.set("standard")


@pytest.mark.parametrize("answer", [True, False])
def test_turning_off_resident_number_asks_first(app, monkeypatch, answer):
    # 사용자의 답만 바꿔 넣습니다. (실제 확인 창은 멈춰서 시험할 수 없음)
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *a, **k: answer)
    app.options_panel.type_vars["rrn"].set(True)
    app.options_panel.type_checks["rrn"].toggle()
    assert app.options_panel.type_vars["rrn"].get() is (not answer)
    app.options_panel.type_vars["rrn"].set(True)


def test_current_options_apply_even_if_settings_cannot_be_saved(app, tmp_path):
    good = app.config_path
    book(tmp_path / "config_old.xlsx", [["x"]])
    app.collect_settings()
    app._save()                                 # 예전 설정(연락처 켬)이 파일에 남음
    os.chmod(good, 0o444)                       # 이후 저장 실패
    try:
        app.add_files([book(tmp_path / "a.xlsx",
                            [["성명", "홍길동"], ["연락처", "010-1234-5678"]])])
        app.options_panel.type_vars["phone"].set(False)
        app.start()
        wait(app)
        out = os.path.join(str(tmp_path), "Moon 가명화 결과", "a_비식별.xlsx")
        ws = openpyxl.load_workbook(out).active
        assert ws["B1"].value == "■■■" and ws["B2"].value == "010-1234-5678"
    finally:
        os.chmod(good, 0o666)
        app.options_panel.type_vars["phone"].set(True)


# ───────────── 취소 · 후보 · 닫기 ─────────────
def test_start_button_becomes_cancel_while_running(app, tmp_path):
    app.add_files([book(tmp_path / "a.xlsx", [["성명", "홍길동"]])])
    app.start()
    assert app.start_button.cget("text") == "취소"
    wait(app)
    assert app.start_button.cget("text") == "시작"


def test_cancel_marks_remaining_files(app, tmp_path):
    app.add_files([book(tmp_path / f"{n}.xlsx", [["성명", "홍길동"]]) for n in "ab"])
    app.start()
    app.cancel()
    wait(app)
    assert [app.tree.item(r, "values")[2] for r in app.tree.get_children()] == ["취소", "취소"]
    assert "취소됨" in app.status.cget("text")
    app.start()                                 # 다시 시작할 수 있음
    wait(app)
    assert [app.tree.item(r, "values")[2] for r in app.tree.get_children()] == ["완료", "완료"]


def test_review_window_failure_does_not_freeze(app, tmp_path, monkeypatch):
    def broken(*args):
        raise RuntimeError("창을 만들 수 없음")

    monkeypatch.setattr("ui.review_window.ReviewWindow", broken)
    monkeypatch.setattr(app, "report_callback_exception", lambda *a: None)
    app.options_panel.review_var.set(True)
    app.add_files([book(tmp_path / "a.xlsx", [["성명", "홍길동"]])])
    app.start()
    wait(app)
    assert not app.running and gc.isenabled()


def test_candidates_are_shown_in_list(app, tmp_path):
    app.add_files([book(tmp_path / "a.xlsx",
                        [["성명", "홍길동"], ["", ""], ["김하준"], ["박지호"]])])
    app.start()
    wait(app)
    assert app.tree.item(app.tree.get_children()[0], "values")[3] == "1건 · 후보 2"


CLOSING = '''
import sys, time
sys.path[:0] = [{root!r}]
from handlers.xlsx_handler import XlsxHandler
from ui import app as app_module

app = app_module.App(config_path={config!r}, startup=False)
app_module.messagebox.askyesno = lambda *a, **k: True
review = {review}
app.options_panel.review_var.set(review)
original = XlsxHandler.save

def save(self, path):
    original(self, path)            # 임시 파일이 있는 동안 닫습니다.
    closing.append(1)
    time.sleep(1.5)

closing = []
XlsxHandler.save = save

def watch():
    if closing or app.review_window is not None:
        app._close()
    else:
        app.after(50, watch)

app.add_files([{source!r}])
app.after(100, app.start)
app.after(200, watch)
app.mainloop()
'''


@pytest.mark.parametrize("review", [False, True])
def test_closing_while_working_or_reviewing_exits(app, tmp_path, review):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = tmp_path / "close.py"
    script.write_text(CLOSING.format(root=root, config=str(tmp_path / "config.json"),
                                     review=review, source=source), encoding="utf-8")
    assert subprocess.run([sys.executable, str(script)], timeout=20).returncode == 0
    out = tmp_path / "Moon 가명화 결과"
    assert not out.exists() or os.listdir(out) == []


# ───────────── 스캔 쪽 확인 화면 ─────────────
@pytest.fixture
def review_window(app):
    """OCR 없이 가짜 쪽 두 개(둘째는 90도 회전)로 확인 창을 띄웁니다."""
    rendered, answers, windows = [], [], []

    def view(number, rotation, boxes):
        size = (200.0, 300.0)

        def image(zoom):
            rendered.append(number)
            width, height = size if rotation in (0, 180) else size[::-1]
            return Image.new("RGB", (round(width * zoom), round(height * zoom)), "white")

        return scan.ScanView(number, rotation, size, boxes, image)

    def make(rotation=90):
        boxes = [scan.ScanBox(0, pymupdf.Rect(20, 20, 80, 40), type="name")]
        window = ScanReviewWindow(app, "신청서.pdf",
                                  [view(0, 0, boxes), view(1, rotation, [])], answers.append)
        windows.append(window)
        app.update()
        return window

    make.rendered, make.answers = rendered, answers
    yield make
    for window in windows:
        if window.winfo_exists():
            window.destroy()


def canvas_point(window, x, y):
    point = pymupdf.Point(x, y) * window.matrix
    return point.x, point.y


def drag(window, start, end):
    window.press(*canvas_point(window, *start))
    window.move(*canvas_point(window, *end))
    window.release(*canvas_point(window, *end))


def click(window, x, y):
    drag(window, (x, y), (x, y))


def test_scan_review_does_not_render_all_pages_upfront(review_window):
    window = review_window()
    assert set(review_window.rendered) == {0}
    window.go(1)
    assert set(review_window.rendered) == {0, 1}


def test_scan_review_save_waits_for_every_page(review_window):
    window = review_window()
    assert not window.can_save() and window.save_button.cget("state") == "disabled"
    window.accept()
    assert review_window.answers == [] and window.winfo_exists()
    window.go(1)
    assert window.can_save() and window.save_button.cget("state") == "normal"
    window.go(5)
    assert window.index == 1


def test_scan_review_click_toggles_box(review_window):
    window = review_window()
    box = window.boxes[0]
    click(window, 50, 30)
    assert box.on is False
    click(window, 50, 30)
    assert box.on is True
    click(window, 150, 200)                     # 빈 곳을 누르면 아무 일도 없음
    assert len(window.boxes) == 1 and box.on is True


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_scan_review_drag_draws_box_in_page_coordinates(review_window, rotation):
    window = review_window(rotation)
    window.go(1)
    drag(window, (150, 250), (30, 100))         # 거꾸로 끌어도 같음
    box = window.boxes[-1]
    assert box.source == "manual" and box.page == 1 and box.on
    assert all(abs(a - b) < 1 for a, b in zip(box.rect, (30, 100, 150, 250)))


def test_scan_review_drag_is_clipped_to_page(review_window):
    window = review_window()
    drag(window, (150, 250), (400, 500))
    assert window.boxes[-1].rect.x1 <= 200 and window.boxes[-1].rect.y1 <= 300


def test_delete_only_removes_manual_boxes(review_window):
    window = review_window()
    detected = window.boxes[0]
    window.delete_box(detected)
    assert window.boxes == [detected]
    drag(window, (100, 100), (150, 150))
    manual = window.boxes[-1]
    click(window, 50, 30)                       # 제안 상자를 고른 상태의 Delete
    window.delete_selected()
    assert window.boxes == [detected, manual]
    click(window, 120, 120)                     # 직접 그린 상자를 고른 상태의 Delete
    window.delete_selected()
    assert window.boxes == [detected]
    window.cancel()
    assert review_window.answers == [None]


def test_scan_review_overlapping_boxes_can_all_be_turned_off(review_window):
    window = review_window()
    drag(window, (10, 10), (120, 60))
    click(window, 50, 30)
    click(window, 50, 30)
    assert not any(b.on for b in window.boxes)


def test_scan_review_zoom_and_result_view(review_window):
    window = review_window()
    for mode in ("page", "width", "150"):
        window.set_zoom(mode)
        click(window, 50, 30)
        click(window, 50, 30)
    window.solid.set(True)
    window.draw()
    rect = next(i for i in window.canvas.find_withtag("box"))
    assert window.canvas.itemcget(rect, "fill") == "black"


@needs_ocr
def test_scan_review_requires_every_page_and_applies_choices(app, tmp_path):
    app.add_files([str(factory.make_scan_pdf(tmp_path / "s.pdf"))])
    chosen = {}

    def act():
        window = app.scan_review_window
        if window is None:
            app.after(50, act)
            return
        assert not window.can_save()
        chosen["name"] = next(b for b in window.boxes if b.type == "name")
        window.toggle(chosen["name"])
        window.go(1)
        window.add_box(1, pymupdf.Rect(100, 100, 200, 150))
        window.accept()

    app.after(50, act)
    app.start()
    wait(app, 60)
    result = app.results[os.path.abspath(str(tmp_path / "s.pdf"))]
    assert result.output, result.warnings
    assert chosen["name"].on is False
    assert any(i.type == "manual" for i in result.items)
    assert app.scan_review_window is None


@needs_ocr
def test_scan_review_close_skips_file(app, tmp_path):
    app.add_files([str(factory.make_scan_pdf(tmp_path / "s.pdf"))])

    def close():
        window = app.scan_review_window
        if window is None:
            app.after(50, close)
            return
        window.tk.call(window.protocol("WM_DELETE_WINDOW"))     # 창 닫기(X) 처리 함수

    app.after(50, close)
    app.start()
    wait(app, 60)
    assert app.tree.item(app.tree.get_children()[0], "values")[2] == "건너뜀"
