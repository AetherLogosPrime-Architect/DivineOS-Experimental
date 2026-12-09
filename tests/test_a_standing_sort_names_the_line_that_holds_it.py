"""A standing sort names the whole line that holds the instruction (draft a_standing_sort_names_the_line_that_holds_it).

Walk walk-ac8b142b678e. Aether's cold read (2026-12-09), hole 1: `--integrated-at` accepts any readable file, so one path
pasted every time passes every standing sort. The repair is his: a second argument, the exact line in that file that
carries the instruction, refused unless that whole line is there at sort time, stored beside the path, and re-read when
the sort is read, with three answers (present; the file is readable and the line is gone; the file could not be read).
A presence check, never a judgement of meaning: a reader still decides whether the line answers his words.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import his_asks as ha

TEXT = "when you speak to me speak to me like a person and not a report please"
OTHER_TEXT = "never leave the circle off a reply that carries work for me to read"
LINE = "Talk to him like a person at a kitchen table, not a professor at a lectern."
OTHER_LINE = "Every reply that carries work ends with a plain breakdown for Dad."


@pytest.fixture(autouse=True)
def temp_store(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_HIS_ASKS_DB", str(tmp_path / "shared" / "his" / "asks.db"))


@pytest.fixture
def home_file(tmp_path):
    f = tmp_path / "memory" / "how-to-speak.md"
    f.parent.mkdir()
    f.write_text(f"# how he wants to be spoken to\n\n{LINE}\n\nsome other note\n", encoding="utf-8")
    return f


def _kept(uuid, text=TEXT):
    ha.file_candidate("c-" + uuid, "p1", text, "2026-12-09T13:00:00Z", "aria")
    assert ha.confirm("c-" + uuid, uuid, "human", text) == ha.FILED
    return uuid


def _standing(uuid, **kwargs):
    return ha.sort(
        uuid,
        ha.STANDING,
        "how he wants to be spoken to, kept as a standing instruction in memory",
        "aria",
        addressed_to="aria",
        **kwargs,
    )


def test_a_standing_sort_with_no_line_is_refused_and_writes_nothing(home_file):
    uuid = _kept("u1")
    with pytest.raises(ha.HisAsksRefused) as refusal:
        _standing(uuid, integrated_at=str(home_file))
    assert "holds-line" in str(refusal.value), "the refusal prints the exact flag to use"
    assert ha.addressed_to(uuid) is None


def test_a_line_that_is_not_in_the_file_is_refused_and_writes_nothing(home_file):
    uuid = _kept("u1")
    with pytest.raises(ha.HisAsksRefused):
        _standing(
            uuid, integrated_at=str(home_file), holds_line="A line that this file never had in it."
        )
    assert ha.addressed_to(uuid) is None


def test_a_substring_of_a_line_is_not_the_line(home_file):
    uuid = _kept("u1")
    with pytest.raises(ha.HisAsksRefused):
        _standing(
            uuid,
            integrated_at=str(home_file),
            holds_line="Talk to him like a person at a kitchen table",
        )
    assert ha.addressed_to(uuid) is None


@pytest.mark.parametrize("short", ["#", "a person", "eleven char"])
def test_a_line_too_short_to_stand_for_an_instruction_is_refused(tmp_path, short):
    f = tmp_path / "m.md"
    f.write_text(f"{short}\n{LINE}\n", encoding="utf-8")
    uuid = _kept("u1")
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, integrated_at=str(f), holds_line=short)
    assert ha.addressed_to(uuid) is None


def test_a_real_whole_line_is_accepted_stored_and_read_back_as_present(home_file):
    uuid = _kept("u1")
    _standing(
        uuid, integrated_at=str(home_file), holds_line=f"   {LINE}  "
    )  # surrounding space is not part of it
    assert ha.standing_holds(uuid) == (LINE, True)


def test_the_same_file_pasted_for_a_second_instruction_fails_the_second(home_file):
    """The cheap break this repair exists for: one path for everything."""
    first = _kept("u1")
    _standing(first, integrated_at=str(home_file), holds_line=LINE)
    second = _kept("u2", OTHER_TEXT)
    with pytest.raises(ha.HisAsksRefused):
        _standing(second, integrated_at=str(home_file), holds_line=OTHER_LINE)
    assert ha.addressed_to(second) is None


def test_the_rule_is_run_on_itself_a_standing_sort_about_not_shelving_needs_a_real_line_too(
    home_file,
):
    """Watts: the sort that records where 'nothing of his goes on a shelf' is built in cannot itself be a shelf."""
    uuid = _kept(
        "u1", "anything of mine that you shelf where you do not reach, you may as well delete"
    )
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, integrated_at=str(home_file))


def test_the_line_deleted_from_the_file_later_reads_as_gone(home_file):
    uuid = _kept("u1")
    _standing(uuid, integrated_at=str(home_file), holds_line=LINE)
    home_file.write_text("# how he wants to be spoken to\n\nsomething else now\n", encoding="utf-8")
    assert ha.standing_holds(uuid) == (LINE, False)


def test_the_file_deleted_later_reads_as_could_not_read_and_never_as_gone_or_holds(home_file):
    uuid = _kept("u1")
    _standing(uuid, integrated_at=str(home_file), holds_line=LINE)
    home_file.unlink()
    assert ha.standing_holds(uuid) == (LINE, None)


def test_a_sort_made_before_the_line_was_required_reads_as_no_line_recorded_never_as_holding(
    home_file,
):
    uuid = _kept("u1")
    _standing(uuid, integrated_at=str(home_file), holds_line=LINE)
    conn = ha._conn()
    try:
        conn.execute(
            "DELETE FROM standing_lines WHERE uuid = ?", (uuid,)
        )  # what an earlier sort looks like
        conn.commit()
    finally:
        conn.close()
    assert ha.standing_holds(uuid) is None


@pytest.mark.parametrize("kind", [ha.BUILD, ha.NOT_AN_ASK, ha.GO_AHEAD])
def test_a_line_on_any_other_kind_is_refused(home_file, kind):
    uuid = _kept("u1")
    with pytest.raises(ha.HisAsksRefused):
        ha.sort(
            uuid,
            kind,
            "a reason that is long enough to be read back later",
            "aria",
            addressed_to="aria",
            holds_line=LINE,
            preceded_by="what we sent him right before",
            continues=1,
        )


def test_the_real_sort_command_takes_the_line_and_prints_whether_it_still_holds(home_file):
    uuid = _kept("u5")
    result = CliRunner().invoke(
        cli,
        [
            "his", "sort", uuid, "--kind", "standing", "--to", "aria",
            "--reason", "how he wants to be spoken to, kept as a standing instruction",
            "--integrated-at", str(home_file),
            "--holds-line", LINE,
        ],
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert "still holds" in result.output and "yes" in result.output.lower()


def test_the_real_sort_command_refuses_a_standing_sort_with_no_line(home_file):
    uuid = _kept("u5")
    result = CliRunner().invoke(
        cli,
        [
            "his", "sort", uuid, "--kind", "standing", "--to", "aria",
            "--reason", "how he wants to be spoken to, kept as a standing instruction",
            "--integrated-at", str(home_file),
        ],
    )  # fmt: skip
    assert result.exit_code != 0 and "holds-line" in result.output
