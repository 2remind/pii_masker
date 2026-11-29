"""라벨 옆 값이 그 항목의 개인정보로 보이는지 검사 (오탐 방지)."""
import re

from core import data
from core.detectors import patterns as p
from core.model import HIGH, LOW, MEDIUM
from core.normalize import compact, normalize_label
from core.patterns_util import luhn_ok, parse_date, plausible_birth, rrn_birth

NAME = re.compile(
    r"\s*(?:[-•·○●▪]\s*)?"
    r"((?:[가-힣][ 　]){1,4}[가-힣](?![가-힣])"
    r"|[가-힣]{2,5}(?![가-힣A-Za-z0-9])"
    r"|[A-Z][a-z]+(?:[ -][A-Z][a-z]+){1,3}"
    r"|[A-Z]{2,}(?: [A-Z]{2,}){1,3})")
_JOSA = "은는이가을를의에도와과만로"
_NAME_SPLIT = re.compile(r"[,/、·ㆍ;\n]")
# 한글로 쓴 외국인 이름처럼 낱말이 여럿인 값 (칸 전체가 이름일 때만)
_WORDS = re.compile(r"\s*((?:[가-힣]{1,5} ){1,3}[가-힣]{1,5})\s*(?:\([^)]*\)\s*)?")
_ORG_ENDINGS = ("과", "실", "팀", "부", "청", "교", "원", "처", "소", "국", "회")
_BIRTH = re.compile(
    r"(?<!\d)(?:(?:\d{4}|\d{2})\s*[-./]\s*\d{1,2}\s*[-./]\s*\d{1,2}(?:\.(?!\d))?"
    r"|(?:\d{4}|\d{2})\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\d{8}|\d{6})(?!\d)")
_RRN = re.compile(r"(?<!\d)\d{6}\s?[-–—]?\s?(?:\d{7}|\d[*●]{6})(?![\d*])")
_PHONE = re.compile(r"(?<![\d])\+?\(?\d[\d\-.() ]{5,}\d(?!\d)")
_ACCOUNT = re.compile(r"(?<!\d)\d[\d\- ]{6,}\d(?!\d)")
_CARD = re.compile(r"(?<!\d)\d[\d\- *]{11,}\d(?!\d)")
_PASSPORT = re.compile(r"(?<![A-Za-z0-9])[A-Z]{1,2}\d{3}[A-Z0-9]\d{4}(?![A-Za-z0-9])"
                       r"|(?<![A-Za-z0-9])[A-Z]{2}\d{7}(?![A-Za-z0-9])")
_LICENSE = re.compile(r"(?:[가-힣]{2}\s?|\d{2}-)\d{2}-\d{6}-\d{2}(?!\d)")
_IDNUM = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9][A-Za-z0-9\-]{2,19}(?![A-Za-z0-9])")
_ADDRESS_HINT = re.compile(r"[가-힣0-9]+(?:로|길|동|리|읍|면)\s*(?:산\s*)?\d")
_QUASI = re.compile(
    r"\s*((?:만\s*)?\d{1,3}\s*(?:세|살|학년|반|번)?(?:\s*\d{1,2}\s*(?:반|번))*"
    r"|남|여|남성|여성|남자|여자|\d{1,2}-\d{1,2}(?:-\d{1,2})?)\s*")


def _digits(text):
    return sum(c.isdigit() for c in text)


def _is_rejected_word(word):
    return (word in data.stopwords() or word in data.titles()
            or normalize_label(word) in data.label_types()
            or normalize_label(word) in data.label_set("header_words"))


def _name_remainder_ok(rest):
    rest = rest.strip()
    if not rest or not ("가" <= rest[0] <= "힣"):
        return True
    word = re.match(r"[가-힣]+", rest).group()
    return any(word.startswith(title) for title in data.titles())


def is_plain_name(word):
    return (2 <= len(word) <= 4 and data.has_surname(word)
            and word not in data.common_words() and not _is_rejected_word(word))


def _word_names(part):
    """여러 낱말로 된 값. 반환: [(시작, 끝, 신뢰도)] 또는 해당 없으면 None."""
    match = _WORDS.fullmatch(part)
    if not match:
        return None
    words = match.group(1).split(" ")
    if max(map(len, words)) < 2:
        return None             # '홍 길 동'
    if all(len(w) == 3 and is_plain_name(w) for w in words):
        result, offset = [], match.start(1)     # '김가온 이도윤'
        for word in words:
            result.append((offset, offset + len(word), HIGH))
            offset += len(word) + 1
        return result
    if not 4 <= sum(map(len, words)) <= 12:
        return None
    for word in words:
        if (word in data.common_words() or _is_rejected_word(word)
                or (len(word) >= 3 and word.endswith(_ORG_ENDINGS))):
            return None
    return [(match.start(1), match.end(1), MEDIUM)]


def _names(segment, mode):
    weak = mode.startswith("weak")
    soft = mode.endswith("soft")
    position = 0
    for part in _NAME_SPLIT.split(segment):
        offset, position = position, position + len(part) + 1
        if not weak and not soft:
            several = _word_names(part)
            if several:
                for start, end, confidence in several:
                    yield offset + start, offset + end, confidence
                continue
        match = NAME.match(part)
        if not match:
            continue
        value = match.group(1)
        word = compact(value)
        korean = "가" <= word[0] <= "힣"
        if korean:
            if _is_rejected_word(word):
                continue
            if not soft and " " not in value and not _name_remainder_ok(part[match.end():]):
                continue
            surname = data.has_surname(word)
            common = word in data.common_words()
            if soft:
                # '명단은', '서명이' 처럼 일반 단어에 조사가 붙은 말은 이름이 아닙니다.
                stem = word[:-1] if word[-1] in _JOSA else ""
                if not surname or common or stem in data.common_words() \
                        or stem in data.stopwords():
                    continue
                if weak and len(word) != 3:
                    continue
                confidence = MEDIUM if len(word) == 3 else LOW
            elif surname and not common and len(word) <= 4:
                confidence = HIGH
            elif weak:
                continue
            else:
                confidence = MEDIUM
        elif weak:
            continue
        else:
            confidence = LOW if soft else MEDIUM
        yield offset + match.start(1), offset + match.end(1), confidence
        if soft:
            break


def _search(pattern, segment, accept):
    for match in pattern.finditer(segment):
        confidence = accept(match.group())
        if confidence:
            yield match.start(), match.end(), confidence


def _birth(value):
    return HIGH if plausible_birth(parse_date(value)) else None


def _address(segment):
    start = len(segment) - len(segment.lstrip())
    value = segment.strip().rstrip(" ,.")
    if not value or compact(value) in data.stopwords():
        return
    region = p.REGION_ANY.search(value)
    if region or _ADDRESS_HINT.search(value):
        yield start, start + len(value), HIGH if region else MEDIUM


def _quasi(segment):
    match = _QUASI.fullmatch(segment)
    if match:
        yield match.start(1), match.end(1), HIGH


_FINDERS = {
    "birth": lambda s: _search(_BIRTH, s, _birth),
    "rrn": lambda s: _search(
        _RRN, s, lambda v: HIGH if rrn_birth(re.sub(r"\D", "", v)) else MEDIUM),
    "phone": lambda s: _search(
        _PHONE, s, lambda v: HIGH if 7 <= _digits(v) <= 12 and not parse_date(v) else None),
    "email": lambda s: _search(p.EMAIL, s, lambda v: HIGH),
    "address": _address,
    "account": lambda s: _search(
        _ACCOUNT, s, lambda v: HIGH if 8 <= _digits(v) <= 16 else None),
    "card": lambda s: _search(
        _CARD, s,
        lambda v: (HIGH if luhn_ok(v) else MEDIUM) if 12 <= _digits(v) <= 16 else None),
    "passport": lambda s: _search(_PASSPORT, s, lambda v: HIGH),
    "license": lambda s: _search(_LICENSE, s, lambda v: HIGH),
    "vehicle": lambda s: _search(p.VEHICLE, s, lambda v: HIGH),
    "idnum": lambda s: _search(_IDNUM, s, lambda v: HIGH if _digits(v) >= 3 else None),
    "ip": lambda s: _search(p.IP, s, lambda v: HIGH),
    "quasi": _quasi,
}


def find_values(type_, segment, mode="cell"):
    """segment 안에서 type_ 값으로 보이는 (시작, 끝, 신뢰도) 목록.
    mode: cell(표의 칸) / inline(라벨: 값) / soft(쌍점 없이 띄어 쓴 값)
    weak(직위·역할 항목명의 값) / weak_soft"""
    if type_ == "name":
        return list(_names(segment, mode))
    return list(_FINDERS[type_](segment))
