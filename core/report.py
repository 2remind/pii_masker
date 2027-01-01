"""결과 보고서와 원문↔대체값 대응표."""
import datetime as dt
import os

import openpyxl

from core.model import CONFIDENCE_LABEL, CUSTOM, METHODS, TYPES, type_label
from core.output import unique_path


def _write_book(path, sheets):
    book = openpyxl.Workbook()
    book.remove(book.active)
    for title, rows, widths in sheets:
        sheet = book.create_sheet(title)
        for row in rows:
            sheet.append(row)
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"    # '=' 로 시작해도 수식이 되지 않게
        for letter, width in zip("ABCDEF", widths):
            sheet.column_dimensions[letter].width = width
    book.save(path)


def write_report(results, out_dir):
    """결과 보고서. 위치·유형·처리 방식만 기록하고 원문은 기록하지 않습니다."""
    os.makedirs(out_dir, exist_ok=True)
    path = unique_path(out_dir, f"비식별화_결과_{dt.date.today():%Y%m%d}", ".xlsx")
    items = [["파일", "위치", "유형", "처리 방식", "신뢰도"]]
    summary = [["파일", "상태", "처리 건수", "안내"]]
    for number, result in enumerate(results, 1):
        # 파일 이름에도 개인정보가 있을 수 있어 결과 파일 이름 대신 번호를 함께 씁니다.
        flagged = any("파일 이름" in w for w in result.warnings)
        name = f"파일 {number}" if flagged else os.path.basename(result.path)
        notes = list(result.warnings)
        if result.candidates:
            notes.append(f"가리지 않은 후보 {result.candidates}개")
        summary.append([name, result.status, result.count, " / ".join(notes)])
        items += [[name, item.location, type_label(item.type), METHODS[item.method],
                   CONFIDENCE_LABEL.get(item.confidence, "")] for item in result.items]
    _write_book(path, [("요약", summary, (36, 10, 12, 100)),
                       ("처리 목록", items, (36, 32, 22, 14, 10))])
    return path


MAPPING_HEADER = ("유형", "원문", "대체값")


def read_mapping(path):
    """write_mapping 이 만든 표를 (유형, 원문, 대체값) 목록으로. 모양이 다르면 ValueError."""
    keys = {type_label(key): key for key in (*TYPES, CUSTOM)}
    try:
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as error:
        raise ValueError("unreadable") from error
    try:
        rows = book.worksheets[0].iter_rows(values_only=True)
        if tuple(next(rows, ()))[:3] != MAPPING_HEADER:
            raise ValueError("header")
        return [(keys[row[0]], str(row[1]), str(row[2])) for row in rows
                if len(row) >= 3 and row[0] in keys and row[1] is not None and row[2] is not None]
    finally:
        book.close()


def write_mapping(mapping, path):
    """원문↔대체값 대응표. 다시 식별할 수 있는 열쇠이므로 따로 보관해야 합니다."""
    rows = [list(MAPPING_HEADER)] + [[type_label(t), o, r] for t, o, r in mapping]
    _write_book(path, [("대응표", rows, (20, 40, 40))])
    return path
