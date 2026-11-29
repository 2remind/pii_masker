"""정답 표와 결과 글자를 비교합니다. 탐지 엔진의 코드는 쓰지 않습니다."""
import re
from collections import Counter
from dataclasses import dataclass

# 남은 횟수를 어느 항목의 실패로 볼지 정하는 순서 (찾기 어려운 쪽부터)
HARDEST_FIRST = ("body_bare", "body_title", "unlabeled", "repeat", "labeled", "format")


@dataclass(frozen=True)
class Item:
    """문서에 심은 개인정보 한 건."""
    value: str
    type: str
    group: str          # format · labeled · repeat · body_title · body_bare · unlabeled
    probes: tuple       # 이 글자 중 하나라도 결과에 남으면 놓친 것
    variant: str = ""
    note: str = ""      # 서식에서의 위치 설명


@dataclass
class Result:
    item: Item
    removed: bool


def normalize(text):
    return re.sub(r"\s+", "", str(text))


def probes_for(type_, value, detail=()):
    """부분만 가려도 알아볼 수 있는 핵심 부분."""
    text = normalize(value)
    if type_ == "rrn":
        return (re.sub(r"\D", "", text)[-7:],)
    if type_ == "phone":
        groups = re.findall(r"\d+", text)
        if len(groups) >= 3:
            return (text[text.rfind(groups[-2]):],)
        return (text[-8:],)
    if type_ == "email":
        return (text.split("@")[0] + "@",)
    if type_ == "account":
        return (text[-8:],)
    if type_ == "address":
        return tuple(normalize(d) for d in detail) or (text,)
    return (text.lstrip("'’"),)


def _count(probe, units):
    return sum(unit.count(probe) for unit in units)


def _expected(items):
    expected = Counter()
    for item in items:
        expected.update(item.probes)
    return expected


def validate(items, source_units):
    """정답 표가 원본과 맞는지 검사합니다. 문제 설명 목록을 돌려줍니다."""
    units = [normalize(u) for u in source_units]
    problems = []
    for probe, expected in _expected(items).items():
        found = _count(probe, units)
        if found != expected:
            problems.append(f"'{probe}': 정답 표 {expected}번, 원본 {found}번")
    return problems


def score(items, output_units):
    units = [normalize(u) for u in output_units]
    groups = {}
    for item in items:
        groups.setdefault(item.probes, []).append(item)
    results = []
    for probes, same in groups.items():
        remaining = max(_count(probe, units) for probe in probes)
        for item in sorted(same, key=lambda i: HARDEST_FIRST.index(i.group)):
            results.append(Result(item, remaining <= 0))
            remaining -= 1
    return results


def classify(detected, items, neutral):
    """탐지한 글자가 정답(correct)·공개 정보(neutral)·과잉(false) 중 무엇인지."""
    text = normalize(detected)

    def overlaps(value):
        value = normalize(value)
        return bool(value) and (text in value or value in text)

    if any(overlaps(i.value) or any(overlaps(p) for p in i.probes) for i in items):
        return "correct"
    if any(overlaps(v) for v in neutral):
        return "neutral"
    return "false"
