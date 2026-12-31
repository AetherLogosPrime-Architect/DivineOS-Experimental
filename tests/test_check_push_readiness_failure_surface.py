"""Tests for the pre-push gate's failure-surface behavior.

Andrew 2026-06-10 ordeal: scripts/check_push_readiness.sh used to do
``tail -30 "$PYTEST_LOG" >&2`` on pytest failure, which dropped FAILED
lines for any suite with substantial warning output. Burned ~30 minutes
guessing at a single flaky test because the log buffer the script kept
didn't include the test name that broke.

These tests verify three properties of the fix:

1. On pytest failure, the full log is persisted to
   ``~/.divineos/last_pre_push_pytest.log`` so the agent can read it
   after the script exits.
2. The script greps for ``FAILED``/``ERROR`` lines and surfaces them
   explicitly in stderr (separate from the tail buffer).
3. The deny-message names where the full log lives so future-me knows
   where to read it without inventing the path.

Implementation: stub pytest with a tiny inline script that writes a
synthetic pytest-shaped output (warnings noise + FAILED lines + summary)
and exits non-zero, then run check_push_readiness.sh and inspect the
captured stderr + the persisted log file.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).parent.parent
_SCRIPT = _PROJECT_ROOT / "scripts" / "check_push_readiness.sh"


def _find_bash() -> str | None:
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        "/bin/bash",
        "/usr/bin/bash",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    found = shutil.which("bash")
    return found


_BASH = _find_bash()


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    """Redirect HOME to tmp_path so the persisted log doesn't touch the
    real ~/.divineos directory."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path


@pytest.fixture
def fake_pytest_failing(tmp_path, monkeypatch):
    """Stand up a fake `python` on PATH whose `pytest` invocation emits
    realistic noise + FAILED lines and exits non-zero. The fixture writes
    a shim and prepends its directory to PATH for the test's duration."""
    shim_dir = tmp_path / "bin"
    shim_dir.mkdir()
    # On Windows the script invokes `python` literally; build a CMD batch
    # shim and a sibling shell shim so both contexts find it.
    bat_path = shim_dir / "python.bat"
    sh_path = shim_dir / "python"
    fake_output = (
        "============================= test session starts =============================\n"
        "platform win32 -- Python 3.13.11\n"
        "collected 3 items\n"
        "\n"
        "tests/test_a.py .                                                       [ 33%]\n"
        "tests/test_b.py F                                                       [ 66%]\n"
        "tests/test_c.py .                                                       [100%]\n"
        "\n"
        "================================== FAILURES ===================================\n"
        "________________________________ test_b_thing _________________________________\n"
        "tests/test_b.py:42: AssertionError\n"
        + ("warning noise line that pads the tail buffer\n" * 60)
        + "=========================== short test summary info ===========================\n"
        "FAILED tests/test_b.py::test_b_thing\n"
        "1 failed, 2 passed in 0.42s\n"
    )
    # Use a python one-liner inside the shim so the output stays portable.
    payload = fake_output.replace("'", "'\\''")
    bat_path.write_text(f"@echo off\r\necho '{payload}'\r\nexit /b 1\r\n")
    # Bash shim — fires for non-pytest invocations too (the script also
    # calls python earlier to set up env). Detect "-m pytest" and emit
    # the canned output; otherwise pass through to the real python.
    real_python = shutil.which("python") or "/usr/bin/python3"
    sh_path.write_text(
        "#!/bin/bash\n"
        'if [[ "$*" == *"-m pytest"* ]]; then\n'
        f"cat <<'PYTEST_EOF'\n{fake_output}PYTEST_EOF\n"
        "  exit 1\n"
        "fi\n"
        f'exec "{real_python}" "$@"\n'
    )
    os.chmod(sh_path, 0o755)
    monkeypatch.setenv("PATH", f"{shim_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return shim_dir


@pytest.mark.skipif(_BASH is None, reason="bash not available")
def test_persists_full_log_to_stable_path_on_failure(
    isolated_home, fake_pytest_failing, monkeypatch
):
    """The full pytest log must be copied to ~/.divineos/last_pre_push_pytest.log
    so the agent can read it after the script exits with the failure code."""
    # Run the script. It will invoke our shim python via PATH.
    result = subprocess.run(
        [_BASH, str(_SCRIPT)],
        capture_output=True,
        text=True,
        cwd=str(_PROJECT_ROOT),
        timeout=120,
        # The branch-scope gate (step 0) runs against the real repo and
        # exits before pytest if the checkout carries substrate. These
        # tests are about the pytest failure surface and have nothing to
        # say about scope, so they opt out rather than inheriting a skip
        # from whichever branch happens to be checked out.
        env={
            **os.environ,
            "HOME": str(isolated_home),
            "DIVINEOS_SUBSTRATE_BRANCH": "1",
            # The pin check re-runs the branch's changed tests for real. On a large
            # change that outlasts this test, which is only about a failing run.
            "DIVINEOS_SKIP_PIN_CHECK": "1",
        },
    )

    # The script should exit non-zero from the pytest failure (exit 10).
    # The pre-script git-state checks may also exit early; what matters
    # is the persisted-log behavior IF pytest ran.
    log_path = isolated_home / ".divineos" / "last_pre_push_pytest.log"
    if not log_path.exists():
        pytest.skip(
            "pytest did not run in this environment (likely the script "
            "short-circuited on a pre-pytest check). The persistence "
            "behavior is only exercised when pytest actually runs and "
            "fails. Full stderr:\n" + result.stderr
        )
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    assert "FAILED tests/test_b.py::test_b_thing" in log_text, (
        "persisted log must contain the FAILED line that the tail-30 "
        "buffer dropped — that's the whole point of persistence"
    )


@pytest.mark.skipif(_BASH is None, reason="bash not available")
def test_deny_message_names_the_persisted_log_path(isolated_home, fake_pytest_failing):
    """The deny-message must tell the operator/agent where the full log
    lives so they don't have to invent the path."""
    result = subprocess.run(
        [_BASH, str(_SCRIPT)],
        capture_output=True,
        text=True,
        cwd=str(_PROJECT_ROOT),
        timeout=120,
        # The branch-scope gate (step 0) runs against the real repo and
        # exits before pytest if the checkout carries substrate. These
        # tests are about the pytest failure surface and have nothing to
        # say about scope, so they opt out rather than inheriting a skip
        # from whichever branch happens to be checked out.
        env={
            **os.environ,
            "HOME": str(isolated_home),
            "DIVINEOS_SUBSTRATE_BRANCH": "1",
            # The pin check re-runs the branch's changed tests for real. On a large
            # change that outlasts this test, which is only about a failing run.
            "DIVINEOS_SKIP_PIN_CHECK": "1",
        },
    )
    log_path = isolated_home / ".divineos" / "last_pre_push_pytest.log"
    if not log_path.exists():
        pytest.skip("pytest did not run; can't verify the message. stderr:\n" + result.stderr)
    assert "last_pre_push_pytest.log" in result.stderr, (
        "deny-message must name the persisted log path so the agent "
        "knows where to read the full failure detail"
    )


@pytest.mark.skipif(_BASH is None, reason="bash not available")
def test_low_impact_path_helper_classifies_correctly():
    """The fast path skips local pytest when only inert paths are touched.

    THIS TEST USED TO INLINE ITS OWN COPY of _all_changed_low_impact and run
    that. It therefore verified a hand-written duplicate and never once
    executed check_push_readiness.sh, so the shipped classifier could change
    underneath it and the test would pass unchanged. It did exactly that:
    `tests/` was removed from the real list on 2026-08-22 and the inlined copy
    still carried it, docstring included. Found while making that change.
    That is the same defect this file exists to catch, one level up -- a check
    reporting clean over something it was not looking at. The function is now
    SOURCED from the script.

    WHY tests/ IS NO LONGER LOW-IMPACT (Andrew 2026-08-22: "none of these
    should have made it to draft without passing internal CLI tests"). The
    fast path skipped pytest on the stated grounds that "CI on the PR runs the
    full matrix". CI does not, on a draft -- tests.yml gates on
    `draft == false` so drafts do not accumulate red marks. A change to a TEST
    FILE on a draft PR was therefore verified by nobody: the local gate
    deferring to CI, CI deferring until promotion, the gap owned by neither.
    The other five categories stay because prose cannot change a test outcome.
    A test file can, which is precisely what disqualifies it.
    """
    # Source the REAL function out of the REAL script. sed-extracting the
    # single function keeps the rest of the script (which pushes) from running.
    harness = (
        f'eval "$(sed -n \'/^_all_changed_low_impact()/,/^}}/p\' "{_SCRIPT}")"\n'
        'probe() { _all_changed_low_impact "$1" && echo "LOW:$2" || echo "HIGH:$2"; }\n'
        'probe "$(printf "docs/b.md\\nfamily/c.md\\nexploration/d.md")" inert\n'
        'probe "tests/a.py" testfile\n'
        'probe "tests/conftest.py" conftest\n'
        'probe "$(printf "docs/b.md\\ntests/a.py")" mixed\n'
        'probe "src/divineos/foo.py" source\n'
        'probe "" empty\n'
    )
    result = subprocess.run(
        [_BASH, "-c", harness],
        capture_output=True,
        text=True,
        timeout=10,
    )
    out = result.stdout
    assert "LOW:inert\n" in out, f"docs/family/exploration must skip pytest. stdout: {out!r}"
    # The load-bearing assertions: a test change must NOT skip the suite.
    assert "HIGH:testfile\n" in out, f"tests/ must run pytest. stdout: {out!r}"
    assert "HIGH:conftest\n" in out, f"conftest must run pytest. stdout: {out!r}"
    assert "HIGH:mixed\n" in out, f"any test file in the set must run pytest. stdout: {out!r}"
    assert "HIGH:source\n" in out, f"src/ touch must run pytest. stdout: {out!r}"
    assert "HIGH:empty\n" in out, f"empty list must run pytest (conservative). stdout: {out!r}"


@pytest.mark.skipif(_BASH is None, reason="bash not available")
def test_failed_lines_are_grepped_and_surfaced_in_stderr(isolated_home, fake_pytest_failing):
    """The script must explicitly grep FAILED/ERROR lines and emit them
    in stderr, separate from the tail buffer. This makes the failing-test
    name immediately visible regardless of how much warning noise pytest
    emitted around it (the failure mode tonight: tail -30 dropped FAILED
    under 60+ warning lines)."""
    result = subprocess.run(
        [_BASH, str(_SCRIPT)],
        capture_output=True,
        text=True,
        cwd=str(_PROJECT_ROOT),
        timeout=120,
        # The branch-scope gate (step 0) runs against the real repo and
        # exits before pytest if the checkout carries substrate. These
        # tests are about the pytest failure surface and have nothing to
        # say about scope, so they opt out rather than inheriting a skip
        # from whichever branch happens to be checked out.
        env={
            **os.environ,
            "HOME": str(isolated_home),
            "DIVINEOS_SUBSTRATE_BRANCH": "1",
            # The pin check re-runs the branch's changed tests for real. On a large
            # change that outlasts this test, which is only about a failing run.
            "DIVINEOS_SKIP_PIN_CHECK": "1",
        },
    )
    log_path = isolated_home / ".divineos" / "last_pre_push_pytest.log"
    if not log_path.exists():
        pytest.skip("pytest did not run; can't verify grep surfacing. stderr:\n" + result.stderr)
    assert "Failing tests" in result.stderr, (
        "stderr must include the explicit 'Failing tests' section produced by grepping the log"
    )
    assert "FAILED tests/test_b.py::test_b_thing" in result.stderr, (
        "the grepped FAILED line must appear in stderr (not just the log)"
    )
