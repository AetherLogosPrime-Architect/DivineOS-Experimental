"""Runs that went past their own time limit, which "started and never ended" cannot see.

The notice Dad sees ("a hook didn't answer in time, so it didn't check this action") describes a hook cut
at its limit. The wrapper can still write that hook's end row late, so counting only starts with no end
row reads such a session as almost clean (Aria, 2026-11-28: 1 unclosed in 12,142 while 351 runs went over
10 s). This joins each finished run to the timeout on its own entry in .claude/settings.json.

It states what it cannot know: a hook registered more than once takes its smallest limit, because the
timing log does not say which registration a run came from; a hook with no limit on its entry is reported
apart and never counted as fine.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

_HOOK_FILE = re.compile(r"/hooks/([\w.\-]+\.(?:sh|py))")
_ID_TAIL = re.compile(r"-\d+-\d+$")


@dataclass
class OverLimit:
    over: Counter = field(default_factory=Counter)  # hook -> runs past its limit
    finished: Counter = field(default_factory=Counter)  # hook -> runs with a known limit that ended
    worst: dict = field(default_factory=dict)  # hook -> its slowest run, in seconds
    no_limit: Counter = field(default_factory=Counter)  # hook -> ended runs with no known limit


def limits_from_settings(settings_path: str | Path) -> dict[str, float]:
    """Hook file name -> its time limit in seconds (the smallest, if registered more than once)."""
    data = json.loads(Path(settings_path).read_text(encoding="utf-8"))
    limits: dict[str, float] = {}
    for groups in data.get("hooks", {}).values():
        for group in groups:
            for hook in group.get("hooks", []):
                found = _HOOK_FILE.search(hook.get("command", ""))
                timeout = hook.get("timeout")
                if not found or not isinstance(timeout, (int, float)):
                    continue
                name = found.group(1)
                limits[name] = min(float(timeout), limits.get(name, float(timeout)))
    return limits


def hook_name(run_id: str) -> str:
    """The hook file name inside a timing-log id such as ``front-door.sh-22774-1795840826193``."""
    return _ID_TAIL.sub("", run_id)


def over_limit(rows: list[dict], session: str, limits: dict[str, float]) -> OverLimit:
    """Count one session's finished runs against their own limits. Never sums across sessions."""
    result = OverLimit()
    for row in rows:
        if row.get("phase") != "end" or (row.get("session") or "none") != session:
            continue
        try:
            seconds = int(row["duration_ms"]) / 1000
        except (KeyError, TypeError, ValueError):
            continue
        hook = hook_name(row.get("id", ""))
        limit = limits.get(hook)
        if limit is None:
            result.no_limit[hook] += 1
            continue
        result.finished[hook] += 1
        result.worst[hook] = max(seconds, result.worst.get(hook, 0.0))
        if seconds > limit:
            result.over[hook] += 1
    return result
