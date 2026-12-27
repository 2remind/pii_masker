import datetime as dt
import hashlib
import re
import zipfile

import openpyxl
import pytest
from lxml import etree

import factory
from core.model import Options
from core.pipeline import process_files


def run(tmp_path, options=None, source=None):
    source = source or factory.make_xlsx(tmp_path / "명단.xlsx")
    results, _ = process_files([str(source)], options or Options(), str(tmp_path / "out"))
    return source, results[0]


def test_originals_are_removed_everywhere(tmp_path):
    source = factory.make_xlsx(tmp_path / "명단.xlsx")
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    _, result = run(tmp_path, source=source)
    assert result.status in ("완료", "경고"), result.warnings
    text = factory.zip_text(result.output)
    for original in factory.ORIGINALS + ["880505-2345678", "1098765432",
                                         "gaon@school.example.kr"]:
        assert original not in text, original
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert result.output.endswith("명단_비식별.xlsx")


def test_masked_workbook_opens_and_keeps_other_content(tmp_path):
    _, result = run(tmp_path)
    wb = openpyxl.load_workbook(result.output)
    ws = wb["명단"]
    assert ws["A1"].value == "2026년 교직원 명단"
    assert ws["B2"].value == "성명"
    assert ws["B3"].value == "■■■"
    assert ws["D3"].value == "■■■■-■■-■■"
    assert ws["E4"].value == "■■■■■■■■■■"
    assert ws["A3"].value == 1
    assert ws["G3"].value == "=B3"
    assert ws["B3"].fill.fgColor.rgb == "FF000000" and ws["B3"].fill.fill_type == "solid"
    assert ws["B2"].fill.fill_type is None
    assert wb["안내"]["A1"].value == "■■■ 선생님께 전달 바랍니다."
    assert wb["안내"]["A1"].fill.fill_type is None
    assert wb["안내"]["A2"].value == "학교 교육과정 운영 계획"
    assert wb["백업"]["A2"].value == "■■■"
    assert wb.properties.creator in (None, "")
    assert wb.properties.lastModifiedBy in (None, "")


def test_formula_cache_removed_and_recalculation_requested(tmp_path):
    _, result = run(tmp_path)
    assert openpyxl.load_workbook(result.output, data_only=True)["명단"]["G3"].value is None
    with zipfile.ZipFile(result.output) as z:
        assert 'fullCalcOnLoad="1"' in z.read("xl/workbook.xml").decode()


def formula_book(tmp_path, header, formulas, extra=()):
    """B열이 수식인 표. formulas: [(새 <c> 안의 <f> 부분, 저장값, 형식)]"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["연번", header])
    for index in range(len(formulas)):
        ws.append([index + 1, f"=0+{index}"])
    for ref, value in extra:
        ws[ref] = value
    source = tmp_path / "f.xlsx"
    wb.save(source)

    def change(xml):
        for index, (formula, cached, kind) in enumerate(formulas):
            row = index + 2
            xml = re.sub(rf'<c r="B{row}"[^>]*>.*?</c>',
                         f'<c r="B{row}"{kind}>{formula}<v>{cached}</v></c>', xml)
        return xml

    factory.rewrite_zip(source, "xl/worksheets/sheet1.xml", change)
    return source


def sheet_xml(path):
    with zipfile.ZipFile(path) as z:
        return factory._plain(z.read("xl/worksheets/sheet1.xml"))


def test_constant_formula_is_replaced_by_masked_value(tmp_path):
    # =DATE(1990,1,1) 은 저장값만 지우면 다시 계산되어 원문이 되살아납니다.
    source = formula_book(tmp_path, "생년월일", [("<f>DATE(1990,1,1)</f>", "19900101", ' t="str"')])
    _, result = run(tmp_path, source=source)
    xml = sheet_xml(result.output)
    assert "DATE(" not in xml and "19900101" not in xml
    assert openpyxl.load_workbook(result.output).active["B2"].value == "■■■■■■■■"


def test_formula_using_unmasked_source_is_replaced(tmp_path):
    source = formula_book(tmp_path, "연락처", [("<f>Z2</f>", "010-1234-5678", ' t="str"')],
                          extra=[("Z2", 55)])
    _, result = run(tmp_path, source=source)
    ws = openpyxl.load_workbook(result.output).active
    assert ws["B2"].value == "■■■-■■■■-■■■■" and ws["Z2"].value == 55


def test_shared_formula_group_is_replaced_together(tmp_path):
    source = formula_book(tmp_path, "연락처", [
        ('<f t="shared" ref="B2:B3" si="0">Z2</f>', "010-1234-5678", ' t="str"'),
        ('<f t="shared" si="0"/>', "010-2345-6789", ' t="str"')],
        extra=[("Z2", 55), ("Z3", 66)])
    _, result = run(tmp_path, source=source)
    assert "<f" not in sheet_xml(result.output)
    ws = openpyxl.load_workbook(result.output).active
    assert ws["B2"].value == ws["B3"].value == "■■■-■■■■-■■■■"


def test_pseudo_is_consistent_and_date_cell_stays_date(tmp_path):
    options = Options(methods={"name": "pseudo", "birth": "pseudo", "phone": "pseudo"})
    _, result = run(tmp_path, options)
    wb = openpyxl.load_workbook(result.output)
    ws = wb["명단"]
    name = ws["B3"].value
    assert len(name) == 3 and name != factory.NAME1 and "■" not in name
    assert wb["안내"]["A1"].value.startswith(name + " ")
    assert isinstance(ws["D3"].value, dt.datetime)
    assert ws["D3"].value != dt.datetime(1990, 1, 1) and 1985 <= ws["D3"].value.year <= 1995
    assert ws["E3"].value.startswith("010-0")


def test_doc_info_can_be_kept_but_detected_names_still_removed(tmp_path):
    _, result = run(tmp_path, Options(clean_doc_info=False))
    assert result.status != "실패"
    assert factory.NAME1 not in factory.zip_text(result.output)


def test_sheet_name_with_person_name_is_renamed(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = factory.NAME1
    ws.append(["성명", factory.NAME1])
    other = wb.create_sheet("합산")
    other["A1"] = f"='{factory.NAME1}'!B1"
    source = tmp_path / "a.xlsx"
    wb.save(source)
    _, result = run(tmp_path, source=source)
    out = openpyxl.load_workbook(result.output)
    first = out.sheetnames[0]
    assert factory.NAME1 not in factory.zip_text(result.output)
    assert out["합산"]["A1"].value == f"='{first}'!B1"


def test_rich_text_shared_string_split_across_runs(tmp_path):
    wb = openpyxl.Workbook()
    wb.active.append(["성명", "자리"])
    wb.active.append(["자리", ""])
    source = tmp_path / "rich.xlsx"
    wb.save(source)
    factory.to_shared_strings(source)
    factory.rewrite_zip(source, "xl/sharedStrings.xml", lambda xml: xml.replace(
        "<t>자리</t>", "<r><t>홍</t></r><r><rPr><b/></rPr><t>길동</t></r>"))
    _, result = run(tmp_path, source=source)
    assert openpyxl.load_workbook(result.output).active["A2"].value == "■■■"


def test_pivot_cache_records_are_cleared(tmp_path):
    source = factory.make_xlsx(tmp_path / "p.xlsx")
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/pivotCache/pivotCacheDefinition1.xml",
                   f'<pivotCacheDefinition {ns}><cacheFields count="1"><cacheField name="성명">'
                   f'<sharedItems><s v="{factory.NAME1}"/></sharedItems></cacheField>'
                   '</cacheFields></pivotCacheDefinition>')
        z.writestr("xl/pivotCache/pivotCacheRecords1.xml",
                   f'<pivotCacheRecords {ns} count="1"><r><s v="최비밀"/></r></pivotCacheRecords>')
    _, result = run(tmp_path, source=source)
    text = factory.zip_text(result.output)
    assert "최비밀" not in text and factory.NAME1 not in text
    assert 'refreshOnLoad="1"' in text


def test_pivot_items_stay_unique_after_masking(tmp_path):
    # 엑셀은 피벗 항목이 겹치면 파일을 열지 못합니다.
    source = factory.make_xlsx(tmp_path / "p.xlsx")
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/pivotCache/pivotCacheDefinition1.xml",
                   f'<pivotCacheDefinition {ns}><cacheFields count="1"><cacheField name="성명">'
                   f'<sharedItems count="2"><s v="{factory.NAME1}"/><s v="{factory.NAME2}"/>'
                   '</sharedItems></cacheField></cacheFields></pivotCacheDefinition>')
    _, result = run(tmp_path, source=source)
    with zipfile.ZipFile(result.output) as z:
        root = etree.fromstring(z.read("xl/pivotCache/pivotCacheDefinition1.xml"))
    values = [e.get("v") for e in root.iter("{*}s")]
    assert len(set(values)) == 2 and all(v.startswith("■■■") for v in values)


def test_threaded_comment_link_author_is_kept(tmp_path):
    # 'tc={번호}' 작성자는 스레드 메모와 연결하는 열쇠라 바꾸면 엑셀이 열지 못합니다.
    source = factory.make_xlsx(tmp_path / "c.xlsx")
    link = "tc={52EC0A40-0C8E-4972-8649-4668FF1C1CAA}"
    factory.rewrite_zip(source, "xl/comments/comment1.xml", lambda xml: xml.replace(
        f"<author>{factory.NAME3}</author>",
        f"<author>{factory.NAME3}</author><author>{link}</author>"))
    _, result = run(tmp_path, source=source)
    text = factory.zip_text(result.output)
    assert f"<author>{link}</author>" in text and factory.NAME3 not in text


def test_table_headers_stay_unique_after_masking(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["성명", factory.NAME1, factory.NAME2])
    ws.append(["자료", 1, 2])
    ws2 = wb.create_sheet("명단")
    ws2.append(["성명", factory.NAME1])
    ws2.append(["성명", factory.NAME2])
    ws.add_table(openpyxl.worksheet.table.Table(displayName="t1", ref="A1:C2"))
    source = tmp_path / "t.xlsx"
    wb.save(source)
    _, result = run(tmp_path, source=source)
    assert result.status != "실패", result.warnings
    out = openpyxl.load_workbook(result.output)
    sheet = out.worksheets[0]
    columns = [c.name for c in sheet.tables["t1"].tableColumns]
    assert len(set(columns)) == 3
    assert [c.value for c in sheet[1]] == columns


def test_encrypted_or_broken_file_fails_cleanly(tmp_path):
    source = tmp_path / "bad.xlsx"
    source.write_bytes(b"\xd0\xcf\x11\xe0 not a zip")
    _, result = run(tmp_path, source=source)
    assert result.status == "실패" and not result.output
    assert any("암호" in w for w in result.warnings)


def test_calc_chain_is_removed_when_formulas_are_replaced(tmp_path):
    # 없어진 수식이 계산 순서 파일에 남아 있으면 엑셀이 파일을 열지 못합니다.
    source = formula_book(tmp_path, "생년월일", [("<f>DATE(1990,1,1)</f>", "19900101", ' t="str"')])
    factory.rewrite_zip(source, "[Content_Types].xml", lambda xml: xml.replace(
        "</Types>", '<Override PartName="/xl/calcChain.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.calcChain+xml"/></Types>'))
    factory.rewrite_zip(source, "xl/_rels/workbook.xml.rels", lambda xml: xml.replace(
        "</Relationships>", '<Relationship Id="rIdCalc" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/calcChain" Target="calcChain.xml"/></Relationships>'))
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/calcChain.xml", '<calcChain xmlns="http://schemas.openxmlformats.org/'
                   'spreadsheetml/2006/main"><c r="B2" i="1"/></calcChain>')
    _, result = run(tmp_path, source=source)
    with zipfile.ZipFile(result.output) as z:
        assert "xl/calcChain.xml" not in z.namelist()
        for name in ("[Content_Types].xml", "xl/_rels/workbook.xml.rels"):
            assert b"calcChain" not in z.read(name)


def test_pivot_dates_and_numbers_stay_valid(tmp_path):
    # 날짜·숫자 항목 자리에 ■ 를 넣거나 최솟값·최댓값에 원문을 남기면 안 됩니다.
    source = factory.make_xlsx(tmp_path / "p.xlsx")
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/pivotCache/pivotCacheDefinition1.xml", f'''<pivotCacheDefinition {ns}>
<cacheFields count="4">
<cacheField name="성명"><sharedItems/></cacheField>
<cacheField name="생년월일"><sharedItems containsDate="1" containsString="0"
 minDate="1988-05-05T00:00:00" maxDate="1990-01-01T00:00:00" count="2">
<d v="1990-01-01T00:00:00"/><d v="1988-05-05T00:00:00"/></sharedItems></cacheField>
<cacheField name="연락처"><sharedItems containsNumber="1" containsString="0"
 minValue="1012345678" maxValue="1098765432"/></cacheField>
<cacheField name="점수"><sharedItems containsNumber="1" containsString="0" count="1">
<n v="95"/></sharedItems></cacheField>
</cacheFields></pivotCacheDefinition>''')
    _, result = run(tmp_path, source=source)
    assert result.status != "실패", result.warnings
    with zipfile.ZipFile(result.output) as z:
        root = etree.fromstring(z.read("xl/pivotCache/pivotCacheDefinition1.xml"))
    fields = {f.get("name"): f[0] for f in root.iter("{*}cacheField")}
    birth = fields["생년월일"]
    assert [etree.QName(e).localname for e in birth] == ["s", "s"]
    assert dict(birth.attrib) == {"count": "2"}
    assert len({e.get("v") for e in birth}) == 2 and all("T00" not in e.get("v") for e in birth)
    assert dict(fields["연락처"].attrib) == {}
    score = fields["점수"]
    assert etree.QName(score[0]).localname == "n" and score.get("containsNumber") == "1"


def test_unreadable_part_is_reported(tmp_path):
    """해석하지 못해 그대로 옮긴 부분이 있으면 알린다."""
    source = factory.make_xlsx(tmp_path / "명단.xlsx")
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/extra.xml", "<a>010-7777-6666</a><junk")
    _, result = run(tmp_path, source=source)
    assert result.status == "경고"
    assert any("해석하지 못해" in w for w in result.warnings), result.warnings


def test_malformed_vml_is_not_reported(tmp_path):
    """엑셀이 만드는 VML 은 XML 규칙에 어긋날 수 있어 안내하지 않는다."""
    source = factory.make_xlsx(tmp_path / "명단.xlsx")
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("xl/drawings/vmlDrawing9.vml", "<xml><br></xml>")
    _, result = run(tmp_path, source=source)
    assert not any("해석하지 못해" in w for w in result.warnings), result.warnings
