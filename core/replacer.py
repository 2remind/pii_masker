"""대체값 생성: 가리기 · 가명 · 부분 가리기. 한 작업 안에서는 같은 원문에 같은 가명."""
import datetime as dt
import random
import re

from core import data
from core.detectors.patterns import REGION_PREFIX
from core.model import METHODS
from core.normalize import compact
from core.patterns_util import (luhn_ok, make_date, parse_date, rrn_birth,
                                rrn_check_digit)

MASK = "■"
_LETTER = re.compile(r"[0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ一-鿿○*]")
_ROADS = ["가람로", "나래길", "다온로", "라온길", "마루로", "바람길", "새솔로", "아름길", "예솔로", "한빛길"]
_EN_FIRST = ["Alex", "Casey", "Jamie", "Morgan", "Robin", "Taylor", "Jordan", "Avery"]
_EN_LAST = ["Reed", "Brooks", "Hayes", "Parker", "Quinn", "Ellis", "Gray", "Lane"]


def _digits(text):
    return re.sub(r"\D", "", text)


def _fill(template, digits):
    """template 의 숫자 자리에 digits 를 차례로 넣습니다."""
    source = iter(digits)
    return "".join(next(source, c) if c.isdigit() else c for c in template)


def _mask_digits(text, keep):
    """keep(순번, 전체 숫자 수)이 거짓인 숫자를 * 로."""
    total, index, out = len(_digits(text)), 0, []
    for c in text:
        if c.isdigit():
            out.append(c if keep(index, total) else "*")
            index += 1
        else:
            out.append(c)
    return "".join(out)


class Replacer:
    def __init__(self, options, seed=None, real_names=()):
        self.options = options
        self.random = random.Random(seed) if seed is not None else random.SystemRandom()
        self.real_names = {compact(n) for n in real_names}
        self._cache = {}
        self._used_names = set()
        self._mapping = {}

    def add_real_names(self, names):
        self.real_names |= {compact(n) for n in names}

    # ───────────── 공통 ─────────────
    def replace(self, type_, original, method):
        if method == "partial":
            result = self._partial(type_, original)
        elif method == "pseudo":
            result = self._pseudo(type_, original) or self._mask(original)
        else:
            result = self._mask(original)
        return result

    def assign(self, detections, allowed=tuple(METHODS)):
        """각 탐지에 처리 방식과 대체값을 채웁니다."""
        for d in detections:
            method = self.options.method_for(d.type)
            if method not in allowed:
                method = "mask"
            d.method = method
            d.replacement = self.replace(d.type, d.original, method)
            self._mapping[(d.type, d.original, d.replacement)] = None

    def mapping(self):
        """작업 전체에서 쓴 (유형, 원문, 대체값). 형식에 따라 방식이 달라도 모두 남깁니다."""
        return list(self._mapping)

    def _mask(self, original):
        if self.options.mask_length == "fixed":
            return MASK * 3
        return _LETTER.sub(MASK, original)

    def _digit_string(self, length):
        return "".join(self.random.choice("0123456789") for _ in range(length))

    def _cached(self, key, make):
        if key not in self._cache:
            self._cache[key] = make()
        return self._cache[key]

    # ───────────── 부분 가리기 ─────────────
    def _partial(self, type_, text):
        if type_ == "name":
            if re.search(r"[가-힣]", text):
                positions = [i for i, c in enumerate(text) if not c.isspace()]
                hidden = positions[1:] if len(positions) <= 2 else positions[1:-1]
                return "".join("○" if i in set(hidden) else c for i, c in enumerate(text))
            return " ".join(w[0] + "○" * (len(w) - 1) for w in text.split())
        if type_ == "phone":
            groups = list(re.finditer(r"\d+", text))
            if len(groups) >= 3:
                first, last = groups[0].end(), groups[-1].start()
                return text[:first] + re.sub(r"\d", "*", text[first:last]) + text[last:]
            return _mask_digits(text, lambda i, n: i < 3 or i >= n - 4)
        if type_ == "birth":
            year = re.match(r"\D*(\d+)", text)
            length = len(year.group(1)) if year else 0
            length = {8: 4, 6: 2}.get(length, length)
            return _mask_digits(text, lambda i, n: i < length)
        if type_ == "rrn":
            return _mask_digits(text, lambda i, n: i < 6)
        if type_ == "email" and "@" in text:
            local, domain = text.split("@", 1)
            shown = 2 if len(local) > 2 else 1
            return local[:shown] + "*" * (len(local) - shown) + "@" + domain
        if type_ in ("account", "card"):
            return _mask_digits(text, lambda i, n: i >= n - 4)
        if type_ == "address":
            prefix = REGION_PREFIX.match(text).end()
            if prefix >= len(text):
                prefix = 0
            return text[:prefix] + _LETTER.sub("○", text[prefix:])
        keep = len(text) // 3
        return text[:keep] + _LETTER.sub("*", text[keep:])

    # ───────────── 가명 ─────────────
    def _pseudo(self, type_, text):
        maker = getattr(self, f"_pseudo_{type_}", None)
        return maker(text) if maker else None

    def _pseudo_name(self, text):
        if not re.search(r"[가-힣]", text):
            words = len(text.split())
            return self._cached(("name", text.lower()), lambda: " ".join(
                [self.random.choice(_EN_FIRST) for _ in range(words - 1)]
                + [self.random.choice(_EN_LAST)]))
        key = compact(text)
        if len(key) < 2:
            return None
        new = self._cached(("name", key), lambda: self._new_name(key))
        source = iter(new)
        return "".join(c if c.isspace() else next(source) for c in text)

    def _new_name(self, original):
        surnames = data.surnames()
        length = 2 if len(original) > 2 and original[:2] in surnames else 1
        pool = [s for s in surnames if len(s) == length]
        weights = [surnames[s] for s in pool]
        syllables = data.given_syllables()
        for _ in range(1000):
            surname = self.random.choices(pool, weights)[0]
            given = self.random.choice(syllables["first"])
            while len(given) < len(original) - length:
                given += self.random.choice(syllables["second"])
            name = surname + given[:len(original) - length]
            if name != original and name not in self.real_names and name not in self._used_names:
                self._used_names.add(name)
                return name
        return None

    def _date(self, date):
        def make():
            today = dt.date.today()
            while True:
                new = date + dt.timedelta(days=self.random.randint(-1825, 1825))
                if new != date and new <= today:
                    return new
        return self._cached(("date", date), make)

    def _pseudo_birth(self, text):
        date = parse_date(text)
        if date is None:
            return None
        new = self._date(date)
        groups = list(re.finditer(r"\d+", text))
        if len(groups) == 1:
            return _fill(text, new.strftime("%Y%m%d" if len(groups[0].group()) == 8 else "%y%m%d"))
        if len(groups) != 3:
            return None
        year, month, day = (g.group() for g in groups)
        padded = any(g.startswith("0") for g in (month, day)) or (
            len(month) == 2 and len(day) == 2 and ". " not in text and "년" not in text)
        values = [str(new.year)[-len(year):],
                  f"{new.month:02d}" if padded else str(new.month),
                  f"{new.day:02d}" if padded else str(new.day)]
        out, last = [], 0
        for group, value in zip(groups, values):
            out += [text[last:group.start()], value]
            last = group.end()
        weekday = "월화수목금토일"[new.weekday()]
        return re.sub(r"\([월화수목금토일]\)", f"({weekday})", "".join(out) + text[last:])

    def _pseudo_rrn(self, text):
        digits = _digits(text)
        birth = rrn_birth(digits)
        if birth is None:
            return None

        def make():
            new = self._date(birth)
            foreign = digits[6] in "5678"
            male = int(digits[6]) % 2
            base = (5 if foreign else 1) if new.year < 2000 else (7 if foreign else 3)
            head = new.strftime("%y%m%d") + str(base + (0 if male else 1)) + self._digit_string(5)
            valid = rrn_check_digit(head)
            banned = {valid, (valid + 2) % 10}
            return head + str(self.random.choice([d for d in range(10) if d not in banned]))

        return _fill(text, self._cached(("rrn", digits), make))

    def _pseudo_phone(self, text):
        digits = _digits(text)
        international = text.strip().startswith("+82")
        core = digits[2:] if international else digits
        had_zero = core.startswith("0")
        # 앞자리 0 이 빠진 번호(숫자 칸, +82 표기)는 0 을 붙여 판단한 뒤 다시 뺍니다.
        restore = not had_zero and (international or (len(core) >= 9 and core[0] in "1234567"))
        full = "0" + core if restore else core
        if not full.startswith("0"):
            new = self._cached(("phone", full), lambda: "0" + self._digit_string(len(full) - 1))
        else:
            if full.startswith("01"):
                area = "010"
            else:
                area = full[:2] if full.startswith("02") else full[:3]
            new = self._cached(("phone", full), lambda: area + "0" + self._digit_string(
                len(full) - len(area) - 1))
        if restore:
            new = new[1:]
        return _fill(text, (digits[:2] if international else "") + new)

    def _pseudo_email(self, text):
        def make():
            count = sum(1 for key in self._cache if key[0] == "email") + 1
            return f"user{count:02d}@example.com"
        return self._cached(("email", text.lower()), make)

    def _random_digits(self, type_, text, keep=0, accept=lambda d: True):
        digits = _digits(text)
        if not digits:
            return None

        def make():
            while True:
                new = digits[:keep] + self._digit_string(len(digits) - keep)
                if new != digits and accept(new):
                    return new

        return _fill(text, self._cached((type_, digits), make))

    def _pseudo_card(self, text):
        return self._random_digits("card", text, accept=lambda d: not luhn_ok(d))

    def _pseudo_account(self, text):
        return self._random_digits("account", text)

    def _pseudo_license(self, text):
        return self._random_digits("license", text, keep=2)

    def _pseudo_passport(self, text):
        return self._random_digits("passport", text)

    def _pseudo_vehicle(self, text):
        return self._random_digits("vehicle", text)

    def _pseudo_idnum(self, text):
        return self._random_digits("idnum", text)

    def _pseudo_quasi(self, text):
        return self._random_digits("quasi", text)

    def _pseudo_ip(self, text):
        def make():
            count = sum(1 for key in self._cache if key[0] == "ip")
            return f"192.0.2.{count % 254 + 1}"   # 문서 예시용으로 예약된 대역
        return self._cached(("ip", text), make)

    def _pseudo_address(self, text):
        def make():
            prefix = REGION_PREFIX.match(text).end()
            if prefix >= len(text):
                region = text.rstrip() + " "
            else:
                region = text[:prefix]
            if region.strip() and not self.options.keep_region:
                sido = data.regions()["sido"]
                region = self.random.choice([s for s in sido if s.endswith(("시", "도"))]) + " "
            road = self.random.choice([r for r in _ROADS if r not in text])
            new = f"{region}{road} {self.random.randint(1, 200)}"
            if re.search(r"\d+\s*호", text):
                new += f", {self.random.randint(101, 120)}동 {self.random.randint(1, 20)}0{self.random.randint(1, 4)}호"
            return new
        return self._cached(("address", compact(text)), make)
