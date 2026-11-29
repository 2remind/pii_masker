"""항목명을 몰라도 열의 내용으로 성명 열을 판단합니다.

한 칸만 보면 '장조림'과 '장수아'를 가를 수 없지만, 열 전체를 보면 사람 이름이 모인 열인지
알 수 있습니다. 열 제목이 사람이 아닌 것(품목·부서 등)을 가리키면 판단하지 않습니다.
"""
import re

from core import data
from core.detectors.values import NAME, is_plain_name, is_rejected_word, word_names
from core.normalize import compact, normalize_label

MIN_VALUES = 3          # 이보다 짧은 열은 내용만으로 판단하지 않습니다.
LONG_COLUMN = 6         # 이만큼 긴 열에서만 드문 성·외국인 이름 모양까지 이름으로 봅니다.
_COMMON_SURNAME = 9     # surnames.txt 의 상대 빈도가 이 이상인 흔한 성
_SHAPED = 0.85          # 값 가운데 사람 이름 모양인 비율
_PLAIN = 0.6            # 〃 성씨 사전의 성으로 시작하는 비율
_STRONG = 0.4           # 〃 흔한 성의 세 글자 이름인 비율
# 이름으로는 드물고 물건·조직·상 이름에는 흔한 끝 글자
_THING_ENDINGS = ("반", "팀", "과", "실", "장", "상", "비", "품", "료", "액", "증", "점", "읍", "물")
_PAREN = re.compile(r"\s*\([^)]*\)\s*$")


def _word(text):
    """괄호 설명을 뺀 값. '홍 길 동'은 붙입니다."""
    value = _PAREN.sub("", text.strip())
    parts = value.split()
    return "".join(parts) if parts and all(len(p) == 1 for p in parts) else value


def name_shape(text):
    """'plain'(성씨로 시작하는 이름) · 'other'(드문 성·외국인 이름 모양) · None."""
    value = _word(text)
    if re.fullmatch(r"[가-힣]{2,4}", value):
        if (value.endswith(_THING_ENDINGS) or value in data.common_words()
                or is_rejected_word(value)):
            return None
        return "plain" if is_plain_name(value) else "other"
    if " " in value:
        if word_names(value):
            return "other"
        match = NAME.fullmatch(value)
        if match and value.isascii():
            return "other"
    return None


def _strong(text):
    value = _word(text)
    return len(value) == 3 and data.surnames().get(value[0], 0) >= _COMMON_SURNAME


def is_name_column(values):
    """값 목록이 사람 이름이 모인 것인지."""
    total = len(values)
    if total < MIN_VALUES:
        return False
    shapes = [name_shape(v) for v in values]
    shaped = [v for v, shape in zip(values, shapes) if shape]
    plain = [v for v, shape in zip(values, shapes) if shape == "plain"]
    strong = [v for v in plain if _strong(v)]
    distinct = len({compact(v) for v in shaped})
    if distinct < len(shaped) * 0.6:
        # 같은 값이 되풀이되는 열은 분류 항목일 수 있어 더 확실할 때만 인정합니다.
        return len(plain) == total and len(strong) >= total * 0.8 and distinct >= MIN_VALUES
    return (len(shaped) >= total * _SHAPED and len(plain) >= total * _PLAIN
            and len(strong) >= total * _STRONG)


def is_non_person_title(title):
    """열 제목이 사람이 아닌 것을 가리키는지."""
    title = normalize_label(title)
    return any(word in title for word in data.label_set("non_person_headers"))
