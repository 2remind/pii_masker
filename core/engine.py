"""탐지 단계 실행, 신뢰도 종합, 겹침 정리."""
import re

from core import data
from core.detectors.context import detect_context
from core.detectors.names import detect_names
from core.detectors.patterns import REGION_PREFIX, detect_patterns
from core.detectors.propagate import propagate
from core.model import CUSTOM, HIGH, LEVELS, Detection
from core.normalize import compact

# 겹칠 때 유형을 정하는 우선순위 (앞이 우선)
PRIORITY = [CUSTOM, "rrn", "card", "email", "license", "passport", "account", "phone",
            "ip", "vehicle", "address", "birth", "name", "idnum", "quasi"]
_ORG_TEXT = re.compile(r"교육청|지원청|학교|센터|청사|[시도군구]청(?![가-힣])")


def word_pattern(word):
    return re.compile(r"\s?".join(map(re.escape, compact(word))))


def _custom(doc, options):
    results = []
    for entry in options.add_words:
        word = entry.partition("=")[0]
        if not compact(word):
            continue
        pattern = word_pattern(word)
        for unit in doc.units.values():
            results += [Detection(unit.id, m.start(), m.end(), CUSTOM, HIGH, "사용자 사전",
                                  m.group()) for m in pattern.finditer(unit.text)]
    return results


def _apply_exclusions(doc, detections, options):
    patterns = [word_pattern(w) for w in options.exclude_words if compact(w)]
    if not patterns:
        return detections
    cache = {}

    def excluded(d):
        if d.unit_id not in cache:
            text = doc.units[d.unit_id].text
            cache[d.unit_id] = [m.span() for p in patterns for m in p.finditer(text)]
        return any(s <= d.start and d.end <= e for s, e in cache[d.unit_id])

    words = {compact(w) for w in options.exclude_words}
    return [d for d in detections if compact(d.original) not in words and not excluded(d)]


def _detail_only(detection):
    """'상세주소만' 선택: 시도·시군구는 남깁니다."""
    prefix = REGION_PREFIX.match(detection.original).end()
    if 0 < prefix < len(detection.original):
        detection.start += prefix
        detection.original = detection.original[prefix:]


def _merge(doc, detections):
    """처리 대상끼리 겹치면 하나로 합치고, 처리 대상과 겹치는 후보는 버립니다."""
    by_unit = {}
    for d in detections:
        by_unit.setdefault(d.unit_id, []).append(d)
    rank = lambda d: (d.confidence, d.end - d.start, -PRIORITY.index(d.type))
    result = []
    for uid, unit in doc.units.items():
        items = by_unit.get(uid, [])
        clusters = []
        for d in sorted((d for d in items if d.selected), key=lambda d: (d.start, -d.end)):
            if clusters and d.start < clusters[-1][1]:
                clusters[-1][1] = max(clusters[-1][1], d.end)
                clusters[-1][2].append(d)
            else:
                clusters.append([d.start, d.end, [d]])
        chosen = []
        for start, end, members in clusters:
            best = max(members, key=rank)
            chosen.append(Detection(uid, start, end, best.type,
                                    max(m.confidence for m in members), best.reason,
                                    unit.text[start:end]))
        for d in sorted((d for d in items if not d.selected), key=rank, reverse=True):
            if all(d.end <= c.start or d.start >= c.end for c in chosen):
                chosen.append(d)
        result += sorted(chosen, key=lambda d: d.start)
    return result


def detect(doc, options, extra_names=()):
    """문서에서 개인정보를 찾습니다. selected=False 는 검토 화면에서만 보여 줄 후보입니다."""
    threshold = LEVELS[options.level]
    enabled = set(options.enabled) | {CUSTOM}

    context = detect_context(doc)
    org_units = {d.unit_id for d, label in context if label in data.label_set("org_labels")}
    found = detect_patterns(doc) + [d for d, _ in context] + detect_names(doc) \
        + _custom(doc, options)

    def organisation(d):
        """'기관 정보 제외'에 해당하는 주소·전화인지."""
        return (options.exclude_org and d.type in ("address", "phone")
                and (d.unit_id in org_units
                     or bool(_ORG_TEXT.search(doc.units[d.unit_id].text))))

    def keep(d):
        return d.type in enabled

    found = _apply_exclusions(doc, [d for d in found if keep(d)], options)
    if options.address_scope == "detail":
        for d in found:
            if d.type == "address":
                _detail_only(d)
    for d in found:
        d.organisation = organisation(d)
        d.selected = d.confidence >= threshold and not d.organisation

    names = {d.original for d in found if d.selected and d.type == "name"}
    if "name" in enabled:
        names |= set(extra_names)
    values = [(d.type, d.original) for d in found if d.selected and d.type != "name"]
    again = _apply_exclusions(doc, [d for d in propagate(doc, names, values, options)
                                    if keep(d)], options)
    for d in again:
        d.organisation = organisation(d)
        d.selected = d.confidence >= threshold and not d.organisation
    return _merge(doc, found + again)
