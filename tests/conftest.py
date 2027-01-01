import pytest
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.dirname(os.path.abspath(__file__))):
    if path not in sys.path:
        sys.path.insert(0, path)

from core import model      # noqa: E402


# 가리기를 확인하는 시험이 많아 시험에서는 처음 값을 '가리기'로 둡니다. 화면 시험은 창을 한 번만
# 만들므로 불러올 때 바꿉니다. 실제 처음 값(가명화)은 real_default 표시를 붙인 시험에서 확인합니다.
model.DEFAULT_METHOD = "mask"


@pytest.fixture(autouse=True)
def real_default(request, monkeypatch):
    if "real_default" in request.keywords:
        monkeypatch.setattr(model, "DEFAULT_METHOD", "pseudo")
