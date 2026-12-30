"""The bare-letter Stop check lives in the module now (Dad 2026-11-17: a hook only points at the OS).

These carry the ten cases of `test_a_bare_letter_is_stamped_at_stop.py` to module level, case for case, with an
injected stamper standing in for the real one, so the loop, the placed check and the block decision are what is under
test. The old file still runs the real shell and stays as the pin on the call itself.
"""

import subprocess

from divineos.core import letter_stamping

OLD = "aether-to-aria-2026-09-03-an-old-bare-letter.md"
NEW = "aether-to-aria-2026-10-19-a-new-bare-letter.md"
NOTICED = "aether-to-aria-2026-10-19-already-announced-itself.md"
BOARD = "aether-to-andrew-volley-board.md"


def _git(project, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=project,
        check=True,
        capture_output=True,
    )


def _project(tmp_path):
    project = tmp_path / "project"
    letters = project / "family" / "letters"
    letters.mkdir(parents=True)
    (letters / OLD).write_text("# an old letter, bare, already committed\n", encoding="utf-8")
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "history")
    return project


def _ok_stamper(path, shared):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n— the thread so far —\n")
    return "mirrored"


def _failing_stamper(path, shared):
    return "crashed: stamp: boom"


def _check(project, tmp_path, stamp=_ok_stamper):
    return letter_stamping.stop_check(project, tmp_path / "shared", stamp=stamp)


def test_a_new_bare_letter_is_stamped_and_named(tmp_path):
    project = _project(tmp_path)
    (project / "family" / "letters" / NEW).write_text("# new\n\nBody.\n", encoding="utf-8")
    stamped, failed = _check(project, tmp_path)
    assert stamped == [NEW] and failed == []
    assert "the thread so far" in (project / "family" / "letters" / NEW).read_text(encoding="utf-8")


def test_a_clean_turn_returns_nothing(tmp_path):
    project = _project(tmp_path)
    assert _check(project, tmp_path) == ([], [])


def test_old_committed_history_is_never_reached_back_into(tmp_path):
    project = _project(tmp_path)
    before = (project / "family" / "letters" / OLD).read_text(encoding="utf-8")
    _check(project, tmp_path)
    assert (project / "family" / "letters" / OLD).read_text(encoding="utf-8") == before


def test_a_letter_that_already_announced_itself_is_left_alone(tmp_path):
    project = _project(tmp_path)
    body = "# x\n\n— the thread could not be counted —\n"
    (project / "family" / "letters" / NOTICED).write_text(body, encoding="utf-8")
    assert _check(project, tmp_path) == ([], [])
    assert (project / "family" / "letters" / NOTICED).read_text(encoding="utf-8") == body


def test_a_letter_that_only_talks_about_the_thread_is_still_stamped(tmp_path):
    project = _project(tmp_path)
    body = (
        'The footer ends with the line "— the thread so far —" and sometimes '
        '"— the thread could not be counted —" instead.\n'
    )
    (project / "family" / "letters" / NEW).write_text(body, encoding="utf-8")
    stamped, failed = _check(project, tmp_path)
    assert stamped == [NEW] and failed == []


def test_a_letter_with_windows_line_endings_that_carries_the_block_is_left_alone(tmp_path):
    project = _project(tmp_path)
    body = "# x\r\n\r\n— the thread so far —\r\n\r\nThis is letter 1.\r\n"
    path = project / "family" / "letters" / NEW
    path.write_bytes(body.encode("utf-8"))
    assert _check(project, tmp_path) == ([], [])
    assert path.read_bytes() == body.encode("utf-8")


def test_a_file_that_is_not_a_dated_letter_is_ignored(tmp_path):
    project = _project(tmp_path)
    (project / "family" / "letters" / BOARD).write_text("# board\n", encoding="utf-8")
    assert _check(project, tmp_path) == ([], [])


def test_a_letter_that_cannot_be_stamped_is_failed_with_its_reason(tmp_path):
    project = _project(tmp_path)
    (project / "family" / "letters" / NEW).write_text("# new\n", encoding="utf-8")
    stamped, failed = _check(project, tmp_path, stamp=_failing_stamper)
    assert stamped == [] and failed == [(NEW, "crashed: stamp: boom")]


def test_a_letter_stamped_but_whose_copy_crashed_is_failed_not_clean(tmp_path):
    """Hawking: the old check read the marker alone, so a letter that was stamped but never copied passed."""
    project = _project(tmp_path)
    (project / "family" / "letters" / NEW).write_text("# new\n", encoding="utf-8")

    def stamped_but_not_copied(path, shared):
        _ok_stamper(path, shared)
        return "crashed: copy: disk full"

    stamped, failed = _check(project, tmp_path, stamp=stamped_but_not_copied)
    assert stamped == [] and failed == [(NEW, "crashed: copy: disk full")]


def test_is_placed_wants_the_marker_as_a_line_of_its_own():
    assert letter_stamping.is_placed("x\n— the thread so far —\ny")
    assert letter_stamping.is_placed("x\r\n— the thread could not be counted —\r\n")
    assert not letter_stamping.is_placed('prose about "— the thread so far —" inline')


def test_main_stop_blocks_with_the_reason_and_stays_quiet_when_clean(tmp_path, monkeypatch, capsys):
    project = _project(tmp_path)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home" / ".divineos-shared" / "letters").mkdir(parents=True)
    assert letter_stamping.main_stop() == 0
    assert capsys.readouterr().out == ""
    (project / "family" / "letters" / NEW).write_text("# new\n", encoding="utf-8")
    monkeypatch.setattr(letter_stamping, "stamp_and_mirror", _failing_stamper)
    assert letter_stamping.main_stop() == 2
    err = capsys.readouterr().err
    assert NEW in err and "COULD NOT STAMP" in err and "boom" in err
