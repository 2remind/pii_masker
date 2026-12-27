"""옵션을 config.json 에 저장하고 읽습니다."""
import dataclasses
import json
import os
from dataclasses import dataclass, field

from core.model import LEVELS, METHODS, TYPES, Options
from core.pipeline import DEFAULT_SUFFIX

APPEARANCES = ("system", "light", "dark")   # 화면 밝기
_CHOICES = {"level": set(LEVELS), "address_scope": {"all", "detail"},
            "mask_length": {"keep", "fixed"}}


@dataclass
class Settings:
    options: Options = field(default_factory=Options)
    out_dir: str = ""
    suffix: str = DEFAULT_SUFFIX
    instant: bool = False       # 끌어다 놓으면 바로 처리
    review_first: bool = True   # 검토하고 저장
    report: bool = True         # 결과 보고서 저장
    save_mapping: bool = False  # 원문↔가명 대응표 저장
    notice_shown: bool = False  # 처음 실행 안내를 보았는지
    appearance: str = "system"  # 화면 밝기


def split_words(text):
    """한 줄에 하나씩 적은 단어 목록 (빈 줄·중복 제거)."""
    return list(dict.fromkeys(line.strip() for line in text.splitlines() if line.strip()))


def valid_suffix(text):
    return not any(c in text for c in '\\/:*?"<>|') and ".." not in text


def _options(data):
    options = Options()
    for item in dataclasses.fields(Options):
        value = data.get(item.name)
        default = getattr(options, item.name)
        if item.name == "enabled":
            if isinstance(value, list):
                options.enabled = {v for v in value if v in TYPES}
        elif item.name == "methods":
            if isinstance(value, dict):
                options.methods = {k: v for k, v in value.items()
                                   if k in TYPES and v in METHODS}
        elif type(value) is type(default):
            if item.name in _CHOICES and value not in _CHOICES[item.name]:
                continue
            if isinstance(value, list):
                value = [v for v in value if isinstance(v, str)]
            setattr(options, item.name, value)
    return options


def load_settings(path):
    """파일이 없거나 잘못된 값은 기본값을 씁니다."""
    settings = Settings()
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        for item in dataclasses.fields(Settings):
            value = data.get(item.name)
            if item.name == "options":
                if isinstance(value, dict):
                    settings.options = _options(value)
            elif type(value) is type(getattr(settings, item.name)):
                if item.name == "appearance" and value not in APPEARANCES:
                    continue
                if item.name != "suffix" or valid_suffix(value):
                    setattr(settings, item.name, value)
    except (OSError, ValueError, AttributeError):
        return Settings()
    return settings


def save_settings(settings, path):
    data = dataclasses.asdict(settings)
    data["options"]["enabled"] = sorted(settings.options.enabled)
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False
