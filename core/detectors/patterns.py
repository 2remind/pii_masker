"""1단계: 형식 탐지 (정규식 + 검증)."""
import re

from core import data
from core.model import HIGH, LOW, MEDIUM, Detection
from core.patterns_util import luhn_ok, parse_date, plausible_birth, rrn_birth


def _alternation(words):
    return "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))


_SIDO = _alternation(data.regions()["sido"])
_SIGUNGU = _alternation(data.regions()["sigungu"])
_PROVINCES = "서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주"

RRN = re.compile(r"(?<!\d)(\d{6})\s?[-–—]?\s?([1-8]\d{6})(?!\d)")
MOBILE = re.compile(
    r"(?<![\d-])(?:\+82[-.\s]?(?:\(0\)[-.\s]?)?0?1[016789]|\(?01[016789]\)?)"
    r"[-.\s]?\d{3,4}[-.\s]?\d{4}(?![\d-])")
LANDLINE = re.compile(
    r"(?<![\d-])(?:\+82[-.\s]?(?:\(0\)[-.\s]?)?(?:2|[3-6][1-5]|70)"
    r"|\(0(?:2|[3-6][1-5]|70)\)"
    r"|0(?:2|3[1-3]|4[1-4]|5[1-5]|6[1-4]|70|50\d?|80))"
    r"[-.\s)]\s?\d{3,4}[-.\s]\d{4}(?![\d-])")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")
CARD = re.compile(r"(?<![\d-])\d{4}([- ]?)\d{4}\1\d{4}\1\d{4}(?![\d-])")
LICENSE = re.compile(
    rf"(?<![\d-])(?:(?:1[1-9]|2[0-68])-|(?:{_PROVINCES})\s?)\d{{2}}-\d{{6}}-\d{{2}}(?![\d-])")
VEHICLE = re.compile(
    rf"(?<![\d가-힣A-Za-z])(?:(?:{_PROVINCES})\s?)?\d{{2,3}}\s?"
    r"[가나다라마거너더러머버서어저고노도로모보소오조구누두루무부수우주바사아자허하호배]\s?\d{4}(?!\d)")
_OCTET = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
IP = re.compile(rf"(?<![\d.])(?:{_OCTET}\.){{3}}{_OCTET}(?!\.?\d)")
PASSPORT = re.compile(
    r"(?<![A-Za-z0-9])(?:[MSRODG]\d{8}|[MSRODG]\d{3}[A-Z]\d{4}|[A-Z]{2}\d{7})(?![A-Za-z0-9])")
DATE = re.compile(
    r"(?<!\d)(?:(?:19|20)\d{2}\s*[-./]\s*\d{1,2}\s*[-./]\s*\d{1,2}(?:\.(?!\d))?"
    r"|(?:19|20)\d{2}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일)(?!\d)")

# ── 주소 ──
REGION = rf"(?:(?:{_SIDO})(?![가-힣])\s*)?(?:(?:{_SIGUNGU})\s*){{0,2}}"
REGION_PREFIX = re.compile(REGION)
REGION_ANY = re.compile(rf"(?<![가-힣])(?:(?:{_SIDO})(?![가-힣])|(?:{_SIGUNGU}))")
_EUPMYEON = r"(?:[가-힣]{1,5}[읍면]\s+)?"
_ROAD = (r"[가-힣A-Za-z0-9·.]{1,20}?(?:로|길)\s*(?:\d+(?:번)?(?:안)?길\s*)?"
         r"(?:지하\s*)?\d+(?:-\d+)?(?:번지)?")
_JIBUN = r"[가-힣0-9]{1,10}(?:동|리|가)\s*(?:산\s*)?\d+(?:-\d+)?(?:번지)?"
_DETAIL = (r"(?:\s*,?\s*(?:\([^()\n]{0,40}\)"
           r"|[가-힣A-Za-z0-9]{0,15}(?:아파트|빌라|맨션|타운|빌딩|오피스텔|연립|주택)"
           r"|[가-힣A-Za-z]{1,15}(?=\s*\d+동\s*\d+호)"
           r"|지하\s*\d+층|\d+(?:동|층|호)(?![가-힣])))*")
ADDRESS = re.compile(
    rf"(?<![가-힣A-Za-z0-9])(?P<region>{REGION}){_EUPMYEON}"
    rf"(?:(?P<road>{_ROAD})|(?P<jibun>{_JIBUN}))(?![\d]){_DETAIL}")


def _each(unit):
    text = unit.text
    for m in RRN.finditer(text):
        if rrn_birth(m.group(1) + m.group(2)):
            yield m.span(), "rrn", HIGH
    for pattern in (MOBILE, LANDLINE):
        for m in pattern.finditer(text):
            yield m.span(), "phone", HIGH
    for m in EMAIL.finditer(text):
        yield m.span(), "email", HIGH
    for m in CARD.finditer(text):
        if luhn_ok(m.group()):
            yield m.span(), "card", HIGH if m.group(1) else MEDIUM
    for m in LICENSE.finditer(text):
        yield m.span(), "license", HIGH
    for m in VEHICLE.finditer(text):
        yield m.span(), "vehicle", MEDIUM
    for m in IP.finditer(text):
        yield m.span(), "ip", HIGH
    for m in PASSPORT.finditer(text):
        yield m.span(), "passport", LOW
    for m in DATE.finditer(text):
        if plausible_birth(parse_date(m.group())):
            yield m.span(), "birth", LOW
    for m in ADDRESS.finditer(text):
        if not m.group("region"):
            confidence = LOW
        elif m.group("road"):
            confidence = HIGH
        else:
            confidence = MEDIUM
        yield (m.start(), m.start() + len(m.group().rstrip(" ,"))), "address", confidence


def detect_patterns(doc):
    return [Detection(unit.id, start, end, type_, confidence, "형식", unit.text[start:end])
            for unit in doc.units.values()
            for (start, end), type_, confidence in _each(unit)]
