import io
import re
import zipfile

import pytest
from lxml import etree
from PIL import Image

import factory
from core.model import Options
from core.pipeline import process_files

HP = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
HH = "{http://www.hancom.co.kr/hwpml/2011/head}"


def run(tmp_path, options=None, source=None):
    source = source or factory.make_hwpx(tmp_path / "신청서.hwpx")
    results, _ = process_files([str(source)], options or Options(), str(tmp_path / "out"))
    return results[0]


def part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name)


def paragraphs(path):
    root = etree.fromstring(part(path, "Contents/section0.xml"))
    result = []
    for p in root.iter(HP + "p"):
        result.append("".join("".join(t.itertext()) for run in p.findall(HP + "run")
                              for t in run.findall(HP + "t")))
    return result


def test_originals_removed_from_every_part(tmp_path):
    result = run(tmp_path)
    assert result.status in ("완료", "경고"), result.warnings
    text = factory.zip_text(result.output)
    for original in factory.ORIGINALS:
        assert original not in text, original
    assert "길동" not in text


def test_split_runs_and_text_are_preserved(tmp_path):
    result = run(tmp_path)
    texts = paragraphs(result.output)
    assert "위 ■■■ 학생은 상담을 신청합니다." in texts
    assert "학생 상담 신청서" in texts
    assert any(t.startswith("이메일: ■■■") for t in texts)


def test_masked_text_gets_black_shade_style(tmp_path):
    result = run(tmp_path)
    header = etree.fromstring(part(result.output, "Contents/header.xml"))
    properties = header.find(f".//{HH}charProperties")
    black = [c.get("id") for c in properties if c.get("shadeColor") == "#000000"]
    assert len(black) == 1 and properties.get("itemCnt") == "2"
    section = etree.fromstring(part(result.output, "Contents/section0.xml"))
    shaded = [t.text for run_ in section.iter(HP + "run") if run_.get("charPrIDRef") == black[0]
              for t in run_.findall(HP + "t")]
    assert "■■■" in shaded
    assert all(set(s) <= set("■-@. ") for s in shaded)
    plain = [t.text for run_ in section.iter(HP + "run") if run_.get("charPrIDRef") == "0"
             for t in run_.findall(HP + "t") if t.text]
    assert "위 " in plain and " 학생은 상담을 신청합니다." in plain


def test_line_layout_removed_only_from_changed_paragraphs(tmp_path):
    result = run(tmp_path)
    section = etree.fromstring(part(result.output, "Contents/section0.xml"))
    for p in section.iter(HP + "p"):
        text = "".join(t.text or "" for r in p.findall(HP + "run") for t in r.findall(HP + "t"))
        if "■" in text:
            assert p.find(HP + "linesegarray") is None
        if text == "학생 상담 신청서":
            assert p.find(HP + "linesegarray") is not None


def test_preview_metadata_and_deleted_text(tmp_path):
    result = run(tmp_path)
    preview = part(result.output, "Preview/PrvText.txt").decode("utf-8")
    assert "학생 상담 신청서" in preview and "■■■" in preview
    image = Image.open(io.BytesIO(part(result.output, "Preview/PrvImage.png")))
    assert image.convert("RGB").getcolors() == [(image.width * image.height, (255, 255, 255))]
    content = part(result.output, "Contents/content.hpf").decode("utf-8")
    assert factory.NAME3 not in content
    assert "삭제된" not in factory.zip_text(result.output)
    assert "남은 글" in paragraphs(result.output)
    assert any("변경 내용" in w for w in result.warnings)


def test_archive_layout(tmp_path):
    result = run(tmp_path)
    with zipfile.ZipFile(result.output) as z:
        first = z.infolist()[0]
        assert first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED


def test_pseudo_has_no_shade(tmp_path):
    methods = {key: "pseudo" for key in ("name", "rrn", "phone", "email", "address", "birth")}
    result = run(tmp_path, Options(methods=methods))
    header = part(result.output, "Contents/header.xml").decode("utf-8")
    assert 'shadeColor="#000000"' not in header
    assert "user01@example.com" in factory.zip_text(result.output)


def test_encrypted_package_is_rejected(tmp_path):
    source = factory.make_hwpx(
        tmp_path / "lock.hwpx",
        extra_parts=[("META-INF/manifest.xml",
                      '<m:manifest xmlns:m="urn:x"><m:file-entry><m:encryption-data/>'
                      "</m:file-entry></m:manifest>")])
    result = run(tmp_path, source=source)
    assert result.status == "실패" and any("암호" in w for w in result.warnings)


@pytest.mark.parametrize("old,new", [
    (r'colSpan="\d+"', 'colSpan=""'), (r'rowSpan="\d+"', 'rowSpan="-1"'),
    (r'colAddr="\d+"', 'colAddr="x"'), (r'rowAddr="\d+"', 'rowAddr=""')])
def test_bad_table_numbers_do_not_fail_the_file(tmp_path, old, new):
    source = factory.make_hwpx(tmp_path / "신청서.hwpx")
    factory.rewrite_zip(source, "Contents/section0.xml",
                        lambda xml: re.sub(old, new, xml, count=1))
    result = run(tmp_path, source=source)
    assert result.status != "실패", result.warnings
    assert "홍길동" not in factory.zip_text(result.output)


def test_unreadable_part_is_reported(tmp_path):
    source = factory.make_hwpx(tmp_path / "a.hwpx", extra_parts=(("Contents/extra.xml", "<a><junk"),))
    result = run(tmp_path, source=source)
    assert any("해석하지 못해" in w for w in result.warnings), result.warnings
