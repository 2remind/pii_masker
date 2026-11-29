import pytest

from core.model import Options
from core.normalize import normalize_label
from helpers import found, originals, text_doc


@pytest.mark.parametrize("raw,expected", [
    ("성   명 :", "성명"), ("성명(한글)*", "성명"), ("이름:", "이름"),
    ("E-mail", "email"), ("H.P", "hp"), ("생년·월일", "생년월일"),
])
def test_label_normalization(raw, expected):
    assert normalize_label(raw) == expected


@pytest.mark.parametrize("value", [
    "900101-1234567", "9001011234567", "900101 - 1234567", "050315-3234567",
    "900101-5234567",
])
def test_resident_numbers_are_found(value):
    assert originals(text_doc(f"번호 {value} 입니다"), "rrn") == [value]


@pytest.mark.parametrize("value", ["901301-1234567", "900101-9234567", "1900101-12345678"])
def test_invalid_resident_numbers_are_ignored(value):
    assert originals(text_doc(value), "rrn") == []


@pytest.mark.parametrize("value", [
    "010-1234-5678", "01012345678", "010 1234 5678", "+82 10-1234-5678",
    "043-290-1234", "02-123-4567", "070-1234-5678", "(043) 290-1234",
])
def test_phone_numbers_are_found(value):
    result = originals(text_doc(f"문의: {value}"), "phone")
    assert len(result) == 1 and result[0].endswith(value[-4:])


@pytest.mark.parametrize("value", ["2026-11-29", "999-1234-5678", "1234-5678"])
def test_non_phone_numbers_are_ignored(value):
    assert originals(text_doc(value), "phone") == []


def test_email_is_found_without_trailing_punctuation():
    doc = text_doc("메일은 hong.gd@school.go.kr. 입니다")
    assert originals(doc, "email") == ["hong.gd@school.go.kr"]


def test_card_number_requires_luhn():
    assert originals(text_doc("4111-1111-1111-1111"), "card") == ["4111-1111-1111-1111"]
    assert originals(text_doc("4111-1111-1111-1112"), "card") == []


def test_driver_license():
    assert originals(text_doc("면허 11-12-123456-12"), "license") == ["11-12-123456-12"]


def test_vehicle_and_ip_are_off_by_default():
    doc = text_doc("차량 12가3456, 123가4567 / 서버 192.168.0.10")
    assert not {t for t, _ in found(doc)} & {"vehicle", "ip"}
    options = Options()
    options.enabled |= {"vehicle", "ip"}
    assert originals(doc, "vehicle", options) == ["123가4567", "12가3456"]
    assert originals(doc, "ip", options) == ["192.168.0.10"]


def test_plain_date_is_not_birth_by_default():
    doc = text_doc("시행일: 2026. 11. 29.", "기간 1990-01-01부터")
    assert originals(doc, "birth") == []
    assert originals(doc, "birth", Options(level="aggressive"))


def test_passport_without_label_is_low_confidence():
    doc = text_doc("코드 M12345678")
    assert originals(doc, "passport") == []
    assert originals(doc, "passport", Options(level="aggressive")) == ["M12345678"]


@pytest.mark.parametrize("value", [
    "충청북도 청주시 상당구 상당로 82",
    "충청북도 청주시 서원구 사직동 123-4번지",
    "서울특별시 종로구 세종대로 209, 101동 1203호",
    "청주시 흥덕구 가로수로 1164번길 41-1",
])
def test_addresses_are_found(value):
    assert originals(text_doc(f"{value} 에 거주"), "address") == [value]


def test_address_detail_scope_keeps_region():
    options = Options(address_scope="detail")
    doc = text_doc("충청북도 청주시 상당구 상당로 82")
    assert originals(doc, "address", options) == ["상당로 82"]


def test_disabled_type_is_not_selected():
    options = Options()
    options.enabled.discard("rrn")
    assert originals(text_doc("900101-1234567"), "rrn", options) == []
