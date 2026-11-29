"""화면을 실제로 만들어 파일 추가 → 처리까지 확인합니다. (화면이 없는 환경에서는 건너뜀)"""
import os
import time
import tkinter

import openpyxl
import pytest

import pii_masker
from core.settings import load_settings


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
        app = pii_masker.App(config_path=str(folder / "config.json"), startup=False)
    except tkinter.TclError as error:
        pytest.skip(f"화면을 만들 수 없습니다: {error}")
    app.withdraw()
    yield app
    app.destroy()


@pytest.fixture
def app(shared_app):
    shared_app.clear_files()
    shared_app.out_dir.set("")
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
    out = os.path.join(str(tmp_path), "비식별화 결과")
    assert app.out_dir.get() == os.path.normpath(out)
    assert "a_비식별.xlsx" in os.listdir(out)
    assert any(name.startswith("비식별화_결과_") for name in os.listdir(out))
    assert load_settings(app.config_path).out_dir == os.path.normpath(out)


def test_options_reflect_widgets(app):
    app.type_vars["name"].set(False)
    app.method_vars["phone"].set("부분 가리기")
    app.level_var.set("conservative")
    options = app.collect_settings().options
    assert "name" not in options.enabled and options.methods["phone"] == "partial"
    assert options.level == "conservative"
    app.type_vars["name"].set(True)
    app.method_vars["phone"].set("가리기")
    app.level_var.set("standard")


@pytest.mark.parametrize("answer", [True, False])
def test_turning_off_resident_number_asks_first(app, monkeypatch, answer):
    # 사용자의 답만 바꿔 넣습니다. (실제 확인 창은 멈춰서 시험할 수 없음)
    monkeypatch.setattr(pii_masker.messagebox, "askyesno", lambda *a, **k: answer)
    app.type_vars["rrn"].set(True)
    app.type_checks["rrn"].toggle()
    assert app.type_vars["rrn"].get() is (not answer)
    app.type_vars["rrn"].set(True)


def test_review_window_returns_choices(app, tmp_path):
    app.add_files([book(tmp_path / "a.xlsx", [["성명", "홍길동"], ["연락처", "010-1234-5678"]])])
    app.review_var.set(True)

    def choose():
        window = app.review_window
        if window is None:
            app.after(50, choose)
            return
        rows = window.tree.get_children()
        assert "홍○동" in window.tree.item(rows[0], "values")
        assert not any("홍길동" in str(window.tree.item(r, "values")) for r in rows)
        window.toggle(rows[0])
        window.accept()

    app.after(50, choose)
    app.start()
    wait(app)
    app.review_var.set(False)
    out = os.path.join(str(tmp_path), "비식별화 결과", "a_비식별.xlsx")
    ws = openpyxl.load_workbook(out).active
    assert ws["B1"].value == "홍길동" and ws["B2"].value == "■■■-■■■■-■■■■"


def test_current_options_apply_even_if_settings_cannot_be_saved(app, tmp_path):
    good = app.config_path
    book(tmp_path / "config_old.xlsx", [["x"]])
    app.collect_settings()
    app._save()                                 # 예전 설정(연락처 켬)이 파일에 남음
    os.chmod(good, 0o444)                       # 이후 저장 실패
    try:
        app.add_files([book(tmp_path / "a.xlsx",
                            [["성명", "홍길동"], ["연락처", "010-1234-5678"]])])
        app.type_vars["phone"].set(False)
        app.start()
        wait(app)
        out = os.path.join(str(tmp_path), "비식별화 결과", "a_비식별.xlsx")
        ws = openpyxl.load_workbook(out).active
        assert ws["B1"].value == "■■■" and ws["B2"].value == "010-1234-5678"
    finally:
        os.chmod(good, 0o666)
        app.type_vars["phone"].set(True)
