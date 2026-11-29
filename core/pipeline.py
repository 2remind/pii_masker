"""일괄 처리: 읽기 → 탐지 → (검토) → 대체 → 저장 → 잔존 검사."""
import datetime as dt
import os
from dataclasses import dataclass, field

import openpyxl

from core.detectors.propagate import name_key
from core.engine import detect
from core.model import CONFIDENCE_LABEL, METHODS, type_label
from core.replacer import Replacer
from core.sweep import Sweeper
from handlers.base import HandlerError
from handlers.hwpx_handler import HwpxHandler
from handlers.pdf_handler import PdfHandler
from handlers.xlsx_handler import XlsxHandler

HANDLERS = {".xlsx": XlsxHandler, ".xlsm": XlsxHandler, ".hwpx": HwpxHandler, ".pdf": PdfHandler}
DEFAULT_SUFFIX = "_비식별"
DONE, WARNING, FAILED, SKIPPED = "완료", "경고", "실패", "건너뜀"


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

    @property
    def count(self):
        return len(self.items)


def handler_class(path):
    return HANDLERS.get(os.path.splitext(path)[1].lower())


def unique_path(folder, stem, extension):
    path = os.path.join(folder, stem + extension)
    number = 1
    while os.path.exists(path):
        number += 1
        path = os.path.join(folder, f"{stem}({number}){extension}")
    return path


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
class _Job:
    result: FileResult
    handler: object = None
    document: object = None
    detections: list = field(default_factory=list)


def _analyze(path, options):
    cls = handler_class(path)
    job = _Job(FileResult(path))
    if cls is None:
        job.result.warnings.append("지원하지 않는 형식입니다. (xlsx · xlsm · hwpx · pdf)")
        return job
    job.result.format = cls.format_name
    handler = cls(path, options)
    try:
        job.document = handler.extract()
        job.detections = handler.dedupe(
            detect(job.document, options, extra_names=handler.extra_names))
        job.handler = handler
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


def _finish(job, options, replacer, out_dir, suffix):
    result, handler = job.result, job.handler
    selected = [d for d in job.detections if d.selected]
    replacer.add_real_names(d.original for d in job.detections if d.type == "name")
    replacer.assign(selected, handler.allowed_methods)
    sweeper = Sweeper(job.detections, replacer, options, handler.extra_names)
    if len(handler.allowed_methods) == 1:
        sweeper.allowed = handler.allowed_methods
    stem, extension = os.path.splitext(os.path.basename(result.path))
    os.makedirs(out_dir, exist_ok=True)
    temporary = unique_path(out_dir, f"~작업중_{os.getpid()}", extension)
    try:
        handler.apply(job.detections, sweeper)
        handler.save(temporary)
        left = _remaining(type(handler), temporary, options, sweeper)
        if left:
            summary = ", ".join(f"{type_label(t)} {n}곳" for t, n in left.items())
            raise HandlerError(f"잔존 검사에서 원문이 남아 있어 저장하지 않았습니다. ({summary})")
        output = unique_path(out_dir, stem + suffix, extension)
        if os.path.abspath(output) == os.path.abspath(result.path):
            raise HandlerError("원본과 같은 이름으로는 저장할 수 없습니다.")
        os.rename(temporary, output)
    except Exception as error:
        result.status = FAILED
        result.warnings += handler.warnings + [_error_text(error)]
        return
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    result.output = output
    result.items = [ReportItem(sweeper.text(job.document.units[d.unit_id].location),
                               d.type, d.method, d.confidence) for d in selected]
    result.warnings += handler.warnings
    if sweeper.find(stem):
        result.warnings.append("파일 이름에 개인정보가 들어 있습니다. 이름을 바꿔 주세요.")
    result.status = WARNING if result.warnings else DONE


def process_files(paths, options, out_dir, suffix=DEFAULT_SUFFIX, progress=None,
                  review=None, replacer=None):
    """파일들을 차례로 비식별화합니다.
    progress(완료 수, 전체 수, 파일 경로, 결과 또는 None), review(경로, 문서, 탐지) -> 계속 여부"""
    replacer = replacer or Replacer(options)
    jobs = []
    shared = set()
    if options.share_names and len(paths) > 1:
        for path in paths:
            job = _analyze(path, options)
            jobs.append(job)
            shared |= {d.original for d in job.detections
                       if d.selected and d.type == "name" and name_key(d.original)}
    results = []
    for index, path in enumerate(paths):
        if progress:
            progress(index, len(paths), path, None)
        job = jobs[index] if jobs else _analyze(path, options)
        if job.handler:
            try:
                if shared:
                    job.handler.extra_names |= shared
                    job.detections = job.handler.dedupe(detect(
                        job.document, options, extra_names=job.handler.extra_names))
                if review and not review(path, job.document, job.detections):
                    job.result.status = SKIPPED
                    job.result.warnings.append("검토 화면에서 취소했습니다.")
                else:
                    _finish(job, options, replacer, out_dir, suffix)
            except Exception as error:
                job.result.status = FAILED
                job.result.warnings.append(_error_text(error))
            finally:
                job.handler.close()
        results.append(job.result)
        if progress:
            progress(index + 1, len(paths), path, job.result)
    return results, replacer


def _write_book(path, sheets):
    book = openpyxl.Workbook()
    book.remove(book.active)
    for title, rows, widths in sheets:
        sheet = book.create_sheet(title)
        for row in rows:
            sheet.append(row)
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"    # '=' 로 시작해도 수식이 되지 않게
        for letter, width in zip("ABCDEF", widths):
            sheet.column_dimensions[letter].width = width
    book.save(path)


def write_report(results, out_dir):
    """결과 보고서. 위치·유형·처리 방식만 기록하고 원문은 기록하지 않습니다."""
    os.makedirs(out_dir, exist_ok=True)
    path = unique_path(out_dir, f"비식별화_결과_{dt.date.today():%Y%m%d}", ".xlsx")
    items = [["파일", "위치", "유형", "처리 방식", "신뢰도"]]
    summary = [["파일", "상태", "처리 건수", "안내"]]
    for number, result in enumerate(results, 1):
        # 파일 이름에도 개인정보가 있을 수 있어 결과 파일 이름 대신 번호를 함께 씁니다.
        flagged = any("파일 이름" in w for w in result.warnings)
        name = f"파일 {number}" if flagged else os.path.basename(result.path)
        summary.append([name, result.status, result.count, " / ".join(result.warnings)])
        items += [[name, item.location, type_label(item.type), METHODS[item.method],
                   CONFIDENCE_LABEL[item.confidence]] for item in result.items]
    _write_book(path, [("요약", summary, (36, 10, 12, 100)),
                       ("처리 목록", items, (36, 32, 22, 14, 10))])
    return path


def write_mapping(mapping, path):
    """원문↔대체값 대응표. 다시 식별할 수 있는 열쇠이므로 따로 보관해야 합니다."""
    rows = [["유형", "원문", "대체값"]] + [[type_label(t), o, r] for t, o, r in mapping]
    _write_book(path, [("대응표", rows, (20, 40, 40))])
    return path
