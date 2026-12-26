"""Deletion-discipline gate — block destructive deletions until justified.

Per the deletion-discipline lesson (Andrew 2026-05-21): deletion is
destructive-but-sometimes-necessary; the forbidden shape is PURE deletion
(deleting without read-understand → investigate → extract-what's-needed).
Proven the same day: investigating ``talk-to-wrapper-collapse`` before
deleting found 47 files of needed work that pure deletion would have lost.

Per [code-does-not-think]: this gate does NOT judge whether a deletion is
wise — that judgment is mine. It RECORDS that I made the judgment (what /
why / what I investigated / what I extracted) and BLOCKS the destructive
operation until that record exists and is fresh. Code gates and records;
the thinking stays with me.

Prereg: prereg-251b15df9461.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from divineos.core.atomic_io import atomic_write_text
from divineos.core.paths import marker_path

_JUSTIFICATION_FILE = "deletion_justifications.json"
_TTL_SECONDS = 600  # a justification is fresh for 10 minutes

# Paths whose recursive/force removal is routine cleanup, not loss of
# substrate. rm of ONLY these must NOT trip the gate — false-positive
# friction trains route-around (the gate-misfire family). Matched per-token.
_EPHEMERAL = re.compile(
    r"(__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|node_modules|"
    r"\.egg-info|htmlcov|\.coverage)|"
    r"\.pyc$|\.pyo$|\.tmp$|\.log$|"
    r"(^|/)(tmp|temp|build|dist)(/|$)|"
    r"^/tmp|^/var/tmp",
    re.IGNORECASE,
)

# Destructive git deletions.
_GIT_PUSH_DELETE = re.compile(r"\bgit\s+push\b[^|;&\n]*(--delete\b|\s:\w)", re.IGNORECASE)
_GIT_BRANCH_DELETE = re.compile(r"\bgit\s+branch\b[^|;&\n]*\s(-D|-d|--delete)\b", re.IGNORECASE)
_GIT_RM = re.compile(r"\bgit\s+rm\b", re.IGNORECASE)
# rm carrying a recursive (-r/-R) or force (-f) flag — the high-blast forms.
_RM_RECURSIVE_OR_FORCE = re.compile(r"\brm\s+(-{1,2}\S+\s+)*-{0,2}\w*[rRf]", re.IGNORECASE)

# Heredoc body: <<'EOF' ... EOF  /  <<EOF ... EOF  /  <<-EOF ... EOF
_HEREDOC = re.compile(r"<<-?\s*'?(\w+)'?.*?\n\1\b", re.DOTALL)
_DQUOTED = re.compile(r'"[^"]*"')
_SQUOTED = re.compile(r"'[^']*'")


def _sanitize_for_trigger(command: str) -> str:
    """Strip quoted-string and heredoc CONTENT before trigger detection.

    A deletion verb inside a commit message, echo, or heredoc body is not an
    invocation — it is text. Matching it is the context-blind-keyword misfire
    family (the gate fired on its own commit message describing it). Triggers
    are detected on this sanitized form; the ephemeral path-check still runs
    on the original (it needs the real paths). Known false-negative: a real
    deletion fully wrapped in quotes (``bash -c "git branch -D x"``) — rare,
    and a miss is safer than blocking every commit that mentions a delete."""
    s = _HEREDOC.sub(" ", command)
    s = _DQUOTED.sub(" ", s)
    s = _SQUOTED.sub(" ", s)
    return s


def _rm_targets_all_ephemeral(command: str) -> bool:
    """True if a recursive/force ``rm`` targets ONLY ephemeral paths.

    Extracts non-flag tokens after the first ``rm`` and checks every one is
    ephemeral. Conservative: if there are no clear targets, returns False
    (so the gate fires rather than waving an ambiguous rm through)."""
    m = re.search(r"\brm\b(.*)$", command, re.IGNORECASE | re.DOTALL)
    if not m:
        return False
    tail = re.split(r"[|;&]", m.group(1))[0]  # only the rm clause itself
    tokens = [t for t in tail.split() if not t.startswith("-")]
    if not tokens:
        return False
    return all(_EPHEMERAL.search(t) for t in tokens)


# Anything in a target that the shell would expand before rm sees it. A path with one of
# these is not a path this check can read, so it is never proved missing.
_UNREADABLE_TARGET = re.compile(r"[*?\[\]{}$`()!]")


def _rm_targets_all_missing(command: str, cwd: str | None = None) -> bool:
    """True only when the command is plain ``rm`` clauses and EVERY target is absent.

    Deleting nothing is not a deletion: a justification asked for removing a folder
    that is already gone records a judgment about nothing. The proof has to be
    complete, so every doubt answers False and the door stays shut:

    - a clause that is not a bare ``rm`` (a ``cd`` that moves relative targets, a
      ``sudo`` or ``xargs`` wrapper, a line that could create the target first),
    - a command the shared splitter cannot read safely (it refuses substitutions),
    - an ``rm`` with no target to check,
    - a target that is a glob, variable, or brace list,
    - a target that exists, including a dangling symlink (``lexists``).

    A relative target is read against ``cwd``, the shell's folder from the hook
    payload, never this process's own. Without it a relative target is not proven
    missing. Written for the one ``rm -rf <gone folder>`` false alarm; it widens
    nothing else.
    """
    import shlex

    from divineos.core.command_parsing import (
        plainly_readable,
        program_name,
        split_shell_segments,
    )

    if not plainly_readable(command):
        return False  # both-empty: a command not read completely is not proven to delete nothing
    segments = split_shell_segments(command)
    if not segments:
        return (
            False  # both-empty: unreadable and not-provably-missing both mean the door stays shut
        )
    targets: list[str] = []
    for segment in segments:
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError:
            return False  # both-empty: a clause that cannot be read is not proven missing
        if not tokens or program_name(tokens[0]) != "rm":
            return False
        rest = tokens[1:]
        if "--" in rest:
            split_at = rest.index("--")
            clause_targets = [t for t in rest[:split_at] if not t.startswith("-")] + rest[
                split_at + 1 :
            ]
        else:
            clause_targets = [t for t in rest if not t.startswith("-")]
        if not clause_targets:
            return False
        targets.extend(clause_targets)
    windows = _running_on_windows()
    for target in targets:
        if _UNREADABLE_TARGET.search(target):
            return False
        native = _native_path(target, windows)
        if native is None:
            return False  # both-empty: a spelling this platform cannot read is not proven missing
        if target.startswith("~") and native == target:
            return False
        if not os.path.isabs(native):
            if not cwd:
                return False  # both-empty: where a relative target lands is unknown
            native = os.path.join(cwd, native)
        try:
            if os.path.lexists(native):
                return False
        except (OSError, ValueError):
            return False  # both-empty: a path that cannot be looked at is not proven missing
    return True


def _running_on_windows() -> bool:
    return os.name == "nt"


_GIT_BASH_DRIVE = re.compile(r"^/(?:cygdrive/)?([A-Za-z])(?:/(.*))?$")


def _native_path(target: str, windows: bool) -> str | None:
    """The spelling to ask the disk about, or None when this platform cannot read it.

    Git Bash writes drive C as ``/c/...`` (or ``/cygdrive/c/...``); native Windows
    Python does not know that spelling, so asking it about ``/c/x`` answers "absent"
    for a folder that is there. Any other leading-slash path (``/tmp``, ``//server``)
    lives behind Git Bash's own mounts, which this process cannot see, so it is not
    readable either. Off Windows nothing changes.
    """
    expanded = os.path.expanduser(target)
    if not windows:
        return expanded
    forward = expanded.replace("\\", "/")
    if not forward.startswith("/"):
        return expanded
    drive = _GIT_BASH_DRIVE.match(forward)
    if drive is None:
        return None
    return f"{drive.group(1).upper()}:/{drive.group(2) or ''}"


def is_destructive_deletion(command: str, cwd: str | None = None) -> tuple[bool, str | None]:
    """Classify a shell command. Returns (is_destructive, target-hint).

    Destructive = remote/local branch deletion, ``git rm``, or recursive/
    force ``rm`` of non-ephemeral paths. The target-hint is a best-effort
    label only; matching to a justification is done on the command text."""
    if not command or not command.strip():
        return False, None
    cmd = command.strip()
    # Detect the delete VERB on the sanitized command (quoted/heredoc content
    # stripped) so a deletion mentioned in a commit message is not a trigger.
    scan = _sanitize_for_trigger(cmd)
    if _GIT_PUSH_DELETE.search(scan):
        return True, "git push delete"
    if _GIT_BRANCH_DELETE.search(scan):
        return True, "git branch delete"
    if _GIT_RM.search(scan):
        return True, "git rm"
    # Ephemeral check runs on the ORIGINAL — it needs the real (possibly
    # quoted) paths to tell rm of /tmp from rm of src/.
    if (
        _RM_RECURSIVE_OR_FORCE.search(scan)
        and not _rm_targets_all_ephemeral(cmd)
        and not _rm_targets_all_missing(cmd, cwd)
    ):
        return True, "rm recursive/force"
    return False, None


def _load() -> list[dict[str, Any]]:
    p = marker_path(_JUSTIFICATION_FILE)
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save(entries: list[dict[str, Any]]) -> None:
    p = marker_path(_JUSTIFICATION_FILE)
    p.parent.mkdir(parents=True, exist_ok=True)
    # whole or not at all: a bad file reads as [], losing every earlier justification; per process, as hooks overlap
    atomic_write_text(p, json.dumps(entries, indent=2), per_process=True)


def record_justification(
    target: str, why: str, investigated: str, extracted: str, now: float | None = None
) -> dict[str, Any]:
    """Record a deletion justification. All four fields must be substantive
    (non-empty after strip) — a hollow justification does not satisfy the
    gate (anti-Goodhart: empty records are rejected at the door)."""
    for label, val in (("why", why), ("investigated", investigated), ("extracted", extracted)):
        if not (val or "").strip():
            raise ValueError(
                f"deletion justification field '{label}' is empty — the gate "
                "requires what/why/investigated/extracted, substantively"
            )
    if not (target or "").strip():
        raise ValueError("deletion justification requires a non-empty target")
    ts = time.time() if now is None else now
    entry = {
        "target": target.strip(),
        "why": why.strip(),
        "investigated": investigated.strip(),
        "extracted": extracted.strip(),
        "ts": ts,
    }
    entries = [e for e in _load() if ts - e.get("ts", 0) < _TTL_SECONDS]
    entries.append(entry)
    _save(entries)
    return entry


def has_fresh_justification(command: str, now: float | None = None) -> bool:
    """True if a fresh (within TTL) justification whose target appears in the
    command exists. Per-deletion matching: justifying branch X does not clear
    deleting branch Y."""
    ts = time.time() if now is None else now
    cmd = (command or "").lower()
    for e in _load():
        if ts - e.get("ts", 0) >= _TTL_SECONDS:
            continue
        tgt = str(e.get("target", "")).strip().lower()
        if tgt and tgt in cmd:
            return True
    return False


def block_reason(command: str, now: float | None = None, cwd: str | None = None) -> str | None:
    """The gate's verdict for a command. Returns a block message if the
    command is a destructive deletion lacking a fresh matching justification,
    else None. Code gates/records; it never decides the deletion is wise."""
    destructive, hint = is_destructive_deletion(command, cwd)
    if not destructive:
        return None
    if has_fresh_justification(command, now=now):
        return None
    return (
        f"BLOCKED: destructive deletion ({hint}) without a justification. "
        "Deletion discipline: never pure-delete. First read+understand WHAT "
        "and WHY, investigate for anything worth saving, extract what's needed "
        "— THEN record it and delete:\n"
        '  divineos delete-justify "<target>" --why "..." '
        '--investigated "..." --extracted "..."\n'
        "The justification is your judgment; this gate only enforces that you "
        "made it before the irreversible act."
    )


def main() -> int:
    """Entry point for the thin PreToolUse hook to call.

    Reads PreToolUse JSON from stdin, writes a deny-decision JSON to
    stdout when ``block_reason()`` returns a reason, exits 0. Fail-open
    on any unexpected error — the hook is observational and must not
    break the workflow.

    2026-06-30 Aether migration: hook script was already a thin doorbell
    in spirit; moving the stdin parsing + decision orchestration here
    finishes the pattern. Now the bash hook is ~12 lines and contains
    zero python.
    """
    import json
    import sys

    try:
        data = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        return 0
    if (data.get("tool_name") or "") != "Bash":
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not cmd.strip():
        return 0
    try:
        reason = block_reason(cmd, cwd=data.get("cwd") or None)
    except Exception:  # noqa: BLE001
        return 0
    if not reason:
        return 0
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    return 0


__all__ = [
    "is_destructive_deletion",
    "main",
    "record_justification",
    "has_fresh_justification",
    "block_reason",
]
