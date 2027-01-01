"""What a hook says arrives in the form that is delivered.

On a tool moment only a JSON object with ``hookSpecificOutput.additionalContext`` reaches the model (measured
2026-11-28, see core/hook_router.main). At session start plain stdout does. Hooks that printed anything else looked
healthy and said nothing.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
HOOKS = REPO / ".claude" / "hooks"
# The bash on PATH. A bare "bash" lets Windows pick System32's WSL shell, which cannot see this checkout.
BASH = shutil.which("bash") or "bash"

TOOL_MOMENT_SPEAKERS = [
    "wwnd-tool-prime.sh",
    "safe-opposite-edit-check.sh",
    "rederivation-detector.sh",
]


def _source(name: str) -> str:
    return (HOOKS / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", TOOL_MOMENT_SPEAKERS)
def test_a_tool_moment_speaker_uses_the_delivered_form(name):
    # In a window where the edit reminder has already moved into the house (2026-11-15), there is no shell file:
    # the same words must then be a registered tool-moment surface, which delivers them in that form.
    if not (HOOKS / name).exists() and name == "wwnd-tool-prime.sh":
        core = REPO / "src" / "divineos" / "core"
        assert (core / "wwnd_tool_prime.py").is_file()
        assert 'register("PreToolUse", "wwnd_tool_prime"' in (core / "hook_surfaces.py").read_text(
            encoding="utf-8"
        )
        return
    assert "say_to_the_model PreToolUse" in _source(name)


def test_the_helper_prints_the_delivered_form():
    done = subprocess.run(
        [
            BASH,
            "-c",
            "source .claude/hooks/_lib.sh; printf 'a \"quote\" \\nand a dash \\xe2\\x80\\x94' "
            "| say_to_the_model PreToolUse",
        ],
        cwd=REPO,
        capture_output=True,
        timeout=60,
        check=False,
    )
    body = json.loads(done.stdout.decode("utf-8"))["hookSpecificOutput"]
    assert body["hookEventName"] == "PreToolUse"
    assert '"quote"' in body["additionalContext"]
    assert "\u2014" in body["additionalContext"]


def test_the_rederivation_warning_reaches_stdout(tmp_path):
    # A throwaway HOME for the hook's own state; git still reads the real one's safe-directory setting.
    env = dict(
        os.environ,
        HOME=tmp_path.as_posix(),
        GIT_CONFIG_GLOBAL=(Path.home() / ".gitconfig").as_posix(),
    )
    said = ""
    for flags in ("--a", "--b", "--c"):
        payload = json.dumps({"tool_input": {"command": f"git log {flags}"}})
        done = subprocess.run(
            [BASH, ".claude/hooks/rederivation-detector.sh"],
            input=payload.encode("utf-8"),
            cwd=REPO,
            env=env,
            capture_output=True,
            timeout=120,
            check=False,
        )
        said += done.stdout.decode("utf-8")
    assert said.strip(), done.stderr.decode("utf-8", "replace")[-600:]
    assert "rg -n" in json.loads(said)["hookSpecificOutput"]["additionalContext"]


def test_the_resolver_warning_is_not_sent_to_the_dropped_stream():
    speaking = [
        ln for ln in _source("resolver-health-check.sh").splitlines() if "[resolver-health]" in ln
    ]
    assert speaking
    assert not [ln for ln in speaking if ">&2" in ln]


@pytest.mark.parametrize("name", ["load-character-sheet.sh", "resolver-health-check.sh"])
def test_it_has_its_own_start_up_room_and_is_not_in_the_queue(name):
    """The queue shows only its start, and cannot print at all when the interpreter is missing."""
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    at_start = [h["command"] for g in settings["hooks"]["SessionStart"] for h in g["hooks"]]
    assert any(name in c for c in at_start)
    roster = _source("session-init-once.sh").split('INIT_HOOKS="', 1)[1].split('\n"', 1)[0]
    assert name not in [ln.strip() for ln in roster.splitlines()]


def test_the_warning_is_heard_when_there_is_no_interpreter(tmp_path):
    """The one case it exists for: the resolver returns nothing."""
    hooks = tmp_path / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, capture_output=True)
    (hooks / "resolver-health-check.sh").write_text(
        _source("resolver-health-check.sh"), encoding="utf-8", newline="\n"
    )
    (hooks / "_lib.sh").write_text(
        "find_divineos_python() { return 1; }\n", encoding="utf-8", newline="\n"
    )
    done = subprocess.run(
        [BASH, ".claude/hooks/resolver-health-check.sh"],
        cwd=tmp_path,
        capture_output=True,
        timeout=60,
        check=False,
    )
    assert "RESOLVER DARK" in done.stdout.decode("utf-8", "replace")


def test_the_character_sheet_prints_plain_text():
    assert 'json.dumps({"additionalContext"' not in _source("load-character-sheet.sh")
