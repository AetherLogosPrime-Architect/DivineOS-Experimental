"""A key is not spent by a push that never lands. See core/bypass_key.py.

Dad, 2026-11-15: *"a failed bypass should never waste your key"*. The gate spends the key at CHECK time,
before the push runs, so a push that then fails for another reason (a remote that did not exist yet, a
second check inside git's pre-push hook) cost the key twice in one afternoon. The refund asks the remote
itself whether what was pushed landed, never the exit code (correction #227: a trailing echo's zero was
read as git's), and refunds only on a clear "no" for EVERY named ref. Everything else stays spent: could
not tell must never mint a key (walk-5195f6e0680e).

These run on real git repositories, a real bare repo as the remote. The severe cases come first: a push
that LANDED must keep the key spent, and so must every case where the answer is not clear.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from divineos.core import bypass_key as bk

GATE = "check-branch-on-push"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    ).stdout.strip()


def _pin_this_ledger(monkeypatch) -> None:
    import sqlite3

    from divineos.core._ledger_base import _get_db_path
    from divineos.core.ledger import log_event

    log_event("USER_INPUT", "user", {"content": "genesis for this test"}, validate=False)
    with sqlite3.connect(str(_get_db_path())) as conn:
        first = conn.execute(
            "SELECT chain_hash FROM system_events ORDER BY rowid LIMIT 1"
        ).fetchone()
    monkeypatch.setattr(bk, "GENESIS_BY_SEAT", {"this-test-seat": first[0]})


@pytest.fixture
def world(tmp_path: Path, monkeypatch) -> dict:
    """A work repo with one commit and a real bare repo as its remote `origin`."""
    # Run inside a git hook (a commit or a push), the process inherits the hook's git environment, and every git
    # command below would then act on the REAL repository: on 2026-12-12 it committed a stray a.txt into the
    # branch under test and flipped core.bare on the shared repository. Strip it before any repository is made.
    for name in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_COMMON_DIR",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_PREFIX",
        "GIT_NAMESPACE",
        "GIT_QUARANTINE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)
    _pin_this_ledger(monkeypatch)
    bare = tmp_path / "remote.git"
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    _git(work, "config", "user.email", "t@t")
    _git(work, "config", "user.name", "t")
    (work / "a.txt").write_text("one", encoding="utf-8")
    _git(work, "add", "a.txt")
    _git(work, "commit", "-q", "-m", "one")
    _git(work, "remote", "add", "origin", str(bare))
    # A spend writes down the commit each named ref carries, resolved where the push runs.
    monkeypatch.chdir(work)
    return {"work": work, "bare": bare, "sha": _git(work, "rev-parse", "HEAD")}


def _spend(command: str, at: float = 100.0) -> None:
    bk.spend(GATE, command[command.find("git push") :], now=at)
    assert not bk.status().held


def test_a_push_that_did_not_land_gives_the_key_back(world) -> None:
    """The refused push: the remote never received the branch."""
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)  # the gate spent it; then something stopped the push
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded", result
    assert bk.status().held, "the key is back"
    assert bk.status().last_reissue.get("refund"), "and the record says it was a refund"


def test_a_push_that_landed_keeps_the_key_spent(world) -> None:
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/backup/x")
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0) == "landed"
    assert not bk.status().held


def test_a_refund_happens_at_most_once_per_spend(world) -> None:
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0) == "refunded"
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=111.0) == "no-spend"


def test_two_refs_with_one_landed_keeps_the_key_spent(world) -> None:
    command = "git push origin HEAD:refs/heads/a HEAD:refs/heads/b"
    _spend(command)
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/a")
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "landed", "ANYTHING landed means the key was used"
    assert not bk.status().held


def test_everything_up_to_date_keeps_the_key_spent(world) -> None:
    """The remote already holds the sha, so the answer is 'landed'; a no-op is not a failure."""
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/backup/x")
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0) == "landed"
    assert not bk.status().held


def test_a_remote_that_does_not_answer_returns_the_key_once_on_doubt(world) -> None:
    """Dad, 2026-11-15: an unclear answer must return the key too, "so you can try something else,
    otherwise you are stuck in the same boat.. no key and no answers". The remote path is gone."""
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    shutil.rmtree(world["bare"])
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded-on-doubt", result
    assert bk.status().held
    assert bk.status().last_reissue.get("on_doubt") is True, "a doubt refund says it was one"


def test_a_second_doubt_without_a_repair_between_does_not_return_the_key(world) -> None:
    """The guard that makes Dad's rule safe: a bare push that LANDED reads as unclear, so doubt alone
    must not be free forever. One doubt refund per unrepaired lock; the next waits for a merged fix."""
    command = "git push"
    _spend(command)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
        == "refunded-on-doubt"
    )
    bk.spend(GATE, command, now=120.0)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=130.0)
        == "could-not-tell"
    )
    assert not bk.status().held


def test_a_repair_resets_the_doubt_refund(world) -> None:
    command = "git push"
    _spend(command)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
        == "refunded-on-doubt"
    )
    bk.spend(GATE, command, now=120.0)
    bk._log(bk.RETURNED, {"gate": GATE, "fingerprint": command, "repaired": "a merged fix"})
    bk.spend(GATE, command, now=130.0)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=140.0)
        == "refunded-on-doubt"
    )


def test_a_clear_no_does_not_use_up_the_doubt_refund(world) -> None:
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0) == "refunded"
    bk.spend(GATE, "git push", now=120.0)
    assert (
        bk.refund_if_not_landed(GATE, "git push", cwd=str(world["work"]), now=130.0)
        == "refunded-on-doubt"
    )


def test_a_clear_yes_is_never_refunded_on_doubt(world) -> None:
    """A landed ref beside an unclear one is still LANDED: doubt is for when nothing is known to have landed."""
    command = "git push origin HEAD:refs/heads/a HEAD"
    _spend(command)
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/a")
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "landed", result
    assert not bk.status().held


def test_a_remote_that_was_never_added_is_a_clear_no(world) -> None:
    """The first of today's two lost keys: the push named a remote that did not exist yet. A bare name
    that is not a configured remote cannot have received anything, so the key comes back."""
    command = "git push vault HEAD:refs/heads/backup/x"
    _spend(command)
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded", result
    assert bk.status().held


def test_a_url_or_path_that_cannot_be_asked_is_doubt_not_a_clear_no(world, tmp_path: Path) -> None:
    """A url or a path is not a configured remote name, so 'no such remote' proves nothing about it:
    it is doubt, and doubt returns the key once."""
    command = f"git push {tmp_path / 'nowhere.git'} HEAD:refs/heads/backup/x"
    _spend(command)
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded-on-doubt", result
    assert bk.status().held


@pytest.mark.parametrize(
    "command",
    [
        "git push",
        "git push origin",
        "git push --all origin",
        "git push origin HEAD",
        "git push origin :refs/heads/gone",
        "git push origin --delete gone",
    ],
)
def test_a_push_that_names_no_clear_ref_is_doubt_and_returns_the_key_once(
    world, command: str
) -> None:
    _spend(command)
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded-on-doubt", result
    assert bk.status().held


def test_a_different_push_than_the_one_that_spent_it_is_not_refunded(world) -> None:
    _spend("git push origin HEAD:refs/heads/a")
    result = bk.refund_if_not_landed(
        GATE, "git push origin HEAD:refs/heads/b", cwd=str(world["work"]), now=110.0
    )
    assert result == "not-this-push", result
    assert not bk.status().held


def test_a_push_with_a_trailing_clause_cannot_ride_the_refund(world) -> None:
    """`git push ...; exit 1` after a push that landed must not be read as a failed push."""
    spent = "git push origin HEAD:refs/heads/backup/x"
    _spend(spent)
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/backup/x")
    result = bk.refund_if_not_landed(GATE, spent + "; exit 1", cwd=str(world["work"]), now=110.0)
    assert result in ("landed", "not-this-push", "chained"), (
        result
    )  # chained: `exit` is not output handling
    assert not bk.status().held


@pytest.mark.parametrize(
    "chain",
    [
        "git push origin HEAD:refs/heads/b && git push origin :refs/heads/b",
        "git push origin HEAD:refs/heads/b; git push origin --delete b",
        "git push origin HEAD:refs/heads/b ; git push origin :b",
        "git push origin HEAD:refs/heads/b && $(git push origin :refs/heads/b)",
        "git push origin HEAD:refs/heads/b\ngit push origin :refs/heads/b",
        # Aletheia's second read, 2026-12-12: a harmless first word hides a command inside it, and the second
        # push does not spell out "git push" in a row.
        "git push origin x:b; echo $(gh api -X DELETE repos/o/r/git/refs/heads/b)",
        "git push origin x:b; echo $(git -C . push origin :b)",
        "git push origin x:b; echo `git  push origin :b`",
        "git push origin x:b; cat <(git push origin :b)",
        "git push origin x:b && git -c core.pager=cat push origin :b",
        "git push origin x:b; git   push --delete origin b",
    ],
)
def test_a_push_that_landed_and_was_deleted_in_the_same_command_keeps_the_key_spent(
    world, chain: str
) -> None:
    """Aletheia's attack, 2026-12-12. The refund asks the remote AFTER the whole command has run, so a push
    that landed and was then deleted by a second push in the same command reads as 'never landed' and
    returns the key, repeatably. The key spent on a push that happened must stay spent whatever follows it."""
    first = bk._push_segment(chain)
    bk.spend(GATE, first, now=100.0)
    assert not bk.status().held
    # Run the command for real: the first push lands, the second deletes what it made.
    _git(world["work"], "push", "-q", "origin", "HEAD:refs/heads/b")
    _git(world["work"], "push", "-q", "origin", ":refs/heads/b")
    assert not _git(world["work"], "ls-remote", "origin", "refs/heads/b"), "the control: it is gone"
    result = bk.refund_if_not_landed(GATE, chain, cwd=str(world["work"]), now=110.0)
    assert result == "chained", result
    assert not bk.status().held, "the key stays spent"


@pytest.mark.parametrize(
    "tail",
    ["; echo done", " && echo ok", " 2>&1 | tail -5", " | cat", "; sleep 1"],
)
def test_a_harmless_clause_after_a_failed_push_still_refunds_the_key(world, tail: str) -> None:
    """The honest case must not be broken by the fix: a push that never landed, followed only by output
    handling, still gives the key back."""
    spent = "git push nowhere HEAD:refs/heads/backup/x"
    bk.spend(GATE, bk._push_segment(spent + tail), now=100.0)
    result = bk.refund_if_not_landed(GATE, spent + tail, cwd=str(world["work"]), now=110.0)
    assert result == "refunded", result
    assert bk.status().held, "the key is back"


def test_no_spend_means_nothing_to_refund(world) -> None:
    result = bk.refund_if_not_landed(
        GATE, "git push origin HEAD:refs/heads/a", cwd=str(world["work"]), now=110.0
    )
    assert result == "no-spend", result


def test_a_refund_is_bound_to_the_one_gate_whose_key_is_spent_on_a_push(world) -> None:
    _spend("git push origin HEAD:refs/heads/a")
    with pytest.raises(ValueError):
        bk.refund_if_not_landed("some-other-gate", "git push origin HEAD:refs/heads/a")


def test_a_refund_is_late_when_the_spend_is_old(world) -> None:
    """A spend from long ago is not this push; a stale window refunds nothing."""
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command, at=100.0)
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=100.0 + 7200)
    assert result == "too-late", result
    assert not bk.status().held


def test_a_refunded_key_can_be_spent_again(world) -> None:
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    assert bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0) == "refunded"
    bk.spend(GATE, command, now=120.0)
    assert not bk.status().held


def test_a_later_identical_push_that_fails_cannot_refund_a_spend_whose_push_landed(world) -> None:
    """Found by reading the code, not the draft (Aria, 2026-12-12, walk on this piece).

    The key was spent on a push that LANDED. Later, inside the window, the same command is run again with
    new work in it and fails for some other reason. The remote then holds the OLD commit, and comparing that
    with the CURRENT local commit read as 'never landed', so the first push's key came back for free."""
    work = world["work"]
    command = "git push origin HEAD:refs/heads/backup/x"
    _spend(command)
    _git(work, "push", "-q", "origin", "HEAD:refs/heads/backup/x")  # the spent push landed
    (work / "a.txt").write_text("two", encoding="utf-8")
    _git(work, "commit", "-q", "-am", "two")  # new work; the same command is tried again and fails
    result = bk.refund_if_not_landed(GATE, command, cwd=str(work), now=110.0)
    assert result == "landed", result
    assert not bk.status().held, "the key was used by the first push and must stay spent"


def test_a_commit_made_by_the_same_command_before_the_push_does_not_read_as_not_landed(
    world,
) -> None:
    """Found re-reading my own fix (Aria, 2026-12-12): the commit recorded at spend time is the one HEAD names
    BEFORE the command runs. In `git commit ... && git push origin HEAD:refs/heads/x` the push then carries a
    NEWER commit, so comparing only with the recorded one read a landed push as never landed and refunded it."""
    work = world["work"]
    command = "git commit -q -am two && git push origin HEAD:refs/heads/backup/x"
    segment = "git push origin HEAD:refs/heads/backup/x"
    bk.spend(
        GATE, segment, now=100.0
    )  # the hook spends on the push segment, before anything has run
    (work / "a.txt").write_text("two", encoding="utf-8")
    _git(work, "commit", "-q", "-am", "two")  # the command's first half
    _git(
        work, "push", "-q", "origin", "HEAD:refs/heads/backup/x"
    )  # its second half lands the NEW commit
    result = bk.refund_if_not_landed(GATE, segment, cwd=str(work), now=110.0)
    assert result == "landed", result
    assert not bk.status().held, "the push landed, so the key was used"
    assert (
        command
    )  # the whole command line is what the shell ran; the segment is what is spent and compared


def test_a_spend_that_recorded_no_commit_is_doubt_not_a_clear_no(world) -> None:
    """Every slot defaults to unknown (Minsky): a spend written before commits were recorded cannot be
    compared with a remote, so it takes the once-per-lock doubt path and never counts as a clear no."""
    command = "git push origin HEAD:refs/heads/backup/x"
    bk._log(bk.SPENT, {"gate": GATE, "fingerprint": bk.fingerprint(command), "at": 100.0})
    result = bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
    assert result == "refunded-on-doubt", result


# The real hook, run for real, and the proof that it is registered (Bengio: automatic, not remembered).
_HOOK = (
    Path(__file__).resolve().parents[1]
    / ".claude"
    / "hooks"
    / "refund-bypass-key-if-push-failed.sh"
)
_SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"


def test_the_refund_hook_is_registered_to_run_after_every_bash_command() -> None:
    import json

    data = json.loads(_SETTINGS.read_text(encoding="utf-8"))
    bash_blocks = [b for b in data["hooks"]["PostToolUse"] if b.get("matcher") == "Bash"]
    commands = [h["command"] for b in bash_blocks for h in b["hooks"]]
    assert any("refund-bypass-key-if-push-failed.sh" in c for c in commands), (
        "built but not wired: nothing would ever call the refund"
    )
    assert _HOOK.is_file()


def test_the_hook_does_nothing_and_says_nothing_for_a_command_that_is_not_a_push(
    tmp_path: Path,
) -> None:
    import json

    found = shutil.which("bash")
    assert found
    payload = json.dumps(
        {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": ""}}
    )
    env = dict(os.environ, PYTHONPATH=str(_HOOK.parents[2] / "src"), DIVINEOS_HOME=str(tmp_path))
    result = subprocess.run(
        [found, str(_HOOK)],
        input=payload,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
        cwd=str(_HOOK.parents[2]),
    )
    assert result.returncode == 0, result.stderr
    assert "bypass key" not in (result.stdout + result.stderr).lower()
    assert sys.platform  # the hook never blocks a command; it only speaks when it refunds


# --- Aether's hostile read of this piece, 2026-12-13. A push sent to the background returns AT ONCE, with a
# --- non-error result, so the hook (which runs when the command returns) asked the remote about a push that had
# --- not finished, heard "not there", and handed the key back; then the push landed. The key bought an extra
# --- push, which is exactly what it exists to stop, and it failed toward minting, the unsafe side.


@pytest.mark.parametrize(
    ("tool_input", "tool_response"),
    [
        ({"command": "git push origin x", "run_in_background": True}, ""),
        ({"command": "git push origin x"}, {"backgroundTaskId": "b1"}),
        (
            {"command": "git push origin x"},
            "Command running in background with ID: bx1. Output is being written to: C:/tmp/bx1.output",
        ),
        ({"command": "git push origin x"}, {"stdout": "The command was moved to the background."}),
        (
            {"command": "git push origin x"},
            {"stdout": "", "stderr": "", "backgroundedByUser": True},
        ),
    ],
)
def test_a_push_that_went_to_the_background_is_recognised_so_the_remote_is_not_asked_yet(
    tool_input: dict, tool_response: object
) -> None:
    assert bk.was_backgrounded(tool_input, tool_response) is True


@pytest.mark.parametrize(
    "command",
    [
        "git push origin x &",
        "git push origin x & sleep 0",
        "nohup git push origin x &",
        "(git push origin x) &",
        "git push origin x&",
    ],
)
def test_a_push_the_shell_itself_sent_to_the_background_is_recognised(command: str) -> None:
    """Walk finding (Schneier, 2026-12-13): the tool reports nothing when the SHELL backgrounds the push with `&`,
    and the refund logic treated the `&` as nothing, so the same early refund was open by another door."""
    assert bk.was_backgrounded({"command": command}, {"stdout": "", "stderr": ""}) is True


@pytest.mark.parametrize(
    "command",
    [
        "git push origin x",
        "git push origin x 2>&1",
        "git push origin x 2>&1 | tail -2",
        "git commit -q -m one && git push origin x",
        "git push origin x; echo done",
        "git push origin x > out.txt 2>&1",
        "git push origin x &> out.txt",
    ],
)
def test_the_other_things_an_ampersand_can_mean_are_not_a_backgrounded_push(command: str) -> None:
    """The controls: `&&`, `2>&1` and `&>` are not backgrounding, or every refund would be switched off."""
    assert bk.was_backgrounded({"command": command}, {"stdout": "", "stderr": ""}) is False


@pytest.mark.parametrize(
    ("tool_input", "tool_response"),
    [
        (
            {"command": "git push origin x"},
            {"stdout": "", "stderr": "To origin\n * [new branch] x -> x"},
        ),
        ({"command": "git push origin x", "run_in_background": False}, "everything up to date"),
        ({"command": "git push origin x"}, None),
        ({"command": "git push origin x"}, ""),
    ],
)
def test_a_push_that_finished_in_the_foreground_is_not_called_backgrounded(
    tool_input: dict, tool_response: object
) -> None:
    """The control: the detector can still say no, or every refund would be switched off."""
    assert bk.was_backgrounded(tool_input, tool_response) is False


def _run_the_hook(payload: dict, home: Path) -> subprocess.CompletedProcess[str]:
    import json

    found = shutil.which("bash")
    assert found
    env = dict(os.environ, PYTHONPATH=str(_HOOK.parents[2] / "src"), DIVINEOS_HOME=str(home))
    return subprocess.run(
        [found, str(_HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
        cwd=str(_HOOK.parents[2]),
    )


def test_the_hook_says_the_key_stays_spent_for_a_push_still_running_and_never_refunds_it(
    tmp_path: Path,
) -> None:
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "git push origin HEAD:refs/heads/x", "run_in_background": True},
        "tool_response": {"stdout": "Command running in background with ID: bx1"},
    }
    import json

    result = _run_the_hook(payload, tmp_path)
    assert result.returncode == 0, result.stderr
    # The harness reads ONLY a JSON additionalContext from an after-command hook; plain output is discarded.
    spoken = json.loads(result.stdout)["hookSpecificOutput"]
    assert spoken["hookEventName"] == "PostToolUse"
    said = spoken["additionalContext"].lower()
    assert "still running" in said and "stays spent" in said, said


def test_the_hook_speaks_only_on_the_channel_that_reaches_the_agent() -> None:
    """Found testing the hook for real (2026-12-13): every message it had was printed to stderr, which the hook's
    own redirect threw away, so 'your key is back' was never heard by anyone. No message may go to stderr again."""
    source = _HOOK.read_text(encoding="utf-8")
    assert "file=sys.stderr" not in source, (
        "a message printed to stderr is thrown away by the redirect"
    )
    assert "additionalContext" in source


def test_the_hook_stays_quiet_for_a_foreground_push_with_nothing_spent(tmp_path: Path) -> None:
    """The control for the control: the new line is not printed for every push."""
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "git push origin HEAD:refs/heads/x"},
        "tool_response": {"stdout": "", "stderr": "To origin"},
    }
    result = _run_the_hook(payload, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "still running" not in (result.stdout + result.stderr).lower()


def test_the_once_per_repair_doubt_refund_is_a_count_not_a_window(world) -> None:
    """Aether: `_doubt_refund_used` read only the newest 50 refund events, so fifty clear-no refunds after a doubt
    refund pushed it out of the window and a second doubt refund was allowed. The bound the draft promises is
    one per unrepaired lock, however many clear refunds come between."""
    command = "git push"
    _spend(command)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=110.0)
        == "refunded-on-doubt"
    )
    for i in range(60):  # sixty clear-no refunds, the cheap thing Aether named
        bk._log(
            bk.REFUNDED,
            {"gate": GATE, "fingerprint": f"git push origin nope{i}", "refund": "clear no"},
        )
    assert bk._doubt_refund_used() is True
    bk.spend(GATE, command, now=300.0)
    assert (
        bk.refund_if_not_landed(GATE, command, cwd=str(world["work"]), now=310.0)
        == "could-not-tell"
    )


def test_these_tests_never_touch_a_repository_named_by_the_git_environment(tmp_path: Path) -> None:
    """Run one of the tests that makes and commits in a throwaway repository, in a child process whose git
    environment points at a decoy, the way a commit or push hook leaves it. The decoy must come out untouched:
    no commit, no staged file, no identity written. This is the proof the fixture is hook-safe, because on
    2026-12-12 it was not (a stray a.txt landed in the branch under test and core.bare flipped)."""
    decoy = tmp_path / "decoy"
    subprocess.run(["git", "init", "-q", str(decoy)], check=True)
    env = dict(
        os.environ,
        GIT_DIR=str(decoy / ".git"),
        GIT_INDEX_FILE=str(decoy / ".git" / "index"),
        GIT_WORK_TREE=str(decoy),
    )
    here = Path(__file__).resolve()
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            str(here),
            "-k",
            "test_a_push_that_landed_keeps_the_key_spent",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        env=env,
        cwd=str(here.parents[1]),
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    head = subprocess.run(
        ["git", "-C", str(decoy), "rev-parse", "--verify", "--quiet", "HEAD"],
        env=clean,
        capture_output=True,
        text=True,
    )
    assert head.returncode != 0, "a commit landed in the decoy repository"
    assert not (decoy / "a.txt").exists(), "a file from the fixture landed in the decoy"
    ident = subprocess.run(
        ["git", "-C", str(decoy), "config", "--local", "--get", "user.email"],
        env=clean,
        capture_output=True,
        text=True,
    )
    assert ident.stdout.strip() == "", "an identity was written into the decoy repository"
