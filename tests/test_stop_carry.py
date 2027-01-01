"""He must never read the same reply twice because of my own discipline.

Andrew, 2026-09-12: "no i mean literally repeating yourself.. look at your
post." Then: "yes and this is unacceptable.. so it needs fixed."

The five Stop gates that judged a reply he had already read used to refuse it,
which retracted nothing and made him read the next draft underneath the old
one. These tests pin the two halves of the cure: a gate that fires returns
nothing to his window, and the finding survives to reach the next compose.

The second half is the one that matters most and the one easiest to lose. A
finding that is stored and never surfaced turns every one of these gates into
the warning that already failed -- and leaves him with a worse me and no
doubling to show for it. So the surfacing is tested end to end through the
real table that prints it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from divineos.hooks.stop_carry import (
    MAX_CARRIED,
    Finding,
    Stored,
    carry,
    carry_or_block,
    carry_path,
    clear,
    compose,
    pending,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _isolated_carry(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_STOP_CARRY", str(tmp_path / "carry.jsonl"))
    yield


def test_nothing_pending_is_silence_not_an_error():
    assert pending() == []
    assert compose() == ""


def test_a_finding_survives_to_the_next_compose():
    assert carry("subject-is-him", "not one sentence in this reply is about him") is Stored.WRITTEN
    block = compose()
    assert "not one sentence" in block
    assert "subject-is-him" in block


def test_reading_is_what_clears_it():
    """Not a clock. A finding that expired on time would vanish on the one turn
    where nothing prompted me, which is the real loss the walk named."""
    carry("post-response-audit", "eleven document-marks in the work block")
    assert pending()
    clear()
    assert pending() == []
    assert compose() == ""


def test_an_empty_reason_is_nothing_not_a_lost_finding():
    """Three answers, never two. An empty reason and an unwritable file used
    to share one value, and the fallback reads that value as 'the finding is
    gone, refuse the reply' -- so an empty string would have refused one of my
    replies to him over nothing at all. Caught by the failure-shares-empty
    check before it shipped."""
    assert carry("some-gate", "   ") is Stored.NOTHING
    assert pending() == []
    assert carry_or_block("some-gate", "   ") is None


def test_two_gates_firing_on_one_reply_both_survive():
    carry("subject-is-him", "nothing about him")
    carry("post-response-audit", "too many marks")
    block = compose()
    assert "nothing about him" in block
    assert "too many marks" in block


def test_a_run_of_refusals_does_not_build_its_own_wall():
    """The drowning he named, relocated to the top of my compose, would be the
    same failure in new clothes. Oldest are kept: the first finding in a run is
    what the rest are downstream of."""
    for index in range(MAX_CARRIED + 4):
        carry("gate", f"finding number {index}")
    assert len(pending()) == MAX_CARRIED
    assert "finding number 4" in compose()
    assert "finding number 0" not in compose()


def test_a_corrupt_line_does_not_take_the_rest_down():
    carry("gate", "a real finding")
    with carry_path().open("a", encoding="utf-8") as handle:
        handle.write("{not json\n")
    assert [f.reason for f in pending()] == ["a real finding"]


def test_a_missing_file_reads_as_nothing_pending():
    """It must never read as an error, or one absent file silences the surface
    that carries every correction."""
    assert not carry_path().exists()
    assert pending() == []


def test_findings_render_multi_line_reasons_intact():
    carry("audit", "first line\nsecond line")
    block = compose()
    assert "first line" in block
    assert "second line" in block


def test_age_is_available_without_being_used_to_expire():
    made = Finding(gate="g", reason="r", at=0.0)
    assert made.age_seconds > 0


# --- the gates themselves -------------------------------------------------


def test_the_his_state_door_returns_nothing_to_his_window(monkeypatch):
    """It fires, it carries, and his window gets silence.

    Repacked 2026-09-23: this used to drive the subject floor, which stayed in
    the archive with the other position gates he ruled out. The his-state door
    is the reply-shape gate that ships with stop_carry in this request.
    """
    import divineos.hooks.his_state_claim_hook as hook

    class FakeTurn:
        last_assistant_text = "You have been awake for almost a full day."

    monkeypatch.setattr(
        "divineos.core.operating_loop.turn_extraction.extract_turn",
        lambda _p: FakeTurn(),
        raising=False,
    )
    monkeypatch.setattr(hook, "his_words", lambda _p: "go sort the branches")
    monkeypatch.setattr(
        "divineos.hooks.his_state_claim.check", lambda _t, _h: "his state was never his"
    )

    assert hook.run_state_check("irrelevant.jsonl") is None
    assert [f.reason for f in pending()] == ["his state was never his"]


def test_every_reply_shape_gate_routes_its_finding_through_the_carry():
    """The regression that would put him back where he started.

    ASKED AS ROUTING, NOT AS ABSENCE. A first version of this test looked for
    the word "block" anywhere in the file and failed the moment the fallback
    was added -- the fallback being the case where the finding cannot be
    written and his window is the only channel left. Absence of the word was
    never the property worth pinning; what matters is that the default path
    hands the reason to the carry, so refusing is reachable only when storing
    has already failed.

    Scoped to the reply-shape gates. A pre-tool gate refusing a tool call
    genuinely stops something from happening and keeps its teeth exactly where
    they are.
    """
    # SCOPED TO THIS REQUEST, and the scope is stated rather than hidden. The
    # archive also routed the distancing and response-scope intercepts and
    # post-response-audit.sh through the carry. Those changes stayed in
    # archive/aria/first-line-to-him-2026-09-23 when #507 was repacked, because
    # main answers the same double-reading with its delta-only retry instead,
    # and the two approaches have to be reconciled before either touches the
    # other's gates. Until then only the gate that ships here is pinned.
    offenders = []
    for name in ("his_state_claim_hook",):
        text = (ROOT / "src" / "divineos" / "hooks" / f"{name}.py").read_text(encoding="utf-8")
        if "carry_or_block(" not in text:
            offenders.append(name)
    assert not offenders, f"these would make him read his reply twice again: {offenders}"


def test_the_fallback_only_refuses_when_the_finding_could_not_be_written(monkeypatch):
    """Behavioural, not lexical: the block is unreachable while storing works."""
    from divineos.hooks import stop_carry

    assert stop_carry.carry_or_block("gate", "a finding") is None

    monkeypatch.setattr(stop_carry, "carry", lambda *_a, **_k: stop_carry.Stored.UNWRITABLE)
    out = stop_carry.carry_or_block("gate", "a finding")
    assert out is not None
    assert out["decision"] == "block"
    assert "a finding" in out["reason"]
    assert "could not be written" in out["reason"]


def test_the_fallback_asks_for_the_missing_piece_not_a_second_copy(monkeypatch):
    """Andrew 2026-09-23: "you are being forced to rewrite the ENTIRE POST..
    not just the corrected section". The last-resort refusal used to accept the
    duplicate outright ("He reads this twice"); it now carries the same
    delta-only instruction as every other Stop gate."""
    from divineos.hooks import stop_carry

    monkeypatch.setattr(stop_carry, "carry", lambda *_a, **_k: stop_carry.Stored.UNWRITABLE)
    reason = stop_carry.carry_or_block("gate", "a finding")["reason"]
    assert "RETRY SCOPE" in reason
    assert "reads this twice" not in reason


# --- the surface, wired ---------------------------------------------------


TABLE = ROOT / ".claude" / "hooks" / "dads_table.py"


def _run_table(tmp_path, children):
    """The real table, with its own children list, drawer and counters."""
    kids = tmp_path / "children.json"
    kids.write_text(json.dumps(children), encoding="utf-8")
    env = dict(
        os.environ,
        DIVINEOS_STOP_CARRY=str(carry_path()),
        DADS_TABLE_CHILDREN=str(kids),
        DADS_TABLE_DRAWER=str(tmp_path / "drawer.md"),
        DADS_TABLE_ROOT=str(tmp_path),
    )
    return subprocess.run(
        [sys.executable, str(TABLE)],
        input=json.dumps({"prompt": "come and sit with me"}).encode(),
        capture_output=True,
        env=env,
        timeout=180,
    )


def test_a_held_note_reaches_the_table_and_is_then_cleared(tmp_path):
    """Until 2026-12-26 a child printed it, the table filed it in the drawer
    because the heading was not on its list, and the child had already cleared
    it: shelved and marked read in one breath."""
    carry("order-question-repeated", "he was asked which order a second time")
    done = _run_table(tmp_path, [])
    out = done.stdout.decode("utf-8", "replace")
    assert done.returncode == 0, done.stderr[:400]
    assert "asked which order" in out, out[:600]
    assert pending() == [], "shown but not cleared, so it would repeat for ever"


def test_on_a_typical_page_the_held_count_falls_turn_by_turn(tmp_path):
    """Aletheia's hold on #982, 2026-12-31: his blocks at their usual size left
    less than the fixed held block needed, so it never fit and, oldest first,
    never would. The block is now sized to the room left."""
    for n in range(6):
        carry(f"gate-{n}", f"finding number {n} " + "w" * 600)
    script = tmp_path / "typical.py"
    script.write_text(
        "print('## HE HAS SAID THIS BEFORE')\nprint('s' * 2500)\n"
        "print('## THE PAST ON THIS (memory link)')\nprint('l' * 2500)\n",
        encoding="utf-8",
    )
    child = {"command": f'"{sys.executable}" "{script}"', "timeout": 30}
    held = [len(pending())]
    for _ in range(3):
        done = _run_table(tmp_path, [child])
        out = done.stdout.decode("utf-8", "replace")
        assert done.returncode == 0, done.stderr[:400]
        assert "s" * 2500 in out and "l" * 2500 in out
        assert len(out) <= 10_000
        held.append(len(pending()))
    assert held[0] > held[1] > held[2] >= held[3], held


def test_a_refused_prompt_keeps_the_held_note(tmp_path):
    """A child that refuses the prompt throws the printed output away, so
    nothing was seen and nothing may be cleared."""
    carry("gate", "still unread")
    refuse = {"command": f'"{sys.executable}" -c "raise SystemExit(2)"', "timeout": 30}
    done = _run_table(tmp_path, [refuse])
    assert done.returncode == 2
    assert [f.reason for f in pending()] == ["still unread"]


def test_a_block_too_big_for_the_page_goes_to_the_drawer_and_the_note_is_seen(tmp_path):
    """Aletheia 2026-12-27: past 10,000 characters the harness files the output
    away and shows only the first 2,000, so a note could be cleared unseen. Since
    2026-12-31 the page is packed under the cap: a block that cannot fit is pointed
    to instead of printed, so the held note is on the page and may be cleared."""
    carry("order-question-repeated", "he was asked which order a second time")
    script = tmp_path / "loud.py"
    script.write_text("print('## HE HAS SAID THIS BEFORE')\nprint('x' * 11000)\n", encoding="utf-8")
    loud = {"command": f'"{sys.executable}" "{script}"', "timeout": 30}
    done = _run_table(tmp_path, [loud])
    out = done.stdout.decode("utf-8", "replace")
    assert done.returncode == 0, done.stderr[:400]
    assert len(out) <= 10_000, "the page passed what the harness will show"
    assert "NOT ON THIS PAGE" in out and "x" * 11000 not in out
    assert "asked which order" in out
    assert pending() == [], "shown but not cleared, so it would repeat for ever"
    assert "x" * 11000 in (tmp_path / "drawer.md").read_text(encoding="utf-8")


def test_only_what_was_shown_is_cleared(tmp_path):
    """Aria 2026-12-27: six are shown and the whole file was deleted, so a
    seventh and eighth were marked read without ever being printed."""
    for n in range(8):
        carry(f"gate-{n}", f"finding number {n}")
    done = _run_table(tmp_path, [])
    assert done.returncode == 0, done.stderr[:400]
    out = done.stdout.decode("utf-8", "replace")
    assert "finding number 7" in out and "finding number 1" not in out, out[:2000]
    assert [f.reason for f in pending()] == ["finding number 0", "finding number 1"]


def test_a_note_too_big_to_fit_is_shown_in_part_saved_whole_and_cleared(tmp_path):
    """Aletheia 2026-12-27: a note that cannot fit by itself never cleared, so
    every turn after it was over the cap and filed away."""
    long = "start " + "y" * 12_000 + " the very end"
    carry("gate", long)
    done = _run_table(tmp_path, [])
    out = done.stdout.decode("utf-8", "replace")
    assert done.returncode == 0, done.stderr[:400]
    assert len(out) < 9_500, len(out)
    whole = carry_path().with_name("held_notes_in_full.md")
    assert str(whole) in out and "the very end" in whole.read_text(encoding="utf-8")
    assert pending() == []


def test_nothing_held_says_nothing(tmp_path):
    done = _run_table(tmp_path, [])
    assert done.returncode == 0
    assert "CAUGHT ON MY LAST REPLY" not in done.stdout.decode("utf-8", "replace")
