"""화면 모양과 밝기 버튼. (화면이 없는 환경에서는 건너뜀)"""
import os
import subprocess
import sys
import tkinter

import customtkinter as ctk
import pytest

from core.pipeline import FAILED
from core.settings import load_settings
from ui import app as app_module
from ui import theme


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    folder = tmp_path_factory.mktemp("theme_ui")
    try:
        app = app_module.App(config_path=str(folder / "config.json"), startup=False)
    except tkinter.TclError as error:
        pytest.skip(f"화면을 만들 수 없습니다: {error}")
    app.update()
    yield app
    app.destroy()


def test_clip_keeps_short_text_and_elides_the_middle():
    assert theme.clip("짧은 이름.xlsx", len, 20) == "짧은 이름.xlsx"
    lines = theme.clip("가" * 50 + "끝.xlsx", len, 10).split("\n")
    assert len(lines) <= 2 and all(len(line) <= 10 for line in lines)
    assert "…" in "".join(lines) and lines[-1].endswith("끝.xlsx")


# 시험은 main을 거치지 않고 창을 만들므로, 만들기만 해도 모양값이 적용돼야 한다
def test_window_uses_square_white_buttons_and_one_accent(app):
    assert app.browse_button.cget("corner_radius") == 0
    for button in (app.browse_button, app.open_button, *app.file_buttons):
        assert button.cget("fg_color") == list(theme.BG)
    assert app.start_button.cget("fg_color") == theme.ACCENT
    assert ctk.CTkFont().cget("family") == theme.FONT


def test_start_button_looks_plain_while_it_is_cancel(app):
    app._running_buttons(True)
    assert app.start_button.cget("text") == "취소"
    assert app.start_button.cget("fg_color") == theme.BG
    app._running_buttons(False)
    assert app.start_button.cget("text") == "비식별화 시작"
    assert app.start_button.cget("fg_color") == theme.ACCENT


def test_mode_button_cycles_and_remembers(app):
    app.btn_mode.mode = app.settings.appearance = "system"
    try:
        seen = []
        for _ in range(3):
            app.btn_mode.invoke()
            app.update()
            seen.append((app.settings.appearance, load_settings(app.config_path).appearance))
        assert seen == [("light", "light"), ("dark", "dark"), ("system", "system")]
    finally:
        ctk.set_appearance_mode("light")
        app.update()


def test_main_window_follows_mode_change(app):
    style = tkinter.ttk.Style(app)
    try:
        for index, mode in ((1, "dark"), (0, "light"), (1, "dark")):
            ctk.set_appearance_mode(mode)
            app.update()
            assert style.lookup("Treeview", "background") == theme.BG[index]
            assert style.lookup("Treeview.Heading", "background") == theme.HEAD_BG[index]
            assert str(app.tree.tag_configure(FAILED, "foreground")) == theme.ERROR[index]
            assert app.btn_mode.cget("bg") == theme.BG[index]
            assert app.table_border.cget("bg") == theme.LINE[index]
    finally:
        ctk.set_appearance_mode("light")
        app.update()


@pytest.mark.parametrize("size", ["1180x760", "1000x640"])
def test_long_status_keeps_buttons_inside_window(app, size):
    app.geometry(size)
    app.update()
    try:
        app.set_status("찾는 중 1/1 … " + "아주 긴 파일 이름 " * 10 + ".xlsx")
        app.update()
        assert app.status.cget("text").count("\n") == 1
        for widget in (app.start_button, app.open_button, app.btn_mode):
            assert widget.winfo_ismapped()
            assert widget.winfo_rooty() + widget.winfo_height() <= app.winfo_rooty() + app.winfo_height()
            assert widget.winfo_rootx() + widget.winfo_width() <= app.winfo_rootx() + app.winfo_width()
        assert app.start_button.winfo_width() >= app.start_button.winfo_reqwidth()
    finally:
        app.set_status("파일을 끌어다 놓으세요.")
        app.geometry("1180x760")


# 옵션을 바꾸고 닫은 뒤 다시 열어도 화면의 값이 그대로여야 한다
REOPEN = '''
import sys
sys.path[:0] = [{root!r}]
from ui import app as app_module
app_module.messagebox.askyesno = lambda *a, **k: True

def values(app):
    p = app.options_panel
    return ([(k, v.get()) for k, v in p.type_vars.items()], [(k, v.get()) for k, v in p.method_vars.items()],
            p.level_var.get(), p.scope_var.get(), p.length_var.get(), [(k, v.get()) for k, v in p.flags.items()],
            p.review_var.get(), p.instant_var.get(), p.report_var.get(), p.mapping_var.get(),
            app.out_dir.get(), app.suffix.get(), app.btn_mode.mode)

app = app_module.App(config_path={config!r}, startup=False)
if sys.argv[1] == "change":
    p = app.options_panel
    for v in [*p.type_vars.values(), *p.flags.values(), p.review_var, p.instant_var, p.report_var, p.mapping_var]:
        v.set(not v.get())
    for v in p.method_vars.values():
        v.set("부분 가리기")
    p.level_var.set("aggressive")
    p.scope_var.set("detail")
    p.length_var.set("fixed")
    app.out_dir.set("C:/결과")
    app.suffix.set("_가림")
    app.btn_mode.invoke()
    app.btn_mode.invoke()
open({out!r} + sys.argv[1], "w", encoding="utf-8").write(repr(values(app)))
app._close()
'''


def test_changed_options_survive_reopening(app, tmp_path):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = tmp_path / "reopen.py"
    out = str(tmp_path / "values_")
    script.write_text(REOPEN.format(root=root, config=str(tmp_path / "config.json"), out=out), encoding="utf-8")
    for step in ("change", "read"):
        assert subprocess.run([sys.executable, str(script), step], timeout=30).returncode == 0
    with open(out + "change", encoding="utf-8") as first, open(out + "read", encoding="utf-8") as second:
        changed = first.read()
        assert "'dark'" in changed and changed == second.read()
