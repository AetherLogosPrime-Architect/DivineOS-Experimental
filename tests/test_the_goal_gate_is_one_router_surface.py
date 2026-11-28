"""require-goal.sh runs the whole pre-tool-use gate from inside the PreToolUse doorbell, not as its own shell hook.

The shell hook started a shell and then Python on every Edit, Write, NotebookEdit and Bash call (about 1,300 s
over 702 runs in the timing log, median 1.4 s, p95 4.4 s) to run one module, `hooks/pre_tool_use_gate.py`, with
its stderr thrown away and every internal error failing open silently. Behind the router it is one surface that
calls a new pure `decide(payload)` on that module, so `main()` and the surface share one copy of every gate.

What this pins, from the walk (walk-32be3745c10b):
  * EQUIVALENCE: for every payload in scope the surface refuses exactly when `main()` printed a deny, with the
    same reason byte for byte, and says nothing exactly when `main()` printed nothing.
  * SCOPE: the shell hook watched Edit, Write, NotebookEdit and Bash only. The surface declares those four, so
    it cannot start refusing Read, Glob, Grep or PowerShell (the gap found on the first gate I tried to move).
  * ITS OWN REMEDY: `divineos goal add`, bare and chained and by venv path, is never refused for having no goal.
  * LOUD, NOT SILENT: an exception inside the gate is a could-not-run outcome by name, never a quiet pass.
  * RETIRED: no shell registration, the old file archived.

One deliberate wire difference, stated here so nobody finds it later: the module's soft advisory returned
`permissionDecision: allow` with context, which auto-approves the call; the router carries a spoken text as
context only and leaves the permission flow alone. That is a tightening.

Dad, 2026-11-28: "I want you and Aria to fix the hook issue today once and for all.. the seven doorbell
consolidation".
"""

from __future__ import annotations

import json
import os
from io import StringIO
from pathlib import Path

import pytest

from divineos.hooks import pre_tool_use_gate as gate

REPO = Path(__file__).resolve().parents[1]
ARCHIVED = REPO / "archive" / "superseded" / ".claude" / "hooks" / "require-goal.sh"
SETTINGS = REPO / ".claude" / "settings.json"


@pytest.fixture(autouse=True)
def _isolated_home(tmp_path, monkeypatch):
    """Redirect ~/.divineos to a tmp dir so the gate does not touch real state."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    original_home = Path.home
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    original_expanduser = os.path.expanduser
    monkeypatch.setattr(
        os.path,
        "expanduser",
        lambda p: str(tmp_path) + p[1:] if p.startswith("~") else original_expanduser(p),
    )
    yield
    monkeypatch.setattr(Path, "home", original_home)


PAYLOADS = [
    {
        "tool_name": "Edit",
        "tool_input": {"file_path": "src/divineos/core/x.py", "old_string": "a", "new_string": "b"},
    },
    {
        "tool_name": "Write",
        "tool_input": {"file_path": "src/divineos/core/new.py", "content": "x = 1\n"},
    },
    {"tool_name": "NotebookEdit", "tool_input": {"notebook_path": "n.ipynb", "new_source": "x"}},
    {"tool_name": "Bash", "tool_input": {"command": "git commit -m 'x'"}},
    {"tool_name": "Bash", "tool_input": {"command": "git status"}},
    {"tool_name": "Bash", "tool_input": {"command": "ls src/"}},
    {"tool_name": "Bash", "tool_input": {"command": "divineos briefing"}},
    {"tool_name": "Bash", "tool_input": {"command": "rm -rf build/"}},
]


def _old_decision(payload, monkeypatch, capsys):
    """What the shell hook printed: main() reading the payload from stdin."""
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(payload)))
    gate.main()
    out = capsys.readouterr().out.strip()
    return json.loads(out)["hookSpecificOutput"] if out else None


def _surface(payload):
    from divineos.core.hook_surfaces import pre_tool_use_gate_surface

    return pre_tool_use_gate_surface(payload)


@pytest.mark.parametrize(
    "payload", PAYLOADS, ids=lambda p: f"{p['tool_name']}:{str(p['tool_input'])[:40]}"
)
def test_the_surface_decides_exactly_as_the_old_hook_printed(payload, monkeypatch, capsys):
    old = _old_decision(payload, monkeypatch, capsys)
    outcome = _surface(payload)
    if old is None:
        assert outcome is None or (outcome.refused is False and not outcome.output)
    elif old["permissionDecision"] == "deny":
        assert outcome is not None and outcome.refused is True
        assert outcome.json_deny is True, "the gate denies by the permission decision, never exit 2"
        assert outcome.reason == old["permissionDecisionReason"]
    else:
        assert outcome is not None and outcome.refused is False
        assert outcome.output == old["additionalContext"]


def test_decide_is_the_one_copy_main_prints_from(monkeypatch, capsys):
    payload = PAYLOADS[3]
    decision = gate.decide(payload)
    monkeypatch.setattr("sys.stdin", StringIO(json.dumps(payload)))
    gate.main()
    printed = capsys.readouterr().out.strip()
    assert (json.loads(printed) if printed else None) == decision


@pytest.mark.parametrize(
    "command",
    [
        "divineos goal add 'work on the hooks'",
        "cd C:/w-hook-voice && divineos goal add 'work on the hooks'",
        "C:/w-hook-voice/.venv/Scripts/divineos goal add 'work on the hooks'",
    ],
)
def test_its_own_remedy_is_never_refused_for_having_no_goal(command):
    outcome = _surface({"tool_name": "Bash", "tool_input": {"command": command}})
    refused = outcome is not None and outcome.refused
    assert not refused, f"the goal gate blocked its own remedy: {command}"


def test_an_exception_inside_the_gate_is_reported_by_name_and_never_passes_quietly(monkeypatch):
    def boom(payload):
        raise RuntimeError("the gate broke")

    monkeypatch.setattr(gate, "decide", boom)
    outcome = _surface(PAYLOADS[0])
    assert outcome is not None
    assert outcome.refused is False
    assert outcome.state == "could-not-run"
    assert "RuntimeError" in (outcome.error or "")


def test_it_is_registered_for_exactly_the_four_tools_the_shell_hook_watched():
    from divineos.core import hook_router, hook_surfaces

    hook_surfaces.install()
    assert "pre_tool_use_gate" in hook_router.registered("PreToolUse")
    assert hook_router.scope_of("PreToolUse", "pre_tool_use_gate") == frozenset(
        {"Edit", "Write", "NotebookEdit", "Bash"}
    )


def test_it_is_no_longer_a_shell_hook_and_the_old_file_is_archived():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    commands = [
        hook["command"]
        for groups in settings["hooks"].values()
        for group in groups
        for hook in group["hooks"]
    ]
    assert not any("require-goal.sh" in c for c in commands)
    assert ARCHIVED.exists()
    assert not (REPO / ".claude" / "hooks" / "require-goal.sh").exists()
