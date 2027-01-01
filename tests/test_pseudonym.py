"""Moon 가명화: 가명 규칙, 검토 창 미리보기, 대응표 불러오기, 원문 되돌리기."""
import openpyxl
import pytest

import factory
from core import pipeline
from core.job import BatchJob, list_review
from core.model import Options
from core.replacer import Replacer
from core.report import read_mapping, write_mapping
from core.restore import RESTORED, restore_files

pytestmark = pytest.mark.real_default


def book(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return str(path)


def values(path):
    return [[c.value for c in row] for row in openpyxl.load_workbook(path).active.iter_rows()]


def batchim(char):
    return (ord(char) - 0xAC00) % 28 > 0


def test_pseudonym_is_the_default():
    assert Options().method_for("name") == "pseudo"


@pytest.mark.parametrize("name", ["홍길동", "이수아", "남궁민수", "탁현"])
def test_name_keeps_length_and_final_consonant(name):
    for seed in range(40):
        new = Replacer(Options(), seed=seed).replace("name", name, "pseudo")
        assert len(new) == len(name) and new != name and batchim(new[-1]) == batchim(name[-1])


def test_given_name_follows_full_name():
    replacer = Replacer(Options(), seed=1)
    full = replacer.replace("name", "홍길동", "pseudo")
    assert replacer.replace("name", "길동", "pseudo") == full[1:]


@pytest.mark.parametrize("type_,text,pattern", [
    ("name", "김", r"[가-힣]"),
    ("birth", "90년생", r"\d\d년생"),
    ("birth", "1990.3.", r"\d{4}\.\d{1,2}\."),
    ("birth", "3월 2일", r"\d{1,2}월 \d{1,2}일"),
    ("quasi", "3학년 2반", r"[12]학년 ([13-9]|10)반"),
    ("quasi", "5학년", r"[46]학년"),
    ("quasi", "15세", r"1[2-46-8]세"),
])
def test_values_that_used_to_be_masked(type_, text, pattern):
    import re
    for seed in range(20):
        new = Replacer(Options(), seed=seed).replace(type_, text, "pseudo")
        assert re.fullmatch(pattern, new) and new != text, new


def test_user_dictionary_replacement_and_fallback_count(tmp_path):
    path = book(tmp_path / "a.xlsx", [["학교", "성별"], ["한빛초등학교 안내", "여"]])
    options = Options(add_words=["한빛초등학교=가온초"])
    result = pipeline.process_files([path], options, str(tmp_path / "out"))[0][0]
    assert values(result.output)[1][0] == "가온초 안내", result.warnings


def test_later_real_name_replaces_colliding_pseudonym():
    replacer = Replacer(Options(), seed=1)
    first = replacer.replace("name", "홍길동", "pseudo")
    replacer.add_real_names([first])
    assert replacer.replace("name", "홍길동", "pseudo") != first


ROWS = [["성명", "휴대전화", "생년월일", "주소", "비고"],
        ["홍길동", factory.PHONE, "1985-03-02", factory.ADDRESS, "홍길동은 전입"]]


def test_preview_and_edit_reach_the_saved_file(tmp_path):
    seen = {}

    def ask(reviews, number):
        review = reviews[0]
        for group in review.groups:
            if group.type == "phone":
                review.override(group, "연락처 비공개")
            seen[group.value] = review.new_text(group)
        return True

    path = book(tmp_path / "a.xlsx", ROWS)
    results, _ = BatchJob([path], Options(), str(tmp_path / "out"),
                          review=list_review(ask)).run()
    row = values(results[0].output)[1]
    assert row[0] == seen["홍길동"] and row[1] == "연락처 비공개"
    assert row[4] == f"{seen['홍길동']}은 전입" and row[3] == seen[factory.ADDRESS]


def test_mapping_round_trip_and_restore(tmp_path):
    path = book(tmp_path / "a.xlsx", ROWS)
    first, replacer = pipeline.process_files([path], Options(), str(tmp_path / "out"))
    table = str(tmp_path / "map.xlsx")
    write_mapping(replacer.mapping(), table)
    entries = read_mapping(table)

    again = Replacer(Options())
    assert again.load(entries) == len(entries)
    second = pipeline.process_files([path], Options(), str(tmp_path / "out2"), replacer=again)[0]
    assert values(second[0].output) == values(first[0].output)

    restored, skipped = restore_files([first[0].output], entries, Options(),
                                      str(tmp_path / "back"))
    assert restored[0].status == RESTORED and skipped == 0, restored[0].warnings
    assert values(restored[0].output) == values(path)


def test_restore_hwpx_and_refuse_pdf(tmp_path):
    source = factory.make_hwpx(str(tmp_path / "a.hwpx"))
    done, replacer = pipeline.process_files([source], Options(), str(tmp_path / "out"))
    results, _ = restore_files([done[0].output, factory.make_pdf(str(tmp_path / "b.pdf"))],
                               replacer.mapping(), Options(), str(tmp_path / "back"))
    assert results[0].status == RESTORED, results[0].warnings
    assert factory.NAME1 in factory.zip_text(results[0].output)
    assert results[1].warnings == ["PDF는 되돌릴 수 없습니다."]


def test_restore_without_match_saves_nothing(tmp_path):
    path = book(tmp_path / "a.xlsx", [["내용"], ["해당 없음"]])
    results, _ = restore_files([path], [("name", "홍길동", "이준영")], Options(),
                               str(tmp_path / "back"))
    assert not results[0].output and results[0].warnings == ["대응표와 맞는 가명이 없습니다."]


def test_mapping_of_wrong_shape_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        read_mapping(book(tmp_path / "x.xlsx", [["아무", "표"]]))


def test_edit_box_and_restore_in_window(tmp_path, monkeypatch):
    tkinter = pytest.importorskip("tkinter")
    from ui import app as app_module
    try:
        app = app_module.App(config_path=str(tmp_path / "config.json"), startup=False)
    except tkinter.TclError as error:
        pytest.skip(f"화면을 만들 수 없습니다: {error}")
    import time

    def wait(done):
        end = time.time() + 15
        while not done() and time.time() < end:
            app.update()
            time.sleep(0.02)
        assert done()

    try:
        source = book(tmp_path / "a.xlsx", ROWS)
        app.add_files([source])
        app.options_panel.mapping_var.set(False)
        app.start()
        wait(lambda: app.review_window is not None)
        window = app.review_window
        row = next(r for r, (g, s) in window.rows.items() if g.value == "홍길동" and s is None)
        window.tree.see(row)
        app.update()
        window.edit(row)
        entry = window.editor[0]
        entry.delete(0, "end")
        entry.insert(0, factory.PHONE)          # 문서의 실제 값은 받지 않습니다.
        window.commit_edit()
        assert window.notice.cget("text") == "문서에 있는 실제 값입니다. 다른 값을 적으세요."
        window.edit(row)
        entry = window.editor[0]
        entry.delete(0, "end")
        entry.insert(0, "김하늘")
        window.commit_edit()
        assert window.tree.set(row, "new") == "김하늘"
        window.accept()
        wait(lambda: not app.running)
        output = app.results[app.files[0]].output
        assert values(output)[1][0] == "김하늘"

        table = str(tmp_path / "map.xlsx")
        write_mapping([("name", "홍길동", "김하늘")], table)
        app.load_mapping(table)
        app.clear_files()
        app.add_files([output])
        monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *a, **k: True)
        monkeypatch.setattr(app_module.messagebox, "showinfo", lambda *a, **k: None)
        app.restore()
        wait(lambda: not app.running)
        restored = app.results[app.files[0]]
        assert values(restored.output)[1][0] == "홍길동"
    finally:
        app.destroy()
