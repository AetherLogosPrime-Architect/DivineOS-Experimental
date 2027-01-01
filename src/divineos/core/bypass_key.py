# AGENT_RUNTIME — not imported by Python. Spent and checked from
# .claude/hooks/check-branch-on-push.sh when the push lock is overridden.
"""One bypass key per seat, spent on use, replaced only by a dogfooded fix.

Andrew 2026-09-30, after the push-lock override I reached for with no
permission: *"maybe the OS should issue you a single bypass key, and in order
to get it replaced when you use it, you must show evidence of an actual root
cause fix from the bypass, without that, your bypass license is revoked"* and
*"DOGFOODING, you will know if it works or not because you will have to prove
it working in action, by using it, and then recording the fix that actually
worked"*.

Design: docs/drafts/the_override_is_a_button_draft_2026-09-30.md (revisions
2-4), walk-0e68ddafaa93, prereg-b3e8453df633.

WHY A KEY AND NOT A RULE. The emergency-bypass protocol logs, reports and
files an obligation, and the obligation is a to-do nothing waits on. So the
override stayed a button. A spent key makes the second press unavailable
(truth 11a, take the option away). The only way back is the fix.

WHERE THE KEY LIVES: THE LEDGER, NOT A FILE. The first version kept the key's
state in a json file in my own home directory, and I could have set it back
to "held" by hand: a key I can reissue to myself. Aria's station-(b) answer,
2026-09-30: spend and return are ledger events, and the key's state is derived
by reading them, so it can only move forward the way the hash-chained record
moves. There is no file to edit.

WHO WITNESSES THE FIX. Not me. The gate calls ``note_clean_pass`` when it
allows a command with no override present, so the dogfood evidence is written
by the lock doing its job, never typed. Return needs, in this order (Holmes):
spend, then a commit touching the gate's own file, then the gate allowing the
same fingerprint. A pass before the commit, or of a different command (Aria),
does not count.

WHAT IT CANNOT SEE (named, not pretended): whether the commit fixed the right
thing, and whether the gate's block case still refuses. The merge gate and
Aletheia hold those. Edits to this file are the meta-bypass (Hofstadter), so a
change here gets the same blanket review every change gets and is read as the
gate's own door.
"""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

__guardrail_required__ = True

REPO_ROOT = Path(__file__).resolve().parents[3]
SPENT = "BYPASS_KEY_SPENT"
RETURNED = "BYPASS_KEY_RETURNED"
# A refund is NOT a repair (walk-5195f6e0680e, Tannen): RETURNED says "you fixed the lock", REFUNDED says
# "the push the key was spent on never landed, so it was never used". One type would let a later reader
# take a refund for a repaired gate.
REFUNDED = "BYPASS_KEY_REFUNDED"

# THE KEY IS ONLY READ FROM THE REAL LEDGER. Aria, 2026-09-30: DIVINEOS_DB
# scopes to one command, so `DIVINEOS_DB=<fresh> git push` would read a fresh,
# empty ledger and see a fresh key -- a quiet door one keystroke wide. The
# ledger's first event is pinned here; a ledger that does not begin with it
# holds no key. If the real first event is ever removed, the key fails closed
# (no key, ask Dad), which is the safe direction. Changing this pin is a
# guardrail edit and goes through the merge gate.
#
# ONE PIN PER SEAT. Aria, 2026-09-30: a single pin was my ledger's, so her
# seat, whose ledger begins differently, would never hold a key and would be
# told its ledger "can't be read" when it reads fine. "One key per seat" means
# every seat's real ledger is known here. A seat is added by its own hash, from
# its own hand, through the merge gate.
GENESIS_BY_SEAT = {
    "aether": "f654a568d2b9958f418390d4261cf1594efdd9ad210582288005e096f91034ed",
    # From her own hand: aria-to-aether-2026-09-30-my-pin-in-my-hand.md
    "aria": "ab4fe1c69f3edbd7e953042bc40b3299c5649570a130e6c762b9991304f93cd3",
}

# The file whose change counts as the fix, per gate. A commit elsewhere is not
# evidence the lock was repaired (Turing, walk-0e68ddafaa93).
GATE_FILES = {"check-branch-on-push": ".claude/hooks/check-branch-on-push.sh"}


class KeySpent(RuntimeError):
    """The seat's key is used and not yet earned back."""


@dataclass
class KeyStatus:
    held: bool
    spent_gate: str = ""
    spent_fingerprint: str = ""
    spent_at: float = 0.0
    # destination ref -> the commit the push carried, written down at spend time. Empty for a spend that
    # recorded none, and then nothing can be compared with a remote.
    spent_shas: dict = field(default_factory=dict)
    readable: bool = True
    known_ledger: bool = True
    last_reissue: dict = field(default_factory=dict)


def fingerprint(command: str) -> str:
    """The whole command, whitespace-collapsed. Not its first word: one push
    must never stand for every git command (Aria, 2026-09-30)."""
    return re.sub(r"\s+", " ", command).strip()


class NotAKnownLedger(RuntimeError):
    """The ledger reads fine but begins with no seat's pinned first event."""


def _last_key_event() -> tuple[str, dict] | None:
    """The newest spend-or-return event, ("", {}) when there is none, and None
    when the ledger cannot be read. Raises NotAKnownLedger when it reads but is
    no seat's real ledger -- a different fact from 'unreadable', and it says so."""
    try:
        from divineos.core._ledger_base import _get_db_path

        with sqlite3.connect(str(_get_db_path()), timeout=10) as conn:
            first = conn.execute(
                "SELECT chain_hash FROM system_events ORDER BY rowid ASC LIMIT 1"
            ).fetchone()
            if first is None or first[0] not in GENESIS_BY_SEAT.values():
                raise NotAKnownLedger(first[0] if first else "")
            row = conn.execute(
                "SELECT event_type, payload FROM system_events "
                "WHERE event_type IN (?, ?, ?) ORDER BY rowid DESC LIMIT 1",
                (SPENT, RETURNED, REFUNDED),
            ).fetchone()
    except (sqlite3.Error, OSError, ImportError):
        return None
    if row is None:
        return ("", {})
    try:
        payload = json.loads(row[1]) if isinstance(row[1], str) else dict(row[1] or {})
    except ValueError:
        return None
    return (row[0], payload)


def status() -> KeyStatus:
    try:
        last = _last_key_event()
    except NotAKnownLedger:
        return KeyStatus(held=False, known_ledger=False)
    if last is None:
        return KeyStatus(held=False, readable=False)
    kind, payload = last
    if kind != SPENT:
        return KeyStatus(held=True, last_reissue=payload if kind in (RETURNED, REFUNDED) else {})
    return KeyStatus(
        held=False,
        spent_gate=str(payload.get("gate", "")),
        spent_fingerprint=str(payload.get("fingerprint", "")),
        spent_at=float(payload.get("at", 0.0)),
        spent_shas=dict(payload.get("shas") or {}),
    )


# The fix must be merged here for the key to come back: merged means reviewed.
MAIN_REF = "origin/main"


def _refusal(st: KeyStatus) -> str:
    if not st.known_ledger:
        return (
            "This ledger reads fine, but it doesn't begin with any seat's pinned first "
            "event, so no key lives here. If this is a seat's real ledger, its pin is "
            "missing from GENESIS_BY_SEAT. If it's a fresh or borrowed ledger, that's "
            "the point: it can't mint a key. Ask Dad."
        )
    if not st.readable:
        return "Your bypass key can't be read from the ledger, so there is no key to use. Ask Dad."
    return (
        f"Your one bypass key is already used: it opened {st.spent_gate} for "
        f"'{st.spent_fingerprint}'. To get it back, fix that lock: change "
        f"{GATE_FILES.get(st.spent_gate, st.spent_gate)} and get the change merged "
        f"into {MAIN_REF} (merged means reviewed; a local edit does not count), then "
        "run the same command through it again with no override. When the lock lets "
        "it through, the key comes back by itself. Or ask Dad -- an inquiry into the "
        "unfixed lock has been opened, because running out of keys means a fix was skipped."
    )


def _log(event_type: str, payload: dict) -> None:
    from divineos.core.ledger import log_event

    log_event(event_type, "bypass_key", payload, validate=False)


INQUIRY = "BYPASS_KEY_INQUIRY"


def spend(gate: str, command: str, now: float | None = None, cwd: str | None = None) -> None:
    """Use the key on ``gate`` for ``command``. Raises KeySpent if there is none.

    A refusal with a spent key is not only a refusal. Andrew 2026-09-30: *"if
    you lose your key, dont fix the issue, end up in another deadlock with no
    key and need my permission to bypass? then that means you gamed the bypass
    somewhere and we will investigate it"*. So the second deadlock writes an
    inquiry naming the unrepaired spend, automatically, before anyone can ask
    him for anything -- he sees why he is being asked, not just that he is.
    """
    st = status()
    if not st.held:
        if st.readable:
            _log(
                INQUIRY,
                {
                    "unrepaired_gate": st.spent_gate,
                    "unrepaired_fingerprint": st.spent_fingerprint,
                    "unrepaired_since": st.spent_at,
                    "second_deadlock_gate": gate,
                    "second_deadlock_fingerprint": fingerprint(command),
                    "at": now or time.time(),
                },
            )
        raise KeySpent(_refusal(st))
    _log(
        SPENT,
        {
            "gate": gate,
            "fingerprint": fingerprint(command),
            "at": now or time.time(),
            "shas": _commits_the_push_carries(command, cwd),
        },
    )


def _gate_commit_after(gate: str, since: float) -> float | None:
    """Commit time of the first MERGED commit touching the gate's file after ``since``.

    Merged means reachable from origin/main, which by Dad's blanket rule means
    reviewed. Aletheia, #597, 2026-10-07: counting any local commit let the key
    come back for a one-space edit to the gate file, or for weakening the lock,
    with nothing fixed. Her second hold, 2026-10-13: the local ``origin/main`` is
    only a note about the remote, and ``git update-ref`` rewrites it in one
    command, so the note is refreshed from GitHub first (a forced fetch overwrites
    a hand-moved one). If GitHub cannot be reached nothing counts: a stale note
    only delays the key, it never returns one.
    """
    path = GATE_FILES.get(gate)
    if not path:
        return None
    try:
        fetched = subprocess.run(
            ["git", "fetch", "--quiet", "origin", f"+refs/heads/main:refs/remotes/{MAIN_REF}"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        fetched = None
    if fetched is None or fetched.returncode != 0:
        print("the key stays spent: couldn't confirm the fix is on main", file=sys.stderr)
        return None
    try:
        out = subprocess.run(
            ["git", "log", "--format=%ct", f"--since=@{int(since)}", MAIN_REF, "--", path],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        ).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return None
    times = sorted(float(t) for t in out if t.isdigit() and float(t) > since)
    return times[0] if times else None


def note_clean_pass(gate: str, command: str, now: float | None = None) -> bool:
    """Called by the gate when it allows ``command`` with no override present.

    Returns True when this pass earned the key back.
    """
    st = status()
    if st.held or not st.readable or st.spent_gate != gate:
        return False
    if fingerprint(command) != st.spent_fingerprint:
        return False
    when = now or time.time()
    commit_time = _gate_commit_after(gate, st.spent_at)
    if commit_time is None or not (st.spent_at < commit_time < when):
        return False
    _log(
        RETURNED,
        {
            "gate": gate,
            "fingerprint": st.spent_fingerprint,
            "spent_at": st.spent_at,
            "commit_time": commit_time,
            "pass_time": when,
        },
    )
    return True


# THE KEY IS FOR A PUSH THAT HAPPENED (Dad 2026-11-15: "a failed bypass should never waste your key"). The
# spend is at CHECK time, before the push has run, so a push stopped by anything else (a remote that was
# never added, a second check inside git's pre-push hook, the network) cost the key twice in one afternoon.
# The refund asks the REMOTE whether what was pushed landed, never the exit code (correction #227: a
# trailing echo's zero read as git's), and refunds only on a clear "no" for EVERY named ref. Anything
# unclear leaves the key spent, because could-not-tell must never mint a key. walk-5195f6e0680e.
REFUND_GATE = "check-branch-on-push"
REFUND_WINDOW_SECONDS = 1800
_VALUE_OPTIONS = {"-o", "--push-option", "--receive-pack", "--exec"}
_UNCLEAR_OPTIONS = {"--repo", "--all", "--mirror", "--branches", "--delete", "-d"}
# What may follow the push in the same command without being able to touch the remote's refs: it only shows or
# trims output. Anything else after the push, including a second push, a subshell, or a command we do not know,
# means the remote's state AFTER the command is not the state the push left (Aletheia, 2026-12-12).
_HARMLESS_AFTER = {"echo", "tail", "head", "cut", "cat", "true", "printf", "sleep"}


def _push_segment(command: str) -> str:
    """The same push segment the hook records on spend, so the two always compare like for like."""
    at = command.find("git push")
    if at < 0:
        return command
    return command[at:].split(";")[0].split("&&")[0].split("||")[0].split("|")[0]


def _pushes_in(command: str) -> int:
    """How many times the command runs `git ... push`, however the words are spaced or optioned.

    Looks at the words that follow each `git` up to the next shell separator, so `git  push`, `git -C . push` and
    `git -c k=v push` all count, which a search for the fixed text `git push` does not (Aletheia, 2026-12-12)."""
    import re

    count = 0
    for found in re.finditer(r"\bgit\b", command):
        words = re.split(r"[;&|\n`()]", command[found.end() :], maxsplit=1)[0].split()
        if "push" in words:
            count += 1
    return count


def _something_after_the_push(command: str) -> bool:
    """True when the command holds anything after the push segment that is not plain output handling.

    The refund asks the remote AFTER the whole command has run. A second push in the same command can delete
    what the first one created, so a push that LANDED reads as one that never did and the key comes back,
    again and again (Aletheia, 2026-12-12, `git push origin x:refs/heads/b && git push origin :refs/heads/b`).
    So a refund is only possible when everything after the push is a command that cannot touch a ref. A
    redirection such as `2>&1` stays part of the segment, because it is part of the push itself."""
    import re

    at = command.find("git push")
    if at < 0:
        return False
    segment = _push_segment(command)
    # A second push anywhere in the command, or a second line inside the segment the spend side recorded
    # (it cuts only at ; && || and |, never at a newline), is more than one thing happening to the remote.
    if _pushes_in(command) > 1 or "\n" in segment.strip():
        return True
    rest = command[at + len(segment) :]
    # A command hidden inside a harmless first word (`echo $(...)`, backticks, `<(...)`, `>(...)`) can do
    # anything, and a check that reads only the first word would call it output handling (Aletheia, second
    # read, 2026-12-12). So the harmless list covers the words run, never what is run inside them.
    if any(opener in rest for opener in ("$(", "`", "<(", ">(")):
        return True
    for part in re.split(r"&&|\|\||;|\||\n", rest):
        words = part.strip().split()
        if words and words[0] not in _HARMLESS_AFTER:
            return True
    return False


def _named_refs(segment: str) -> tuple[str | None, list[tuple[str, str]], bool]:
    """(remote, the refs the push names clearly as (source, full destination), unclear).

    ``unclear`` is True when anything about the push cannot be read from the command: no remote, no ref,
    a bare name git resolves by its own rules, a delete, ``--all``. The clear refs are still returned, so a
    ref that clearly landed beside an unclear one still counts as landed."""
    import re
    import shlex

    try:
        tokens = shlex.split(segment)
    except ValueError:
        return None, [], True
    if tokens[:2] != ["git", "push"]:
        return None, [], True
    unclear = False
    positionals: list[str] = []
    args = tokens[2:]
    i = 0
    while i < len(args):
        arg = args[i]
        if re.match(r"^\d*>{1,2}", arg):
            # A redirection (`2>&1`, `>out`, `2>/dev/null`) is part of the shell line, not a ref the push names;
            # a bare `>` or `>>` takes the next word as its file. Found by Aletheia's hold on this piece: a
            # trailing `2>&1` used to read as a bare ref name and made every such push 'unclear'.
            if re.fullmatch(r"\d*>{1,2}", arg):
                i += 1
        elif arg in _UNCLEAR_OPTIONS or arg.startswith("--repo="):
            unclear = True
        elif arg in _VALUE_OPTIONS:
            i += 1
        elif not arg.startswith("-"):
            positionals.append(arg)
        i += 1
    if not positionals:
        return None, [], True  # no remote named: git decides, and we cannot see where
    remote, refspecs = positionals[0], positionals[1:]
    if not refspecs:
        unclear = True  # no ref named: git decides what is pushed
    refs: list[tuple[str, str]] = []
    for refspec in refspecs:
        spec = refspec.lstrip("+")
        if ":" not in spec or spec.startswith(":"):
            unclear = True  # a bare name resolves by git's rules, and a leading colon deletes
            continue
        source, destination = spec.split(":", 1)
        if not source or not destination:
            unclear = True
            continue
        if not destination.startswith("refs/"):
            destination = "refs/heads/" + destination
        refs.append((source, destination))
    return remote, refs, unclear


# A lone `&`: not `&&`, not `&>`, and not the `&` of `2>&1` or `|&`. An `&` inside quotes (a commit message) reads
# as backgrounding too, which only ever leaves the key spent.
_SHELL_AMPERSAND = re.compile(r"(?<![&>|])&(?![&>])")


def _mentions_background(value: object) -> bool:
    if isinstance(value, dict):
        for key, inner in value.items():
            if "background" in str(key).lower() and inner not in (None, False, "", 0):
                return True
            if _mentions_background(inner):
                return True
        return False
    if isinstance(value, (list, tuple)):
        return any(_mentions_background(inner) for inner in value)
    if isinstance(value, str):
        return bool(re.search(r"background", value, re.IGNORECASE))
    return False


def was_backgrounded(tool_input: object, tool_response: object) -> bool:
    """True when the push command was sent to the background, so it may still be running.

    Aether's hostile read, 2026-12-13: a backgrounded command returns AT ONCE with a non-error result, so the
    refund hook fired while the push was still in flight, asked the remote, heard 'not there', and handed the
    key back; then the push landed and the key had bought an extra push (the thing it exists to stop, and it
    failed toward MINTING). The same happens to a foreground push that outlives the tool's time limit and is
    moved to the background. Two signals, either one is enough: the call asked to run in the background, or
    the tool's own answer says it did (a key naming the background with a real value, or the word in its text).
    A foreground push whose output happens to contain the word reads as backgrounded too: that only ever
    leaves the key spent, the safe side."""
    if isinstance(tool_input, dict):
        if tool_input.get("run_in_background") is True:
            return True
        # The SHELL can send the push to the background itself with a single `&` (`git push ... &`), and then the
        # tool reports nothing at all (Schneier, on the walk, 2026-12-13). `&&`, `&>` and `2>&1` are not that.
        if _SHELL_AMPERSAND.search(str(tool_input.get("command") or "")):
            return True
    return _mentions_background(tool_response)


def _doubt_refund_used() -> bool:
    """True when a doubt refund was already given and no repair has come since.

    Dad, 2026-11-15: an unclear answer must return the key too, "so you can try something else, otherwise
    you are stuck in the same boat.. no key and no answers". But a bare push that LANDED also reads as
    unclear, so doubt alone must not be free forever (his own rule: a lost key and a deadlock means the
    bypass was gamed). So: ONE doubt refund per unrepaired lock. A RETURNED event, which only a merged
    fix earns, starts the count again."""
    try:
        from divineos.core._ledger_base import _get_db_path

        with sqlite3.connect(str(_get_db_path()), timeout=10) as conn:
            # NO row limit: the newest RETURNED (a repair) or a doubt refund decides, however many clear-no
            # refunds lie between (Aether, 2026-12-13: a 50-row window let fifty cheap refunds push the doubt out
            # and allow a second one). The loop stops at the first deciding row, so it reads only that far.
            for kind, payload in conn.execute(
                "SELECT event_type, payload FROM system_events WHERE event_type IN (?, ?) ORDER BY rowid DESC",
                (RETURNED, REFUNDED),
            ):
                if kind == RETURNED:
                    return False
                try:
                    body = json.loads(payload) if isinstance(payload, str) else dict(payload or {})
                except ValueError:
                    return True
                if body.get("on_doubt") is True:
                    return True
    except (sqlite3.Error, OSError, ImportError):
        return True  # could not read the record: do not mint a second one
    return False


def _git_out(args: list[str], cwd: str | None) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args], cwd=cwd or None, capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _commits_the_push_carries(command: str, cwd: str | None) -> dict[str, str]:
    """destination ref -> the commit its source resolves to, written down when the key is spent.

    Found by reading the code, not the draft (Aria, 2026-12-12, walk on this piece): asking the remote
    about the commit the source names AFTER the push meant a later identical command, with new work in it,
    failing for some other reason, compared the remote's OLD commit with the NEW local one, read 'never
    landed', and handed back a key the first push had really used. The commit has to be the one that was
    about to be pushed, recorded before the push. A ref that cannot be resolved is left out, and a ref
    left out is never a clear no."""
    _remote, refs, _unclear = _named_refs(fingerprint(command))
    carried: dict[str, str] = {}
    for source, destination in refs:
        resolved = _git_out(["rev-parse", "--verify", "--quiet", f"{source}^{{commit}}"], cwd)
        if resolved is not None and resolved.returncode == 0 and resolved.stdout.strip():
            carried[destination] = resolved.stdout.strip()
    return carried


def _ref_landed(
    remote: str, pushed: str | None, source: str, destination: str, cwd: str | None
) -> bool | None:
    """True when the remote holds a commit the spent push carried, False when it clearly holds neither, else None.

    ``pushed`` is the commit the source named when the key was spent. Without it nothing can be compared, because
    asking about the CURRENT commit alone is what let a later identical push refund an earlier landed spend. But
    the push can also carry a NEWER commit than the one recorded, when the same command commits and then pushes
    (`git commit ... && git push origin HEAD:...`: HEAD names the old commit at spend time and the new one when
    the push runs). So the remote holding either the recorded commit or the source's present commit means it
    landed; only holding neither is a clear no (Aria, 2026-12-12, found re-reading my own fix)."""
    if not pushed:
        return None
    candidates = {pushed}
    present = _git_out(["rev-parse", "--verify", "--quiet", f"{source}^{{commit}}"], cwd)
    if present is not None and present.returncode == 0 and present.stdout.strip():
        candidates.add(present.stdout.strip())
    # A name that is not a configured remote and not a url or a path cannot have received anything.
    configured = _git_out(["remote", "get-url", "--push", remote], cwd)
    if configured is None:
        return None
    if configured.returncode != 0:
        return False if ("/" not in remote and ":" not in remote and "\\" not in remote) else None
    asked = _git_out(["ls-remote", remote, destination], cwd)
    if asked is None or asked.returncode != 0:
        return None
    lines = [ln.split() for ln in asked.stdout.splitlines() if ln.strip()]
    held = next((ln[0] for ln in lines if len(ln) > 1 and ln[1] == destination), "")
    return held in candidates


def refund_if_not_landed(
    gate: str, command: str, *, cwd: str | None = None, now: float | None = None
) -> str:
    """Give the key back when the push it was spent on provably never landed.

    Returns one word: 'refunded', 'landed' (used, stays spent), 'could-not-tell' (stays spent),
    'not-this-push', 'too-late', or 'no-spend'. Bound to the one gate whose key is spent on a push.
    """
    if gate != REFUND_GATE:
        raise ValueError(f"a refund is only for {REFUND_GATE}, not {gate!r}")
    st = status()
    if st.held or not st.readable or st.spent_gate != gate:
        return "no-spend"
    segment = _push_segment(command)
    if fingerprint(segment) != st.spent_fingerprint:
        return "not-this-push"
    when = now or time.time()
    if when - st.spent_at > REFUND_WINDOW_SECONDS:
        return "too-late"
    if _something_after_the_push(command):
        # The remote is asked after the WHOLE command, so anything after the push that is not plain output
        # handling could have undone it (a second push that deletes the branch). The key stays spent, and
        # this is neither a doubt refund nor a clear no: nothing here is asked of the remote at all.
        return "chained"
    remote, refs, unclear = _named_refs(segment)
    answers = (
        [
            _ref_landed(remote, st.spent_shas.get(destination), source, destination, cwd)
            for source, destination in refs
        ]
        if remote
        else []
    )
    if any(a is True for a in answers):
        return "landed"  # a clear yes beats any doubt beside it: the key was used
    if unclear or not refs or any(a is None for a in answers):
        # Doubt returns the key ONCE per unrepaired lock (Dad 2026-11-15), so a seat is never left with no
        # key and no answers; the second doubt waits for a merged fix.
        if _doubt_refund_used():
            return "could-not-tell"
        _log(
            REFUNDED,
            {
                "gate": gate,
                "fingerprint": st.spent_fingerprint,
                "spent_at": st.spent_at,
                "refund": "could not tell whether the push landed; returned once so something else can be tried",
                "on_doubt": True,
                "remote": remote,
                "refs": [list(r) for r in refs],
                "at": when,
            },
        )
        return "refunded-on-doubt"
    _log(
        REFUNDED,
        {
            "gate": gate,
            "fingerprint": st.spent_fingerprint,
            "spent_at": st.spent_at,
            "refund": "the push did not land, so the key was never used",
            "remote": remote,
            "refs": [list(r) for r in refs],
            "at": when,
        },
    )
    return "refunded"
