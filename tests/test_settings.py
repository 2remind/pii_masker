import json

from core.model import Options
from core.settings import Settings, load_settings, save_settings, split_words


def test_round_trip(tmp_path):
    path = tmp_path / "config.json"
    settings = Settings()
    settings.options.enabled = {"name", "ip"}
    settings.options.methods = {"name": "pseudo"}
    settings.options.add_words = ["가온초등학교"]
    settings.options.level = "aggressive"
    settings.out_dir = "C:/결과"
    settings.review_first = False
    assert save_settings(settings, str(path))
    assert load_settings(str(path)) == settings


def test_missing_or_broken_file_gives_defaults(tmp_path):
    assert load_settings(str(tmp_path / "none.json")) == Settings()
    path = tmp_path / "bad.json"
    path.write_text("{broken", encoding="utf-8")
    assert load_settings(str(path)) == Settings()


def test_invalid_values_are_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "suffix": "../밖", "instant": "yes", "unknown": 1,
        "options": {"level": "최강", "enabled": ["name", "없는유형"],
                    "methods": {"name": "삭제", "phone": "partial"}, "add_words": "문자열"},
    }), encoding="utf-8")
    settings = load_settings(str(path))
    assert settings.suffix == Settings().suffix and settings.instant is False
    assert settings.options.level == "standard"
    assert settings.options.enabled == {"name"}
    assert settings.options.methods == {"phone": "partial"}
    assert settings.options.add_words == Options().add_words


def test_split_words():
    assert split_words(" 홍길동 \n\n가온초등학교\n홍길동\n") == ["홍길동", "가온초등학교"]


def test_old_settings_turn_review_on_once(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"review": False, "options": {"add_words": ["가온초"]}}),
                    encoding="utf-8")
    settings = load_settings(str(path))
    assert settings.review_first is True
    assert settings.options.add_words == ["가온초"]


def test_appearance_is_remembered_and_old_files_follow_system(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"out_dir": "C:/a"}), encoding="utf-8")
    assert load_settings(str(path)).appearance == "system"
    assert save_settings(Settings(appearance="dark"), str(path))
    assert load_settings(str(path)).appearance == "dark"
    path.write_text(json.dumps({"appearance": "x"}), encoding="utf-8")
    assert load_settings(str(path)).appearance == "system"
