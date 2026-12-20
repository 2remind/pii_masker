"""프로그램 이름·버전·주소."""
import os
import sys

APP_NAME = "개인정보 비식별화 도우미"
VERSION = "1.1.0"
VERSION_INFO_SOURCE = "https://raw.githubusercontent.com/2remind/pii_masker/main/version.json"
SOURCE_URL = "https://github.com/2remind/pii_masker"


def resource_path(name):
    """함께 배포하는 파일의 경로. exe 에서는 압축을 푼 임시 폴더입니다."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, name)
