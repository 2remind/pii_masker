"""라벨·글자 정규화."""
import re
import unicodedata

_PAREN = re.compile(r"[\(\[<〈【][^\)\]>〉】]*[\)\]>〉】]")
_NOISE = re.compile(r"[\s·ㆍ・‧∙\.:：\*※\-_■□○●ㅇ▶▷◆◇]+")


def normalize_label(text):
    """'성   명 :', '성명(한글)*' 를 '성명' 처럼 비교하기 쉬운 꼴로 바꿉니다."""
    text = unicodedata.normalize("NFKC", text or "")
    text = _PAREN.sub("", text)
    return _NOISE.sub("", text).lower()


def compact(text):
    """공백을 모두 없앤 글자."""
    return re.sub(r"\s+", "", text or "")
