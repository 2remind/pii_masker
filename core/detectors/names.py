"""4단계: 호칭·직위 기반 이름 추정 (라벨 없는 본문)."""
import re

from core import data
from core.model import LOW, MEDIUM, Detection

_SURNAMES = "|".join(sorted(data.surnames(), key=len, reverse=True))
_JOSA = r"(?:은|는|이|가|을|를|의|와|과|께|에게|도|만|로|랑)"
_END = rf"(?=$|[^가-힣]|{_JOSA})"
_HONORIFICS = ("학생|학부모|선생님|선생|교사|주무관|교장|교감|과장|팀장|장학사|장학관|실장|부장|"
               "사무관|연구사|연구관|원장|국장|계장|대리|씨|님|군|양|어머니|아버지")
HONORIFIC = re.compile(
    rf"(?<![가-힣])(?P<name>(?:{_SURNAMES})[가-힣]{{1,3}}?)[ ]?(?:{_HONORIFICS}){_END}")
CANDIDATE = re.compile(rf"(?<![가-힣])(?P<name>(?:{_SURNAMES})[가-힣]{{2}}){_END}")


SCHOOL_HEAD = re.compile(r"^\S*[초중고학]교장")


def _acceptable(name):
    return not (name in data.common_words() or name in data.stopwords()
                or name in data.titles())


def detect_names(doc):
    results = []
    for unit in doc.units.values():
        for pattern, reason in ((HONORIFIC, "호칭"), (CANDIDATE, "성씨 후보")):
            for m in pattern.finditer(unit.text):
                name = m.group("name")
                # '가온중학교장' 은 학교의 장이지 사람 이름이 아닙니다.
                if not _acceptable(name) or SCHOOL_HEAD.search(m.group()):
                    continue
                confidence = MEDIUM if reason == "호칭" and len(name) >= 3 else LOW
                results.append(Detection(unit.id, m.start("name"), m.end("name"), "name",
                                         confidence, reason, name))
    return results
