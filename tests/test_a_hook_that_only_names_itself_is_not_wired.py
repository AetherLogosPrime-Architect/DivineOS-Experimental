"""A hook's own header is not a caller: the register called a hook wired because it named itself.

Aether's cold read of #924, 2026-12-13. `collect()` calls a hook wired by "called by another script" when its name
appears in the text of scripts/, setup/, .git/hooks and .claude/hooks, and the last of those folders includes the hook's
OWN file, whose header says `Usage: that-hook.sh`. He modelled the logic over all 138 hooks with main's settings: exactly
one hook was "called by another script" only through naming itself, and it was the one whose own header says
"intentionally unwired". So the register, the tool the house leans on to find what is plugged in, said wired about the
hook that says it is not.

Both directions are pinned: a self-mention does not count, and a real caller (a script, or another hook) still does.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import generate_automation_register as gen


@pytest.fixture
def house(tmp_path: Path, monkeypatch) -> dict[str, Path]:
    root = tmp_path / "repo"
    hooks = root / ".claude" / "hooks"
    scripts = root / "scripts"
    git_hooks = root / ".git" / "hooks"
    for d in (hooks, scripts, git_hooks):
        d.mkdir(parents=True)
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps({"hooks": {}}), encoding="utf-8")
    monkeypatch.setattr(gen, "ROOT", root)
    monkeypatch.setattr(gen, "HOOKS_DIR", hooks)
    monkeypatch.setattr(gen, "GIT_HOOKS", git_hooks)
    monkeypatch.setattr(gen, "SETTINGS", settings)
    monkeypatch.setattr(gen, "_mainline_ref", lambda: None)
    monkeypatch.setattr(gen, "_git_last_touched", lambda *a, **k: "")
    return {"hooks": hooks, "scripts": scripts}


def _row(name: str) -> dict:
    return next(r for r in gen.collect() if r["name"] == name)


def test_a_hook_whose_only_mention_is_its_own_header_is_not_wired(house) -> None:
    (house["hooks"] / "lonely.sh").write_text(
        "#!/bin/bash\n# lonely.sh -- Usage: lonely.sh <seat>\necho hi\n", encoding="utf-8"
    )
    row = _row("lonely.sh")
    assert row["wired"] is False, row
    assert "NOTHING CALLS" in row["via"], row


def test_a_script_that_names_the_hook_still_counts_as_a_caller(house) -> None:
    (house["hooks"] / "called.sh").write_text("#!/bin/bash\n# called.sh\n", encoding="utf-8")
    (house["scripts"] / "runner.sh").write_text("bash .claude/hooks/called.sh\n", encoding="utf-8")
    row = _row("called.sh")
    assert row["wired"] is True and row["via"] == "called by another script", row


def test_another_hook_that_names_the_hook_still_counts_as_a_caller(house) -> None:
    (house["hooks"] / "inner.sh").write_text("#!/bin/bash\n# inner.sh\n", encoding="utf-8")
    (house["hooks"] / "outer.sh").write_text("#!/bin/bash\nbash inner.sh\n", encoding="utf-8")
    assert _row("inner.sh")["wired"] is True
    assert (
        _row("outer.sh")["wired"] is False
    )  # nothing names outer.sh but outer.sh's own header, if any
