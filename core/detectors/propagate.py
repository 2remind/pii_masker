"""3단계: 확정된 이름·번호를 문서 전체에서 다시 검색.

찾을 말이 수천 개여도 빠르도록, 경계 조건이 같은 말끼리 하나의 정규식(글자 나무)으로 묶습니다.
"""
import re

from core import data
from core.model import HIGH, MEDIUM, Detection
from core.normalize import compact

# 형식이 뚜렷해 같은 글자열을 그대로 다시 찾아도 안전한 유형
DISTINCT_TYPES = {"rrn", "phone", "email", "card", "license", "passport", "account",
                  "address", "vehicle", "ip", "idnum", "custom"}
_PARTICLES = r"(?:이|아|야|가|는|은|도|를|의|에게|한테)"
_SPACE = r"[ 　]?"      # '홍 길 동' 처럼 띄어 쓴 이름


def name_key(name):
    """재검색에 쓸 이름. 일반 단어이거나 너무 짧으면 None."""
    korean = bool(re.search(r"[가-힣]", name))
    key = compact(name) if korean else " ".join(name.split())
    if len(key) < 2 or key in data.common_words() or key in data.stopwords():
        return None
    return key


def _trie_pattern(words, separator=""):
    """단어들을 앞글자를 공유하는 정규식 하나로. 겹치면 긴 단어를 먼저 찾습니다."""
    root = {}
    for word in words:
        node = root
        for char in word:
            node = node.setdefault(char, {})
        node[""] = {}

    def build(node, first):
        branches = [re.escape(char) + build(child, False)
                    for char, child in sorted(node.items()) if char]
        if not branches:
            return ""
        body = branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"
        if not first:
            body = separator + body
        if "" in node:
            body = "(?:" + body + ")?"
        return body

    return build(root, True)


def _name_type(_):
    return "name"


def search_patterns(names, values, given_name_only=False):
    """다시 찾을 (유형을 알려 주는 함수, 정규식, 신뢰도) 목록.
    names: 이름 모음, values: (유형, 원문) 모음."""
    keys = {k for k in map(name_key, names) if k}
    korean = {k for k in keys if re.search(r"[가-힣]", k)}
    given = {k[1:] for k in korean if given_name_only and len(k) == 3
             and k[:2] not in data.surnames()}
    types = {original: type_ for type_, original in sorted(set(values))
             if type_ in DISTINCT_TYPES and (len(original) >= 6 or type_ == "custom")}
    digits = {v for v in types if v[:1].isdigit()}
    # (단어들, 앞 조건, 뒤 조건, 글자 사이, 신뢰도, 유형 함수)
    groups = [
        ({k for k in korean if len(k) == 2}, r"(?<![가-힣])", "", _SPACE, HIGH, _name_type),
        ({k for k in korean if len(k) > 2}, "", "", _SPACE, HIGH, _name_type),
        (keys - korean, r"(?<![A-Za-z])", r"(?![A-Za-z])", "", HIGH, _name_type),
        (given, r"(?<![가-힣])", rf"(?=$|[^가-힣]|{_PARTICLES})", "", MEDIUM, _name_type),
        (digits, r"(?<!\d)", r"(?!\d)", "", HIGH, types.get),
        (set(types) - digits, "", "", "", HIGH, types.get),
    ]
    return [(type_of, re.compile(before + _trie_pattern(words, separator) + after), confidence)
            for words, before, after, separator, confidence, type_of in groups if words]


def propagate(doc, names, values, options):
    searches = search_patterns(names, values, options.given_name_only)
    return [Detection(unit.id, m.start(), m.end(), type_of(m.group()), confidence,
                      "재검색", m.group())
            for unit in doc.units.values()
            for type_of, pattern, confidence in searches
            for m in pattern.finditer(unit.text)]
