"""Is the main house passing its own checks right now?

Why: main failed on every run from #886 on (2026-12-28), across three merges, and nothing carried that to a seat.
The stamp step asks, because every merge passes through it. It only speaks; the mend for a red main must stamp too.
"""

from __future__ import annotations

import json
import subprocess
from typing import Callable

WORKFLOW = "Tests & Lint"


def red_line(run: Callable = subprocess.run) -> str:
    """Empty when the latest finished test run on main passed; otherwise one plain sentence."""
    command = ["gh", "run", "list", "--branch", "main", "--workflow", WORKFLOW]
    command += ["--limit", "5", "--json", "status,conclusion,displayTitle"]
    try:
        done = run(
            command, capture_output=True, text=True, encoding="utf-8", timeout=30, check=True
        )
        # A cancelled or skipped run judged nothing, so it is neither green nor red.
        finished = [
            r
            for r in json.loads(done.stdout)
            if r.get("status") == "completed"
            and r.get("conclusion") not in ("cancelled", "skipped")
        ]
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return (
            f"[main] could not read the main house's checks ({type(exc).__name__}); "
            "not the same as passing."
        )
    if not finished:
        return "[main] could not read the main house's checks (no finished run); not passing."
    latest = finished[0]
    if latest.get("conclusion") == "success":
        return ""
    return (
        f"MAIN IS RED: its last finished test run ({latest.get('displayTitle', '?')}) ended "
        f"'{latest.get('conclusion')}'. Nothing will merge cleanly until that is mended."
    )
