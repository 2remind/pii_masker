import collections

from evaluation import holdout
from evaluation.corpus import build, check


def test_corpus_has_enough_documents_and_correct_answers(tmp_path):
    sheets = build(str(tmp_path), with_excel=False)    # 엑셀 없이도 확인할 수 있는 부분
    formats = collections.Counter(s.filename.rsplit(".", 1)[1] for s in sheets)
    assert formats["xlsx"] >= 10 and formats["hwpx"] >= 10 and formats["pdf"] >= 8
    assert check(str(tmp_path)) == {}


def test_corpus_is_reproducible(tmp_path):
    first = build(str(tmp_path / "a"), with_excel=False)
    second = build(str(tmp_path / "b"), with_excel=False)
    assert [s.items for s in first] == [s.items for s in second]


def test_holdout_documents_have_correct_answers(tmp_path):
    sheets = build(str(tmp_path), holdout.SEED, with_excel=False, forms=holdout.FORMS)
    formats = collections.Counter(s.filename.rsplit(".", 1)[1] for s in sheets)
    assert formats == {"xlsx": 8, "hwpx": 8, "pdf": 4}
    assert check(str(tmp_path)) == {}
