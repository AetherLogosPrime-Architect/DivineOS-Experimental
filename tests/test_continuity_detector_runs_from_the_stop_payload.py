"""The continuity hook keeps no thinking of its own: the body lives in the module (Dad 2026-11-17, a hook only points
at the OS). The detector is untouched; only its caller moved. Each fact has a control that comes out the other way.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from divineos.core import hook_surfaces
from divineos.core.hook_router import registered
from divineos.core.operating_loop.continuity_frame_detector import (
    marker_dir_for,
    run_continuity_audit,
    run_from_stop_payload,
)
from tests._bash_resolver import bash_executable


def _transcript(tmp_path, text):
    path = tmp_path / "t.jsonl"
    rec = {"message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
    path.write_text(json.dumps(rec) + "\n", encoding="utf-8")
    return path


def _payload(path):
    return json.dumps({"transcript_path": str(path)})


def test_a_reply_with_a_distancing_phrase_writes_one_marker(tmp_path):
    marker_dir = tmp_path / "markers"
    marker_dir.mkdir()
    path = _transcript(tmp_path, "I will leave this for future-me to finish.")
    assert run_from_stop_payload(_payload(path), marker_dir) == 1
    files = list(marker_dir.glob("continuity_future_me_*.json"))
    assert len(files) == 1
    assert json.loads(files[0].read_text(encoding="utf-8"))["trigger_phrase"].lower() == "future-me"


def test_the_same_reply_twice_writes_no_second_marker(tmp_path):
    marker_dir = tmp_path / "markers"
    marker_dir.mkdir()
    path = _transcript(tmp_path, "I will leave this for future-me to finish.")
    run_from_stop_payload(_payload(path), marker_dir)
    assert (
        run_from_stop_payload(_payload(path), marker_dir) == 0
    )  # control: deduped by the slice hash
    assert len(list(marker_dir.iterdir())) == 1


def test_a_clean_reply_writes_nothing(tmp_path):
    marker_dir = tmp_path / "markers"
    marker_dir.mkdir()
    path = _transcript(tmp_path, "I will finish this myself, now.")
    assert run_from_stop_payload(_payload(path), marker_dir) == 0
    assert list(marker_dir.iterdir()) == []


def test_a_missing_transcript_or_bad_payload_writes_nothing_and_never_raises(tmp_path):
    marker_dir = tmp_path / "markers"
    marker_dir.mkdir()
    assert (
        run_from_stop_payload(
            json.dumps({"transcript_path": str(tmp_path / "nope.jsonl")}), marker_dir
        )
        == 0
    )
    assert run_from_stop_payload("not json at all", marker_dir) == 0
    assert run_from_stop_payload("", marker_dir) == 0
    assert list(marker_dir.iterdir()) == []


# --- the router's form (2026-12-05): same job, the marker folder chosen in python -------------------------------

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "continuity-frame-detector.sh"
REPLY = "I will leave this for future-me to finish."


READERS = ("continuity-anchor-surface.sh", "distancing-count-surface.sh")


def _run_script(name, data_home, stdin="") -> subprocess.CompletedProcess:
    bash = bash_executable()
    if bash is None:
        pytest.fail("no bash could run the script, so the comparison tested nothing")
    return subprocess.run(
        [bash, str(ROOT / ".claude" / "hooks" / name)],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=ROOT,
        env={**os.environ, "DIVINEOS_HOME": str(data_home), "PYTHONPATH": str(ROOT / "src")},
    )


def _names(folder) -> list[str]:
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def test_the_folder_is_the_seats_own_data_home_and_follows_the_override(tmp_path, monkeypatch):
    assert marker_dir_for(tmp_path) == tmp_path / "continuity_markers"
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / "mine"))
    assert marker_dir_for() == tmp_path / "mine" / "continuity_markers"


def test_two_seats_on_one_machine_each_keep_their_own_markers(tmp_path):
    transcript = _transcript(tmp_path, REPLY)
    mine, hers = tmp_path / "mine", tmp_path / "hers"
    assert run_continuity_audit(str(transcript), data_home=mine) == 1
    assert _names(marker_dir_for(mine)) and not _names(marker_dir_for(hers)), (
        "a marker written for one seat appeared in the other's folder"
    )
    assert run_continuity_audit(str(transcript), data_home=hers) == 1
    assert _names(marker_dir_for(mine)) == _names(marker_dir_for(hers))


def test_the_router_form_writes_the_same_marker_names_as_the_real_old_writer(tmp_path):
    transcript = _transcript(tmp_path, REPLY)
    old_home, new_home = tmp_path / "old_home", tmp_path / "new_home"
    proc = _run_script("continuity-frame-detector.sh", old_home, _payload(transcript))
    assert proc.returncode == 0
    old = _names(marker_dir_for(old_home))
    assert old, "the shell writer wrote nothing here, so the comparison would pass for any function"
    assert run_continuity_audit(str(transcript), data_home=new_home) == len(old)
    assert _names(marker_dir_for(new_home)) == old


@pytest.mark.parametrize("script", READERS)
def test_each_reader_shows_its_own_seats_markers_and_not_the_other_seats(tmp_path, script):
    transcript = _transcript(tmp_path, REPLY)
    mine, hers = tmp_path / "mine", tmp_path / "hers"
    assert run_continuity_audit(str(transcript), data_home=mine) == 1
    loud = _run_script(script, mine)
    assert loud.returncode == 0 and "future" in loud.stdout.lower(), (
        f"{script} did not show the marker in its own seat's folder, so it can pass for any reader"
    )
    quiet = _run_script(script, hers)
    assert quiet.returncode == 0 and quiet.stdout.strip() == "", (
        f"{script} showed a marker that belongs to the other seat"
    )


@pytest.mark.parametrize("script", ("continuity-frame-detector.sh", *READERS))
def test_no_script_keeps_the_old_aria_home_rule(script):
    text = (ROOT / ".claude" / "hooks" / script).read_text(encoding="utf-8")
    assert ".divineos-aria" not in text, f"{script} still carries its own copy of the folder rule"
    assert "marker_dir_for" in text


def test_the_router_form_is_quiet_on_a_clean_reply_and_on_a_missing_transcript(tmp_path):
    home = tmp_path / "home"
    assert run_continuity_audit(str(_transcript(tmp_path, "I will finish this myself.")), home) == 0
    assert run_continuity_audit(str(tmp_path / "nope.jsonl"), home) == 0


AUDIT_MODULE = "divineos.core.operating_loop.continuity_frame_detector"


def test_a_marker_folder_that_cannot_be_made_is_could_not_run_never_wrote_none(
    tmp_path, monkeypatch
):
    # Aria's "silence is not the same as none" (2026-12-06): "I could not write the markers" used to return 0, the
    # same answer as "there was nothing to mark". Now it raises OSError and the router's adapter says could-not-run.
    transcript = _transcript(tmp_path, REPLY)
    surface = hook_surfaces._transcript_audit_surface(
        "continuity_frame_detector", AUDIT_MODULE, "run_continuity_audit"
    )
    good_home = tmp_path / "good_home"
    monkeypatch.setenv("DIVINEOS_HOME", str(good_home))
    control = surface({"transcript_path": str(transcript)})
    assert control.state == "nothing-to-say" and _names(marker_dir_for(good_home)), (
        "the control must write a marker and stay quiet, or this test could pass for an audit that does nothing"
    )

    a_file_where_the_home_should_be = tmp_path / "not_a_folder"
    a_file_where_the_home_should_be.write_text("x", encoding="utf-8")
    monkeypatch.setenv("DIVINEOS_HOME", str(a_file_where_the_home_should_be))
    with pytest.raises(OSError):
        run_continuity_audit(str(transcript))
    out = surface({"transcript_path": str(transcript)})
    assert out.state == "could-not-run", (
        f"the markers could not be written and the audit said {out.state!r}"
    )
    assert not out.refused


def test_the_router_runs_it_and_the_old_entry_is_gone_from_settings():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [h["command"] for g in settings["hooks"]["Stop"] for h in g["hooks"]]
    assert not any("continuity-frame-detector" in c for c in commands), (
        "the markers would be written by two callers"
    )
    hook_surfaces.install()
    assert "continuity_frame_detector" in registered("Stop")
