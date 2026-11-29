"""data 폴더의 사전 파일 읽기."""
import json
import os
import sys
from functools import lru_cache

from core.normalize import normalize_label


def data_dir():
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "data")


def _read(name):
    with open(os.path.join(data_dir(), name), "r", encoding="utf-8-sig") as f:
        return f.read()


def _lines(name):
    return [line.strip() for line in _read(name).splitlines()
            if line.strip() and not line.startswith("#")]


@lru_cache(maxsize=None)
def labels():
    return json.loads(_read("labels.json"))


@lru_cache(maxsize=None)
def label_types():
    """정규화한 라벨 -> 유형."""
    return {normalize_label(word): type_
            for type_, words in labels()["labels"].items() for word in words}


@lru_cache(maxsize=None)
def label_set(key):
    return frozenset(normalize_label(word) for word in labels()[key])


@lru_cache(maxsize=None)
def stopwords():
    return frozenset(json.loads(_read("stopwords.json"))["values"])


@lru_cache(maxsize=None)
def titles():
    return frozenset(json.loads(_read("stopwords.json"))["titles"])


@lru_cache(maxsize=None)
def common_words():
    return frozenset(word for line in _lines("common_words.txt") for word in line.split())


@lru_cache(maxsize=None)
def surnames():
    """성씨 -> 상대 빈도."""
    result = {}
    for line in _lines("surnames.txt"):
        name, weight = line.split()
        result[name] = int(weight)
    return result


@lru_cache(maxsize=None)
def given_syllables():
    result = {}
    for line in _lines("given_syllables.txt"):
        key, *syllables = line.split()
        result[key] = syllables
    return result


@lru_cache(maxsize=None)
def regions():
    return json.loads(_read("sido_sigungu.json"))


def has_surname(name):
    return name[:1] in surnames() or name[:2] in surnames()
