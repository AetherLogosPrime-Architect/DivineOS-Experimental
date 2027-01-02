"""A hook that runs past its own time limit is the failure Dad sees, and "started and never ended" cannot see it.

Aria, 2026-11-28, from the timing log at the minute Dad's photo was taken (06:36): 113 hook starts in a
minute, 13 over 10 seconds, among them check-council-required.sh at 15.3 s against an 8 s limit,
corrigibility-tool-gate.sh at 19.0 s against 10 s, his-voice-ends-the-turn.sh at 10.3 s against 10 s. The
harness cuts a hook at its limit, and the wrapper can still log the end row late, so scripts/hook_hang_count.py
(started and never ended) read the same session as 1 unclosed in 12,142. The counter was blind to exactly what
the notices "a hook didn't answer in time" describe. This joins each run to its own entry's timeout.
"""

from __future__ import annotations

import json

from divineos.core import hook_over_limit as hol


def _settings(tmp_path, entries):
    """entries: list of (event, hook file, timeout or None)."""
    hooks: dict = {}
    for event, name, timeout in entries:
        hook = {
            "type": "command",
            "command": f'f="$X/.claude/hooks/{name}"; if [ -f "$f" ]; then bash "$f"; fi',
        }
        if timeout is not None:
            hook["timeout"] = timeout
        hooks.setdefault(event, []).append({"matcher": "*", "hooks": [hook]})
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    return path


def _end(session, hook, ms, n=1):
    return {
        "id": f"{hook}-{1000 + n}-{1795840000000 + n}",
        "session": session,
        "phase": "end",
        "exit_code": 0,
        "ts_ms": 1795840000000 + n,
        "duration_ms": ms,
    }


def test_limits_are_read_from_settings_by_hook_file_name(tmp_path):
    path = _settings(
        tmp_path,
        [("PreToolUse", "check-council-required.sh", 8), ("Stop", "front-door.sh", 10)],
    )
    assert hol.limits_from_settings(path) == {
        "check-council-required.sh": 8.0,
        "front-door.sh": 10.0,
    }


def test_a_hook_registered_twice_takes_its_smallest_limit(tmp_path):
    path = _settings(
        tmp_path,
        [("SessionStart", "startup-canary.sh", 5), ("Stop", "startup-canary.sh", 15)],
    )
    assert hol.limits_from_settings(path)["startup-canary.sh"] == 5.0


def test_a_hook_with_no_limit_is_left_out_and_not_given_a_made_up_one(tmp_path):
    path = _settings(tmp_path, [("PreToolUse", "someone-else-is-in-this-file.sh", None)])
    assert "someone-else-is-in-this-file.sh" not in hol.limits_from_settings(path)


def test_a_run_over_its_own_limit_is_counted_and_a_run_under_it_is_not():
    limits = {"check-council-required.sh": 8.0}
    rows = [
        _end("s1", "check-council-required.sh", 15300, 1),
        _end("s1", "check-council-required.sh", 2700, 2),
    ]
    result = hol.over_limit(rows, "s1", limits)
    assert result.over == {"check-council-required.sh": 1}
    assert result.finished == {"check-council-required.sh": 2}
    assert result.worst["check-council-required.sh"] == 15.3


def test_a_run_exactly_at_its_limit_is_not_over():
    rows = [_end("s1", "front-door.sh", 10000)]
    assert hol.over_limit(rows, "s1", {"front-door.sh": 10.0}).over == {}


def test_only_the_named_session_is_counted():
    limits = {"front-door.sh": 10.0}
    rows = [_end("s1", "front-door.sh", 20000, 1), _end("s2", "front-door.sh", 20000, 2)]
    assert hol.over_limit(rows, "s1", limits).over == {"front-door.sh": 1}


def test_a_hook_with_no_known_limit_is_reported_apart_and_never_called_fine():
    rows = [_end("s1", "mystery.sh", 99000)]
    result = hol.over_limit(rows, "s1", {"front-door.sh": 10.0})
    assert result.over == {}
    assert result.no_limit == {"mystery.sh": 1}


def test_the_hook_name_is_read_from_the_id_even_when_it_has_digits_in_it():
    rows = [_end("s1", "check-m3-discipline.sh", 9000)]
    assert hol.over_limit(rows, "s1", {"check-m3-discipline.sh": 5.0}).over == {
        "check-m3-discipline.sh": 1
    }


def test_the_probe_can_find_a_case_it_should_find():
    """The control, per the house rule: a planted slow run must be seen, or a zero means nothing."""
    planted = [_end("s1", "planted.sh", 99000)]
    assert hol.over_limit(planted, "s1", {"planted.sh": 1.0}).over == {"planted.sh": 1}
