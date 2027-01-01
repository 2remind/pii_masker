"""저장 전 검토 목록: 같은 값을 묶고, 구역을 나누고, 주변 글자를 만듭니다. (화면을 모릅니다)"""
import re
from dataclasses import dataclass, replace

from core.detectors.context import Headers
from core.engine import detect
from core.model import LOW, Detection, Options
from core.replacer import Replacer, value_id
from core.sweep import Sweeper, value_key

MAYBE, AUTO, ORG = "maybe", "auto", "org"
_AROUND = 12
_LABEL = re.compile(r"(?:라벨|표 라벨|이름이 모인 열)\((.*)\)", re.DOTALL)


@dataclass(eq=False)
class Spot:
    detection: Detection
    places: list


@dataclass(eq=False)
class Group:
    zone: str
    type: str
    value: str
    spots: list

    @property
    def count(self):
        return sum(len(spot.places) for spot in self.spots)

    @property
    def state(self):
        """모두 켜짐 True, 모두 꺼짐 False, 일부 None."""
        states = {spot.detection.selected for spot in self.spots}
        return states.pop() if len(states) == 1 else None

    def set(self, on):
        for spot in self.spots:
            spot.detection.selected = on


def _flat(text):
    return " ".join(text.split("\n"))


class FileReview:
    def __init__(self, job):
        self.job = job
        self.groups = []
        self.visited = False
        self._preview = Replacer(Options(), seed=0)
        self._headers = None
        self._spans = {}            # unit id -> [(시작, 끝, 유형)]

    def zone(self, name):
        return [group for group in self.groups if group.zone == name]

    @property
    def label(self):
        job = self.job
        if job.handler is None:
            return "실패"
        if job.skipped:
            return "건너뜀"
        if self.groups:
            return f"확인 {len(self.zone(MAYBE))}"
        return "스캔" if job.detections else "없음"

    def _partial(self, type_, text):
        return _flat(self._preview.replace(type_, text, "partial"))

    def can_edit(self):
        handler = self.job.handler
        return handler is not None and "pseudo" in handler.allowed_methods

    def new_text(self, group):
        """저장할 때 들어갈 글자. 저장과 같은 생성기를 씁니다."""
        replacer = self.job.replacer or self._preview
        return _flat(replacer.resolve(group.type, group.value,
                                      self.job.handler.allowed_methods)[1])

    def override(self, group, text):
        """직접 적은 값. 비우면 자동으로 만든 값으로 돌아갑니다."""
        replacer = self.job.replacer
        key = value_id(group.type, group.value)
        text = "".join(c for c in text if c.isprintable()).strip()
        if text:
            replacer.overrides[key] = text
        else:
            replacer.overrides.pop(key, None)

    def value_text(self, group, reveal):
        return _flat(group.value) if reveal else self._partial(group.type, group.value)

    def _masked(self, unit_id, start, end, reveal):
        """글자 덩어리의 [start, end). 그 안의 다른 탐지값은 일부만 보입니다."""
        text = self.job.document.units[unit_id].text
        if reveal:
            return _flat(text[start:end])
        pieces, last = [], start
        for a, b, type_ in self._spans.get(unit_id, []):
            if b <= last or a >= end:
                continue
            if a >= last and b <= end:
                pieces += [text[last:a], self._partial(type_, text[a:b])]
            else:           # 보려는 범위에 걸친 값은 통째로 가립니다.
                pieces += [text[last:max(a, last)], "○" * (min(b, end) - max(a, last))]
            last = min(b, end)
        pieces.append(text[last:end])
        return _flat("".join(pieces))

    def context_text(self, spot, reveal):
        d = spot.detection
        text = self.job.document.units[d.unit_id].text
        value = _flat(d.original) if reveal else self._partial(d.type, d.original)
        if text.strip() == d.original.strip():
            match = _LABEL.fullmatch(d.reason)
            label = match[1] if match else self._headers.label(d.unit_id)
            return f"{_flat(label).strip()} | {value}" if label else spot.places[0]
        before = self._masked(d.unit_id, 0, d.start, reveal)
        after = self._masked(d.unit_id, d.end, len(text), reveal)
        if len(before) > _AROUND:
            before = "…" + before[-_AROUND:]
        if len(after) > _AROUND:
            after = after[:_AROUND] + "…"
        return before + value + after


def _on_scan(handler, detection):
    check = getattr(handler, "is_scan_unit", None)
    return bool(check) and check(detection.unit_id)


def _zones(job, listed):
    """자리마다 구역을 정하고, 자동으로 가릴 자리는 켭니다."""
    options, handler = job.base_options, job.handler
    base = job.detections
    if job.options.level != options.level:
        # 스캔 쪽이 있는 파일은 적극적으로 찾았으므로, 구역은 고른 강도로 다시 봅니다.
        base = handler.dedupe(detect(job.document, options, extra_names=handler.extra_names))
    sweeper = Sweeper(base, Replacer(options), options, handler.extra_names)
    automatic = {}
    for d in base:
        if d.selected:
            automatic.setdefault(d.unit_id, []).append((d.start, d.end))
    swept, zones = {}, {}
    for d in listed:
        if d.unit_id not in swept:
            text = job.document.units[d.unit_id].text
            swept[d.unit_id] = [(a, b) for a, b, _ in sweeper.find(text)]
        spans = automatic.get(d.unit_id, []) + swept[d.unit_id]
        if any(a <= d.start and d.end <= b for a, b in spans):
            zones[id(d)] = AUTO
            d.selected = True
        else:
            zones[id(d)] = ORG if d.organisation else MAYBE
    return zones


def _search_again(job, listed, zones):
    """후보를 켜면 문서 전체의 같은 값이 바뀌므로, 그 자리도 목록에 넣습니다."""
    candidates = [replace(d, selected=True, decided=False)
                  for d in listed if zones[id(d)] == MAYBE]
    if not candidates:
        return []
    options, handler = job.base_options, job.handler
    sweeper = Sweeper(candidates, Replacer(options), options)
    taken = {}
    for d in job.detections:
        taken.setdefault(d.unit_id, []).append((d.start, d.end))
    new = []
    for uid, unit in job.document.units.items():
        if _on_scan(handler, Detection(uid, 0, 0, "", LOW, "", "")):
            continue
        for start, end, type_ in sweeper.find(unit.text):
            if all(end <= a or start >= b for a, b in taken.get(uid, [])):
                new.append(Detection(uid, start, end, type_, LOW, "재검색",
                                     unit.text[start:end], selected=False))
    fresh = {id(d) for d in new}
    return [d for d in handler.dedupe(job.detections + new) if id(d) in fresh]


def _build(job):
    review = FileReview(job)
    handler = job.handler
    if handler is None:
        return review
    listed = [d for d in job.detections if not _on_scan(handler, d)]
    zones = _zones(job, listed)
    added = _search_again(job, listed, zones)

    groups = {}
    order = {uid: index for index, uid in enumerate(job.document.units)}
    position = lambda d: (order[d.unit_id], d.start)

    def put(zone, key, d):
        group = groups.get((zone, key))
        if group is None:
            group = groups[zone, key] = Group(zone, d.type, d.original, [])
        group.spots.append(Spot(d, handler.places(d)))

    for d in sorted(listed, key=position):
        put(zones[id(d)], value_key(d.type, d.original), d)
    maybe = {key: group for (zone, key), group in groups.items() if zone == MAYBE}
    for d in added:
        key = value_key(d.type, d.original)
        if key not in maybe and d.type == "name":      # 성을 뺀 이름
            key = next((k for k, g in maybe.items()
                        if g.type == "name" and g.value.endswith(d.original)), key)
        if key in maybe:
            d.selected = any(spot.detection.selected for spot in maybe[key].spots)
        put(MAYBE, key, d)
        maybe[key] = groups[MAYBE, key]
    job.detections += added

    for group in groups.values():
        group.spots.sort(key=lambda s: position(s.detection))
    review.groups = sorted(groups.values(), key=lambda g: position(g.spots[0].detection))

    for d in job.detections:
        review._spans.setdefault(d.unit_id, []).append((d.start, d.end, d.type))
    for spans in review._spans.values():
        spans.sort(key=lambda s: (s[0], -s[1]))
    review._headers = Headers(job.document, set(review._spans))
    return review


def build_reviews(jobs):
    return [_build(job) for job in jobs]


def confirm(reviews):
    """'선택대로 저장': 목록의 모든 자리를 사용자가 확인한 것으로 적습니다."""
    for review in reviews:
        for group in review.groups:
            for spot in group.spots:
                spot.detection.decided = True
