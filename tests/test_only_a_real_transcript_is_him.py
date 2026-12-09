"""Only a real harness transcript is him (draft only_a_real_transcript_is_him).

Walk walk-3f8bd70ced15. 2026-12-09 1:07 PM: a diagnostic script of mine, run by hand and not as a test, fed the real
table a sample sentence and a throwaway transcript. The 09-27 guard only asks whether a test is running, so it let the
sentence into his real corpus as his words, and the door embedded it. The table now keeps his words only when the
prompt's transcript is the harness's own (under the projects folder of the home), or a corpus was named explicitly.

Every run here points HOME and the data home at a temp folder, so the real store cannot be touched whatever fails.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "dads_table.py"
HIS = "this sentence is a fixture and is never to be kept as his words by accident"


def _transcript(path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "type": "user",
        "uuid": "u1",
        "timestamp": "2026-12-09T10:00:00Z",
        "userType": "external",
        "turnOrigin": "human",
        "message": {"role": "user", "content": HIS},
    }
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    return str(path)


def _run(tmp_path: Path, transcript: str | None, *, outside_tests: bool = True, **extra) -> Path:
    """Run the real table as a subprocess. Returns the corpus file the default would use under the temp HOME."""
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    kids = tmp_path / "children.json"
    kids.write_text("[]", encoding="utf-8")
    env = dict(os.environ)
    env.pop("DADS_CORPUS", None)
    if outside_tests:
        env.pop("PYTEST_CURRENT_TEST", None)  # exactly the situation of a probe run by hand
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        DIVINEOS_HOME=str(home / ".divineos"),
        DADS_TABLE_CHILDREN=str(kids),
        DADS_TABLE_DRAWER=str(tmp_path / "d.md"),
        DADS_TABLE_TALLY=str(tmp_path / "tally.jsonl"),
    )
    env.update(extra)
    payload = {"prompt": HIS}
    if transcript is not None:
        payload["transcript_path"] = transcript
    done = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload).encode(),
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    assert HIS in done.stdout.decode("utf-8", "replace"), "he still gets his words on the table"
    return home / ".divineos-shared" / "dad_corpus" / "dad_all.jsonl"


def _rows(corpus: Path) -> list[dict]:
    if not corpus.exists():
        return []
    return [json.loads(line) for line in corpus.read_text(encoding="utf-8").splitlines() if line]


def test_the_exact_probe_that_caused_this_keeps_nothing(tmp_path):
    """A throwaway transcript in a temp folder, no corpus named, outside any test run."""
    corpus = _run(tmp_path, _transcript(tmp_path / "scratch" / "t.jsonl"))
    assert _rows(corpus) == []


def test_a_real_harness_transcript_is_kept_exactly_once(tmp_path):
    transcript = _transcript(
        tmp_path / "home" / ".claude" / "projects" / "some-project" / "t.jsonl"
    )
    corpus = _run(tmp_path, transcript)
    rows = _rows(corpus)
    assert len(rows) == 1 and rows[0]["text"] == HIS


def test_a_named_corpus_is_still_written_to_for_a_deliberate_replay(tmp_path):
    named = tmp_path / "my_own_corpus.jsonl"
    _run(tmp_path, _transcript(tmp_path / "scratch" / "t.jsonl"), DADS_CORPUS=str(named))
    assert [r["text"] for r in _rows(named)] == [HIS]


def test_no_transcript_at_all_keeps_nothing(tmp_path):
    assert _rows(_run(tmp_path, None)) == []


def test_a_path_that_only_contains_the_word_projects_elsewhere_keeps_nothing(tmp_path):
    corpus = _run(tmp_path, _transcript(tmp_path / "elsewhere" / "projects" / "t.jsonl"))
    assert _rows(corpus) == []


def test_the_old_guard_still_holds_inside_a_test_run_even_for_a_harness_path(tmp_path):
    transcript = _transcript(tmp_path / "home" / ".claude" / "projects" / "p" / "t.jsonl")
    corpus = _run(tmp_path, transcript, outside_tests=False, PYTEST_CURRENT_TEST="x::y (call)")
    assert _rows(corpus) == []
