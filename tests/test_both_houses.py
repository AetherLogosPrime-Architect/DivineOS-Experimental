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


def test_a_jobs_tests_cannot_write_into_a_real_home(world, tmp_path, monkeypatch):
    source, houses = world
    live = tmp_path / "live"
    live.mkdir()
    monkeypatch.setenv("HOME", str(live))
    monkeypatch.setenv("USERPROFILE", str(live))
    _save(
        source,
        "tests/test_thing.py",
        "from pathlib import Path\n\nfrom thing import VALUE\n\n\ndef test_writes_home():\n"
        "    (Path.home() / 'stray.txt').write_text('x')\n    assert VALUE == 2\n",
    )
    for seat, house in houses.items():
        _save(house, "src/thing.py", "VALUE = 2\n")
        bh.record_house(house, seat)
    assert _hold(source) == ""
    assert not (live / "stray.txt").exists()


def test_unsaved_changes_in_a_window_are_said(world):
    source, houses = world
    for seat, house in houses.items():
        bh.record_house(house, seat)
    (houses["aria"] / "src" / "thing.py").write_text("VALUE = 2\n", encoding="utf-8")
    assert "unsaved changes" in _hold(source)


def test_a_rewritten_record_file_is_not_an_unsaved_window(world):
    source, houses = world
    _git(source, "checkout", "-q", "main")
    _save(source, "docs/record.md", "one\n")
    _git(source, "checkout", "-q", "job")
    for seat, house in houses.items():
        _git(house, "pull", "-q")
        _save(house, "src/thing.py", "VALUE = 2\n")
        (house / "docs" / "record.md").write_text("rewritten by sleep\n", encoding="utf-8")
        bh.record_house(house, seat)
    assert _hold(source) == ""


def test_a_run_that_only_skips_is_not_a_pass(world):
    source, houses = world
    _save(
        source,
        "tests/test_thing.py",
        "import pytest\n\n\n@pytest.mark.skip\ndef test_value():\n    pass\n",
    )
    for seat, house in houses.items():
        bh.record_house(house, seat)
    assert "nothing can show it" in _hold(source)


def test_a_house_wide_test_already_red_does_not_refuse_the_job(world):
    """931 only added a line to whole-tree tests that were failing before (Aletheia)."""
    source, houses = world
    _save(source, "tests/test_house_wide.py", "def test_already_red():\n    assert False\n")
    for seat, house in houses.items():
        _save(house, "src/thing.py", "VALUE = 2\n")
        bh.record_house(house, seat)
    assert _hold(source) == ""


def test_a_census_the_job_did_not_write_is_not_asked_of_a_window(world):
    """Aria: a window that differs from main fails a house-wide count whatever the job does."""
    source, houses = world
    census = (
        "from pathlib import Path\n\nKNOWN = ['thing.py']\n\n\ndef test_census():\n"
        "    assert sorted(p.name for p in Path('src').glob('*.py')) == KNOWN\n"
    )
    _git(source, "checkout", "-q", "main")
    _save(source, "tests/test_census.py", census)
    _git(source, "checkout", "-q", "job")
    _git(source, "merge", "-q", "--no-edit", "main")
    _save(source, "src/more.py", "")
    _save(source, "tests/test_census.py", census.replace("['thing.py']", "['more.py', 'thing.py']"))
    for seat, house in houses.items():
        _save(house, "src/thing.py", "VALUE = 2\n")
        bh.record_house(house, seat)
    assert _hold(source) == ""


def test_a_test_that_passes_without_the_job_is_not_asked_of_a_window(world):
    """The job's own test, green on main too, shows nothing about a window."""
    source, houses = world
    _save(
        source,
        "tests/test_thing.py",
        TEST + "\n\ndef test_no_extra():\n    from pathlib import Path\n\n"
        "    assert not Path('src/extra.py').exists()\n",
    )
    for seat, house in houses.items():
        _save(house, "src/thing.py", "VALUE = 2\n")
        _save(house, "src/extra.py", "")
        bh.record_house(house, seat)
    assert _hold(source) == ""


def test_what_cannot_be_looked_at_is_held(world):
    source, houses = world
    for seat, house in houses.items():
        _save(house, "src/thing.py", "VALUE = 2\n")
        bh.record_house(house, seat)
    assert bh.hold(source, "no-such-job", base="main").startswith("could not look")
    (houses["aria"] / ".git" / "index").write_bytes(b"not an index")
    assert "aria's window: could not look" in _hold(source)


def test_a_list_the_guards_read_is_not_a_document(world):
    source, _ = world
    _git(source, "checkout", "-qb", "list", "main")
    _save(source, "scripts/guardrail_files.txt", "src/thing.py\n")
    assert "brings no test" in bh.hold(source, "list", base="main")


def test_code_with_no_test_is_held_and_documents_are_not(world):
    source, _ = world
    _git(source, "checkout", "-qb", "bare", "main")
    _save(source, "src/thing.py", "VALUE = 3\n")
    assert "brings no test" in bh.hold(source, "bare", base="main")
    _git(source, "checkout", "-qb", "words", "main")
    _save(source, "docs/note.md", "a note\n")
    assert bh.hold(source, "words", base="main") == ""


@pytest.mark.parametrize(
    ("changed", "passes"),
    [
        (["tests/test_slow.py", "docs/note.md"], True),
        (["tests/test_slow.py", "src/thing.py"], False),
        (["tests/test_slow.py", "src/persona.md"], False),
        (["tests/test_slow.py", ".claude/settings.json"], False),
    ],
)
def test_only_tests_and_outside_documents_run_nowhere(world, changed, passes):
    """957 gave two slow tests more time; no test of it can fail without it."""
    source, houses = world
    _git(source, "checkout", "-qb", "slow", "main")
    for name in changed:
        _save(source, name, "def test_ok():\n    pass\n" if name.endswith(".py") else "x\n")
    for seat, house in houses.items():
        bh.record_house(house, seat)
    assert (bh.hold(source, "slow", base="main") == "") is passes


def test_code_moved_into_tests_is_still_held(world):
    source, houses = world
    _git(source, "checkout", "-qb", "moved", "main")
    (source / "tests").mkdir(exist_ok=True)
    _git(source, "mv", "src/thing.py", "tests/thing.py")
    _git(source, "commit", "-qm", "moved")
    for seat, house in houses.items():
        bh.record_house(house, seat)
    assert bh.hold(source, "moved", base="main") != ""


def test_a_work_copy_is_not_a_running_house(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path / "shared"))
    (tmp_path / "copy").mkdir()
    (tmp_path / "copy" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    assert not bh.record_house(tmp_path / "copy", "aether")
