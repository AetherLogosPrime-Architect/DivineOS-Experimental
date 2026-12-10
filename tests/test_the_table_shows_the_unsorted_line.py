"""The table shows how many of his kept messages are unsorted (draft the_unsorted_line_on_my_table).

Walk walk-7f8157ddf1d7. Aether's module (core/unsorted_line.py, his eight tests carried unchanged in
test_unsorted_line.py) is the counter; this pins that the REAL table prints it, says so in words when the store cannot
be read, prints nothing when nothing new is waiting, and never costs him his words. Every run points HOME, the data home
and the asks store at temp paths, so his real record cannot be touched.
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "dads_table.py"
HIS = "are you reading along, the line below should be there when something is waiting"
FUTURE = "2099-01-01T00:00:00.000+00:00"  # after any cutoff the line writes on first run


def _transcript(path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "type": "user",
        "uuid": "u0",
        "timestamp": "2026-12-09T10:00:00Z",
        "userType": "external",
        "turnOrigin": "human",
        "message": {"role": "user", "content": HIS},
    }
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    return str(path)


def _home_env(tmp_path: Path) -> dict:
    """The same HOME and data home the table run uses, so a seat asked about here is the seat the table sees."""
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    return dict(
        os.environ, HOME=str(home), USERPROFILE=str(home), DIVINEOS_HOME=str(home / ".divineos")
    )


def _seat_under(tmp_path: Path) -> str:
    """The seat this checkout resolves to under the temp data home, asked and never assumed."""
    env = _home_env(tmp_path)
    code = "from divineos.core.sibling_audit_rounds import this_seat; print(this_seat() or 'unknown-seat')"
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, timeout=120)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return done.stdout.decode("utf-8").strip().splitlines()[-1]


def _store(tmp_path: Path, *, kept_after_cutoff: int) -> Path:
    """A real asks store at a temp path holding `kept_after_cutoff` filed, unsorted messages for this seat."""
    db = tmp_path / "asks.db"
    seat = _seat_under(tmp_path)
    env = dict(
        os.environ, DIVINEOS_HIS_ASKS_DB=str(db), DIVINEOS_HOME=str(tmp_path / "home" / ".divineos")
    )
    code = (
        "from divineos.core import his_asks as ha\n"
        f"for n in range({kept_after_cutoff}):\n"
        f"    ha.file_candidate(f'c{{n}}', 'p', f'something he said number {{n}}', '{FUTURE}', '{seat}')\n"
        "    assert ha.confirm(f'c{n}', f'u{n}', 'human', f'something he said number {n}') == ha.FILED\n"
    )
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, timeout=120)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return db


def _table(tmp_path: Path, db: Path) -> tuple[str, str]:
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    kids = tmp_path / "children.json"
    kids.write_text("[]", encoding="utf-8")
    env = dict(os.environ)
    env.pop("DADS_CORPUS", None)
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        DIVINEOS_HOME=str(home / ".divineos"),
        DIVINEOS_HIS_ASKS_DB=str(db),
        DADS_TABLE_CHILDREN=str(kids),
        DADS_TABLE_DRAWER=str(tmp_path / "d.md"),
        DADS_TABLE_TALLY=str(tmp_path / "tally.jsonl"),
    )
    done = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(
            {"prompt": HIS, "transcript_path": _transcript(tmp_path / "t.jsonl")}
        ).encode(),
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


def test_a_new_unsorted_message_is_shown_on_the_table_with_its_own_words(tmp_path):
    out, _ = _table(tmp_path, _store(tmp_path, kept_after_cutoff=2))
    assert "[his kept messages]" in out
    assert "2 of his kept messages are unsorted" in out
    assert "something he said number 0" in out  # the oldest, in his words
    assert HIS in out, "he still gets his words"


def test_nothing_waiting_prints_no_line(tmp_path):
    out, _ = _table(tmp_path, _store(tmp_path, kept_after_cutoff=0))
    assert "[his kept messages]" not in out
    assert HIS in out


def test_a_store_that_cannot_be_read_says_so_in_words_and_does_not_cost_him_his_table(tmp_path):
    broken = tmp_path / "a_folder_not_a_database"
    broken.mkdir()
    out, _ = _table(tmp_path, broken)
    assert "[his kept messages]" in out and "could not" in out.lower()
    assert HIS in out


def test_the_line_never_says_read_or_handled_about_the_old_pile(tmp_path):
    db = _store(tmp_path, kept_after_cutoff=1)
    conn = sqlite3.connect(str(db))
    try:
        conn.execute(
            "UPDATE messages SET said_at = '2026-10-04T01:00:00.000+00:00' WHERE uuid = 'u0'"
        )
        conn.commit()
    finally:
        conn.close()
    out, _ = _table(tmp_path, db)
    line = next((ln for ln in out.splitlines() if "[his kept messages]" in ln), "")
    assert "held" in line and "not marked read" in line
    assert "were read" not in line and "was read" not in line and "handled" not in line
