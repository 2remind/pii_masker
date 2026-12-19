from core.model import LOW, Detection, Options
from core.replacer import Replacer
from core.sweep import Sweeper


def d(text, on, decided, confidence=LOW, type_="name"):
    return Detection("u", 0, len(text), type_, confidence, "시험", text,
                     selected=on, decided=decided)


def sweeper(*detections):
    options = Options()
    return Sweeper(list(detections), Replacer(options), options)


def test_value_turned_off_is_protected_from_shorter_names():
    s = sweeper(d("김민", True, True), d("김민수", False, True))
    assert s.text("김민수 김민 담당") == "김민수 ■■ 담당"


def test_value_turned_off_is_protected_when_written_with_spaces():
    s = sweeper(d("김민", True, True), d("김민수", False, True))
    assert s.text("김 민 수") == "김 민 수"


def test_longer_value_still_masks_over_a_value_turned_off():
    s = sweeper(d("김민수", True, True), d("김민", False, True))
    assert s.text("김민수") == "■■■"


def test_low_confidence_value_turned_off_in_one_place_is_not_swept():
    s = sweeper(d("김하준", True, True), d("김하준", False, True))
    assert s.find("김하준") == []


def test_undecided_detections_behave_as_before():
    s = sweeper(d("김민", True, False), d("김민수", False, False))
    assert s.text("김민수") == "■■수"          # 검토하지 않은 결과는 v1.1.0과 같아야 함
