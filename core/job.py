"""작업 흐름: 찾기 → 검토 → 스캔 확인 → 저장. 취소와 묶음 나누기. (화면을 모릅니다)"""
import threading

from core import pipeline
from core.detectors.propagate import name_key
from core.engine import detect
from core.output import clean_leftovers
from core.replacer import Replacer
from core.review import build_reviews, confirm
from handlers.base import Cancelled

UNIT_LIMIT = 200_000    # 검토를 기다리며 열어 둘 글자 덩어리 수


def list_review(ask):
    """검토 목록을 만들어 ask(reviews, number) 로 묻는 BatchJob 의 review 함수."""
    def review(jobs, number):
        reviews = build_reviews(jobs)
        if not any(r.groups for r in reviews):
            return True
        if not ask(reviews, number):
            return False
        confirm(reviews)
        return True
    return review


class BatchJob:
    """run() 은 작업 스레드 하나에서 부르고, cancel() 은 어느 스레드에서나 부를 수 있습니다.

    progress(단계 "find"|"save", 끝낸 수, 전체 수, 파일 경로, 결과 또는 None)
    review(FileJob 목록, 묶음 번호) -> False 면 전체 취소. 나누지 않았으면 번호는 0
    page_review(경로, 스캔 쪽 목록) -> 확정한 상자 목록 또는 None(건너뜀)
    """

    def __init__(self, paths, options, out_dir, suffix=pipeline.DEFAULT_SUFFIX, *, replacer=None,
                 progress=None, ocr_progress=None, review=None, page_review=None,
                 unit_limit=UNIT_LIMIT):
        self.paths = list(paths)
        self.options, self.out_dir, self.suffix = options, out_dir, suffix
        self.replacer = replacer or Replacer(options)
        self.progress = progress or (lambda *a: None)
        self.ocr_progress, self.review, self.page_review = ocr_progress, review, page_review
        self.unit_limit = unit_limit
        self.results = []
        self._stop = threading.Event()

    def cancel(self):
        self._stop.set()

    @property
    def cancelled(self):
        return self._stop.is_set()

    def _check(self):
        if self._stop.is_set():
            raise Cancelled()

    def run(self):
        clean_leftovers(self.out_dir)
        total = len(self.paths)
        shared = self.options.share_names and total > 1
        jobs, units, number = [], 0, 0
        self.results = []
        try:
            for index, path in enumerate(self.paths):
                self._check()
                self.progress("find", index, total, path, None)
                job = pipeline._analyze(path, self.options, self.ocr_progress, self._check)
                jobs.append(job)
                if job.handler:
                    units += len(job.document.units)
                # 이름을 함께 처리할 때는 모두 모은 뒤에야 저장할 수 있어 나누지 않습니다.
                if not shared and units > self.unit_limit and index < total - 1:
                    number += 1
                    self._process(jobs, number)
                    jobs, units = [], 0
            if shared:
                self._share(jobs)
            if jobs:
                self._process(jobs, number + 1 if number else 0)
        except Cancelled:
            self._cancel_rest(jobs)
        finally:
            self._close(jobs)
        return self.results, self.replacer

    def _share(self, jobs):
        names = {d.original for job in jobs for d in job.detections
                 if d.selected and d.type == "name" and name_key(d.original)}
        for job in jobs:
            self._check()
            if not job.handler or not names:
                continue
            try:
                job.handler.extra_names |= names
                job.detections = job.handler.dedupe(detect(
                    job.document, job.options, extra_names=job.handler.extra_names))
            except Exception as error:
                self._fail(job, error)

    @staticmethod
    def _fail(job, error):
        job.result.status = pipeline.FAILED
        job.result.warnings.append(pipeline._error_text(error))
        if job.handler:
            job.handler.close()
            job.handler = None

    @staticmethod
    def _close(jobs):
        for job in jobs:
            if job.handler:
                job.handler.close()

    def _process(self, jobs, number):
        """한 묶음: 검토한 뒤 파일마다 스캔 확인과 저장."""
        self._check()
        opened = [job for job in jobs if job.handler]
        self.replacer.prepare([d for job in opened for d in job.detections],
                              {n for job in opened for n in job.handler.extra_names})
        for job in opened:
            job.replacer = self.replacer
        if self.review and opened and not self.review(jobs, number):
            self.cancel()
        self._check()
        total = len(self.paths)
        for job in jobs:
            self._check()
            path, index = job.result.path, len(self.results)
            self.progress("save", index, total, path, None)
            if job.handler:
                try:
                    if job.skipped:
                        job.result.status = pipeline.SKIPPED
                        job.result.warnings.append("검토 화면에서 취소했습니다.")
                    elif pipeline._confirm_scans(job, self.replacer, self.page_review):
                        self._check()
                        pipeline._finish(job, self.replacer, self.out_dir, self.suffix)
                except Cancelled:
                    raise
                except Exception as error:
                    self._fail(job, error)
                finally:
                    if job.handler:
                        job.handler.close()
                        job.handler = None
            self.results.append(job.result)
            self.progress("save", index + 1, total, path, job.result)
        jobs.clear()

    def _cancel_rest(self, jobs):
        """끝내지 못한 파일을 '취소'로 채웁니다. 이미 실패한 파일은 그대로 둡니다."""
        done = len(self.results)
        by_path = {job.result.path: job for job in jobs}
        for index, path in enumerate(self.paths[done:], done):
            job = by_path.get(path)
            result = job.result if job else pipeline.FileResult(path)
            if result.status != pipeline.FAILED:
                result.status = pipeline.CANCELLED
            self.results.append(result)
            self.progress("save", index + 1, len(self.paths), path, result)
