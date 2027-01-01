"""대응표로 가명을 원문으로 되돌립니다. (엑셀·한글)"""
import os
import re
from dataclasses import replace

from core import pipeline
from core.detectors.propagate import _trie_pattern
from core.model import HIGH, Detection
from core.output import temporary_path, unique_path
from core.patterns_util import parse_date

SUFFIX = "_원문"
RESTORED = "되돌림"
NO_MATCH = "대응표와 맞는 가명이 없습니다."
NO_PDF = "PDF는 되돌릴 수 없습니다."


def table(entries):
    """(대체값 -> (원문, 유형), 되돌리지 못하는 값의 수)"""
    found, bad = {}, set()
    for type_, original, new in entries:
        if (set(new) & {"■", "○", "*"} or type_ == "quasi" or len(new.strip()) < 2
                or (type_ == "birth" and parse_date(new) is None)):
            bad.add(new)
        elif new != original:
            if found.setdefault(new, (original, type_))[0] != original:
                bad.add(new)
    for new in bad:
        found.pop(new, None)
    return found, len(bad)


class RestoreSweeper:
    """저장 처리기가 쓰는 Sweeper 와 같은 모양. 가명을 찾아 원문으로 바꿉니다."""

    def __init__(self, found):
        self.found = found
        digits = [w for w in found if w[0].isdigit()]
        short = [w for w in found if re.fullmatch("[가-힣]{2}", w)]
        rest = [w for w in found if w not in set(digits) | set(short)]
        self.patterns = [re.compile(before + _trie_pattern(words) + after)
                         for words, before, after in ((digits, r"(?<!\d)", r"(?!\d)"),
                                                      (short, "(?<![가-힣])", ""),
                                                      (rest, "", "")) if words]

    def find(self, text):
        hits = [(m.start(), m.end(), self.found[m.group()][1])
                for pattern in self.patterns for m in pattern.finditer(text or "")]
        result, last = [], 0
        for start, end, type_ in sorted(hits, key=lambda h: (h[0], -h[1])):
            if start >= last:
                result.append((start, end, type_))
                last = end
        return result

    def spans(self, text):
        return [(a, b, self.found[text[a:b]][0], "pseudo") for a, b, _ in self.find(text)]

    def text(self, text):
        for start, end, new, _ in reversed(self.spans(text)):
            text = text[:start] + new + text[end:]
        return text


def restore_file(path, options, sweeper, out_dir):
    cls = pipeline.handler_class(path)
    result = pipeline.FileResult(path, status=pipeline.FAILED)
    if cls is None or "pseudo" not in cls.allowed_methods:
        result.status = pipeline.SKIPPED
        result.warnings.append(NO_PDF)
        return result
    result.format = cls.format_name
    handler = cls(path, replace(options, clean_doc_info=False))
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
        handler.save(temporary)
        output = unique_path(out_dir, stem + SUFFIX, extension)
        os.rename(temporary, output)
        result.output, result.status = output, RESTORED
        result.items = [pipeline.ReportItem("", d.type, "pseudo", HIGH) for d in detections]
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

    def run(self, progress=lambda *a: None):
        """(결과 목록, 되돌리지 못하는 값의 수)"""
        found, skipped = table(self.entries)
        sweeper = RestoreSweeper(found)
        results, total = [], len(self.paths)
        for index, path in enumerate(self.paths):
            if self.cancelled:
                break
            progress("save", index, total, path, None)
            results.append(restore_file(path, self.options, sweeper, self.out_dir))
            progress("save", index + 1, total, path, results[-1])
        return results, skipped


def restore_files(paths, entries, options, out_dir):
    return RestoreJob(paths, entries, options, out_dir).run()
