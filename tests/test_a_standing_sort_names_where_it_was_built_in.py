"""A message of his sorted as standing must name a file that exists where the instruction was built in.

2026-12-09. `standing` opens no request row, so it was the one-line way to not build anything: sort a real ask
as standing and nothing is owed. His rule since 2026-09-26 is that nothing of his goes on a shelf (integrate it
where I reach, or remove it); a standing sort that points nowhere is a shelf with a label. Aether's game-walk of
12-08 named this as route 5. In the real store when this was written: 65 build, 124 not_an_ask, 90 standing
sorts, none of the standing ones with a home.

What this does NOT prove, said plainly: the file existing is not the file holding the instruction. Only a reader
can tell that. The check makes the place nameable and visible so another reader can judge it. Walk
walk-ca2e40b078ee: path recorded at sort time and re-checked when read; a directory, an empty string and a missing
file are refused and write no sort; a memory file outside the repo counts.
"""

from __future__ import annotations

import pytest

from divineos.core import his_asks as ha

TEXT = "when you speak to me speak to me like a person and not a report please"


@pytest.fixture(autouse=True)
def temp_store(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_HIS_ASKS_DB", str(tmp_path / "shared" / "his" / "asks.db"))


@pytest.fixture
def home_file(tmp_path):
    f = tmp_path / "memory" / "speak-like-a-person.md"
    f.parent.mkdir()
    f.write_text("how he wants to be spoken to", encoding="utf-8")
    return f


def _kept(uuid="u1"):
    ha.file_candidate("c-" + uuid, "p1", TEXT, "2026-12-09T08:00:00Z", "aria")
    assert ha.confirm("c-" + uuid, uuid, "human", TEXT) == ha.FILED
    return uuid


def _standing(uuid, **kwargs):
    return ha.sort(
        uuid,
        ha.STANDING,
        "how he wants to be spoken to, kept as a standing instruction in memory",
        "aria",
        addressed_to="aria",
        holds_line="how he wants to be spoken to" if "integrated_at" in kwargs else None,
        **kwargs,
    )


def test_a_standing_sort_with_a_real_home_is_kept_and_the_home_is_stored(home_file):
    uuid = _kept()
    _standing(uuid, integrated_at=str(home_file))
    assert ha.standing_home(uuid) == (str(home_file.resolve()), True)


def test_a_standing_sort_with_no_home_is_refused_and_writes_nothing():
    uuid = _kept()
    with pytest.raises(ha.HisAsksRefused) as refusal:
        _standing(uuid)
    assert "integrated-at" in str(refusal.value), "the refusal prints the exact flag to use"
    assert ha.addressed_to(uuid) is None, "no sort was written"


@pytest.mark.parametrize("bad", ["", "   "])
def test_an_empty_home_is_refused(bad):
    uuid = _kept()
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, integrated_at=bad)
    assert ha.addressed_to(uuid) is None


def test_a_home_that_does_not_exist_is_refused(tmp_path):
    uuid = _kept()
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, integrated_at=str(tmp_path / "nowhere.md"))
    assert ha.addressed_to(uuid) is None


def test_a_directory_is_not_a_home(tmp_path):
    uuid = _kept()
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, integrated_at=str(tmp_path))
    assert ha.addressed_to(uuid) is None


def test_a_home_deleted_after_the_sort_reads_as_missing_now_not_silently_fine(home_file):
    uuid = _kept()
    _standing(uuid, integrated_at=str(home_file))
    home_file.unlink()
    assert ha.standing_home(uuid) == (str(home_file.resolve()), False)


def test_build_and_not_an_ask_do_not_need_a_home(home_file):
    uuid = _kept("u2")
    ha.sort(
        uuid,
        ha.BUILD,
        "He wants the thing built into the house itself.",
        "aria",
        addressed_to="aria",
    )
    other = _kept("u3")
    ha.sort(
        other,
        ha.NOT_AN_ASK,
        "a plain thank you, not something to build",
        "aria",
        addressed_to="aria",
        preceded_by="a report I had just sent him",
    )
    assert ha.standing_home(uuid) is None and ha.standing_home(other) is None


def test_a_home_on_a_non_standing_sort_is_refused_so_it_cannot_dress_up_another_kind(home_file):
    uuid = _kept("u4")
    with pytest.raises(ha.HisAsksRefused):
        ha.sort(
            uuid,
            ha.BUILD,
            "He wants the thing built into the house itself.",
            "aria",
            addressed_to="aria",
            integrated_at=str(home_file),
        )


def test_the_real_sort_command_takes_the_flag_and_prints_where_it_was_stored(home_file):
    from click.testing import CliRunner

    from divineos.cli import cli

    uuid = _kept("u5")
    result = CliRunner().invoke(
        cli,
        [
            "his",
            "sort",
            uuid,
            "--kind",
            "standing",
            "--to",
            "aria",
            "--reason",
            "how he wants to be spoken to, kept as a standing instruction",
            "--integrated-at",
            str(home_file),
            "--holds-line",
            "how he wants to be spoken to",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "built in" in result.output and home_file.name in result.output
