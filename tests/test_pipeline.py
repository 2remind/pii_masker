import os

import openpyxl

import factory
from core.model import Options
from core.pipeline import process_files, write_mapping, write_report
from handlers.xlsx_handler import XlsxHandler


def book(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return str(path)


def cells(path):
    ws = openpyxl.load_workbook(path).active
    return [[c.value for c in row] for row in ws.iter_rows()]


def test_existing_output_is_not_overwritten(tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    out = str(tmp_path / "out")
    first, _ = process_files([source], Options(), out)
    second, _ = process_files([source], Options(), out)
    assert os.path.basename(second[0].output) == "a_비식별(2).xlsx"
    assert os.path.exists(first[0].output)


def test_empty_suffix_never_overwrites_source(tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    results, _ = process_files([source], Options(), str(tmp_path), suffix="")
    assert results[0].output != source and cells(source) == [["성명", "홍길동"]]


def test_unsupported_file_is_skipped(tmp_path):
    source = tmp_path / "a.hwp"
    source.write_bytes(b"x")
    results, _ = process_files([str(source)], Options(), str(tmp_path / "out"))
    assert results[0].status == "건너뜀"


def test_names_shared_between_files(tmp_path):
    a = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    b = book(tmp_path / "b.xlsx", [["내용"], ["홍길동 관련 자료"]])
    results, _ = process_files([a, b], Options(), str(tmp_path / "x"))
    assert cells(results[1].output)[1][0] == "홍길동 관련 자료"
    results, _ = process_files([a, b], Options(share_names=True), str(tmp_path / "y"))
    assert cells(results[1].output)[1][0] == "■■■ 관련 자료"


def test_same_pseudonym_across_files(tmp_path):
    a = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    b = book(tmp_path / "b.xlsx", [["이름", "홍길동"]])
    results, replacer = process_files(
        [a, b], Options(methods={"name": "pseudo"}), str(tmp_path / "out"))
    assert cells(results[0].output)[0][1] == cells(results[1].output)[0][1]
    mapping = tmp_path / "map.xlsx"
    write_mapping(replacer.mapping(), str(mapping))
    assert ["성명", "홍길동", cells(results[0].output)[0][1], ] == cells(mapping)[1]


def test_review_can_deselect(tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"], ["연락처", "010-1234-5678"],
                                        ["비고", "홍길동 확인"]])

    def review(path, document, detections):
        for d in detections:
            if d.type == "name":
                d.selected = False
        return True

    results, _ = process_files([source], Options(), str(tmp_path / "out"), review=review)
    assert results[0].status == "완료", results[0].warnings
    values = cells(results[0].output)
    assert values[0][1] == "홍길동" and values[2][1] == "홍길동 확인"
    assert values[1][1] == "■■■-■■■■-■■■■"


def test_review_cancel_skips_file(tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    results, _ = process_files([source], Options(), str(tmp_path / "out"),
                               review=lambda *a: False)
    assert results[0].status == "건너뜀" and not results[0].output


def test_remaining_original_fails_and_deletes_output(tmp_path, monkeypatch):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"]])
    monkeypatch.setattr(XlsxHandler, "apply", lambda self, detections, sweeper: None)
    results, _ = process_files([source], Options(), str(tmp_path / "out"))
    assert results[0].status == "실패" and not results[0].output
    assert os.listdir(tmp_path / "out") == []
    assert not any("홍길동" in w for w in results[0].warnings)


def test_org_phone_kept_in_one_place_does_not_fail(tmp_path):
    source = book(tmp_path / "a.xlsx", [["연락처", "043-290-2000"],
                                        ["○○학교 043-290-2000", ""]])
    results, _ = process_files([source], Options(exclude_org=True), str(tmp_path / "out"))
    assert results[0].status == "완료", results[0].warnings
    assert cells(results[0].output)[1][0] == "○○학교 043-290-2000"


def test_excluded_phrase_is_left_alone(tmp_path):
    source = book(tmp_path / "a.xlsx", [["성명", "홍길동"], ["비고", "홍길동장학회 후원"]])
    results, _ = process_files([source], Options(exclude_words=["홍길동장학회"]),
                               str(tmp_path / "out"))
    assert results[0].status == "완료", results[0].warnings
    assert cells(results[0].output)[1][1] == "홍길동장학회 후원"


def test_report_contains_no_originals(tmp_path):
    source = book(tmp_path / "홍길동_자료.xlsx", [["성명", "홍길동"], ["연락처", "010-1234-5678"]])
    results, _ = process_files([source], Options(), str(tmp_path / "out"))
    assert any("파일 이름" in w for w in results[0].warnings)
    report = write_report(results, str(tmp_path / "out"))
    text = factory.zip_text(report)
    assert "홍길동" not in text and "010-1234-5678" not in text
    assert "성명" in text
