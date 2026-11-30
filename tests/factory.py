"""가상 데이터로 시험 문서를 만듭니다. 실제 개인정보는 쓰지 않습니다."""
import datetime as dt
import io
import os
import re
import zipfile
from xml.sax.saxutils import escape

import openpyxl
import pymupdf
from openpyxl.comments import Comment
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image

NAME1, NAME2, NAME3 = "홍길동", "김가온", "박서준"
RRN = "900101-1234567"
PHONE = "010-1234-5678"
EMAIL = "gildong@school.example.kr"
ADDRESS = "충청북도 청주시 상당구 상당로 82"
ORIGINALS = [NAME1, NAME2, NAME3, RRN, PHONE, EMAIL, ADDRESS]


def _plain(data):
    """&#54861; 처럼 숫자로 적힌 한글을 글자로 되돌립니다."""
    def restore(match):
        code = int(match.group(1), 16) if match.group(1) else int(match.group(2))
        return chr(code) if code >= 128 else match.group()
    return re.sub(r"&#(?:x([0-9A-Fa-f]+)|(\d+));", restore, data.decode("utf-8", "ignore"))


def zip_text(path):
    """압축 파일 안의 모든 글자 파일 내용을 이어 붙입니다."""
    with zipfile.ZipFile(path) as z:
        return "\n".join(_plain(z.read(n)) for n in z.namelist())


def to_shared_strings(path):
    """엑셀처럼 글자를 공유 문자열(sharedStrings.xml)로 옮깁니다."""
    with zipfile.ZipFile(path) as z:
        entries = {i.filename: z.read(i) for i in z.infolist()}
    if "xl/sharedStrings.xml" in entries:
        return path
    strings = []

    def move(match):
        attributes, body = match.group(1), match.group(2)
        item = body
        if item not in strings:
            strings.append(item)
        return f'<c{attributes} t="s"><v>{strings.index(item)}</v></c>'

    for name, data in entries.items():
        if re.match(r"xl/worksheets/sheet\d+\.xml$", name):
            xml = re.sub(r'<c((?:(?!t=")[^>])*?) t="inlineStr"[^>]*><is>(.*?)</is></c>',
                         move, _plain(data))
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
        for name, data in entries.items():
            z.writestr(name, data)
    return path


def rewrite_zip(path, name, change):
    with zipfile.ZipFile(path) as z:
        entries = [(i, z.read(i)) for i in z.infolist()]
    assert name in [i.filename for i, _ in entries], f"{name} 이 없습니다."
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in entries:
            if info.filename == name:
                changed = change(_plain(data))
                assert changed != _plain(data), f"{name}: 바꿀 내용을 찾지 못했습니다."
                data = changed.encode("utf-8")
            z.writestr(info, data)


def make_xlsx(path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "명단"
    ws["A1"] = "2026년 교직원 명단"
    ws.merge_cells("A1:G1")
    ws.append(["연번", "성명", "주민등록번호", "생년월일", "연락처", "이메일", "확인"])
    ws.append([1, NAME1, RRN, dt.datetime(1990, 1, 1), PHONE, EMAIL, None])
    ws.append([2, NAME2, "880505-2345678", dt.datetime(1988, 5, 5), 1098765432,
               "gaon@school.example.kr", None])
    ws["D3"].number_format = "yyyy-mm-dd"
    ws["D4"].number_format = "yyyy-mm-dd"
    ws["G3"] = "=B3"
    ws["F3"].hyperlink = "mailto:" + EMAIL
    ws["B3"].comment = Comment(f"{NAME1} 학부모 연락 요망", NAME3)
    ws.oddHeader.left.text = f"담당자: {NAME3}"
    validation = DataValidation(type="list", formula1=f'"{NAME1},{NAME2}"')
    ws.add_data_validation(validation)
    validation.add("G4")
    note = wb.create_sheet("안내")
    note["A1"] = f"{NAME1} 선생님께 전달 바랍니다."
    note["A2"] = "학교 교육과정 운영 계획"
    hidden = wb.create_sheet("백업")
    hidden.sheet_state = "hidden"
    hidden.append(["성명", "주소"])
    hidden.append([NAME2, ADDRESS])
    wb.properties.creator = NAME3
    wb.properties.lastModifiedBy = NAME3
    wb.save(path)
    to_shared_strings(path)
    # 수식의 저장값(엑셀이 저장해 두는 결과)을 흉내 냅니다.
    rewrite_zip(path, "xl/worksheets/sheet1.xml", lambda xml: re.sub(
        r'<c r="G3"[^>]*><f>B3</f><v\s*/?>(</v>)?',
        f'<c r="G3" t="str"><f>B3</f><v>{NAME1}</v>', xml))
    return path


# ───────────────────────── HWPX ─────────────────────────
_NS = ('xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
       'xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
       'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head" '
       'xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core"')


def para(*runs):
    body = "".join(
        '<hp:run charPrIDRef="0">'
        + (r if r.startswith("<hp:t>") else f"<hp:t>{escape(r)}</hp:t>")
        + "</hp:run>"
        for r in runs)
    return f'<hp:p id="0" paraPrIDRef="0">{body}<hp:linesegarray><hp:lineseg textpos="0"/></hp:linesegarray></hp:p>'


def table(rows):
    out = []
    for r, row in enumerate(rows):
        cells = "".join(
            f'<hp:tc><hp:subList>{para(text)}</hp:subList>'
            f'<hp:cellAddr colAddr="{c}" rowAddr="{r}"/><hp:cellSpan colSpan="1" rowSpan="1"/></hp:tc>'
            for c, text in enumerate(row))
        out.append(f"<hp:tr>{cells}</hp:tr>")
    return ('<hp:p id="0" paraPrIDRef="0"><hp:run charPrIDRef="0">'
            f'<hp:tbl>{"".join(out)}</hp:tbl><hp:t/></hp:run></hp:p>')


def make_hwpx(path, body=None, extra_parts=()):
    if body is None:
        body = "".join([
            para("학생 상담 신청서"),
            table([["성명", NAME1, "주민등록번호", RRN],
                   ["연락처", PHONE, "주소", ADDRESS]]),
            para("위 ", "홍", "길동", " 학생은 상담을 신청합니다."),
            para(f"<hp:t><hp:tab/>이메일: {EMAIL}</hp:t>"),
            para('<hp:t><hp:deleteBegin Id="1" TcId="1"/>삭제된 김가온'
                 '<hp:deleteEnd Id="1" TcId="1"/>남은 글</hp:t>'),
        ])
    section = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><hs:sec {_NS}>{body}</hs:sec>'
    header = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><hh:head {_NS}><hh:refList>'
              '<hh:charProperties itemCnt="1"><hh:charPr id="0" height="1000" textColor="#000000" '
              'shadeColor="none"><hh:fontRef hangul="0"/></hh:charPr></hh:charProperties>'
              '</hh:refList></hh:head>')
    content = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<opf:package xmlns:opf="http://www.idpf.org/2007/opf/"><opf:metadata>'
               f'<opf:title>{NAME1} 신청서</opf:title>'
               f'<opf:meta name="creator" content="text">{NAME3}</opf:meta>'
               f'<opf:meta name="lastsaveby" content="text">{NAME3}</opf:meta>'
               '</opf:metadata></opf:package>')
    image = io.BytesIO()
    Image.new("RGB", (40, 60), (200, 30, 30)).save(image, "PNG")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/hwp+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("Contents/header.xml", header)
        z.writestr("Contents/section0.xml", section)
        z.writestr("Contents/content.hpf", content)
        z.writestr("Preview/PrvText.txt", f"학생 상담 신청서\r\n<성명><{NAME1}>\r\n{RRN}")
        z.writestr("Preview/PrvImage.png", image.getvalue())
        for name, data in extra_parts:
            z.writestr(name, data)
    return path


# ───────────────────────── PDF ─────────────────────────
def pdf_text(page, x, y, text, size=11, **kw):
    page.insert_text((x, y), text, fontname="korea", fontsize=size, **kw)


def _first_page_text(page, dy=0, **kw):
    """make_pdf 첫 쪽의 글자를 (0, dy)만큼 옮겨 적습니다."""
    def put(x, y, text, size=11):
        pdf_text(page, x, y + dy, text, size, **kw)
    put(72, 60, "학생 상담 신청서", 16)
    rows = [["성명", NAME1, "연락처", PHONE], ["주민등록번호", RRN, "비고", "교육과정"]]
    xs = [72, 160, 300, 370, 520]
    ys = [90, 115, 140]
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            put(xs[c] + 5, ys[r] + 17, text)
    put(72, 180, f"{NAME1} 학생은 상담을 신청합니다.")
    put(72, 200, f"이메일: {EMAIL}  접수 완료")
    put(72, 240, "보호자")
    put(250, 240, NAME2)


def make_pdf(path, rotation=0):
    doc = pymupdf.open()
    page = doc.new_page()
    xs = [72, 160, 300, 370, 520]
    ys = [90, 115, 140]
    for y in ys:
        page.draw_line((xs[0], y), (xs[-1], y))
    for x in xs:
        page.draw_line((x, ys[0]), (x, ys[-1]))
    _first_page_text(page)
    page.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(72, 190, 300, 205),
                      "uri": "mailto:" + EMAIL})
    page.add_text_annot((400, 300), f"{NAME3} 확인")
    if rotation:
        page.set_rotation(rotation)
    scan = doc.new_page()
    image = io.BytesIO()
    Image.new("RGB", (200, 200), (120, 120, 120)).save(image, "PNG")
    scan.insert_image(pymupdf.Rect(50, 50, 450, 450), stream=image.getvalue())
    doc.set_metadata({"author": NAME3, "title": f"{NAME1} 신청서"})
    doc.set_toc([[1, f"{NAME1} 신청 내용", 1]])
    doc.embfile_add("원본.txt", f"{NAME1} {RRN}".encode("utf-8"))
    doc.save(path)
    doc.close()
    return path


def make_scan_pdf(path, rotation=0, searchable=False, misaligned=False):
    """make_pdf 첫 쪽을 200dpi 회색조 그림으로 담은 스캔 PDF. 둘째 쪽은 빈 스캔 쪽."""
    source = pymupdf.open(make_pdf(str(path) + ".src.pdf"))
    pix = source[0].get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
    data = pix.tobytes("png")
    source.close()
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(page.rect, stream=data)
    if searchable:
        _first_page_text(page, dy=300 if misaligned else 0, render_mode=3)
    if rotation:                    # 새 쪽을 만들면 앞 쪽 객체를 쓸 수 없어 먼저 돌립니다.
        page.set_rotation(rotation)
    blank = doc.new_page()
    gray = io.BytesIO()
    Image.new("L", (200, 200), 120).save(gray, "PNG")
    blank.insert_image(blank.rect, stream=gray.getvalue())
    doc.save(path)
    doc.close()
    os.remove(str(path) + ".src.pdf")
    return path


def make_sideways_scan_pdf(path):
    """그림은 옆으로 누워 저장되고 쪽 회전(90)으로 바로 보이는 스캔 PDF."""
    upright = pymupdf.open(make_scan_pdf(str(path) + ".up.pdf"))
    pix = upright[0].get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
    size = upright[0].rect
    upright.close()
    image = Image.frombytes("L", (pix.width, pix.height), pix.samples).rotate(90, expand=True)
    data = io.BytesIO()
    image.save(data, "PNG")
    doc = pymupdf.open()
    page = doc.new_page(width=size.height, height=size.width)
    page.insert_image(page.rect, stream=data.getvalue())
    page.set_rotation(90)
    doc.save(path)
    doc.close()
    os.remove(str(path) + ".up.pdf")
    return path
