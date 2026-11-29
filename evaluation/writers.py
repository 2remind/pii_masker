"""가상 서식을 xlsx · hwpx · pdf 파일로 씁니다."""
import io
import os
import re
import zipfile
from xml.sax.saxutils import escape

import openpyxl
import pymupdf
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter
from PIL import Image


# ───────────────────────── 엑셀 ─────────────────────────
def _plain(text):
    def restore(match):
        code = int(match.group(1), 16) if match.group(1) else int(match.group(2))
        return chr(code) if code >= 128 else match.group()
    return re.sub(r"&#(?:x([0-9A-Fa-f]+)|(\d+));", restore, text)


def to_shared_strings(path):
    """엑셀처럼 글자를 공유 문자열(sharedStrings.xml)로 옮깁니다."""
    with zipfile.ZipFile(path) as z:
        entries = {i.filename: z.read(i) for i in z.infolist()}
    if "xl/sharedStrings.xml" in entries:
        return path
    strings = []

    def move(match):
        attributes, item = match.group(1), match.group(2)
        if item not in strings:
            strings.append(item)
        return f'<c{attributes} t="s"><v>{strings.index(item)}</v></c>'

    for name, content in entries.items():
        if re.match(r"xl/worksheets/sheet\d+\.xml$", name):
            xml = re.sub(r'<c((?:(?!t=")[^>])*?) t="inlineStr"[^>]*><is>(.*?)</is></c>',
                         move, _plain(content.decode("utf-8")))
            entries[name] = xml.encode("utf-8")
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    entries["xl/sharedStrings.xml"] = (
        f'<sst xmlns="{ns}">' + "".join(f"<si>{s}</si>" for s in strings) + "</sst>").encode()
    entries["[Content_Types].xml"] = entries["[Content_Types].xml"].replace(
        b"</Types>", b'<Override PartName="/xl/sharedStrings.xml" ContentType="application/'
        b'vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
    entries["xl/_rels/workbook.xml.rels"] = entries["xl/_rels/workbook.xml.rels"].replace(
        b"</Relationships>", b'<Relationship Id="rIdShared" Type="http://schemas.openxmlformats.'
        b'org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        b"</Relationships>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in entries.items():
            z.writestr(name, content)
    return path


def write_xlsx(path, *sheets):
    """sheets: dict(title, rows, merge=[], comments={}, header="", widths=[])"""
    book = openpyxl.Workbook()
    book.remove(book.active)
    for spec in sheets:
        ws = book.create_sheet(spec["title"])
        for row in spec["rows"]:
            ws.append(row)
        for area in spec.get("merge", []):
            ws.merge_cells(area)
        for ref, text in spec.get("comments", {}).items():
            ws[ref].comment = Comment(text, "작성자")
        if spec.get("header"):
            ws.oddHeader.right.text = spec["header"]
        for index in range(1, ws.max_column + 1):
            longest = max((len(str(ws.cell(r, index).value or ""))
                           for r in range(2, ws.max_row + 1)), default=8)
            ws.column_dimensions[get_column_letter(index)].width = min(max(longest * 1.9, 9), 70)
        for row in ws.iter_rows():
            for cell in row:
                if hasattr(cell.value, "year"):
                    cell.number_format = "yyyy-mm-dd"
    book.save(path)
    return to_shared_strings(path)


def excel_to_pdf(jobs):
    """[(xlsx, pdf)] 를 실제 엑셀로 내보냅니다. 별도 엑셀 인스턴스를 씁니다."""
    import win32com.client
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    try:
        for source, target in jobs:
            book = excel.Workbooks.Open(os.path.abspath(source))
            for sheet in book.Worksheets:
                setup = sheet.PageSetup
                setup.Orientation = 2
                setup.Zoom = False
                setup.FitToPagesWide = 1
                setup.FitToPagesTall = False
            book.ExportAsFixedFormat(0, os.path.abspath(target))
            book.Close(False)
    finally:
        excel.Quit()


# ───────────────────────── 한글 ─────────────────────────
_NS = ('xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
       'xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
       'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head"')
_LAYOUT = '<hp:linesegarray><hp:lineseg textpos="0"/></hp:linesegarray>'


def P(*runs):
    """문단. 인수를 여러 개 주면 서식이 달라 나뉜 글자처럼 run 을 나눕니다."""
    body = "".join(f'<hp:run charPrIDRef="0"><hp:t>{escape(r)}</hp:t></hp:run>' for r in runs)
    return f'<hp:p id="0" paraPrIDRef="0">{body}{_LAYOUT}</hp:p>'


def T(rows):
    """표. 칸: 글자 | (글자, 가로병합, 세로병합) | [문단, …]"""
    taken, out = set(), []
    for r, row in enumerate(rows):
        cells, c = [], 0
        for cell in row:
            while (r, c) in taken:
                c += 1
            colspan = rowspan = 1
            if isinstance(cell, tuple):
                cell, colspan, rowspan = cell
            body = "".join(cell) if isinstance(cell, list) else P(cell)
            taken |= {(r + i, c + j) for i in range(rowspan) for j in range(colspan)}
            cells.append(f'<hp:tc><hp:subList>{body}</hp:subList>'
                         f'<hp:cellAddr colAddr="{c}" rowAddr="{r}"/>'
                         f'<hp:cellSpan colSpan="{colspan}" rowSpan="{rowspan}"/></hp:tc>')
            c += colspan
        out.append(f"<hp:tr>{''.join(cells)}</hp:tr>")
    return ('<hp:p id="0" paraPrIDRef="0"><hp:run charPrIDRef="0">'
            f'<hp:tbl>{"".join(out)}</hp:tbl><hp:t/></hp:run></hp:p>')


def _area(kind, text):
    return ('<hp:p id="0" paraPrIDRef="0"><hp:run charPrIDRef="0"><hp:ctrl>'
            f'<hp:{kind}><hp:subList>{P(text)}</hp:subList></hp:{kind}></hp:ctrl>'
            '<hp:t/></hp:run></hp:p>')


def write_hwpx(path, blocks, header="", footer="", note=""):
    body = "".join(blocks)
    for kind, text in (("header", header), ("footer", footer), ("footNote", note)):
        if text:
            body += _area(kind, text)
    section = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><hs:sec {_NS}>{body}</hs:sec>'
    head = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><hh:head {_NS}><hh:refList>'
            '<hh:charProperties itemCnt="1"><hh:charPr id="0" height="1000" textColor="#000000" '
            'shadeColor="none"/></hh:charProperties></hh:refList></hh:head>')
    content = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<opf:package xmlns:opf="http://www.idpf.org/2007/opf/"><opf:metadata>'
               '<opf:title/></opf:metadata></opf:package>')
    image = io.BytesIO()
    Image.new("RGB", (20, 30), (255, 255, 255)).save(image, "PNG")
    preview = "\r\n".join(re.findall(r"<hp:t>([^<]*)</hp:t>", body))[:1000]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/hwp+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("Contents/header.xml", head)
        z.writestr("Contents/section0.xml", section)
        z.writestr("Contents/content.hpf", content)
        z.writestr("Preview/PrvText.txt", preview)
        z.writestr("Preview/PrvImage.png", image.getvalue())
    return path


# ───────────────────────── PDF ─────────────────────────
FONT_FILE = r"C:\Windows\Fonts\malgun.ttf"


class Page:
    """위에서 아래로 써 내려가는 A4 쪽."""

    def __init__(self, width=595, height=842):
        self.document = pymupdf.open()
        self.font = pymupdf.Font(fontfile=FONT_FILE)
        self.size = (width, height)
        self._new_page()

    def _new_page(self):
        self.page = self.document.new_page(width=self.size[0], height=self.size[1])
        self.page.insert_font(fontname="mg", fontfile=FONT_FILE)
        self.y = 60

    def at(self, x, y, text, size=10):
        assert x + self.font.text_length(text, size) <= self.size[0] - 20, f"쪽을 벗어남: {text}"
        self.page.insert_text((x, y), text, fontname="mg", fontsize=size)

    def line(self, text, x=60, size=10, gap=18):
        if self.y > self.size[1] - 60:
            self._new_page()
        self.at(x, self.y, text, size)
        self.y += gap if size <= 12 else gap + size - 10

    def space(self, height=14):
        self.y += height

    def table(self, rows, widths, x=40, height=22, size=9, border=True):
        if self.y + height * len(rows) > self.size[1] - 40:
            self._new_page()
        top = self.y
        for r, row in enumerate(rows):
            left = x
            for width, text in zip(widths, row):
                assert self.font.text_length(text, size) <= width - 6, f"칸을 벗어남: {text}"
                if text:
                    self.at(left + 3, top + height * r + height * 0.68, text, size)
                left += width
        if border:
            right = x + sum(widths)
            for r in range(len(rows) + 1):
                self.page.draw_line((x, top + height * r), (right, top + height * r))
            left = x
            for width in [0] + list(widths):
                left += width
                self.page.draw_line((left, top), (left, top + height * len(rows)))
        self.y = top + height * len(rows) + 24

    def save(self, path):
        self.document.subset_fonts()    # 쓴 글자만 담아 파일 크기를 줄입니다.
        self.document.save(path, garbage=3, deflate=True)
        self.document.close()
        return path
