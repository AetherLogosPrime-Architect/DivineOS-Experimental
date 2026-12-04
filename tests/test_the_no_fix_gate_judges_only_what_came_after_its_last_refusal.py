"""The no-fix gate must not refuse a sentence it already refused (Dad, 2026-12-04).

A dozen times in one turn the gate refused "if the game keeps churning, we leave it alone",
because it judged every block since his last message and the refused sentence stayed in the
window. Design: docs/drafts/the_no_fix_gate_judges_only_what_came_after_its_last_refusal_draft_2026-12-04.md

The record shapes are the real ones (see test_who_opened_the_turn.py): his typed message is
turnOrigin "human"; the gate's refusal is recorded as a user-role isMeta record carrying the
marker, which is not his message and so does not end the window by itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from divineos.core.hook_surfaces import no_fix_claim_surface

SLIP = "That part is settled, nothing to be done about it."
CLEAN = "I looked again and the next check is game length, so I will measure that."
MARKER = "BLOCKED by no_fix_claim: THE ENQUIRY WAS CLOSED"


def _user(text: str, **stamps) -> dict:
    rec = {
        "type": "user",
        "userType": "external",
        "uuid": "u-" + str(abs(hash(text)) % 10**8),
        "timestamp": "2026-12-04T18:00:00.000Z",
        "promptId": "p-" + str(abs(hash(text)) % 10**6),
        "message": {"role": "user", "content": text},
    }
    rec.update(stamps)
    return rec


def _assistant(text: str, n: int) -> dict:
    return {
        "type": "assistant",
        "uuid": f"a-{n}",
        "timestamp": "2026-12-04T18:00:01.000Z",
        "message": {"role": "assistant", "content": [{"type": "text", "text": text}]},
    }


def _payload(tmp_path: Path, records: list[dict]) -> dict:
    path = tmp_path / "transcript.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return {"transcript_path": str(path)}


def _his() -> dict:
    return _user("what do you think", turnOrigin="human", promptSource="sdk")


def _refusal() -> dict:
    return _user(MARKER, isMeta=True, turnOrigin="system", promptSource="system")


def test_a_first_slip_is_still_refused(tmp_path):
    payload = _payload(tmp_path, [_his(), _assistant(SLIP, 1)])
    out = no_fix_claim_surface(payload)
    assert out is not None and out.refused, "a first slip must still be caught"


def test_a_refused_sentence_is_not_refused_again_after_a_clean_follow_up(tmp_path):
    payload = _payload(
        tmp_path,
        [_his(), _assistant(SLIP, 1), _refusal(), _assistant(CLEAN, 2)],
    )
    out = no_fix_claim_surface(payload)
    assert out is None or not out.refused, (
        "the refusal ended the window: the earlier sentence must not be judged again"
    )


def test_repeating_the_sentence_after_a_refusal_is_refused_again(tmp_path):
    payload = _payload(
        tmp_path,
        [_his(), _assistant(SLIP, 1), _refusal(), _assistant(SLIP, 2)],
    )
    out = no_fix_claim_surface(payload)
    assert out is not None and out.refused, "saying it again is a new slip, not the old one"


def test_my_own_text_quoting_the_marker_does_not_end_the_window(tmp_path):
    # Aria's reading raised quoted markers. My own reply can quote the marker (this one does); only a
    # user-type isMeta harness record may bound the window, so assistant text that quotes it must not.
    quoting = _assistant("The gate said " + MARKER + " about this.", 3)
    payload = _payload(tmp_path, [_his(), _assistant(SLIP, 1), quoting, _assistant(CLEAN, 2)])
    out = no_fix_claim_surface(payload)
    assert out is not None and out.refused, "my own quoting of the marker is not a refusal"


def test_a_request_copy_record_carrying_the_marker_does_not_end_the_window(tmp_path):
    blob = {
        "type": "api-request-blob",
        "isMeta": True,
        "message": {"role": "user", "content": MARKER},
    }
    payload = _payload(tmp_path, [_his(), _assistant(SLIP, 1), blob, _assistant(CLEAN, 2)])
    out = no_fix_claim_surface(payload)
    assert out is not None and out.refused, "only a real user-type refusal record bounds the window"


def test_a_refusal_from_a_different_gate_does_not_end_the_window(tmp_path):
    other = _user("BLOCKED by waiting_claim: something", isMeta=True, turnOrigin="system")
    payload = _payload(tmp_path, [_his(), _assistant(SLIP, 1), other, _assistant(CLEAN, 2)])
    out = no_fix_claim_surface(payload)
    assert out is not None and out.refused, "only this gate's own refusal bounds its window"
