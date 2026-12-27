"""형식 처리기 공통 인터페이스: extract() → apply() → save() → strings()."""
from core.model import METHODS


class HandlerError(Exception):
    """사용자에게 그대로 보여 줄 수 있는 오류 (원문을 담지 않습니다)."""


UNREADABLE_NOTICE = "파일 안의 일부를 해석하지 못해 검사하지 않았습니다. 결과 파일을 확인하세요."


class Cancelled(Exception):
    """사용자가 작업을 취소함."""


class BaseHandler:
    format_name = ""
    allowed_methods = tuple(METHODS)

    def __init__(self, path, options):
        self.path = path
        self.options = options
        self.warnings = []
        self.extra_names = set()    # 문서 정보 등에서 알게 된 이름

    def check_cancel(self):
        """취소를 요청받았으면 Cancelled. 작업 흐름이 바꿔 넣습니다."""

    def warn(self, message):
        if message not in self.warnings:
            self.warnings.append(message)

    def extract(self):
        """탐지에 쓸 core.model.Document 를 만듭니다."""
        raise NotImplementedError

    def dedupe(self, detections):
        """같은 곳을 두 번 가리키는 탐지를 정리합니다."""
        return detections

    def places(self, detection):
        """탐지한 값이 나오는 위치 목록."""
        return [self.document.units[detection.unit_id].location]

    def apply(self, detections, sweeper):
        """대체값이 채워진 탐지 결과를 문서에 반영합니다."""
        raise NotImplementedError

    def save(self, out_path):
        raise NotImplementedError

    @classmethod
    def strings(cls, path, options):
        """저장한 결과 파일의 모든 글자 (잔존 검사용)."""
        raise NotImplementedError

    def verify(self, path, sweeper):
        """형식별 추가 검사. 문제가 있으면 안내 문구 목록 (원문을 담지 않습니다)."""
        return []

    def close(self):
        pass
