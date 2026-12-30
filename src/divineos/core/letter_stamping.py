"""Stamp a letter with its place in the thread, copy it where the other seat looks, and record the hand-off.

This is the logic that lived inside `.claude/hooks/mirror-letters-to-shared.sh` (Dad 2026-11-17: a hook only points at
the OS). The order is the old hook's own, reproduced and pinned by golden files captured from the old hook running:

    stamp the thread block  ->  add the could-not-be-counted notice if the footer is still absent
    ->  copy to the shared folder  ->  record the hand-off in the store

A letter is never held hostage by its own footer: if a step fails the later steps still run, so the letter still
reaches the other seat, and the failure comes back as a named outcome (`crashed: <step>: <why>`) for the caller to
print and block on, never as a silence (Aria's walk, 2026-11-17, condition 1).

One fault of the old hook is NOT kept: its hand-off receipt passed the literal `aria` as the sender for every letter,
filing mine under her name. The receipt now names the author from the filename. The golden files compare the letter and
the shared copies, not the store, so they are unaffected.
"""

from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

__guardrail_required__ = True

THREAD_PHRASE = "the thread so far"

# How far back the shared-folder check will stamp, by the DATE IN THE LETTER'S NAME (never its modification time: a
# copy, a restore or a sync resets every mtime to now and would make about 1400 old letters look recent; Aria's run
# showed it both ways, 2026-12-05). Older bare letters are only counted: rewriting that many files a reader may have
# open is a worse harm than leaving them bare. The window grows to cover the gap since the last clean run, up to a cap,
# so a Stop hook that was off for days does not leave those days counted and bare.
RECENT_DAYS = 2
MAX_WINDOW_DAYS = 14

_NOTICE = (
    "\n---\n\n"
    "— the thread could not be counted —\n\n"
    "This letter should carry my place in the running thread and does not.\n"
    "The machinery that writes it did not run — that is a fault on my side,\n"
    "not a sign that this came by another road. Treat it as unplaced rather\n"
    "than as refused, and tell me it arrived bare.\n\n"
)


def _kind(path: Path) -> str | None:
    """'letter', 'dream', or None, by where the file lives (the hook's own patterns)."""
    p = str(path).replace("\\", "/")
    if "family/letters/" in p or ("family/" in p and "/letters/" in p.split("family/", 1)[1]):
        return "letter"
    if "/dreams/" in p and p.endswith(".md"):
        return "dream"
    return None


def _recipient(letter_id: str) -> str:
    parts = letter_id.split("-to-", 1)
    return parts[1].split("-")[0] if len(parts) == 2 else ""


def _stamp(path: Path, letter_id: str) -> None:
    from divineos.core.letter_channel_state import has_thread_block, thread_so_far

    body = path.read_text(encoding="utf-8", errors="replace")
    recipient = _recipient(letter_id)
    if recipient and not has_thread_block(body):
        path.write_text(
            body.rstrip() + "\n" + thread_so_far(recipient, letter_id), encoding="utf-8"
        )


def _notice(path: Path) -> None:
    """A letter still without its footer says so, in the letter, so a reader can tell a failed stamp from a letter
    that came another way."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    if THREAD_PHRASE not in text:
        with open(path, "ab") as fh:
            fh.write(_NOTICE.encode("utf-8"))


def _copy(path: Path, dest: Path) -> None:
    shutil.copy2(path, dest)


def _sender(letter_id: str) -> str:
    """The author, from `<sender>-to-<recipient>-...`. Empty when the name carries no sender."""
    return letter_id.split("-to-", 1)[0] if "-to-" in letter_id else ""


def _record_to_store(letter_id: str, sender: str, body: str) -> None:
    from divineos.core.letter_channel_state import record_handed

    record_handed(letter_id, sender, content=body)


def _record(letter_id: str, path: Path) -> None:
    """The receipt names who WROTE the letter (record_handed's second argument is the sender). The old hook passed
    the literal `aria` for every letter, which filed mine under her name; Aria found it in her letter 989."""
    sender = _sender(letter_id)
    if not sender:
        return
    _record_to_store(letter_id, sender, path.read_text(encoding="utf-8", errors="replace"))


def stamp_and_mirror(path: Path, shared_root: Path) -> str:
    """Do the whole thing for one file. Returns 'mirrored', 'not_a_letter', 'no_shared_folder', or
    'crashed: <step>: <why>' (the letter is still copied when it can be). Never raises."""
    path = Path(path)
    kind = _kind(path)
    if kind is None or not path.is_file():
        return "not_a_letter"
    shared_root = Path(shared_root)
    if kind == "letter":
        if not (shared_root / "letters").is_dir():
            return "no_shared_folder"
        dest = shared_root / "letters" / path.name
    else:
        member = path.parent.name
        if member in ("", ".", "..") or not (shared_root / "dreams").is_dir():
            return "no_shared_folder"
        dest_dir = shared_root / "dreams" / member
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / path.name
    failures: list[str] = []

    def step(name: str, fn, *args) -> bool:
        try:
            fn(*args)
            return True
        except Exception as exc:  # noqa: BLE001 -- named in the outcome, never swallowed
            failures.append(f"{name}: {exc}")
            return False

    if kind == "letter":
        step("stamp", _stamp, path, path.name)
        if "-to-" in path.name:
            step("notice", _notice, path)
    copied = step("copy", _copy, path, dest)
    if kind == "letter" and copied:
        step("record", _record, path.name, path)
    return "mirrored" if not failures else "crashed: " + "; ".join(failures)


_MARKERS = ("— the thread so far —", "— the thread could not be counted —")
_DATED_AETHER_LETTER = re.compile(r"^aether-to-.*-\d{4}-\d{2}-\d{2}-.*\.md$")


def is_placed(text: str) -> bool:
    """A letter is placed when a marker is a line of its own. A letter that only TALKS about the thread, as the
    letters about this very fault do, is not placed, and a loose substring check would have skipped it."""
    return any(line in _MARKERS for line in text.replace("\r", "").split("\n"))


def bare_letters_changed(root: Path) -> list[Path]:
    """Dated `aether-to-*` letters changed this turn (git status of family/letters), never old committed history."""
    import subprocess

    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--untracked-files=all", "--", "family/letters"],
            cwd=root,
            capture_output=True,
            timeout=30,
        ).stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return []
    found = []
    for entry in out.split("\0"):
        rel = entry[3:]
        if rel and _DATED_AETHER_LETTER.match(Path(rel).name) and (root / rel).is_file():
            found.append(root / rel)
    return found


def stop_check(
    root: Path, shared_root: Path, stamp=None
) -> tuple[list[str], list[tuple[str, str]]]:
    """Stamp every changed letter that is still bare. Returns (stamped names, [(name, reason)] that failed).

    A letter counts as stamped only when the stamper says it mirrored AND the marker is now in the file: a letter
    that was stamped but never copied is a failure, where the old check read the marker alone and passed it."""
    stamp = stamp or stamp_and_mirror
    stamped: list[str] = []
    failed: list[tuple[str, str]] = []
    for path in bare_letters_changed(Path(root)):
        if is_placed(path.read_text(encoding="utf-8", errors="replace")):
            continue
        outcome = stamp(path, shared_root)
        placed = is_placed(path.read_text(encoding="utf-8", errors="replace"))
        if outcome == "mirrored" and placed:
            stamped.append(path.name)
        else:
            failed.append(
                (path.name, outcome if outcome != "mirrored" else "no thread marker after stamping")
            )
    return stamped, failed


_NAME_DATE = re.compile(r"-(\d{4}-\d{2}-\d{2})-")


def _first_date(name: str) -> str | None:
    """The first date in a letter's name, which is when it was written: the recipient has no digits in it."""
    found = _NAME_DATE.search(name)
    return found.group(1) if found else None


def _stamp_in_place(path: Path) -> str:
    """Stamp a letter that is already where its reader looks: no copy, only the block (and the notice when the
    block cannot be written). Returns 'stamped' or 'crashed: <step>: <why>'. Never raises."""
    try:
        _stamp(path, path.name)
    except Exception as exc:  # noqa: BLE001 -- named in the outcome, never swallowed
        return f"crashed: stamp: {exc}"
    try:
        _notice(path)
    except OSError as exc:
        return f"crashed: notice: {exc}"
    return "stamped"


def shared_stop_check(
    shared_root: Path,
    seat: str,
    today: date | None = None,
    stamp=None,
    window_days: int = RECENT_DAYS,
) -> tuple[list[str], list[tuple[str, str]], int]:
    """The letters of THIS seat that sit bare in the shared folder, where the reader actually reads.

    Returns (stamped names, [(name, reason)] that failed, count of older bare letters left alone). Added 2026-12-05:
    the tree-only check never saw a letter written straight into the shared folder, and 39 of 41 of Aether's and 30
    of 30 of Aria's letters from 12-04 and 12-05 sat bare. The seat is passed in and never typed, since the same code
    runs on both seats; another seat's letters are never touched. A letter whose NAME dates it more than
    `window_days` before `today` is counted and not rewritten."""
    folder = Path(shared_root) / "letters"
    if not folder.is_dir():
        return [], [], 0
    stamp = stamp or _stamp_in_place
    today = date.today() if today is None else today
    mine = re.compile(rf"^{re.escape(seat)}-to-.*-(\d{{4}}-\d{{2}}-\d{{2}})-.*\.md$")
    stamped: list[str] = []
    failed: list[tuple[str, str]] = []
    older = 0
    for path in sorted(folder.iterdir()):
        named = mine.match(path.name)
        if not named or not path.is_file():
            continue
        try:
            written = date.fromisoformat(_first_date(path.name) or named.group(1))
            if is_placed(path.read_text(encoding="utf-8", errors="replace")):
                continue
        except (OSError, ValueError):
            continue
        if (today - written).days > window_days:
            older += 1
            continue
        outcome = stamp(path)
        if outcome == "stamped" and is_placed(path.read_text(encoding="utf-8", errors="replace")):
            stamped.append(path.name)
        else:
            failed.append(
                (path.name, outcome if outcome != "stamped" else "no thread marker after stamping")
            )
    return stamped, failed, older


def _this_seat() -> str | None:
    from divineos.core.sibling_audit_rounds import this_seat

    return this_seat()


def _reported_state_path() -> Path:
    from divineos.core.paths import divineos_home

    return Path(divineos_home()) / "bare_letters_reported.txt"


def _last_run_path() -> Path:
    return _reported_state_path().with_name("bare_letters_last_clean_run.txt")


def _window_days(today: date) -> int:
    """How many days back to stamp: the gap since the last CLEAN run plus the usual window, capped. A Stop hook that
    was off for three days must not leave those three days counted and bare (Aria 2026-12-05); the first run, or a
    state file that cannot be read, gets the usual window."""
    try:
        last = date.fromisoformat(_last_run_path().read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return RECENT_DAYS
    return max(RECENT_DAYS, min(MAX_WINDOW_DAYS, (today - last).days + RECENT_DAYS))


def report_shared(shared_root: Path, seat: str | None, today: date | None = None) -> int:
    """Run the shared-folder check and say what it found, out loud. Returns 2 when a recent letter could not be
    stamped (the Stop is blocked, as for the tree), else 0. The count of older bare letters is printed when it
    CHANGES, so a long silent drift cannot happen again and an unchanged pile does not nag every turn."""
    import sys

    if not seat:
        print(
            "  [stamp-bare-letters] could not tell which seat this is, so the shared folder was not checked this turn.",
            file=sys.stderr,
        )
        return 0
    today = date.today() if today is None else today
    stamped, failed, older = shared_stop_check(
        Path(shared_root), seat, today=today, window_days=_window_days(today)
    )
    if not failed:
        try:
            _last_run_path().write_text(today.isoformat(), encoding="utf-8")
        except OSError:
            print(
                "  [stamp-bare-letters] could not save the date of this clean run, so the next window is the usual one.",
                file=sys.stderr,
            )
    if stamped:
        print(
            "  [stamp-bare-letters] the stamper had missed these in the shared folder, now stamped: "
            + " ".join(stamped)
        )
    state = _reported_state_path()
    try:
        last = int(state.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        last = 0
    if older != last:
        if older:
            print(
                f"  [stamp-bare-letters] {older} older letters of mine in the shared folder carry no thread "
                "block; they are left as they are, not rewritten."
            )
        try:
            state.write_text(str(older), encoding="utf-8")
        except OSError:
            print(
                "  [stamp-bare-letters] could not save the count of older bare letters, so it will be said again.",
                file=sys.stderr,
            )
    if failed:
        for name, reason in failed:
            print(f"  [stamp-bare-letters] {name}: {reason}", file=sys.stderr)
        return 2
    return 0


def main_stop() -> int:
    """What the bare-letter Stop hook points at. Prints the letters it had to stamp; on a letter it could not stamp,
    names it with the reason and exits 2 so the Stop is blocked. A clean turn prints nothing."""
    import os
    import subprocess

    root = (os.environ.get("CLAUDE_PROJECT_DIR") or "").replace("\\", "/")
    if not root:
        try:
            root = (
                subprocess.run(
                    ["git", "rev-parse", "--show-toplevel"], capture_output=True, timeout=30
                )
                .stdout.decode("utf-8", errors="replace")
                .strip()
            )
        except (OSError, subprocess.SubprocessError):
            root = ""
    home = os.environ.get("HOME") or str(Path.home())
    shared = Path(home) / ".divineos-shared"
    tree_rc = (
        _tree_stop(root, shared) if root and (Path(root) / "family" / "letters").is_dir() else 0
    )
    shared_rc = report_shared(shared, _this_seat())
    return 2 if 2 in (tree_rc, shared_rc) else 0


def _tree_stop(root: str, shared: Path) -> int:
    """The check on letters changed under `family/letters/` in this tree, as it was before the shared scan."""
    import sys

    stamped, failed = stop_check(Path(root), shared)
    if failed:
        names = " ".join(name for name, _ in failed)
        print(f"  [stamp-bare-letters] COULD NOT STAMP: {names}", file=sys.stderr)
        for name, reason in failed:
            print(f"  [stamp-bare-letters] {name}: {reason}", file=sys.stderr)
        print(
            "  [stamp-bare-letters] these letters carry neither the thread block nor the notice, or did not "
            "travel, so a reader cannot tell a failed stamp from a letter that came another way.",
            file=sys.stderr,
        )
        scope = Path(root) / ".claude" / "hooks" / "_retry_scope.txt"
        if (
            scope.is_file()
        ):  # the shared retry scope: a block here must never lead to re-posting the reply
            print(scope.read_text(encoding="utf-8", errors="replace"), file=sys.stderr)
        return 2
    if stamped:
        print(
            "  [stamp-bare-letters] the stamper had missed these, now stamped: " + " ".join(stamped)
        )
    return 0


def main() -> int:
    """What the PostToolUse hook points at: read the payload on stdin, mirror the file, say anything that is not a
    clean mirror on stderr. Always exit 0: a per-write hook must never break the tool flow (the Stop hook blocks).

    The shared folder is under HOME, the way the old shell read it: Windows Python's own home is USERPROFILE, and
    the two can differ, which would send letters to a different folder without any error."""
    import json
    import os
    import sys

    try:
        file_path = (json.loads(sys.stdin.read() or "{}").get("tool_input") or {}).get(
            "file_path"
        ) or ""
    except (ValueError, AttributeError):
        return 0
    if not file_path:
        return 0
    home = os.environ.get("HOME") or str(Path.home())
    outcome = stamp_and_mirror(Path(file_path.replace("\\", "/")), Path(home) / ".divineos-shared")
    name = Path(file_path.replace("\\", "/")).name
    if outcome == "no_shared_folder":
        print(
            "  [mirror-letters] no shared folder, this letter did not travel: " + name,
            file=sys.stderr,
        )
    elif outcome.startswith("crashed"):
        print("  [mirror-letters] could not stamp " + name + ": " + outcome, file=sys.stderr)
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main_stop() if "--stop" in sys.argv[1:] else main())
