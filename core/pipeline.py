"""일괄 처리: 읽기 → 탐지 → (검토 · 스캔 쪽 확인) → 대체 → 저장 → 잔존 검사."""
import os
from dataclasses import dataclass, field, replace

from core.engine import detect
from core.model import LEVELS, MANUAL, Options, type_label
from core.output import temporary_path, unique_path
from core.report import write_mapping, write_report  # noqa: F401  (다시 내보냄)
from core.sweep import Sweeper, value_key
from handlers.base import Cancelled, HandlerError
from handlers.hwpx_handler import HwpxHandler
from handlers.pdf_handler import PdfHandler
from handlers.xlsx_handler import XlsxHandler

HANDLERS = {".xlsx": XlsxHandler, ".xlsm": XlsxHandler, ".hwpx": HwpxHandler, ".pdf": PdfHandler}
DEFAULT_SUFFIX = "_비식별"
DONE, WARNING, FAILED, SKIPPED = "완료", "경고", "실패", "건너뜀"
CANCELLED = "취소"


@dataclass
class ReportItem:
    location: str
    type: str
    method: str
    confidence: int


@dataclass
class FileResult:
    path: str
    format: str = ""
    status: str = SKIPPED
    output: str = ""
    items: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    candidates: int = 0             # 가리지 않은 후보 묶음 수

    @property
    def count(self):
        return len(self.items)


def handler_class(path):
    return HANDLERS.get(os.path.splitext(path)[1].lower())


def _error_text(error):
    """오류 안내에는 문서 내용이 섞이지 않도록 정해진 문구만 씁니다."""
    if isinstance(error, HandlerError):
        return str(error)
    if isinstance(error, PermissionError):
        return "파일에 접근할 수 없습니다. 다른 프로그램에서 열려 있는지 확인하세요."
    if isinstance(error, OSError):
        return f"파일을 읽거나 쓰지 못했습니다. ({type(error).__name__})"
    return f"처리 중 오류가 발생했습니다. ({type(error).__name__})"


@dataclass
class FileJob:
    result: FileResult
    handler: object = None
    document: object = None
    detections: list = field(default_factory=list)
    options: Options = None     # 이 파일에 쓰는 설정 (스캔 쪽이 있으면 적극적 탐지)
    base_options: Options = None    # 사용자가 고른 설정
    skipped: bool = False
    replacer: object = None      # 검토 창의 미리보기와 저장이 함께 씁니다.


def _on_scan(handler, detection):
    check = getattr(handler, "is_scan_unit", None)
    return bool(check) and check(detection.unit_id)


def _analyze(path, options, ocr_progress=None, check_cancel=None):
    cls = handler_class(path)
    job = FileJob(FileResult(path), base_options=options)
    if cls is None:
        job.result.warnings.append("지원하지 않는 형식입니다. (xlsx · xlsm · hwpx · pdf)")
        return job
    job.result.format = cls.format_name
    handler = cls(path, options)
    if check_cancel:
        handler.check_cancel = check_cancel
    if ocr_progress and hasattr(handler, "ocr_progress"):
        handler.ocr_progress = lambda done, total: ocr_progress(path, done, total)
    try:
        handler.check_cancel()
        job.document = handler.extract()
        handler.check_cancel()
        # 글자 인식은 틀리게 읽는 곳이 많아 넓게 제안하고 사람이 빼도록 합니다.
        job.options = replace(options, level="aggressive") \
            if getattr(handler, "scan_pages", None) else options
        job.detections = handler.dedupe(
            detect(job.document, job.options, extra_names=handler.extra_names))
        job.handler = handler
    except Cancelled:
        handler.close()
        raise
    except Exception as error:
        handler.close()
        job.result.status = FAILED
        job.result.warnings.append(_error_text(error))
    return job


def _remaining(cls, path, options, sweeper):
    """결과 파일에 남은 원문의 유형별 개수."""
    left = {}
    for text in cls.strings(path, options):
        for _, _, type_ in sweeper.find(text):
            left[type_] = left.get(type_, 0) + 1
    return left


def _sweeper(job, replacer):
    handler = job.handler
    allowed = handler.allowed_methods if len(handler.allowed_methods) == 1 else None
    return Sweeper(job.detections, replacer, job.options, handler.extra_names, allowed)


def _confirm_scans(job, replacer, page_review):
    """스캔 쪽의 가림 상자를 확인받습니다. 사용자가 건너뛰면 False.
    확인 창이 없으면 확정하지 않고 넘겨, 저장 단계에서 실패하게 합니다."""
    handler = job.handler
    if not getattr(handler, "scan_pages", None) or not page_review:
        return True
    boxes = handler.propose_boxes(job.detections, _sweeper(job, replacer))
    answer = page_review(job.result.path, handler.scan_views(boxes))
    if answer is None:
        job.result.status = SKIPPED
        job.result.warnings.append("확인 화면에서 건너뛰었습니다.")
        return False
    handler.confirm(answer, job.detections)
    return True


def _candidates(job, sweeper):
    """가리지 않고 남긴 후보 묶음의 수."""
    threshold = LEVELS[job.base_options.level]
    widened = job.options.level != job.base_options.level
    found, spans = set(), {}
    for d in job.detections:
        if d.selected or d.organisation or _on_scan(job.handler, d):
            continue
        if d.confidence >= threshold and not (widened and d.decided):
            continue
        if d.unit_id not in spans:
            spans[d.unit_id] = sweeper.find(job.document.units[d.unit_id].text)
        if not any(a <= d.start and d.end <= b for a, b, _ in spans[d.unit_id]):
            found.add(value_key(d.type, d.original))
    return len(found)


def _finish(job, replacer, out_dir, suffix):
    result, handler, options = job.result, job.handler, job.options
    selected = [d for d in job.detections if d.selected]
    replacer.prepare(job.detections, handler.extra_names)
    fallbacks = replacer.assign(selected, handler.allowed_methods)
    sweeper = _sweeper(job, replacer)
    stem, extension = os.path.splitext(os.path.basename(result.path))
    os.makedirs(out_dir, exist_ok=True)
    temporary = temporary_path(out_dir, extension)
    try:
        handler.check_cancel()
        handler.apply(job.detections, sweeper)
        handler.check_cancel()
        handler.save(temporary)
        handler.check_cancel()
        left = _remaining(type(handler), temporary, options, sweeper)
        if left:
            summary = ", ".join(f"{type_label(t)} {n}곳" for t, n in left.items())
            raise HandlerError(f"잔존 검사에서 원문이 남아 있어 저장하지 않았습니다. ({summary})")
        handler.check_cancel()
        problems = handler.verify(temporary, sweeper)
        if problems:
            raise HandlerError(" / ".join(problems))
        output = unique_path(out_dir, stem + suffix, extension)
        if os.path.abspath(output) == os.path.abspath(result.path):
            raise HandlerError("원본과 같은 이름으로는 저장할 수 없습니다.")
        os.rename(temporary, output)
    except Cancelled:
        raise
    except Exception as error:
        result.status = FAILED
        result.warnings += handler.warnings + [_error_text(error)]
        return
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    result.output = output
    result.candidates = _candidates(job, sweeper)
    result.items = [ReportItem(sweeper.text(job.document.units[d.unit_id].location),
                               d.type, d.method, d.confidence) for d in selected]
    result.items += [ReportItem(f"{box.page + 1}쪽(스캔)", MANUAL, "mask", 0)
                     for box in getattr(handler, "confirmed", None) or []
                     if box.on and box.source == MANUAL]
    result.warnings += handler.warnings
    if fallbacks:
        result.warnings.append(f"가명을 만들지 못해 가린 값 {fallbacks}건")
    if replacer.dropped:
        result.warnings.append("정해 둔 가명 일부에 문서의 실제 이름이 들어 있어 새로 만들었습니다.")
        replacer.dropped = False
    if sweeper.find(stem):
        result.warnings.append("파일 이름에 개인정보가 들어 있습니다. 이름을 바꿔 주세요.")
    result.status = WARNING if result.warnings else DONE


def process_files(paths, options, out_dir, suffix=DEFAULT_SUFFIX, progress=None,
                  review=None, replacer=None, page_review=None, ocr_progress=None):
    """파일들을 화면 없이 비식별화합니다.
    progress(완료 수, 전체 수, 파일 경로, 결과 또는 None), review(경로, 문서, 탐지) -> 계속 여부,
    page_review(경로, 스캔 쪽 목록) -> 확정한 상자 목록 또는 None(건너뜀),
    ocr_progress(경로, 읽은 스캔 쪽 수, 전체 스캔 쪽 수)"""
    from core.job import BatchJob       # job 이 이 모듈을 쓰므로 여기서 불러옵니다.

    def report(stage, done, total, path, result):
        if progress and stage == "save":
            progress(done, total, path, result)

    def each_file(jobs, number):
        for job in jobs:
            # 스캔 쪽의 탐지는 목록이 아니라 쪽 그림 확인 화면에서 봅니다.
            listed = [d for d in job.detections if not _on_scan(job.handler, d)]
            if not listed and getattr(job.handler, "scan_pages", None):
                continue
            try:
                job.skipped = not review(job.result.path, job.document, listed)
            except Exception as error:
                job.result.status = FAILED
                job.result.warnings.append(_error_text(error))
                job.handler.close()
                job.handler = None
        return True

    return BatchJob(paths, options, out_dir, suffix, replacer=replacer, progress=report,
                    ocr_progress=ocr_progress, review=each_file if review else None,
                    page_review=page_review).run()
