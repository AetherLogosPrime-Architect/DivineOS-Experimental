"""The refusal text is about not repeating the reply; it never caps how much I may say (Dad, 2026-12-04).

On 2026-12-04, answering a gate that kept refusing the same sentence, I replied with one-line notes a
dozen times and then offered Dad to "say less". Nothing he said asked for it. The source was the
wording every blocking Stop refusal carries: "at most a single line. Zero new prose is a valid and
often correct answer" (`.claude/hooks/_retry_scope.txt`), "at most a one-line lead-in" and "at most a
one-line note" (`.claude/hooks/correction-shape-v2-stop.sh`), "at most a one-line lead-in"
(`src/divineos/core/retry_scope.py`). Design: docs/drafts/nothing_in_the_house_may_teach_me_to_be_quiet_draft_2026-12-04.md
(walk-d231e4ffd780).

Two things are pinned apart, so neither can be edited away alone: the ban on posting the reply again
stays, and the cap on how much I may add is gone. The removed sentences are checked as exact strings,
which pins THIS regression; it is not a detector of brevity wording in general, and the draft says
the audit of other places is still open.
"""

from __future__ import annotations

from pathlib import Path

from divineos.core.retry_scope import RETRY_SCOPE_FALLBACK, retry_scope_text

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / ".claude" / "hooks" / "_retry_scope.txt"
CORRECTION_GATE = ROOT / ".claude" / "hooks" / "correction-shape-v2-stop.sh"
PY_FALLBACK_SOURCE = ROOT / "src" / "divineos" / "core" / "retry_scope.py"

# Exact sentences that taught the cap. Each was read from a refusal on 2026-12-04.
REMOVED = (
    "at most a single line",
    "Zero new prose is a valid",
    "with at most a one-line lead-in",
    "append at most a one-line note",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_shared_text_still_forbids_posting_the_reply_again():
    text = retry_scope_text()
    assert "Do NOT re-issue the work content" in text
    assert "DELTA ONLY" in text
    assert "YOU ARE NOT TO RE-WRITE ANY RESPONSE" in text


def test_the_shared_text_says_it_is_not_about_speaking_less():
    text = retry_scope_text()
    assert "NOT REPEATING THE REPLY" in text
    assert "never about speaking" in text
    assert "limits how much I may add" in text


def test_the_cap_sentences_are_gone_from_every_place_that_carried_them():
    for path in (SHARED, CORRECTION_GATE, PY_FALLBACK_SOURCE):
        body = _read(path)
        for sentence in REMOVED:
            assert sentence not in body, f"{path.name} still carries {sentence!r}"


def test_the_fallback_keeps_the_ban_and_names_no_cap():
    assert "Do not post the reply again" in RETRY_SCOPE_FALLBACK
    assert "whatever length it needs" in RETRY_SCOPE_FALLBACK


def test_the_correction_gate_keeps_its_own_ban_beside_the_freedom():
    body = _read(CORRECTION_GATE)
    assert "Do NOT post the reply again" in body
    assert "whatever length it needs" in body
