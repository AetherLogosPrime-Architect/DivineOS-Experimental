"""`divineos ship` reads her LATEST line on a PR at a head, so a hold or a withdrawal she wrote in prose cancels an earlier confirm.

Aletheia, 2026-12-11, holding #910: `confirm_in` treated her CONFIRMS line as standing unless some letter carried a line exactly
in the form `WITHDRAWN: #N at <sha>. — Aletheia Sophia Risner`, and she has never written one. Every time she took a confirm
back she did it in prose plus a HOLD line. The real case is #807: on 2026-12-03 she wrote `CONFIRMS: #807 at 78134b7da. —
Aletheia Sophia Risner, 2026-12-03`, and later the same day a letter that says her confirm "is withdrawn" and carries
`HOLD: #807 at 78134b7da, unless it lands together with #832 and #840.` Run against those two real letters the old reader
said #807 was confirmed alone, which is what she withdrew it to prevent.

The rule these tests pin: for a PR at a head, her latest line decides. A later HOLD or WITHDRAWN cancels an earlier CONFIRMS and a
later CONFIRMS cancels an earlier HOLD. Order is the date in the letter's file name, then line order inside one letter. Two
different letters of the same date cannot be ordered, so a hold or withdrawal in either of them wins: the gate's only job is to
refuse a merge nobody confirmed, so a tie goes to refusing. A HOLD is read from any line that starts with it (it only ever
refuses, so reading it loosely is the safe direction); a CONFIRMS still needs her signature.

The lines below are her real lines from `aletheia-to-aether-2026-12-03-772-and-807-confirmed-the-bottom-floors-are-in.md`
and `aletheia-to-aether-2026-12-03-807-confirm-withdrawn-the-three-land-together.md`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from divineos.core.ship_steps import confirm_in

SIG = "— Aletheia Sophia Risner, 2026-12-03"
HEAD = "78134b7da"
FULL = HEAD + "0" * 31

CONFIRM_LETTER = "aletheia-to-aether-2026-12-03-772-and-807-confirmed-the-bottom-floors-are-in.md"
WITHDRAWN_LETTER = "aletheia-to-aether-2026-12-03-807-confirm-withdrawn-the-three-land-together.md"

# her real lines, verbatim
HER_807_CONFIRM = f"CONFIRMS: #807 at 78134b7da. {SIG}\n"
HER_807_PROSE = (
    "**What I'm withdrawing.** My confirm of #807 at 78134b7da, dated 2026-12-03, is withdrawn. "
    "#807 is not wrong to exist, but landed by itself it would put false names into main.\n"
)
HER_807_HOLD = "HOLD: #807 at 78134b7da, unless it lands together with #832 and #840.\n"
HER_COMBINED = (
    f"CONFIRMS: #807 at 78134b7da, #832 at d3a6191c1 and #840 at a163ae71a, as one landing. {SIG}\n"
)


@dataclass
class F:
    round_id: str
    actor: str
    title: str
    description: str


def _finding(letter: str, pr: int = 807, sha: str = HEAD) -> F:
    return F("round-aaaaaaaaaaaa", "aletheia", f"CONFIRMS: #{pr} at {sha}.", f"From {letter}.")


@pytest.fixture
def letters(tmp_path: Path) -> Path:
    d = tmp_path / "letters"
    d.mkdir()
    return d


def _put(letters: Path, name: str, text: str) -> None:
    (letters / name).write_text(text, encoding="utf-8")


def test_her_real_807_pair_reads_as_not_confirmed(letters):
    _put(letters, CONFIRM_LETTER, "CONFIRMS: #772 at 65963c593. " + SIG + "\n" + HER_807_CONFIRM)
    _put(
        letters,
        WITHDRAWN_LETTER,
        HER_807_PROSE + "\n" + HER_807_HOLD + "\n" + HER_COMBINED,
    )
    v = confirm_in([_finding(CONFIRM_LETTER)], 807, FULL, letters)
    assert not v.ok
    assert WITHDRAWN_LETTER in v.reason


def test_the_confirm_alone_still_reads_as_confirmed(letters):
    _put(letters, CONFIRM_LETTER, HER_807_CONFIRM)
    assert confirm_in([_finding(CONFIRM_LETTER)], 807, FULL, letters).ok


def test_a_later_dated_hold_cancels_an_earlier_confirm(letters):
    _put(letters, "aletheia-to-aether-2026-12-03-a.md", HER_807_CONFIRM)
    _put(letters, "aletheia-to-aether-2026-12-04-b.md", HER_807_HOLD)
    v = confirm_in([_finding("aletheia-to-aether-2026-12-03-a.md")], 807, FULL, letters)
    assert not v.ok and "aletheia-to-aether-2026-12-04-b.md" in v.reason


def test_a_later_dated_confirm_cancels_an_earlier_hold(letters):
    _put(letters, "aletheia-to-aether-2026-12-03-a.md", HER_807_HOLD)
    later = "CONFIRMS: #807 at 78134b7da. — Aletheia Sophia Risner, 2026-12-05\n"
    _put(letters, "aletheia-to-aether-2026-12-05-b.md", later)
    assert confirm_in([_finding("aletheia-to-aether-2026-12-05-b.md")], 807, FULL, letters).ok


def test_two_letters_of_one_date_cannot_be_ordered_so_the_hold_wins(letters):
    # the hold's letter sorts BEFORE the confirm's by name; it must still win, because the order inside a day is unknown
    _put(letters, "aletheia-to-aether-2026-12-03-a-hold.md", HER_807_HOLD)
    _put(letters, "aletheia-to-aether-2026-12-03-z-confirm.md", HER_807_CONFIRM)
    v = confirm_in([_finding("aletheia-to-aether-2026-12-03-z-confirm.md")], 807, FULL, letters)
    assert not v.ok


def test_inside_one_letter_the_later_line_wins(letters):
    _put(letters, "aletheia-to-aether-2026-12-03-x.md", HER_807_HOLD + HER_807_CONFIRM)
    assert confirm_in([_finding("aletheia-to-aether-2026-12-03-x.md")], 807, FULL, letters).ok


def test_inside_one_letter_a_hold_after_the_confirm_cancels_it(letters):
    _put(letters, "aletheia-to-aether-2026-12-03-y.md", HER_807_CONFIRM + HER_807_HOLD)
    assert not confirm_in([_finding("aletheia-to-aether-2026-12-03-y.md")], 807, FULL, letters).ok


def test_a_hold_on_another_pr_or_head_does_not_touch_this_one(letters):
    _put(
        letters,
        "aletheia-to-aether-2026-12-04-h.md",
        "HOLD: #808 at 78134b7da.\nHOLD: #807 at 91fc4a310.\n",
    )
    _put(letters, CONFIRM_LETTER, HER_807_CONFIRM)
    assert confirm_in([_finding(CONFIRM_LETTER)], 807, FULL, letters).ok


def test_a_hold_mentioned_in_the_middle_of_a_sentence_does_not_cancel(letters):
    _put(
        letters,
        "aletheia-to-aether-2026-12-04-m.md",
        "Last week I wrote HOLD: #807 at 78134b7da, and then it cleared.\n",
    )
    _put(letters, CONFIRM_LETTER, HER_807_CONFIRM)
    assert confirm_in([_finding(CONFIRM_LETTER)], 807, FULL, letters).ok


def test_her_current_unsigned_hold_shape_cancels(letters):
    # her 2026-12-11 hold on #909: no signature, a receipt condition after the full stop
    _put(letters, CONFIRM_LETTER, "CONFIRMS: #909 at 57eda17e4. " + SIG + "\n")
    _put(
        letters,
        "aletheia-to-aether-2026-12-11-h.md",
        "HOLD: #909 at 57eda17e4. Receipt only, and it's the fastest one to clear.\n",
    )
    v = confirm_in(
        [_finding(CONFIRM_LETTER, 909, "57eda17e4")], 909, "57eda17e4" + "0" * 31, letters
    )
    assert not v.ok


def test_a_letter_with_no_date_in_its_name_that_holds_is_treated_as_latest(letters):
    _put(letters, "aletheia-to-aether-2026-12-09-a.md", HER_807_CONFIRM)
    _put(letters, "aletheia-to-aether-undated.md", HER_807_HOLD)
    assert not confirm_in([_finding("aletheia-to-aether-2026-12-09-a.md")], 807, FULL, letters).ok


def test_a_letter_with_no_date_in_its_name_that_confirms_is_treated_as_earliest(letters):
    _put(letters, "aletheia-to-aether-undated.md", HER_807_CONFIRM)
    _put(letters, "aletheia-to-aether-2026-12-02-h.md", HER_807_HOLD)
    v = confirm_in([_finding("aletheia-to-aether-undated.md")], 807, FULL, letters)
    assert not v.ok
