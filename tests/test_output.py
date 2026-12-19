import os
import subprocess
import sys
from unittest.mock import Mock

from core.output import clean_leftovers, temporary_path, unique_path


def test_unique_path_adds_number(tmp_path):
    (tmp_path / "a.xlsx").write_bytes(b"x")
    assert unique_path(str(tmp_path), "a", ".xlsx") == os.path.join(str(tmp_path), "a(2).xlsx")


def test_temporary_path_carries_process_number(tmp_path):
    name = os.path.basename(temporary_path(str(tmp_path), ".pdf"))
    assert name == f"~작업중_{os.getpid()}.pdf"


def test_leftovers_of_dead_processes_are_removed(tmp_path):
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    dead = tmp_path / f"~작업중_{process.pid}.xlsx"
    numbered = tmp_path / f"~작업중_{process.pid}(2).pdf"
    mine = tmp_path / f"~작업중_{os.getpid()}.hwpx"
    others = [tmp_path / n for n in ("~작업중_abc.xlsx", f"~작업중_{process.pid}.docx", "a.xlsx")]
    for path in (dead, numbered, mine, *others):
        path.write_bytes(b"x")
    assert clean_leftovers(str(tmp_path)) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(p.name for p in (mine, *others))


def test_missing_folder_and_locked_file_are_ignored(tmp_path, monkeypatch):
    assert clean_leftovers(str(tmp_path / "none")) == 0
    (tmp_path / "~작업중_999999.xlsx").write_bytes(b"x")
    monkeypatch.setattr(os, "remove", Mock(side_effect=PermissionError))
    assert clean_leftovers(str(tmp_path)) == 0
