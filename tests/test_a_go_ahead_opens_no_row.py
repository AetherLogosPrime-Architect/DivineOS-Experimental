"""A go-ahead opens no row and names the one it continues (draft a_go_ahead_opens_no_row_and_names_the_one_it...).

Walk walk-e7d5e310e504. Aether's cold read of the build-sort change (2026-12-09): a message like "ok go ahead" is a
permission to continue something already open, not a build, not a standing rule and not a dismissal. Sorted as build
it opens a row nothing will close; sorted as not_an_ask it forces an invented `preceded_by`. The fourth kind, go_ahead,
must name the OPEN row it continues, opens nothing, closes nothing, and links his words to that row.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

from divineos.cli import cli
from divineos.core import andrew_request_repeats as repeats
from divineos.core import his_asks as ha

BUILD_WORDS = "please make the circle part of the structure so that it cannot be dropped"
PLAIN = "He wants the circle to be built into the house itself, not checked after the fact."
GO = "ok go ahead and do that one next, I am here"


@pytest.fixture(autouse=True)
def stores(monkeypatch, tmp_path):
    monkeypatch.setenv("DIVINEOS_HIS_ASKS_DB", str(tmp_path / "shared" / "his" / "asks.db"))
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / "home"))


def _kept(candidate, text, uuid):
    ha.file_candidate(candidate, "p1", text, "2026-12-09T13:00:00Z", "aria")
    assert ha.confirm(candidate, uuid, "human", text) == ha.FILED
    return uuid


def _an_open_row():
    """A real open row, made the way the house makes one: a build sort of an earlier message."""
    uuid = _kept("c1", BUILD_WORDS, "u1")
    ha.sort(uuid, ha.BUILD, PLAIN, "aria", addressed_to="aria")
    rows = repeats.owed()
    assert rows is not None and len(rows) == 1
    return rows[0].request_id


def _links(uuid):
    conn = ha._conn()
    try:
        return [
            r[0]
            for r in conn.execute("SELECT request_id FROM go_ahead_links WHERE uuid = ?", (uuid,))
        ]
    finally:
        conn.close()


def test_the_kind_exists():
    assert ha.GO_AHEAD == "go_ahead" and ha.GO_AHEAD in ha.KINDS


def test_a_go_ahead_naming_an_open_row_opens_no_row_and_links_his_words_to_it():
    row = _an_open_row()
    go = _kept("c2", GO, "u2")
    ha.sort(
        go,
        ha.GO_AHEAD,
        "a permission to continue the circle build",
        "aria",
        addressed_to="aria",
        continues=row,
    )
    owed = repeats.owed()
    assert [o.request_id for o in owed] == [row], "the same one open row, no new one"
    assert _links(go) == [row], "his go-ahead is on the row it continues"


def _row_state(request_id):
    conn = repeats._conn()
    try:
        return conn.execute(
            "SELECT status, verbatim, plain, opened_at FROM requests WHERE id = ?", (request_id,)
        ).fetchone()
    finally:
        conn.close()


def test_a_go_ahead_closes_nothing_and_leaves_the_row_exactly_as_it_was():
    """Aether's note: the old assertion was the first test's again. This reads the row itself, before and after."""
    row = _an_open_row()
    before = _row_state(row)
    go = _kept("c2", GO, "u2")
    ha.sort(
        go,
        ha.GO_AHEAD,
        "a permission to continue the circle build",
        "aria",
        addressed_to="aria",
        continues=row,
    )
    after = _row_state(row)
    assert before[0] == repeats.OPEN and after[0] == repeats.OPEN, "still the open status"
    assert after == before, (
        "status, his words, the plain sentence and the time it opened are byte-identical"
    )


def test_a_message_sorted_go_ahead_and_corrected_to_build_still_opens_its_row():
    """Aether's hole, found by reading: the go-ahead link must not make the build sort think a row was already opened."""
    row = _an_open_row()
    go = _kept("c2", GO, "u2")
    first = ha.sort(
        go,
        ha.GO_AHEAD,
        "a permission to continue the circle build",
        "aria",
        addressed_to="aria",
        continues=row,
    )
    ha.sort(
        go,
        ha.BUILD,
        "on reading again this is a new ask: he wants the next one done too",
        "aria",
        addressed_to="aria",
        supersedes=first,
    )
    owed = repeats.owed()
    assert len(owed) == 2, "the corrected build opens its own row; it was not silently dropped"
    assert any(o.verbatim == GO for o in owed)


def test_a_go_ahead_to_a_row_that_is_not_open_is_refused_and_writes_nothing():
    row = _an_open_row()
    repeats.mark_landed(row, "yes that landed, thank you, it is done and working")
    go = _kept("c2", GO, "u2")
    with pytest.raises(ha.HisAsksRefused):
        ha.sort(
            go,
            ha.GO_AHEAD,
            "a permission to continue the circle build",
            "aria",
            addressed_to="aria",
            continues=row,
        )
    assert _links(go) == []
    conn = ha._conn()
    try:
        assert conn.execute("SELECT COUNT(*) FROM sorts WHERE uuid = ?", (go,)).fetchone()[0] == 0
    finally:
        conn.close()


def test_a_go_ahead_to_a_row_that_does_not_exist_is_refused():
    go = _kept("c2", GO, "u2")
    with pytest.raises(ha.HisAsksRefused):
        ha.sort(
            go,
            ha.GO_AHEAD,
            "a permission to continue something",
            "aria",
            addressed_to="aria",
            continues=999,
        )


def test_a_go_ahead_with_no_row_named_is_refused():
    _an_open_row()
    go = _kept("c2", GO, "u2")
    with pytest.raises(ha.HisAsksRefused) as why:
        ha.sort(go, ha.GO_AHEAD, "a permission to continue something", "aria", addressed_to="aria")
    assert "continues" in str(why.value)


@pytest.mark.parametrize(
    "kind,extras",
    [
        (ha.BUILD, {}),
        (ha.NOT_AN_ASK, {"preceded_by": "what we sent him right before"}),
        (ha.STANDING, {"integrated_at": __file__}),
    ],
)
def test_continues_on_any_other_kind_is_refused_for_that_reason(kind, extras):
    """Aether's note: assert the MESSAGE, and give each kind only what it needs, so another refusal cannot pass it."""
    row = _an_open_row()
    other = _kept("c2", GO, "u2")
    with pytest.raises(ha.HisAsksRefused) as why:
        ha.sort(
            other,
            kind,
            "a reason that is long enough to read back later",
            "aria",
            addressed_to="aria",
            continues=row,
            **extras,
        )
    assert "continues" in str(why.value)


def test_a_reason_shorter_than_ten_characters_is_refused():
    row = _an_open_row()
    go = _kept("c2", GO, "u2")
    with pytest.raises(ha.HisAsksRefused):
        ha.sort(go, ha.GO_AHEAD, "go on", "aria", addressed_to="aria", continues=row)


def test_the_real_sort_command_takes_the_kind_and_the_row():
    row = _an_open_row()
    go = _kept("c2", GO, "u2")
    result = CliRunner().invoke(
        cli,
        [
            "his",
            "sort",
            go,
            "--kind",
            "go_ahead",
            "--to",
            "aria",
            "--continues",
            str(row),
            "--reason",
            "a permission to continue the circle build",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "go_ahead" in result.output
    assert [o.request_id for o in repeats.owed()] == [row]


def test_the_sort_command_refuses_a_go_ahead_with_no_row():
    _an_open_row()
    go = _kept("c2", GO, "u2")
    result = CliRunner().invoke(
        cli,
        [
            "his",
            "sort",
            go,
            "--kind",
            "go_ahead",
            "--to",
            "aria",
            "--reason",
            "a permission to continue",
        ],
    )
    assert result.exit_code != 0 and "continues" in result.output


def test_the_usage_text_the_sort_door_prints_names_the_fourth_kind():
    from divineos.core import sort_first

    assert "go_ahead" in sort_first.SORT_USAGE
