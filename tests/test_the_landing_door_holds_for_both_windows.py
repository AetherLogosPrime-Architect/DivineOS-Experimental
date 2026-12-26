"""stamp-ready asks the both-windows hold before it changes anything (Dad, 2026-12-24)."""

from __future__ import annotations

import json
import subprocess

from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import both_houses


def test_a_held_job_is_not_stamped(monkeypatch) -> None:
    calls: list[list[str]] = []

    def fake(args, **kwargs):
        calls.append(list(args))
        body = {"headRefName": "job", "title": "t", "body": "", "isDraft": True, "state": "OPEN"}
        return subprocess.CompletedProcess(args, 0, stdout=json.dumps(body), stderr="")

    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setattr(both_houses, "hold", lambda *a, **k: "aria's window: not there")
    done = CliRunner().invoke(cli, ["stamp-ready", "7", "--audit-round", "round-x"])

    assert done.exit_code == 1, done.output
    assert "held, not working in both windows: aria's window" in done.output
    assert not any(a[:3] in (["gh", "pr", "edit"], ["gh", "pr", "ready"]) for a in calls)
