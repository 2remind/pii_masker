"""탐지된 원문을 문서의 숨은 위치까지 바꾸고(쓸기), 남았는지 검사합니다."""
import re

from core.detectors.propagate import (_SPACE, _trie_pattern, DISTINCT_TYPES, name_key,
                                      search_patterns)
from core.engine import word_pattern
from core.model import LEVELS, METHODS
from core.normalize import compact


def value_key(type_, original):
    """같은 값인지 비교하는 열쇠. 한글 이름은 빈칸을 빼고, 나머지는 글자 그대로."""
    if type_ == "name":
        return type_, name_key(original)
    return type_, original


def _keep_pattern(detections):
    """사용자가 끈 값의 글자를 지킬 정규식 하나. 없으면 None."""
    words = {compact(d.original) if re.search(r"[가-힣]", d.original) and d.type == "name"
             else d.original for d in detections if d.decided and not d.selected}
    words.discard("")
    return re.compile(_trie_pattern(words, _SPACE)) if words else None


class Sweeper:
    """문서 하나에서 '어디에 있든 바꿔야 하는' 원문 목록.
    사용자가 한 곳이라도 남기기로 한 원문과, 가리지 않을 단어 안의 글자는 건드리지 않습니다."""

    def __init__(self, detections, replacer, options, extra_names=(), allowed=None):
        threshold = LEVELS[options.level]
        kept = {value_key(d.type, d.original) for d in detections
                if not d.selected and (d.decided or d.confidence >= threshold)}
        selected = [d for d in detections if d.selected
                    and value_key(d.type, d.original) not in kept]
        names = {d.original for d in selected if d.type == "name"}
        if "name" in options.enabled:
            names |= {n for n in extra_names if ("name", name_key(n)) not in kept}
        values = [(d.type, d.original) for d in selected if d.type in DISTINCT_TYPES
                  and not (d.type == "address" and "pseudo" in (allowed or METHODS)
                           and replacer.keeps_region(d.original))]
        self.targets = search_patterns(names, values, options.given_name_only)
        self.excluded = [word_pattern(w) for w in options.exclude_words if w.strip()]
        self.keep = _keep_pattern(detections)
        self.replacer = replacer
        self.allowed = allowed

    def find(self, text):
        """(시작, 끝, 유형) 목록. 겹치면 긴 것을 고릅니다."""
        if not text or not self.targets:
            return []
        hits = [(m.start(), m.end(), type_of(m.group()))
                for type_of, pattern, _ in self.targets
                for m in pattern.finditer(text)]
        if not hits:
            return []
        patterns = self.excluded + ([self.keep] if self.keep else [])
        protected = [m.span() for p in patterns for m in p.finditer(text)]
        result, last = [], 0
        for start, end, type_ in sorted(hits, key=lambda h: (h[0], -h[1])):
            if start >= last and not any(s <= start and end <= e for s, e in protected):
                result.append((start, end, type_))
                last = end
        return result

    def spans(self, text):
        """(시작, 끝, 대체값, 처리 방식) 목록."""
        result = []
        for start, end, type_ in self.find(text):
            original = text[start:end]
            method, new, _ = self.replacer.resolve(type_, original,
                                                   self.allowed or tuple(METHODS))
            self.replacer.record(type_, original, new)
            result.append((start, end, new, method))
        return result

    def text(self, text):
        for start, end, new, _ in reversed(self.spans(text)):
            text = text[:start] + new + text[end:]
        return text
