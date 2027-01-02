import os
from xml.dom import minidom

from core.version import VERSION
from tools.make_msix import build_manifest, msix_version
from ui import app as app_module


def test_manifest_is_valid_xml_with_four_part_version():
    ident = {"name": "A.B", "publisher": "CN=X", "publisher_display_name": '가 & "나"',
             "store_id": "9X"}
    xml = build_manifest(ident, VERSION)
    node = minidom.parseString(xml.encode("utf-8")).getElementsByTagName("Identity")[0]
    assert node.getAttribute("Version") == msix_version(VERSION) == VERSION + ".0"
    assert 'Executable="moon_pseudonym.exe"' in xml


def test_unwritable_program_folder_uses_appdata(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(app_module, "_writable", lambda folder: False)
    assert app_module.default_config_path() == os.path.join(str(tmp_path), "pii_masker", "config.json")


def test_writable_probe(tmp_path):
    assert app_module._writable(str(tmp_path))
    assert os.listdir(tmp_path) == []
    assert not app_module._writable(str(tmp_path / "없는 폴더"))
