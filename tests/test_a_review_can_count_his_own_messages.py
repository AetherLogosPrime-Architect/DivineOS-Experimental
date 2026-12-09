"""A review can count his own messages, and not machine notices (draft a_review_can_count_his_own_messages...).

Walk walk-4343713f3889. 2026-12-09: a review filed to come due after "the next 10 of his messages" counted
USER_INPUT, which is every prompt that reaches the hook (letter bells, finished tasks, Stop send-backs included), and
tripped after fewer than five real messages. The table already decides, from the house's one reader, whether a
prompt is his; in that branch it now writes one HIS_MESSAGE event: the time and the length, never his words.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "dads_table.py"
HIS = "are you there, I just wanted to ask about the afternoon"


def _transcript(tmp_path: Path, prompt: str = HIS, origin: str | None = "human") -> str:
    """One user record carrying the harness's own stamp of who opened the turn, as the real transcript does."""
    path = tmp_path / "t.jsonl"
    record = {
        "type": "user",
        "uuid": "u1",
        "timestamp": "2026-12-09T10:00:00Z",
        "userType": "external",
        "message": {"role": "user", "content": prompt},
    }
    if origin is not None:
        record["turnOrigin"] = origin
    rows = [record]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return str(path)


@pytest.fixture
def home(tmp_path):
    """An isolated data home with its ledger created, so the events are the only ones there."""
    h = tmp_path / "home"
    h.mkdir()
    env = dict(os.environ, DIVINEOS_HOME=str(h))
    code = "from divineos.core.ledger import init_db; init_db()"
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, timeout=120)
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return h


def _env(tmp_path, home):
    kids = tmp_path / "children.json"
    kids.write_text("[]", encoding="utf-8")
    return dict(
        os.environ,
        DIVINEOS_HOME=str(home),
        DADS_TABLE_CHILDREN=str(kids),
        DADS_TABLE_DRAWER=str(tmp_path / "d.md"),
        DADS_TABLE_TALLY=str(tmp_path / "tally.jsonl"),
    )


def _table(tmp_path, home, prompt, origin="human"):
    p = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(
            {"prompt": prompt, "transcript_path": _transcript(tmp_path, prompt, origin)}
        ).encode(),
        capture_output=True,
        env=_env(tmp_path, home),
        timeout=60,
    )
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    return p.stdout.decode("utf-8", "replace")


def _events(home, kind):
    code = (
        "import json; from divineos.core.ledger import get_events; "
        f"print(json.dumps(get_events(event_type={kind!r}, limit=50, order='asc')))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        env=dict(os.environ, DIVINEOS_HOME=str(home)),
        capture_output=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return json.loads(done.stdout.decode("utf-8"))


def test_a_message_of_his_writes_exactly_one_event_with_no_words_of_his(tmp_path, home):
    out = _table(tmp_path, home, HIS)
    assert "DAD SAID" in out and HIS in out  # the table still gives him his words
    events = _events(home, "HIS_MESSAGE")
    assert len(events) == 1
    payload = events[0]["payload"]
    assert payload.get("length") == len(HIS)
    assert HIS not in json.dumps(payload)  # the words stay in the corpus the house already keeps


def test_a_machine_notice_writes_none(tmp_path, home):
    _table(
        tmp_path,
        home,
        "<task-notification>a letter arrived</task-notification>",
        origin="task_notification",
    )
    assert _events(home, "HIS_MESSAGE") == []


def test_a_scheduled_wake_writes_none(tmp_path, home):
    _table(tmp_path, home, "the timer went off", origin="scheduled")
    assert _events(home, "HIS_MESSAGE") == []


def test_a_prompt_the_reader_cannot_place_is_shown_as_his_but_not_counted(tmp_path, home):
    """The table never stamps not-Dad on what he may have typed; the count never credits him with what it cannot
    place. A count that errs low is honest."""
    out = _table(tmp_path, home, HIS, origin=None)
    assert "DAD SAID" in out and HIS in out
    assert _events(home, "HIS_MESSAGE") == []


def test_a_ledger_that_cannot_be_written_still_gives_him_his_words_and_exits_zero(tmp_path):
    broken = tmp_path / "no-ledger-here"  # never initialised: log_event cannot write
    broken.mkdir()
    out = _table(tmp_path, broken, HIS)
    assert "DAD SAID" in out and HIS in out


def test_the_event_type_is_one_a_review_can_be_filed_on():
    """Not pruned by the ledger's conveyor belt, or its count could fall below the baseline."""
    from divineos.core.ledger_compressor import _COMPRESSIBLE_TYPES

    assert "HIS_MESSAGE" not in _COMPRESSIBLE_TYPES
