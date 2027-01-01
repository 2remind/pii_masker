"""대응표로 가명을 원문으로 되돌립니다. (엑셀·한글)"""
import os
import re
from dataclasses import replace

from core import pipeline
from core.detectors.propagate import _trie_pattern
from core.model import HIGH, Detection
from core.normalize import compact
from core.output import temporary_path, unique_path
from core.patterns_util import parse_date
from core.replacer import is_masked
from handlers.base import Cancelled

SUFFIX = "_원문"
RESTORED = "되돌림"
NO_MATCH = "대응표와 맞는 가명이 없습니다."
NO_PDF = "PDF는 되돌릴 수 없습니다."


def table(entries):
    """(대체값 -> (원문, 유형), 되돌리지 못하는 대체값). 띄어쓰기만 다른 원문은 같은 값으로 봅니다."""
    found, bad = {}, set()
    for type_, original, new in entries:
        if (is_masked(new) or type_ == "quasi" or len(new.strip()) < 2
                or (type_ == "birth" and parse_date(new) is None)):
            bad.add(new)
        elif new != original \
                and compact(found.setdefault(new, (original, type_))[0]) != compact(original):
            bad.add(new)
    for new in bad:
        found.pop(new, None)
    return found, bad


class RestoreSweeper:
    """저장 처리기가 쓰는 Sweeper 와 같은 모양. 가명을 찾아 원문으로 바꿉니다.
    되돌리지 못하는 값도 함께 찾아, 그 안의 일부만 바뀌지 않게 합니다."""

    def __init__(self, found, bad=()):
        self.found = found
        groups = {}
        for word in {*found, *(w for w in bad if w.strip() and not is_masked(w))}:
            before = r"(?<!\d)" if word[0].isdigit() else (
                "(?<![가-힣])" if re.fullmatch("[가-힣]{1,2}", word) else "")
            groups.setdefault((before, r"(?!\d)" if word[-1].isdigit() else ""), set()).add(word)
        self.patterns = [re.compile(before + _trie_pattern(words) + after)
                         for (before, after), words in groups.items()]

    def find(self, text):
        hits = [(m.start(), m.end(), self.found.get(m.group(), ("", None))[1])
                for pattern in self.patterns for m in pattern.finditer(text or "")]
        result, last = [], 0
        for start, end, type_ in sorted(hits, key=lambda h: (h[0], -h[1])):
            if start >= last:
                last = end
                if type_:
                    result.append((start, end, type_))
        return result

    def spans(self, text):
        return [(a, b, self.found[text[a:b]][0], "pseudo") for a, b, _ in self.find(text)]

    def text(self, text):
        for start, end, new, _ in reversed(self.spans(text)):
            text = text[:start] + new + text[end:]
        return text


def restore_file(path, options, sweeper, out_dir, check_cancel=lambda: None):
    cls = pipeline.handler_class(path)
    result = pipeline.FileResult(path, status=pipeline.FAILED)
    if cls is None or "pseudo" not in cls.allowed_methods:
        result.status = pipeline.SKIPPED
        result.warnings.append(NO_PDF)
        return result
    result.format = cls.format_name
    handler = cls(path, replace(options, clean_doc_info=False))
    handler.check_cancel = check_cancel
    temporary = None
    try:
        document = handler.extract()
        detections = handler.dedupe([
            Detection(unit.id, a, b, type_, HIGH, "대응표", unit.text[a:b],
                      replacement=new, method="pseudo")
            for unit in document.units.values()
            for (a, b, new, _), (_, _, type_) in zip(sweeper.spans(unit.text),
                                                     sweeper.find(unit.text))])
        if not detections and not any(sweeper.find(t) for t in cls.strings(path, handler.options)):
            result.status = pipeline.SKIPPED
            result.warnings.append(NO_MATCH)
            return result
        os.makedirs(out_dir, exist_ok=True)
        stem, extension = os.path.splitext(os.path.basename(path))
        temporary = temporary_path(out_dir, extension)
        handler.apply(detections, sweeper)
        check_cancel()
        handler.save(temporary)
        check_cancel()
        output = unique_path(out_dir, stem + SUFFIX, extension)
        os.rename(temporary, output)
        result.output, result.status = output, RESTORED
        result.warnings += handler.warnings
        result.items = [pipeline.ReportItem("", d.type, "pseudo", HIGH) for d in detections]
    except Cancelled:
        result.status = pipeline.CANCELLED
    except Exception as error:
        result.warnings.append(pipeline._error_text(error))
    finally:
        handler.close()
        if temporary and os.path.exists(temporary):
            os.remove(temporary)
    return result


class RestoreJob:
    """run() 은 작업 스레드에서, cancel() 은 어느 스레드에서나 부릅니다."""

    def __init__(self, paths, entries, options, out_dir):
        self.paths, self.entries = list(paths), entries
        self.options, self.out_dir = options, out_dir
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def _check(self):
        if self.cancelled:
            raise Cancelled()

    def run(self, progress=lambda *a: None):
        """(결과 목록, 되돌리지 못하는 값의 수)"""
        found, bad = table(self.entries)
        sweeper = RestoreSweeper(found, bad)
        results, total = [], len(self.paths)
        for index, path in enumerate(self.paths):
            if self.cancelled:
                results.append(pipeline.FileResult(path, status=pipeline.CANCELLED))
            else:
                progress("save", index, total, path, None)
                results.append(restore_file(path, self.options, sweeper, self.out_dir, self._check))
            progress("save", index + 1, total, path, results[-1])
        return results, len(bad)


def restore_files(paths, entries, options, out_dir):
    return RestoreJob(paths, entries, options, out_dir).run()
