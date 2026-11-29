"""탐지된 원문을 문서의 숨은 위치까지 바꾸고(쓸기), 남았는지 검사합니다."""
from core.detectors.propagate import DISTINCT_TYPES, name_key, search_patterns
from core.engine import word_pattern
from core.model import LEVELS


def _key(type_, original):
    if type_ == "name":
        return type_, name_key(original)
    return type_, original


class Sweeper:
    """문서 하나에서 '어디에 있든 바꿔야 하는' 원문 목록.
    사용자가 한 곳이라도 남기기로 한 원문과, 가리지 않을 단어 안의 글자는 건드리지 않습니다."""

    def __init__(self, detections, replacer, options, extra_names=()):
        threshold = LEVELS[options.level]
        kept = {_key(d.type, d.original) for d in detections
                if not d.selected and d.confidence >= threshold}
        selected = [d for d in detections if d.selected
                    and _key(d.type, d.original) not in kept]
        names = {d.original for d in selected if d.type == "name"}
        if "name" in options.enabled:
            names |= {n for n in extra_names if ("name", name_key(n)) not in kept}
        values = [(d.type, d.original) for d in selected if d.type in DISTINCT_TYPES]
        self.targets = search_patterns(names, values, options.given_name_only)
        self.excluded = [word_pattern(w) for w in options.exclude_words if w.strip()]
        self.replacer = replacer
        self.allowed = None

    def find(self, text):
        """(시작, 끝, 유형) 목록. 겹치면 긴 것을 고릅니다."""
        if not text or not self.targets:
            return []
        hits = [(m.start(), m.end(), type_of(m.group()))
                for type_of, pattern, _ in self.targets
                for m in pattern.finditer(text)]
        if not hits:
            return []
        protected = [m.span() for p in self.excluded for m in p.finditer(text)]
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
            method = self.replacer.options.method_for(type_)
            if self.allowed and method not in self.allowed:
                method = "mask"
            result.append((start, end, self.replacer.replace(type_, text[start:end], method),
                           method))
        return result

    def text(self, text):
        for start, end, new, _ in reversed(self.spans(text)):
            text = text[:start] + new + text[end:]
        return text
