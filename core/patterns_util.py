"""날짜·검증번호 계산."""
import datetime as dt
import re

_WEEKDAY = re.compile(r"\s*\([월화수목금토일]\)")
_DATE_FORMS = [
    re.compile(r"(\d{4}|\d{2})\s*[-./]\s*(\d{1,2})\s*[-./]\s*(\d{1,2})\s*\.?"),
    re.compile(r"(\d{4}|\d{2})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일"),
    re.compile(r"(\d{4})(\d{2})(\d{2})"),
    re.compile(r"(\d{2})(\d{2})(\d{2})"),
]


def full_year(text):
    year = int(text)
    if len(text) == 2:
        year += 2000 if year <= dt.date.today().year % 100 else 1900
    return year


def make_date(year, month, day):
    try:
        return dt.date(year, month, day)
    except ValueError:
        return None


def parse_date(text):
    """날짜 하나로만 이루어진 글자를 date 로. 해석할 수 없으면 None."""
    text = _WEEKDAY.sub("", (text or "").strip())
    for form in _DATE_FORMS:
        match = form.fullmatch(text)
        if match:
            y, m, d = match.groups()
            return make_date(full_year(y), int(m), int(d))
    return None


def plausible_birth(date, min_age=0):
    if date is None:
        return False
    today = dt.date.today()
    return date <= today and min_age <= today.year - date.year <= 120


def luhn_ok(text):
    digits = [int(c) for c in text if c.isdigit()]
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return bool(digits) and total % 10 == 0


def rrn_check_digit(digits):
    """주민등록번호 앞 12자리의 검증번호 (2020년 10월 이전 부여 방식)."""
    weights = (2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5)
    total = sum(int(d) * w for d, w in zip(digits[:12], weights))
    return (11 - total % 11) % 10


def rrn_birth(digits):
    """13자리 번호의 생년월일. 날짜나 성별 자리가 맞지 않으면 None."""
    if len(digits) != 13 or digits[6] not in "12345678":
        return None
    century = 1900 if digits[6] in "1256" else 2000
    date = make_date(century + int(digits[:2]), int(digits[2:4]), int(digits[4:6]))
    return date if plausible_birth(date) else None
