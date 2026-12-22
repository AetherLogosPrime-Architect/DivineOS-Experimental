"""The shared whole-append: many writers at once, and nothing of anyone's is lost."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from divineos.core.append_whole import write_at_end

_WRITER = """
import sys
from pathlib import Path
from divineos.core.append_whole import write_at_end
who, n, target = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
for i in range(n):
    write_at_end(target, (f"{who}:{i}:" + "x" * 4000 + "\\n").encode("utf-8"))
"""

_NAIVE = """
import sys
from pathlib import Path
who, n, target = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
for i in range(n):
    with open(target, "ab") as fh:
        fh.write((f"{who}:{i}:" + "x" * 4000 + "\\n").encode("utf-8"))
"""


def _child_env() -> dict[str, str]:
    """The writers must import the SAME source tree the test imported, wherever it runs from.

    Found the first time this ran from another checkout: the children picked up the installed
    package, which had no such module, and the race "failed" for a reason that had nothing to
    do with appending."""
    import divineos.core.append_whole as module

    src = str(Path(module.__file__).resolve().parents[2])
    env = dict(os.environ)
    env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
    return env


def _race(script: str, target: Path, writers: int, each: int) -> list[str]:
    env = _child_env()
    procs = [
        subprocess.Popen([sys.executable, "-c", script, f"w{w}", str(each), str(target)], env=env)
        for w in range(writers)
    ]
    for p in procs:
        assert p.wait(timeout=120) == 0
    return target.read_text(encoding="utf-8").splitlines()


def test_one_write_lands_whole_and_creates_the_file(tmp_path: Path) -> None:
    target = tmp_path / "a.txt"
    write_at_end(target, b"first\n")
    write_at_end(target, b"second\n")
    assert target.read_bytes() == b"first\nsecond\n"


def test_an_empty_piece_is_allowed_and_changes_nothing(tmp_path: Path) -> None:
    target = tmp_path / "a.txt"
    write_at_end(target, b"")
    assert target.read_bytes() == b""
    write_at_end(target, b"kept\n")
    write_at_end(target, b"")
    assert target.read_bytes() == b"kept\n"


def test_a_missing_folder_raises_and_creates_nothing(tmp_path: Path) -> None:
    target = tmp_path / "no_such_folder" / "a.txt"
    try:
        write_at_end(target, b"x\n")
    except OSError:
        pass
    else:
        raise AssertionError("a missing folder must raise")
    assert not target.parent.exists()


def test_eight_writers_at_once_lose_nothing(tmp_path: Path) -> None:
    target = tmp_path / "race.txt"
    lines = _race(_WRITER, target, writers=8, each=25)
    assert len(lines) == 200
    seen = {line.split(":x", 1)[0].rstrip(":") for line in lines}
    assert seen == {f"w{w}:{i}" for w in range(8) for i in range(25)}
    assert all(len(line.rsplit(":", 1)[1]) == 4000 for line in lines)


def test_the_control_is_alive_the_race_really_runs(tmp_path: Path) -> None:
    """The plain writer, run the same way, must finish and write: a race test whose writers
    never ran would pass for any opener. On Windows the plain writer usually loses lines here;
    that is reported and not asserted, since it is a property of the platform and not of ours."""
    target = tmp_path / "naive.txt"
    lines = _race(_NAIVE, target, writers=8, each=25)
    assert 0 < len(lines) <= 200
