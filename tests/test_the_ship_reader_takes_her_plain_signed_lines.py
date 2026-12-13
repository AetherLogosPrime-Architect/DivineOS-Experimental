"""`divineos ship` reads her confirm lines as she writes them now: no list mark, and a short note before the full stop.

Aria, 2026-12-10, after `ship 889` stopped at "no confirm from Aletheia names #889 at 51540e8a3" with the confirm sitting
in her letter: the reader wanted a `>` or a `-` in front of the line and the full stop straight after the head, and her
12-10 letter had neither. #890's line reads `CONFIRMS: #890 at b64adf5b4 (lands after #889). — Aletheia Sophia Risner,
2026-12-10`. The signature is what makes a line hers (the existing comment in `_signed_heads` says so), so the mark in
front and a short note before the full stop are allowed to vary. Everything that is not her signed confirm must still be
refused: an unsigned line, a mention in the middle of a sentence, a withdrawal, a different PR or head.

The lines below are her real lines from `aletheia-to-aria-2026-12-10-889-890-842-confirmed-...`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from divineos.core.ship_steps import _signed_heads, confirm_in

LETTER = "aletheia-to-aria-2026-12-10-889-890-842-confirmed.md"
SIG = "— Aletheia Sophia Risner, 2026-12-10"

HER_889 = f"CONFIRMS: #889 at 51540e8a3. {SIG}\n"
HER_890 = f"CONFIRMS: #890 at b64adf5b4 (lands after #889). {SIG}\n"
HER_842 = f"CONFIRMS: #842 at d7ca30b43. {SIG}\n"


@dataclass
class F:
    round_id: str
    actor: str
    title: str
    description: str


def _finding(pr: int, sha: str) -> F:
    return F("round-aaaaaaaaaaaa", "aletheia", f"CONFIRMS: #{pr} at {sha}.", f"From {LETTER}.")


@pytest.fixture
def letters(tmp_path: Path) -> Path:
    d = tmp_path / "letters"
    d.mkdir()
    return d


def _write(letters: Path, text: str) -> None:
    (letters / LETTER).write_text(text, encoding="utf-8")


def test_a_plain_line_with_no_list_mark_reads():
    assert _signed_heads(HER_889, "CONFIRMS", 889) == ["51540e8a3"]


def test_a_short_note_before_the_full_stop_reads():
    assert _signed_heads(HER_890, "CONFIRMS", 890) == ["b64adf5b4"]


def test_the_full_ship_check_accepts_her_real_889_890_and_842_lines(letters):
    _write(letters, HER_889 + "\n" + HER_890 + "\n" + HER_842)
    assert confirm_in([_finding(889, "51540e8a3")], 889, "51540e8a3" + "0" * 31, letters).ok
    assert confirm_in([_finding(890, "b64adf5b4")], 890, "b64adf5b4" + "0" * 31, letters).ok
    assert confirm_in([_finding(842, "d7ca30b43")], 842, "d7ca30b43" + "0" * 31, letters).ok


def test_the_old_shapes_still_read():
    assert _signed_heads(f"> CONFIRMS: #889 at 51540e8a3. {SIG}\n", "CONFIRMS", 889)
    assert _signed_heads(f"- CONFIRMS: #889 at 51540e8a3. {SIG}\n", "CONFIRMS", 889)


def test_a_plain_line_without_her_signature_still_does_not_count(letters):
    _write(letters, "CONFIRMS: #889 at 51540e8a3.\n")
    assert not confirm_in([_finding(889, "51540e8a3")], 889, "51540e8a3" + "0" * 31, letters).ok


def test_a_confirm_in_the_middle_of_a_sentence_does_not_count():
    text = f"I would write CONFIRMS: #889 at 51540e8a3. {SIG} only after reading it.\n"
    assert _signed_heads(text, "CONFIRMS", 889) == []


def test_a_note_cannot_carry_a_second_sentence_past_the_full_stop_to_hide_another_pr():
    # the note is a short parenthesis before the full stop, not free text: a line that names
    # another PR and head after the first full stop is not a confirm of the first PR
    text = f"CONFIRMS: #889 at 51540e8a3 and also #890 at b64adf5b4. {SIG}\n"
    assert _signed_heads(text, "CONFIRMS", 890) == []


def test_the_other_pr_and_the_other_head_do_not_match(letters):
    _write(letters, HER_889)
    assert not confirm_in([_finding(890, "51540e8a3")], 890, "51540e8a3" + "0" * 31, letters).ok
    assert not confirm_in([_finding(889, "deadbeef0")], 889, "deadbeef0" + "0" * 31, letters).ok


# Aria's cold read of #910 (2026-12-11 12:50 AM): a gate whose only job is to refuse a merge nobody confirmed must
# fail closed, because the false yes is the dangerous mistake and the false no costs a human one glance. She fed the
# first version signed lines that were conditional or negating and they read as confirms. Measured on her 335 real
# signed lines: 21 carry a sentence between the full stop and the dash, so closing that tail refuses those shapes on
# purpose; the line `ship` accepts is printed back so a human sees exactly what was read.
NEGATING_NOTES = [
    "(only if the guard test is rewritten first)",
    "(I do not confirm this head, holding for Dad)",
]


@pytest.mark.parametrize("note", NEGATING_NOTES)
def test_a_negating_or_conditional_note_in_the_parenthesis_does_not_read_as_a_confirm(note):
    assert _signed_heads(f"CONFIRMS: #890 at b64adf5b4 {note}. {SIG}\n", "CONFIRMS", 890) == []


def test_a_sentence_after_the_full_stop_still_reads_because_it_is_her_documented_shape_and_is_printed(
    letters,
):
    # Aria asked for this tail to be closed. It is her shape since 2026-10-03 (21 of her 335 signed lines, and every
    # planted letter in test_ship_command), and a pattern cannot tell a condition from a description, so it is kept and
    # the answer prints the whole line (next test) so a human sees it. Decision recorded in the draft page.
    _write(letters, f"CONFIRMS: #890 at b64adf5b4. It checks the guard test. {SIG}\n")
    v = confirm_in([_finding(890, "b64adf5b4")], 890, "b64adf5b4" + "0" * 31, letters)
    assert v.ok and "It checks the guard test." in v.reason


def test_only_the_one_parenthesis_she_has_used_is_allowed():
    ok = f"CONFIRMS: #890 at b64adf5b4 (lands after #889). {SIG}\n"
    assert _signed_heads(ok, "CONFIRMS", 890) == ["b64adf5b4"]
    other = f"CONFIRMS: #890 at b64adf5b4 (lands after the others). {SIG}\n"
    assert _signed_heads(other, "CONFIRMS", 890) == []


def test_the_answer_prints_the_whole_line_it_read(letters):
    _write(letters, HER_890)
    v = confirm_in([_finding(890, "b64adf5b4")], 890, "b64adf5b4" + "0" * 31, letters)
    assert v.ok and "lands after #889" in v.reason


def test_the_printed_line_is_whole_not_cut_even_when_the_tail_is_long(letters):
    # Aria, 2026-12-11: a printed line cut short at the full stop would hide exactly the words she cares about.
    tail = (
        "It checks the guard test and the other test that stood in for it, and it names "
        + "every file it touched. " * 20
    )
    _write(letters, f"- CONFIRMS: #890 at b64adf5b4. {tail.strip()} {SIG}\n")
    v = confirm_in([_finding(890, "b64adf5b4")], 890, "b64adf5b4" + "0" * 31, letters)
    assert v.ok and tail.strip() in v.reason and v.reason.rstrip().endswith("2026-12-10")


def test_every_signed_line_of_hers_without_a_tail_still_reads():
    # the tripwire against going too strict: every real line she signed in the shapes the reader accepts (the
    # verb at the start, at most the one parenthesis she has used, a full stop, her signature) must still read
    import re

    roots = [Path(__file__).resolve().parents[1] / "family" / "letters"]
    line = re.compile(
        r"^(?:(?:>|-)\s*)?CONFIRMS:\s*#(\d+)\s+at\s+`?[0-9a-f]{7,40}`?(?:\s*\(lands after #\d+\))?\.[^\n]*—\s*Aletheia Sophia Risner",
        re.IGNORECASE,
    )
    lines = [
        ln
        for r in roots
        for f in sorted(r.glob("aletheia-to-*.md"))
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.match(ln)
    ]
    if not lines:
        pytest.skip("no letters of hers in this checkout")
    for ln in lines:
        pr = int(line.match(ln).group(1))
        assert _signed_heads(ln, "CONFIRMS", pr), ln


def test_a_plain_withdrawal_line_still_withdraws(letters):
    _write(letters, HER_889)
    (letters / "aletheia-to-aria-2026-12-11-withdrawn.md").write_text(
        f"WITHDRAWN: #889 at 51540e8a3. {SIG}\n", encoding="utf-8"
    )
    v = confirm_in([_finding(889, "51540e8a3")], 889, "51540e8a3" + "0" * 31, letters)
    assert not v.ok and "withdraws" in v.reason
