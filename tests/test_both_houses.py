"""A job is held until its own tests pass on what each running window has (real git repos)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from divineos.core import both_houses as bh


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _save(repo: Path, name: str, text: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    _git(repo, "add", name)
    _git(repo, "commit", "-qm", name)


TEST = "from thing import VALUE\n\n\ndef test_value():\n    assert VALUE == 2\n"


@pytest.fixture
def world(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path / "shared"))
    source = tmp_path / "source"
    subprocess.run(["git", "init", "-q", "-b", "main", str(source)], check=True)
    _git(source, "config", "user.email", "t@example.com")
    _git(source, "config", "user.name", "t")
    _save(source, "src/thing.py", "VALUE = 1\n")
    houses = {}
    for seat in ("aether", "aria"):
        house = tmp_path / seat
        subprocess.run(["git", "clone", "-q", str(source), str(house)], check=True)
        _git(house, "config", "user.email", "t@example.com")
        _git(house, "config", "user.name", "t")
        houses[seat] = house
    _git(source, "checkout", "-qb", "job")
    _save(source, "src/thing.py", "VALUE = 2\n")
    _save(source, "tests/test_thing.py", TEST)
    return source, houses


def _hold(source: Path) -> str:
    return bh.hold(source, "job", base="main")


def test_no_window_recorded_is_never_a_pass(world):
    assert "has not recorded" in _hold(world[0])


def test_held_until_both_windows_run_it_however_it_got_there(world):
    source, houses = world
    for seat, house in houses.items():
        assert bh.record_house(house, seat)
    _save(houses["aether"], "src/thing.py", "VALUE = 2  # settled by hand\n")
    why = _hold(source)
    assert "aria's window" in why and "aether's window" not in why
    _save(houses["aria"], "src/thing.py", "VALUE = 2\n")
    assert _hold(source) == ""


def test_unsaved_changes_in_a_window_are_said(world):
    source, houses = world
    for seat, house in houses.items():
        bh.record_house(house, seat)
    (houses["aria"] / "src" / "thing.py").write_text("VALUE = 2\n", encoding="utf-8")
    assert "unsaved changes" in _hold(source)


def test_code_with_no_test_is_held_and_documents_are_not(world):
    source, _ = world
    _git(source, "checkout", "-qb", "bare", "main")
    _save(source, "src/thing.py", "VALUE = 3\n")
    assert "brings no test" in bh.hold(source, "bare", base="main")
    _git(source, "checkout", "-qb", "words", "main")
    _save(source, "docs/note.md", "a note\n")
    assert bh.hold(source, "words", base="main") == ""


def test_a_work_copy_is_not_a_running_house(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path / "shared"))
    (tmp_path / "copy").mkdir()
    (tmp_path / "copy" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    assert not bh.record_house(tmp_path / "copy", "aether")
