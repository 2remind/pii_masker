"""대체값 생성: 가리기 · 가명 · 부분 가리기. 한 작업 안에서는 같은 원문에 같은 가명."""
import datetime as dt
import random
import re
from functools import lru_cache
from itertools import count

from core import data
from core.detectors.patterns import REGION_PREFIX
from core.model import METHODS, TYPES
from core.normalize import compact
from core.patterns_util import (luhn_ok, parse_date, rrn_birth,
                                rrn_check_digit)

MASK = "■"
_LETTER = re.compile(r"[0-9A-Za-z가-힣ㄱ-ㅎㅏ-ㅣ一-鿿○*]")
_ROADS = [stem + end for stem in "가람 나래 다온 라온 마루 바람 새솔 아름 예솔 한빛".split() for end in "로길"]
_EN_FIRST = ("Alex Casey Jamie Morgan Robin Taylor Jordan Avery Blake Cameron Dana Drew Emery Finley Harper "
             "Hayden Jessie Kendall Logan Marley Parker Quinn Reese Riley Rowan Sage Skyler Sydney").split()
_EN_LAST = ("Reed Brooks Hayes Porter Quincy Ellis Gray Lane Abbott Barker Carver Dalton Fisher Garner Holland "
            "Keller Lawson Mercer Norton Osborne Palmer Ramsey Sawyer Thornton Underwood Vaughn Walton York").split()
_COMMON_SURNAMES = 30       # 이 안의 성으로 시작하는 두 글자는 '성을 뺀 이름'으로 보지 않습니다.
_TRIES = 1000
_KOREAN = re.compile(r"[가-힣]")


@lru_cache(maxsize=None)
def _common_surnames():
    surnames = data.surnames()
    return frozenset(sorted(surnames, key=surnames.get, reverse=True)[:_COMMON_SURNAMES])


def _spaced(text, new):
    """'홍 길 동' 처럼 띄어 쓴 이름에는 가명도 같은 자리에서 띄웁니다."""
    if not _KOREAN.search(text) or len(compact(text)) != len(compact(new)):
        return new
    source = iter(compact(new))
    return "".join(c if c.isspace() else next(source) for c in text)


def is_masked(new):
    return any(c in new for c in MASK + "○*")


def value_id(type_, original):
    return type_, compact(original) if type_ == "name" else original


def _batchim(char):
    return "가" <= char <= "힣" and (ord(char) - 0xAC00) % 28 > 0


def split_word(entry):
    """사용자 사전의 한 줄 '원문=바꿀 말' -> (원문, 바꿀 말). '=' 가 없으면 바꿀 말은 빈 글자."""
    word, _, new = entry.partition("=")
    return word.strip(), new.strip()


def _phone_parts(text):
    """(판단에 쓰는 번호, 숫자만, +82 표기, 앞자리 0 을 붙였는지)"""
    digits = _digits(text)
    international = text.strip().startswith("+82")
    core = digits[2:] if international else digits
    # 앞자리 0 이 빠진 번호(숫자 칸, +82 표기)는 0 을 붙여 판단한 뒤 다시 뺍니다.
    restore = not core.startswith("0") and (
        international or (len(core) >= 9 and core[0] in "1234567"))
    return "0" + core if restore else core, digits, international, restore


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
        self._used = set()          # (유형, 이미 쓴 가명)
        self._fulls = {}            # 성을 뺀 이름 -> 전체 이름
        self._mapping = {}
        self.overrides = {}         # value_id -> 검토 창에서 직접 적은 값
        self._loaded = {}           # value_id -> 이전 대응표의 가명
        self._loaded_entries = []
        self.dropped = False        # 정한 가명이 실제 이름과 겹쳐 버렸는지
        words = dict(map(split_word, options.add_words))
        self.words = {compact(w): new for w, new in words.items()
                      if new and not any(compact(o) in compact(new) for o in words if compact(o))}
        # 가명에 들어가면 안 되는 글자: 실제 이름, 사용자 사전의 단어
        self._blocked = self.real_names | {compact(w) for w in words}
        self._real = set()          # 그 밖의 실제 값

    def add_real_names(self, names):
        names = {compact(n) for n in names}
        self.real_names |= names
        self._blocked |= {n for n in names if len(n) > 1}
        # 앞서 정한 가명에 뒤에 나온 실제 이름이 들어 있으면 새로 만듭니다.
        for key in [k for k, v in self._cache.items() if k[0] == "name" and v and self._clashes(v)]:
            del self._cache[key]
        for chosen in (self._loaded, self.overrides):
            for key in [k for k, v in chosen.items() if k[0] == "name" and self._clashes(v)]:
                del chosen[key]
                self.dropped = True

    def _clashes(self, new):
        new = compact(new)
        return any(new[a:b] in self._blocked for a in range(len(new))
                   for b in range(a + 1, len(new) + 1))

    def prepare(self, detections, extra_names=()):
        """검토 전에 문서의 실제 값을 알리고, 전체 이름을 먼저 기억해 성을 뺀 이름이 따르게 합니다."""
        names = {d.original for d in detections if d.type == "name"}
        self.add_real_names(names | set(extra_names))
        for d in detections:
            if d.type != "name":
                self._real |= {d.original, _digits(d.original)}
        self._real.discard("")
        for key in [k for k, v in self._cache.items() if isinstance(v, str) and k[0] != "name"
                    and v in self._real and v != k[1]]:
            del self._cache[key]
        for name in {d.original for d in detections if d.type == "name" and d.selected}:
            self._remember_full(compact(name))

    def _remember_full(self, key):
        if len(key) == 3 and _KOREAN.match(key):
            self._fulls.setdefault(key[1:], key)

    # ───────────── 공통 ─────────────
    def resolve(self, type_, original, allowed=tuple(METHODS), method=None):
        """(처리 방식, 대체값, 가명을 만들지 못해 가렸는지)"""
        method = method or self.options.method_for(type_)
        if method not in allowed:
            method = "mask"
        if "pseudo" in allowed:
            key = value_id(type_, original)
            if key in self.overrides:
                return "pseudo", self._fit(type_, original, self.overrides[key]), False
            if method == "pseudo" and key in self._loaded:
                return method, self._fit(type_, original, self._loaded[key]), False
        if method == "partial":
            return method, self._partial(type_, original), False
        if method == "pseudo":
            result = self._pseudo(type_, original)
            if result is not None:
                return method, result, False
            return "mask", self._mask(original), type_ in TYPES
        return method, self._mask(original), False

    @staticmethod
    def _fit(type_, original, new):
        return _spaced(original, new) if type_ == "name" else new

    def replace(self, type_, original, method):
        return self.resolve(type_, original, method=method)[1]

    def record(self, type_, original, new):
        self._mapping[(type_, original, new)] = None

    def assign(self, detections, allowed=tuple(METHODS)):
        """각 탐지에 처리 방식과 대체값을 채웁니다. 반환: 가명을 만들지 못해 가린 건수."""
        fallbacks = 0
        for d in sorted(detections, key=lambda d: -len(d.original)):
            d.method, d.replacement, fallback = self.resolve(d.type, d.original, allowed)
            fallbacks += fallback
        for d in detections:
            self.record(d.type, d.original, d.replacement)
        return fallbacks

    def mapping(self):
        """작업 전체에서 쓴 (유형, 원문, 대체값)과 불러온 대응표. 다시 불러올 수 있게 모두 남깁니다."""
        return list({**dict.fromkeys(self._loaded_entries), **self._mapping})

    def load(self, entries):
        """이전 대응표. 같은 원문에는 같은 가명을 씁니다. 가린 값은 읽지 않습니다."""
        count = 0
        for type_, original, new in entries:
            if not new or is_masked(new):
                continue
            self._loaded[value_id(type_, original)] = new
            self._loaded_entries.append((type_, original, new))
            self._seed(type_, original, new)
            count += 1
        return count

    def _seed(self, type_, original, new):
        """표기가 달라도 같은 값이면 같은 가명이 나오게 생성기의 기억을 채웁니다."""
        self._used |= {(type_, new), (type_, compact(new)), (type_, _digits(new))}
        before, after = _digits(original), _digits(new)
        if type_ == "name":
            if _KOREAN.search(original):
                self._cache["name", compact(original)] = compact(new)
                self._remember_full(compact(original))
        elif type_ == "birth":
            old_date, new_date = parse_date(original), parse_date(new)
            if old_date and new_date:
                self._cache["date", old_date] = new_date
                self._used.add(("date", new_date))
        elif type_ == "email":
            self._cache["email", original.lower()] = new
        elif type_ == "address":
            self._cache["address", compact(original)] = new
        elif type_ == "phone":
            before, after = _phone_parts(original)[0], _phone_parts(new)[0]
            if before and len(before) == len(after):
                self._cache["phone", before] = after
        elif type_ in ("rrn", "card", "account", "license", "passport", "vehicle", "idnum"):
            if before and len(before) == len(after):
                self._cache[type_, before] = after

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

    def _fresh(self, type_, make):
        """쓰지 않았고 문서의 실제 값도 아닌 가명. 못 만들면 None(가림)."""
        for _ in range(_TRIES):
            new = make()
            if (type_, new) not in self._used and new not in self._real:
                self._used.add((type_, new))
                return new
        return None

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
        if not _KOREAN.search(text):
            words = len(text.split())

            def make():
                new = " ".join([self.random.choice(_EN_FIRST) for _ in range(words - 1)]
                               + [self.random.choice(_EN_LAST)])
                return None if new.lower() == text.lower() else new
            return self._cached(("name", text.lower()), lambda: self._fresh("name", make))
        key = compact(text)
        self._remember_full(key)
        new = self._given_of_full(key) or self._cached(("name", key), lambda: self._new_name(key))
        return new and _spaced(text, new)

    def _given_of_full(self, key):
        """'길동'은 이번 작업의 '홍길동'에게 준 가명에서 성을 뺀 것."""
        full = self._fulls.get(key)
        if full is None or key[0] in _common_surnames():
            return None
        new = self.overrides.get(("name", full)) or self._pseudo_name(full)
        return compact(new)[1:] if new and len(compact(new)) == len(full) else None

    def _new_name(self, original):
        """글자 수와 끝 글자의 받침 유무(은/는, 이/가)를 지킨 새 이름."""
        surnames = data.surnames()
        if len(original) == 1:
            return self.random.choice([s for s in surnames if len(s) == 1 and s != original])
        length = 2 if len(original) > 2 and original[:2] in surnames else 1
        pool = [s for s in surnames if len(s) == length]
        weights = [surnames[s] for s in pool]
        syllables = data.given_syllables()
        wanted, size = _batchim(original[-1]), len(original) - length
        banned = data.common_words() | data.stopwords()

        def make():
            surname = self.random.choices(pool, weights)[0]
            given = [self.random.choice(syllables["first" if i == 0 else "second"])
                     for i in range(size)]
            last = syllables["first" if size == 1 else "second"]
            given[-1] = self.random.choice([s for s in last if _batchim(s) == wanted])
            return surname + "".join(given)

        for _ in range(_TRIES):
            name = make()
            # 일반 단어와 같으면 되돌릴 때 엉뚱한 글자가 바뀝니다.
            if name != original and ("name", name) not in self._used \
                    and name not in banned and name[1:] not in banned and not self._clashes(name):
                self._used.add(("name", name))
                return name
        return None

    def _date(self, date):
        def make():
            today = dt.date.today()
            for _ in range(_TRIES):
                new = date + dt.timedelta(days=self.random.randint(-1825, 1825))
                if new != date and new <= today and ("date", new) not in self._used:
                    self._used.add(("date", new))
                    break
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

        new = self._cached(("rrn", digits), lambda: self._fresh("rrn", make))
        return new and _fill(text, new)

    def _pseudo_phone(self, text):
        full, digits, international, restore = _phone_parts(text)

        def make():
            if not full.startswith("0"):
                return "0" + self._digit_string(len(full) - 1)
            if full.startswith("01"):
                area = "010"
            else:
                area = full[:2] if full.startswith("02") else full[:3]
            return area + "0" + self._digit_string(len(full) - len(area) - 1)

        new = self._cached(("phone", full), lambda: self._fresh("phone", make))
        if new is None:
            return None
        if restore:
            new = new[1:]
        return _fill(text, (digits[:2] if international else "") + new)

    def _numbered(self, type_, values):
        """차례로 만든 값 가운데 아직 쓰지 않은 첫 값."""
        new = next((v for v in values if (type_, v) not in self._used and v not in self._real), None)
        self._used.add((type_, new))
        return new

    def _pseudo_email(self, text):
        return self._cached(("email", text.lower()), lambda: self._numbered(
            "email", (f"user{n:02d}@example.com" for n in count(1))))

    def _random_digits(self, type_, text, keep=0, accept=lambda d: True):
        digits = _digits(text)
        if not digits:
            return None

        def make():
            while True:
                new = digits[:keep] + self._digit_string(len(digits) - keep)
                if new != digits and accept(new):
                    return new

        new = self._cached((type_, digits), lambda: self._fresh(type_, make))
        return new and _fill(text, new)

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
        """나이는 1~3살, 학년·반은 가까운 다른 값. 성별처럼 숫자가 없으면 가립니다."""
        if not _digits(text):
            return None

        def other(match):
            value = int(match.group())
            after = match.string[match.end():].lstrip()
            if after.startswith("반"):
                pool = range(1, 11)
            elif value <= 6 and not after.startswith(("세", "살")):     # 학년
                pool = range(1, 4) if value <= 3 else range(4, 7)
            else:
                pool = range(max(value - 3, 1), value + 4)
            return str(self.random.choice([n for n in pool if n != value]))

        return self._cached(("quasi", text), lambda: re.sub(r"\d+", other, text))

    def _pseudo_custom(self, text):
        return self.words.get(compact(text))

    def _pseudo_ip(self, text):
        # 문서 예시용으로 예약된 대역
        return self._cached(("ip", text), lambda: self._numbered(
            "ip", (f"{net}.{n}" for net in ("192.0.2", "198.51.100", "203.0.113") for n in range(1, 255))))

    def keeps_region(self, text):
        """시·군·구만 적힌 주소를 그대로 두는지. 옵션 '가명 주소에서 시·군·구 유지'."""
        return (self.options.keep_region and self.options.method_for("address") == "pseudo"
                and value_id("address", text) not in self.overrides
                and REGION_PREFIX.match(text).end() >= len(text.rstrip()))

    def _pseudo_address(self, text):
        if self.keeps_region(text):
            return text
        size = REGION_PREFIX.match(text).end()
        regions = [s for s in data.regions()["sido"] if s.endswith(("시", "도")) and s not in text]

        def make():
            region = text[:size]
            if region.strip() and not self.options.keep_region:
                region = self.random.choice(regions) + " "
            new = f"{region}{self.random.choice(_ROADS)} {self.random.randint(1, 999)}"
            if re.search(r"\d+\s*호", text):
                new += f", {self.random.randint(101, 120)}동 {self.random.randint(1, 20)}0{self.random.randint(1, 4)}호"
            return new
        return self._cached(("address", compact(text)), lambda: self._fresh("address", make))
