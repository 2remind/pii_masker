"""저장한 값이 미리 본 값과 같고, 대응표로 되돌리면 원본과 같은지 여러 자료로 확인합니다."""
import random

import openpyxl
import pytest

import factory
from core.job import BatchJob, list_review
from core.model import Options
from core.replacer import Replacer
from core.restore import RESTORED, restore_files

pytestmark = pytest.mark.real_default


def book(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)
    return str(path)


def column(path, index=0):
    return [row[index].value for row in openpyxl.load_workbook(path).active.iter_rows(min_row=2)]


def run(tmp_path, tables, options=None, replacer=None, seed=3, **kwargs):
    """(결과 목록, 대응표, 미리 본 값). tables: 파일마다 [머리글, 값, …]"""
    options = options or Options()
    paths = [book(tmp_path / f"{i}.xlsx", [[v] for v in rows]) for i, rows in enumerate(tables)]
    seen = {}

    def ask(reviews, number):
        for review in reviews:
            for group in review.groups:
                seen[review.job.result.path, group.value] = review.new_text(group)
        return True

    results, used = BatchJob(paths, options, str(tmp_path / "out"), review=list_review(ask),
                             replacer=replacer or Replacer(options, seed=seed), **kwargs).run()
    assert all(r.output for r in results), [r.warnings for r in results]
    for result, rows in zip(results, tables):
        for value, saved in zip(rows[1:], column(result.output)):
            assert seen.get((result.path, value), saved) == saved
    return results, used.mapping(), seen


def restored(tmp_path, results, mapping):
    back, skipped = restore_files([r.output for r in results], mapping, Options(),
                                  str(tmp_path / "back"))
    assert all(r.status == RESTORED for r in back), [r.warnings for r in back]
    return [column(r.output) for r in back], skipped


def names(count, short, seed):
    rng = random.Random(seed)
    sur, mid, end = "김이박최정강조윤장임한오서신권", "민서지도예주현수영은", "준윤서연우아원현호진"
    made = set()
    while len(made) < count:
        made.add(rng.choice(sur) + rng.choice(mid) + (rng.choice(end) if len(made) >= short else ""))
    return sorted(made)


@pytest.mark.parametrize("seed", range(6))
def test_many_names_with_two_letter_names(tmp_path, seed):
    table = ["성명", *names(150, 15, seed)]
    results, mapping, _ = run(tmp_path, [table], seed=seed)
    assert restored(tmp_path, results, mapping) == ([table[1:]], 0)


def test_birthdays_are_restored_once(tmp_path):
    days = [f"2010-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 26)]
    rows = [["성명", "생년월일"], *map(list, zip(names(300, 0, 1), days))]
    results, used = BatchJob([book(tmp_path / "a.xlsx", rows)], Options(),
                             str(tmp_path / "out")).run()
    assert not [(a, b) for a, b in zip(days, column(results[0].output, 1)) if a == b]
    back, skipped = restore_files([results[0].output], used.mapping(), Options(), str(tmp_path / "b"))
    assert column(back[0].output, 1) == days and skipped == 0


def test_addresses_in_one_district(tmp_path):
    table = ["주소", *(f"충청북도 청주시 상당구 상당로 {n}" for n in range(1, 801))]
    results, mapping, _ = run(tmp_path, [table])
    assert restored(tmp_path, results, mapping) == ([table[1:]], 0)


def test_student_numbers(tmp_path):
    rng = random.Random(1)
    table = ["학번", *(str(n) for n in rng.sample(range(100000, 999999), 1500))]
    results, mapping, _ = run(tmp_path, [table], Options(enabled={"idnum"}))
    assert restored(tmp_path, results, mapping) == ([table[1:]], 0)


def test_english_names_get_different_pseudonyms(tmp_path):
    replacer = Replacer(Options(), seed=1)
    made = [replacer.replace("name", f"{a} {b}", "pseudo") for a in "ABCDEF" for b in "KLMNO"]
    assert len(set(made)) == 30


def test_later_batch_with_a_colliding_real_name(tmp_path):
    first = run(tmp_path, [["성명", "홍길동"]])[2]
    taken = next(iter(first.values()))
    results, mapping, _ = run(tmp_path, [["성명", "홍길동"], ["성명", taken, "홍길동", "한지민"]],
                              unit_limit=1)
    back, _ = restored(tmp_path, results[1:], mapping)
    assert back == [[taken, "홍길동", "한지민"]]


def test_spaced_name_survives_a_loaded_table(tmp_path):
    table = ["성명", "홍길동", "홍 길 동"]
    results, mapping, _ = run(tmp_path, [table])
    again = Replacer(Options())
    again.load(mapping)
    second = run(tmp_path, [table], replacer=again)
    assert column(second[0][0].output) == column(results[0].output)
    assert restored(tmp_path, second[0], second[1])[0] == [table[1:]]


def test_region_only_address_is_kept_and_saved(tmp_path):
    table = ["주소", "충청북도 청주시", "충청북도 청주시 상당구 상당로 82"]
    results, _, _ = run(tmp_path, [table])
    assert column(results[0].output)[0] == "충청북도 청주시"
    run(tmp_path, [table], Options(keep_region=False))


def test_chained_dictionary_words_are_not_replaced_twice():
    words = Replacer(Options(add_words=["가온초=나래초", "나래초=다솜초", "한빛=한빛초"])).words
    assert words == {"나래초": "다솜초"}


def test_loaded_phone_of_another_length_leaks_nothing():
    replacer = Replacer(Options(), seed=1)
    replacer.load([("phone", "010-1234-5678", "1577-0000"), ("name", "홍길동", "김하"),
                   ("ip", "10.1.1.1", "192.0.2.1")])
    assert "678" not in replacer.replace("phone", "01012345678", "pseudo")[-3:]
    assert len(replacer.replace("name", "길동", "pseudo")) == 2
    assert replacer.replace("ip", "10.1.1.2", "pseudo") != "192.0.2.1"


def test_given_name_follows_an_edited_full_name():
    replacer = Replacer(Options(), seed=1)
    replacer.replace("name", "홍길동", "pseudo")
    replacer.overrides["name", "홍길동"] = "김하늘"
    assert replacer.replace("name", "길동", "pseudo") == "하늘"


def test_plain_dictionary_word_is_not_counted_as_failure(tmp_path):
    results, _, _ = run(tmp_path, [["안내", "가온고 행사"]], Options(add_words=["가온고"]))
    assert results[0].status == "완료"


def test_ambiguous_value_is_left_whole(tmp_path):
    path = book(tmp_path / "a.xlsx", [["주소"], ["가람로 12"], ["가람로 1"]])
    entries = [("address", "상당로 1", "가람로 1"), ("address", "중앙로 5", "가람로 12"),
               ("address", "중앙로 6", "가람로 12")]
    results, skipped = restore_files([path], entries, Options(), str(tmp_path / "back"))
    assert column(results[0].output) == ["가람로 12", "상당로 1"] and skipped == 1


def test_everything_in_the_factory_files_comes_back(tmp_path):
    for make, name in ((factory.make_xlsx, "a.xlsx"), (factory.make_hwpx, "a.hwpx")):
        source = make(str(tmp_path / name))
        results, used = BatchJob([source], Options(), str(tmp_path / "out")).run()
        text = factory.zip_text(results[0].output)
        assert not [v for v in factory.ORIGINALS if v in text]
        assert not [c for c in text if ord(c) >= 0x100000]
        back, _ = restore_files([results[0].output], used.mapping(), Options(), str(tmp_path / "b"))
        assert factory.NAME1 in factory.zip_text(back[0].output)
