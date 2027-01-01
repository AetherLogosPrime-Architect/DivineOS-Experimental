"""The push gate sets GIT_DIR for the hook; the tests must not inherit it.

Found 2027-01-01 pushing from a work copy: the gate exports GIT_DIR pointing at the copy's git
directory, and every test that runs `git -C <temp repo> ...` then ran against THAT repository instead of
its temp one. tests/test_new_module_checklist.py went from 21 passed to 40 errors, and the real-repo
config tripwire fired because the writes landed on the real repository's config.

The guard lives in tests/conftest.py. This test pins it from outside: it starts a child pytest with a
GIT_DIR that points at an empty decoy folder (never the real repository), and the child must still pass.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_a_git_dir_in_the_environment_does_not_reach_the_tests(tmp_path):
    decoy = tmp_path / "decoy_git_dir"
    decoy.mkdir()
    env = dict(os.environ)
    env["GIT_DIR"] = str(decoy)
    env["GIT_WORK_TREE"] = str(tmp_path)
    env["GIT_INDEX_FILE"] = str(decoy / "index")
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            str(ROOT / "tests" / "test_new_module_checklist.py"),
            "--rootdir",
            str(ROOT),
            "-q",
            "-p",
            "no:cacheprovider",
            "-p",
            "no:xdist",
        ],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    tail = (done.stdout + done.stderr)[-1500:]
    assert done.returncode == 0, tail
    assert " passed" in done.stdout, tail
