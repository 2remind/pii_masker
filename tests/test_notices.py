"""라이선스와 오픈소스 고지."""
from core.version import SOURCE_URL, VERSION, resource_path
from tools.make_notices import PACKAGES


def text(name):
    with open(resource_path(name), encoding="utf-8") as stream:
        return stream.read()


def test_notices_name_every_package():
    notices = text("THIRD_PARTY_NOTICES.txt").lower().replace("_", "-")
    for name in PACKAGES + ["MuPDF", "libxml2", "libxslt", "Tcl/Tk", "tkdnd", "Expat",
                            "libmpdec", "OpenSSL", "Leptonica", "SIL OPEN FONT LICENSE",
                            "GNU LESSER GENERAL PUBLIC LICENSE"]:
        assert name.lower().replace("_", "-") in notices, name


def test_license_is_agpl():
    assert text("LICENSE").lstrip().startswith("GNU AFFERO GENERAL PUBLIC LICENSE")


def test_info_window_shows_version_source_and_license():
    from ui.dialogs import InfoWindow

    for part in (VERSION, SOURCE_URL, "AGPL-3.0", "Copyright (C)"):
        assert part in InfoWindow.ABOUT
