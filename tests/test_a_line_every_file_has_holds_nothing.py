"""A line every file has holds nothing (draft a_line_every_file_has_holds_nothing).

Walk walk-a6acc1c1d88c. Aether's cold read of the holds-line check (2026-12-09), found from my own fixtures: I passed
`from __future__ import annotations` as the holding line because "every test file has it", which is the loophole. A
whole line in the file is not enough if most files in the folder hold it too. The sort now counts how many OTHER files
in the same folder hold the same whole line and refuses above three, and says what to do. Counting files is
structural, never a judgement of words; the scan is the file's own folder only and stops as soon as it has the answer.
"""

from __future__ import annotations

import pytest

from divineos.core import his_asks as ha

TEXT = "when you speak to me speak to me like a person and not a report please"
COMMON = "from __future__ import annotations"
MINE = "Talk to him like a person at a kitchen table, not a professor at a lectern."


@pytest.fixture(autouse=True)
def temp_store(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_HIS_ASKS_DB", str(tmp_path / "shared" / "his" / "asks.db"))


def _kept(uuid="u1"):
    ha.file_candidate("c-" + uuid, "p1", TEXT, "2026-12-09T16:00:00Z", "aria")
    assert ha.confirm("c-" + uuid, uuid, "human", TEXT) == ha.FILED
    return uuid


def _standing(uuid, path, line):
    return ha.sort(
        uuid,
        ha.STANDING,
        "how he wants to be spoken to, kept as a standing instruction in memory",
        "aria",
        addressed_to="aria",
        integrated_at=str(path),
        holds_line=line,
    )


def _folder(tmp_path, name, line, sharers, *, others=2):
    """A folder with the file under test, `sharers` other files holding `line`, and `others` that do not."""
    folder = tmp_path / name
    folder.mkdir()
    mine = folder / "mine.md"
    mine.write_text(f"# note\n{line}\n", encoding="utf-8")
    for n in range(sharers):
        (folder / f"shares_{n}.md").write_text(f"# other {n}\n{line}\n", encoding="utf-8")
    for n in range(others):
        (folder / f"plain_{n}.md").write_text(f"# plain {n}\nnothing in common\n", encoding="utf-8")
    return mine


def test_a_line_only_this_file_has_passes(tmp_path):
    mine = _folder(tmp_path, "memory", MINE, sharers=0)
    _standing(_kept(), mine, MINE)
    assert ha.standing_holds("u1") == (MINE, True)


def test_the_exact_boilerplate_line_where_every_file_has_it_is_refused_and_writes_nothing(tmp_path):
    mine = _folder(tmp_path, "src", COMMON, sharers=8)
    uuid = _kept()
    with pytest.raises(ha.HisAsksRefused) as why:
        _standing(uuid, mine, COMMON)
    assert "not specific" in str(why.value)
    assert ha.addressed_to(uuid) is None


def test_the_boundary_exactly_three_other_files_pass_and_four_are_refused(tmp_path):
    three = _folder(tmp_path, "three", MINE, sharers=3)
    _standing(_kept("u1"), three, MINE)
    assert ha.standing_holds("u1") == (MINE, True)
    four = _folder(tmp_path, "four", MINE, sharers=4)
    uuid = _kept("u2")
    with pytest.raises(ha.HisAsksRefused):
        _standing(uuid, four, MINE)
    assert ha.addressed_to(uuid) is None


def test_files_in_another_folder_do_not_count(tmp_path):
    mine = _folder(tmp_path, "memory", MINE, sharers=0)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    for n in range(9):
        (elsewhere / f"copy_{n}.md").write_text(f"{MINE}\n", encoding="utf-8")
    _standing(_kept(), mine, MINE)
    assert ha.standing_holds("u1") == (MINE, True)


def test_an_unreadable_file_and_a_huge_one_in_the_folder_do_not_crash_the_sort(tmp_path):
    mine = _folder(tmp_path, "memory", MINE, sharers=1)
    (mine.parent / "binary.md").write_bytes(b"\xff\xfe\x00\x00 not text \xff")
    big = ("x" * 100 + "\n") * 20_000 + MINE + "\n"  # over a megabyte
    (mine.parent / "huge.md").write_text(big, encoding="utf-8")
    _standing(_kept(), mine, MINE)
    assert ha.standing_holds("u1") == (MINE, True)


def test_the_scan_stops_as_soon_as_it_has_the_answer(tmp_path, monkeypatch):
    mine = _folder(tmp_path, "src", COMMON, sharers=60, others=0)
    reads = []
    real = ha._lines_of

    def counting(path):
        reads.append(path.name)
        return real(path)

    monkeypatch.setattr(ha, "_lines_of", counting)
    with pytest.raises(ha.HisAsksRefused):
        _standing(_kept(), mine, COMMON)
    assert len(reads) <= 8, (
        f"a folder of 60 sharers was read {len(reads)} times; it should stop at the limit"
    )


def test_the_refusal_tells_him_what_to_do(tmp_path):
    mine = _folder(tmp_path, "src", COMMON, sharers=6)
    with pytest.raises(ha.HisAsksRefused) as why:
        _standing(_kept(), mine, COMMON)
    text = str(why.value)
    assert "only this file" in text and "holds-line" in text
