"""가상 개인정보 생성. 성명·번호는 프로그램의 가명 생성기를 쓰고,
생성기가 만들지 않는 어려운 표기(외자·복성·희귀 성·외국인 이름)를 일정 비율로 섞습니다."""
import datetime as dt
import random

from core import data
from core.model import Options
from core.replacer import Replacer

_VARIANTS = (("common", 84), ("single", 4), ("compound", 4), ("rare", 5), ("foreign", 3))
_RARE = "해초상시대후궁묵돈증근운난뇌란"
_FOREIGN = ["응우옌 티 흐엉", "왕웨이", "Michael Brown", "Sarah Johnson", "사토 유키",
            "쩐 반 남", "NGUYEN VAN AN", "아리프 라흐만", "Emily Carter", "알탄 체첵"]
REGIONS = ["충청북도 청주시 상당구", "충청북도 청주시 서원구", "충청북도 청주시 흥덕구",
           "충청북도 청주시 청원구", "충청북도 충주시", "충청북도 제천시", "충청북도 음성군",
           "충청북도 진천군", "충북 청주시 서원구", "충북 옥천군", "청주시 흥덕구", "세종특별자치시",
           "대전광역시 유성구", "경기도 수원시 영통구"]
_ROADS = ["가람로", "나래길", "다온로", "새솔로", "한빛길", "예솔로", "푸른로", "햇살길", "솔밭로"]
_VILLAGES = ["괴산읍 서부리", "사직동", "복대동", "금천동", "오송읍 연제리", "용암동"]
_APARTMENTS = ["한빛아파트", "푸른마을아파트", "새솔빌라", "가람타운"]
_DOMAINS = ["school.example.kr", "example.com", "korea.example.kr", "edu.example.net"]


class People:
    def __init__(self, seed=2026):
        self.random = random.Random(seed)
        self.generator = Replacer(Options(), seed=seed)
        self.used = []
        self.serial = 0
        self.foreign = list(_FOREIGN)

    def _next(self):
        self.serial += 1
        return self.serial

    def _unique(self, make):
        """이미 만든 값과 같거나 서로 포함하지 않는 값."""
        for _ in range(500):
            value = make()
            key = value.replace(" ", "")
            if not any(key in other or other in key for other in self.used):
                self.used.append(key)
                return value
        raise RuntimeError("겹치지 않는 값을 만들지 못했습니다.")

    def name(self, variant=None):
        """(성명, 변형)."""
        if variant is None:
            names, weights = zip(*_VARIANTS)
            variant = self.random.choices(names, weights)[0]
        if variant == "foreign":
            if not self.foreign:
                variant = "common"
            else:
                value = self.foreign.pop(self.random.randrange(len(self.foreign)))
                self.used.append(value.replace(" ", ""))
                return value, variant

        def make():
            base = self.generator._new_name("가나다")
            if variant == "single":
                return base[:2]
            if variant == "compound":
                return self.random.choice(["남궁", "황보", "제갈", "선우"]) + base[1:]
            if variant == "rare":
                rare = [c for c in _RARE if c not in data.surnames()]
                return self.random.choice(rare) + base[1:]
            return base

        return self._unique(make), variant

    def birth(self, young=False):
        low, high = (2008, 2018) if young else (1962, 2001)

        def make():
            start = dt.date(low, 1, 1)
            days = (dt.date(high, 12, 31) - start).days
            return (start + dt.timedelta(days=self.random.randrange(days))).isoformat()

        return dt.date.fromisoformat(self._unique(make))

    def rrn(self):
        def make():
            n = self._next()
            birth = self.birth()
            first = (1 if birth.year < 2000 else 3) + n % 2     # 세기에 맞는 성별 자리
            value = self.generator.replace("rrn", f"{birth:%y%m%d}-{first}{n:06d}", "pseudo")
            assert any(c.isdigit() for c in value), "주민등록번호를 만들지 못했습니다."
            return value

        return self._unique(make)

    def phone(self, mobile=True):
        def make():
            n = self._next()
            dummy = (f"010-{n:04d}-{n:04d}" if mobile else f"043-{200 + n % 700}-{n:04d}")
            return self.generator.replace("phone", dummy, "pseudo")

        return self._unique(make)

    def email(self):
        def make():
            letters = "".join(self.random.choice("abcdefghjkmnprstuwy") for _ in range(
                self.random.randint(3, 6)))
            return (f"{letters}{self.random.choice(['', '.', '_'])}"
                    f"{self.random.randint(10, 9999)}@{self.random.choice(_DOMAINS)}")

        return self._unique(make)

    def account(self):
        shapes = ["301-####-####-##", "110-###-######", "1002-###-######",
                  "######-##-######", "###-##-#######", "##############"]

        def make():
            shape = self.random.choice(shapes)
            return "".join(str(self.random.randrange(10)) if c == "#" else c for c in shape)

        return self._unique(make)

    def address(self):
        """(주소, 상세 부분 목록)."""
        r = self.random
        region = r.choice(REGIONS)
        kind = r.choices(["road", "apartment", "number", "jibun"], [5, 3, 1, 1])[0]

        def make():
            if kind == "jibun":
                return f"{r.choice(_VILLAGES)} {r.randint(100, 999)}-{r.randint(1, 99)}"
            road = r.choice(_ROADS)
            if kind == "number":
                return f"{road} {r.randint(2, 99)}번길 {r.randint(100, 999)}"
            return f"{road} {r.randint(100, 999)}"

        main = self._unique(make)
        detail = [main]
        value = f"{region} {main}"
        if kind == "apartment":
            unit = f"{r.randint(101, 129)}동 {r.randint(1, 25)}0{r.randint(1, 8)}호"
            value += f", {r.choice(_APARTMENTS)} {unit}"
            detail.append(unit)
        return value, tuple(detail)
