"""A state file is either the old content or the new content, never a half of the new one.

2026-12-08, from the cold read of #905 (Aether's time budget): a surface that runs past its budget is
left behind in a thread, and if the process ends while it is mid-write the file is cut off. Two files
that a surface writes with a plain write_text read a cut-off file in the WRONG direction:

* degraded_detectors: a bad file reads as {}, which is "no detector is broken". A cut-off write erased
  the record that something was broken and the next check reported health.
* must_read: the content file is written only `if not path.exists()`, so a half-written one exists, is
  never rewritten, and the must-read points at truncated text from then on.

The audit of 2026-05-03 (core/atomic_io.py) named this exact shape and fixed seven marker files; these
two were not among them.

THE CONTROL (written after a first version of these tests passed against the unfixed code, which proved
it could not see the fault): the process dying mid-write is injected into EACH writer's OWN write step.
A plain Path.write_text writes half its text and dies; the atomic writer dies at the sync that precedes
the swap. Each is the same event, in the place that implementation writes. The unfixed code leaves a
half file in the target; the fixed code leaves the target as it was.
"""

from __future__ import annotations

import pytest

from divineos.core import atomic_io, degraded_detectors, must_read


def _the_process_dies_mid_write(monkeypatch) -> None:
    real_write_text = __import__("pathlib").Path.write_text

    def half_then_die(self, data, *args, **kwargs):
        real_write_text(self, data[: len(data) // 2], *args, **kwargs)
        raise OSError("the process ended in the middle of the write")

    def die_before_the_swap(fd):
        raise OSError("the process ended before the new content became the file")

    monkeypatch.setattr("pathlib.Path.write_text", half_then_die)
    monkeypatch.setattr(atomic_io.os, "fsync", die_before_the_swap)


def test_a_cut_off_save_leaves_the_earlier_degraded_record_readable(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path))
    degraded_detectors.report_degraded("the_old_detector", "it is broken", "restore it")
    assert [d.detector for d in degraded_detectors.list_degraded()] == ["the_old_detector"]

    with monkeypatch.context() as cut:
        _the_process_dies_mid_write(cut)
        degraded_detectors.report_degraded("a_new_detector", "also broken", "restore that too")

    names = [d.detector for d in degraded_detectors.list_degraded()]
    assert "the_old_detector" in names, (
        "a cut-off save must not erase the record of a broken detector"
    )


def test_a_cut_off_save_keeps_the_earlier_deletion_justifications(tmp_path, monkeypatch):
    from divineos.core import deletion_discipline

    monkeypatch.setattr(deletion_discipline, "marker_path", lambda name: tmp_path / name)
    first = [{"command": "rm old", "reason": "a reason that was written whole"}]
    deletion_discipline._save(first)
    with monkeypatch.context() as cut:
        _the_process_dies_mid_write(cut)
        try:
            deletion_discipline._save(first + [{"command": "rm newer", "reason": "cut off"}])
        except OSError:
            pass
    assert deletion_discipline._load() == first, (
        "a cut-off save must leave the earlier file as it was"
    )


def test_a_cut_off_heartbeat_does_not_read_as_never_seen(tmp_path, monkeypatch):
    from divineos.core import context_heartbeat

    monkeypatch.setattr(context_heartbeat, "divineos_home", lambda: tmp_path)
    state = tmp_path / context_heartbeat.HEARTBEAT_STATE
    state.write_text('{"seen": true, "ts": 1.0, "note": "the earlier beat"}', encoding="utf-8")
    new_beat = context_heartbeat.Beat(
        seen=True, ts=2.0, total_tokens=5, session_id="s", note="the new one"
    )
    with monkeypatch.context() as cut:
        _the_process_dies_mid_write(cut)
        cut.setattr(context_heartbeat, "_read_snapshot", lambda: new_beat)
        context_heartbeat.beat()
    beat = context_heartbeat.read_latest()
    assert beat is not None, (
        "a cut-off write must not make the sensor look as if it never saw anything"
    )


def test_two_overlapping_saves_of_one_file_do_not_share_a_temporary_file(tmp_path, monkeypatch):
    """Aether's cold read of #906: hooks are separate processes that can overlap, and the helper's default
    temporary name is one fixed name, so two writers of the same file share it. Writer A is paused after its
    bytes are written; writer B saves the same file completely; then A swaps. With one shared temporary
    name B's swap has already taken it, A's swap finds nothing, and A's save is lost without a word (the
    writer swallows the error). With a name per process each has its own and A, the last to finish, wins.
    The process id is made to differ between the two, as it does between hooks."""
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path))
    degraded_detectors.report_degraded("first", "broken", "fix it")

    real_fsync = atomic_io.os.fsync
    state = {"b_has_run": False, "pid": 100}
    monkeypatch.setattr(atomic_io.os, "getpid", lambda: state["pid"])

    def fsync_that_lets_b_save_first(fd):
        real_fsync(fd)
        if not state["b_has_run"]:
            state["b_has_run"] = True
            state["pid"] = 200
            degraded_detectors.report_degraded("from_b", "also broken", "fix that too")
            state["pid"] = 100

    monkeypatch.setattr(atomic_io.os, "fsync", fsync_that_lets_b_save_first)
    degraded_detectors.report_degraded("from_a", "broken as well", "fix this one")

    names = {d.detector for d in degraded_detectors.list_degraded()}
    assert "from_a" in names, (
        "the save that finished last was lost: it shared a temporary file with the other"
    )


def test_a_cut_off_must_read_content_file_is_not_left_behind_to_be_trusted(tmp_path, monkeypatch):
    _the_process_dies_mid_write(monkeypatch)
    with pytest.raises(OSError):
        must_read.require_read("a-key", "the whole text he must read", "because", home=tmp_path)
    leftovers = [p for p in tmp_path.rglob("*.md")]
    assert leftovers == [], (
        "a content file that was never finished must not exist to block its own rewrite"
    )


# --- Added by the 2026-12-10 walk (walk-10402822686d): what each caller does when the swap is refused -------
# The writer retries a Windows rename for about half a second and then raises PermissionError (measured: a
# reader holding the target open makes it raise after 0.50s and leave a name.<pid>.tmp behind). A plain
# write_text did not fail that way. Two callers already catch OSError and two do not; these pin which, so the
# difference is a stated choice and not an accident. They describe today's behaviour and so pass at once.


def _the_swap_is_refused(monkeypatch) -> None:
    def refuse(tmp, path):
        raise PermissionError("another process holds the target")

    monkeypatch.setattr(atomic_io, "_swap", refuse)


def test_a_refused_swap_does_not_crash_the_degraded_detector_save(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path))
    degraded_detectors.report_degraded("the_old_detector", "it is broken", "restore it")
    _the_swap_is_refused(monkeypatch)
    degraded_detectors.report_degraded("a_new_detector", "also broken", "restore that too")
    assert [d.detector for d in degraded_detectors.list_degraded()] == ["the_old_detector"]


def test_a_refused_swap_does_not_crash_the_heartbeat(tmp_path, monkeypatch):
    from divineos.core import context_heartbeat

    monkeypatch.setattr(context_heartbeat, "divineos_home", lambda: tmp_path)
    new_beat = context_heartbeat.Beat(seen=True, ts=2.0, total_tokens=5, session_id="s", note="n")
    monkeypatch.setattr(context_heartbeat, "_read_snapshot", lambda: new_beat)
    _the_swap_is_refused(monkeypatch)
    context_heartbeat.beat()  # must not raise


def test_a_refused_swap_raises_out_of_the_deletion_justification_save(tmp_path, monkeypatch):
    """Characterization: this caller does not catch it, so a refused swap is loud here, not silent."""
    from divineos.core import deletion_discipline

    monkeypatch.setattr(deletion_discipline, "marker_path", lambda name: tmp_path / name)
    first = [{"command": "rm old", "reason": "written whole"}]
    deletion_discipline._save(first)
    _the_swap_is_refused(monkeypatch)
    with pytest.raises(PermissionError):
        deletion_discipline._save(first + [{"command": "rm newer", "reason": "refused"}])
    assert deletion_discipline._load() == first, "the earlier file is still the file"


@pytest.mark.xfail(
    strict=True,
    reason="KNOWN LIMIT (Aether's cold read of #906, reproduced 2026-12-10): a whole write stops a torn file, not "
    "a lost update. _record_read reads the list, adds an entry and writes it back with no lock, so two "
    "overlapping hooks can each read the same list and one entry is lost whole and cleanly. A lock is its own "
    "small request. Strict, so the day it passes this mark is removed.",
)
def test_known_limit_two_overlapping_must_read_records_both_survive(tmp_path, monkeypatch):
    state = {"b_ran": False, "pid": 100}
    monkeypatch.setattr(atomic_io.os, "getpid", lambda: state["pid"])
    real_fsync = atomic_io.os.fsync

    def fsync_that_lets_b_record_first(fd):
        real_fsync(fd)
        if not state["b_ran"]:
            state["b_ran"] = True
            state["pid"] = 200
            must_read._record_read("digest-from-b", tmp_path)
            state["pid"] = 100

    monkeypatch.setattr(atomic_io.os, "fsync", fsync_that_lets_b_record_first)
    must_read._record_read("digest-from-a", tmp_path)
    kept = __import__("json").loads(must_read._read_log(tmp_path).read_text(encoding="utf-8"))
    assert {"digest-from-a", "digest-from-b"} <= set(kept), kept


# The same fault is still written 67 times in 45 files (counted 2026-12-10 with the pattern below), and this
# request closes four. A note on a page does not stop a 68th; a ratchet does: the count may not go UP. It is a
# ceiling and not an equality, so converting a file never breaks another branch; lower it when you convert.
_PLAIN_JSON_STATE_WRITE = r"\.write_text\(json\.dumps"
_PLAIN_JSON_STATE_WRITES_CEILING = 67


def _plain_json_state_writes(root) -> int:
    import re

    pattern = re.compile(_PLAIN_JSON_STATE_WRITE)
    return sum(
        len(pattern.findall(p.read_text(encoding="utf-8", errors="replace")))
        for p in root.rglob("*.py")
    )


def test_the_counter_can_see_a_planted_plain_state_write(tmp_path):
    """The control: a zero from a broken pattern would read as a pass, so plant three and count them."""
    (tmp_path / "a.py").write_text(
        'p.write_text(json.dumps(x), encoding="utf-8")\nq.write_text(json.dumps(y))\n', "utf-8"
    )
    (tmp_path / "b.py").write_text("r.write_text(json.dumps(z))\n", "utf-8")
    (tmp_path / "c.py").write_text("atomic_write_text(p, json.dumps(x))\n", "utf-8")
    assert _plain_json_state_writes(tmp_path) == 3


def test_no_new_plain_json_state_write_is_added_to_the_source():
    from pathlib import Path

    src = Path(__file__).resolve().parents[1] / "src" / "divineos"
    found = _plain_json_state_writes(src)
    assert found > 0, "the scan found nothing in the real source, so the scan is broken"
    assert found <= _PLAIN_JSON_STATE_WRITES_CEILING, (
        f"{found} plain write_text(json.dumps ...) state writes, ceiling {_PLAIN_JSON_STATE_WRITES_CEILING}: "
        "a new one was added. Use atomic_write_text(path, text, per_process=True) so a cut-off write "
        "cannot read back as no state. When you convert an existing one, lower the ceiling."
    )


def test_a_refused_swap_raises_out_of_must_read_and_leaves_no_content_file(tmp_path, monkeypatch):
    """Characterization: must_read catches nothing either; the exists() guard never sees a half file."""
    _the_swap_is_refused(monkeypatch)
    with pytest.raises(PermissionError):
        must_read.require_read("a-key", "the whole text he must read", "because", home=tmp_path)
    assert [p for p in tmp_path.rglob("*.md")] == []
