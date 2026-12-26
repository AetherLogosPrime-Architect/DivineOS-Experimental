"""Say, at the end of a reply, when a change-set was just parked in a stash.

A stash leaves a clean tree, so every surface that hunts for unfinished work reports all-clear while the parked change
sits on no branch, and one careless clear takes it. This moved out of `.claude/hooks/parked-work-must-not-be-invisible.sh`
(decided 2026-11-17 in `my_seven_stop_hooks_each_decided_draft_2026-11-17.md`: pure information, becomes a router surface;
Dad 2026-12-05: work through the hooks one at a time, the plan already exists). The words are the old hook's, unchanged.

It never refuses and reads no transcript. Its one cost is a single `git stash list` call. The clock and the repository are
arguments so every case is an ordinary function call with a known answer.
"""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

#: A stash newer than this is "just parked". The old hook's own window, kept.
RECENT_SECONDS = 3600
#: The oldest stash is named only when it has waited longer than this.
OLD_AFTER_DAYS = 30

_GIT_TIMEOUT_SECONDS = 10


class StashUnreadable(RuntimeError):
    """Git could not say what is parked. Never the same answer as "nothing is parked".

    An empty list used to stand for both, so the one note whose whole job is to say that parked work exists went
    quiet exactly when git was broken (Aria's "silence is not the same as none", 2026-12-06). The router already has
    the honest word for it, `could-not-run`: `parked_work_surface` turns any raise into that state, so the failure
    only has to stop being swallowed here.
    """


def _stash_times(repo_root: Path) -> list[int]:
    """The creation time (seconds since the epoch) of every stash, newest first.

    An empty list means git ran and there are none. If git could not run, or ran and failed, it raises
    `StashUnreadable`: one path, no fallback."""
    try:
        done = subprocess.run(
            ["git", "stash", "list", "--format=%ct"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise StashUnreadable(f"git could not run: {type(exc).__name__}") from exc
    if done.returncode != 0:
        raise StashUnreadable(f"git stash list failed with status {done.returncode}")
    out = done.stdout
    times = []
    for line in out.splitlines():
        line = line.strip()
        if line.isdigit():
            times.append(int(line))
    return times


def news(
    repo_root: Path, now: float | None = None, recent_seconds: int = RECENT_SECONDS
) -> str | None:
    """The text to say about parked work, or None when no stash was made inside the window."""
    times = _stash_times(Path(repo_root))
    if not times:
        return None
    now = time.time() if now is None else now
    recent = sum(1 for t in times if t > now - recent_seconds)
    if not recent:
        return None
    total = len(times)
    lines = [
        "",
        "## PARKED WORK JUST GREW -- and this drawer is listed nowhere else",
        "",
    ]
    if total == 1:
        lines.append("  This is the only parked change-set in this repository.")
    else:
        lines.append(f"  That makes {total} parked change-sets here, {recent} from this stretch.")
    age_days = int((now - min(times)) // 86400)
    if age_days > OLD_AFTER_DAYS:
        lines.append(f"  The oldest has waited {age_days} days for somebody to come back to it.")
    lines += [
        "",
        "  Parking is fine. Nothing is blocked and nothing needs undoing. The point",
        "  is that a parked change is INVISIBLE: it leaves a clean tree, so every",
        "  surface hunting unfinished work reports all-clear, and its contents sit",
        "  on no branch. One careless clear takes the whole drawer with it.",
        "",
        "  See what is in there:   git stash list",
        "  See one set's contents: git stash show --include-untracked --stat stash@{N}",
        "  Make one safe forever:  git tag -a preserve/<name> stash@{N} -m '<why>'",
        "",
    ]
    return "\n".join(lines)
