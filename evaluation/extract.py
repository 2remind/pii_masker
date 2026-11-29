"""채점용 글자 추출. 처리기의 맹점이 채점에 옮지 않도록 따로 만듭니다.
돌려주는 값은 '글자 덩어리' 목록입니다. (덩어리끼리는 이어 붙이지 않습니다.)"""
import datetime as dt
import os
import re
import zipfile

import openpyxl
import pymupdf
from lxml import etree


def _excel(path):
    book = openpyxl.load_workbook(path)
    units = []
    for sheet in book.worksheets:
        units.append(sheet.title)
        for row in sheet.iter_rows():
            for cell in row:
                value = cell.value
                if isinstance(value, dt.datetime):
                    value = value.date().isoformat()
                if value is not None:
                    units.append(str(value))
                if cell.comment:
                    units.append(cell.comment.text)
        for part in (sheet.oddHeader, sheet.oddFooter):
            units += [p.text for p in (part.left, part.center, part.right) if p.text]
    return units


def _local(element):
    return element.tag.rsplit("}", 1)[-1]


def _hwpx(path):
    units = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            # 미리보기 글자(PrvText)는 본문의 사본이라 횟수를 두 번 세지 않도록 뺍니다.
            if re.match(r"Contents/section\d+\.xml$", name):
                root = etree.fromstring(archive.read(name))
                for paragraph in root.iter("{*}p"):
                    units.append("".join(
                        "".join(t.itertext())
                        for run in paragraph if _local(run) == "run"
                        for t in run if _local(t) == "t"))
    return [u for u in units if u]


def _pdf(path):
    with pymupdf.open(path) as document:
        # 줄이 바뀌어 나뉜 값도 찾도록 쪽 전체를 한 덩어리로 봅니다.
        return [page.get_text() for page in document]


def extract(path):
    extension = os.path.splitext(path)[1].lower()
    return {".xlsx": _excel, ".hwpx": _hwpx, ".pdf": _pdf}[extension](path)
