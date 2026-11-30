import openpyxl

from core.model import Options
from evaluation.measure import rate, run_document
from evaluation.scan import judge
from evaluation.scoring import Item, probes_for


def item(value, group):
    return Item(value, "name", group, probes_for("name", value))


def test_run_document_scores_the_saved_result(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["성명", "홍길동"])
    ws.append(["비고", "어제 한서윤 방문"])
    ws.append(["안내", "시행일 2026-01-01"])
    wb.save(tmp_path / "a.xlsx")
    items = [item("홍길동", "labeled"), item("한서윤", "body_bare")]
    result = run_document(str(tmp_path / "a.xlsx"), items, [], Options(), str(tmp_path / "out"))
    removed = {r.item.value: r.removed for r in result.results}
    assert removed == {"홍길동": True, "한서윤": False}
    assert result.candidates == {"한서윤"}      # 검토 화면에는 후보로 보임
    assert result.status in ("완료", "경고") and result.false_positives == []

    result = run_document(str(tmp_path / "a.xlsx"), items, [], Options(level="aggressive"),
                          str(tmp_path / "out2"))
    assert all(r.removed for r in result.results)
    assert ("birth", "2026-01-01") in result.false_positives


def test_rate_text():
    assert rate(0, 0) == "-"
    assert rate(99, 100) == "99.0% (99/100)"


def test_judge_counts_remaining_hardest_first():
    items = [item("홍길동", "labeled"), item("홍길동", "body_bare")]
    results = {i.group: ok for i, ok in judge(items, {items[0].probes[0]: 1})}
    assert results == {"body_bare": False, "labeled": True}
