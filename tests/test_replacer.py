import datetime as dt
import re

import pytest

from core.model import Detection, Options
from core.patterns_util import luhn_ok, parse_date, rrn_check_digit
from core.replacer import Replacer


def rep(type_, original, method, **options):
    replacer = Replacer(Options(**options), seed=1)
    return replacer.replace(type_, original, method)


@pytest.mark.parametrize("type_,original,expected", [
    ("name", "홍길동", "■■■"),
    ("phone", "010-1234-5678", "■■■-■■■■-■■■■"),
    ("birth", "1990-01-01", "■■■■-■■-■■"),
])
def test_mask_keeps_length_and_separators(type_, original, expected):
    assert rep(type_, original, "mask") == expected


def test_mask_fixed_length():
    assert rep("address", "충청북도 청주시 상당로 82", "mask", mask_length="fixed") == "■■■"


@pytest.mark.parametrize("type_,original,expected", [
    ("name", "홍길동", "홍○동"),
    ("name", "탁현", "탁○"),
    ("phone", "010-1234-5678", "010-****-5678"),
    ("birth", "1990-01-01", "1990-**-**"),
    ("rrn", "900101-1234567", "900101-*******"),
    ("email", "honggd@school.kr", "ho****@school.kr"),
    ("account", "301-0123-4567-81", "***-****-**67-81"),
    ("address", "충청북도 청주시 상당로 82", "충청북도 청주시 ○○○ ○○"),
])
def test_partial(type_, original, expected):
    assert rep(type_, original, "partial") == expected


def test_pseudo_name_keeps_length_and_is_consistent():
    replacer = Replacer(Options(), seed=1, real_names={"홍길동"})
    first = replacer.replace("name", "홍길동", "pseudo")
    assert len(first) == 3 and first != "홍길동"
    assert replacer.replace("name", "홍길동", "pseudo") == first
    spaced = replacer.replace("name", "홍 길 동", "pseudo")
    assert spaced.replace(" ", "") == first and len(spaced) == 5
    assert len(replacer.replace("name", "탁현", "pseudo")) == 2


def test_pseudo_birth_keeps_format_and_age_range():
    replacer = Replacer(Options(), seed=2)
    value = replacer.replace("birth", "1990.01.01", "pseudo")
    assert re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", value) and value != "1990.01.01"
    assert 1985 <= int(value[:4]) <= 1995
    loose = replacer.replace("birth", "1990. 1. 1.", "pseudo")
    assert re.fullmatch(r"\d{4}\. \d{1,2}\. \d{1,2}\.", loose)
    assert parse_date(loose) == parse_date(value)


def test_pseudo_resident_number_matches_birth_and_fails_checksum():
    replacer = Replacer(Options(), seed=3)
    for index in range(30):
        original = f"900{index % 9 + 1}01-1234567"
        birth = parse_date(f"19{original[:2]}-{original[2:4]}-{original[4:6]}")
        value = replacer.replace("rrn", original, "pseudo")
        pseudo_birth = parse_date(replacer.replace("birth", birth.isoformat(), "pseudo"))
        assert value[:6] == pseudo_birth.strftime("%y%m%d")
        digits = value.replace("-", "")
        assert int(digits[12]) != rrn_check_digit(digits)


def test_pseudo_phone_uses_unassigned_band():
    value = rep("phone", "010-1234-5678", "pseudo")
    assert re.fullmatch(r"010-0\d{3}-\d{4}", value)
    assert re.fullmatch(r"043-0\d{2}-\d{4}", rep("phone", "043-290-1234", "pseudo"))
    assert re.fullmatch(r"0100\d{7}", rep("phone", "01012345678", "pseudo"))


def test_pseudo_email_card_address():
    assert rep("email", "a@b.kr", "pseudo") == "user01@example.com"
    card = rep("card", "4111-1111-1111-1111", "pseudo")
    assert re.fullmatch(r"\d{4}(-\d{4}){3}", card) and not luhn_ok(card)
    address = rep("address", "충청북도 청주시 상당로 82", "pseudo")
    assert address.startswith("충청북도 청주시 ") and address != "충청북도 청주시 상당로 82"
    assert "상당로" not in address


def test_assign_fills_detections_and_mapping():
    detections = [Detection("a", 0, 3, "name", 3, "라벨", "홍길동")]
    replacer = Replacer(Options(methods={"name": "partial"}), seed=1)
    replacer.assign(detections, allowed=("mask", "pseudo", "partial"))
    assert detections[0].replacement == "홍○동"
    replacer.assign(detections, allowed=("mask",))
    assert detections[0].replacement == "■■■" and detections[0].method == "mask"
    assert ("name", "홍길동", "홍○동") in replacer.mapping()


def test_parse_date_formats():
    expected = dt.date(1990, 1, 5)
    for text in ["1990-01-05", "1990.01.05.", "1990. 1. 5.", "1990년 1월 5일", "900105",
                 "90.01.05", "19900105", "1990/1/5"]:
        assert parse_date(text) == expected, text
    assert parse_date("1990-02-30") is None
