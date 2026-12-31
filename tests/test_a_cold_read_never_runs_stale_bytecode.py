"""The second run of a cold read sees the files as they are, not as they were compiled a moment ago.

Found 2026-12-29: main's checks failed because a source file rewritten within the same second, at the same size,
was run from the first run's compiled copy, so removing the change removed nothing.
"""

from __future__ import annotations

import os

from divineos.core import cold_read_starter as crs


def test_a_same_size_rewrite_at_the_same_time_is_still_seen(tmp_path, monkeypatch):
    # Dad's machine suppresses compiled copies globally, which hid this; the checking server does not.
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    worktree = tmp_path / "wt"
    (worktree / "tests").mkdir(parents=True)
    module = worktree / "mod.py"
    module.write_text("def f():\n    return 2\n")
    (worktree / "tests" / "test_f.py").write_text(
        "import mod\n\n\ndef test_f():\n    assert mod.f() == 2\n"
    )
    stamp = module.stat().st_mtime

    first = crs._run_tests(worktree, ["tests/test_f.py"], "with.xml", 120)
    module.write_text("def f():\n    return 1\n")
    os.utime(module, (stamp, stamp))
    second = crs._run_tests(worktree, ["tests/test_f.py"], "without.xml", 120)

    assert first == (1, 0), "control: the change in place passes"
    assert second == (0, 1), "the rewritten file must be the one that runs"
