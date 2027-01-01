"""A block of his words has a byte budget, shared across his asks, so it is never withheld whole.

Aletheia, hold on #980 (2026-12-31): the router withholds any block over 10,000 bytes, whole. With his words
printed whole and no limit, three asks of 3,500 characters made the STILL OWED block 11,100 bytes and NONE of it
arrived, only its name: main showed a hundred characters of each, and the first version of #980 could show nothing of
him. The cure: a share of the budget for the block, split across its asks. Short ones whole, long ones cut with the
marker that already names the way to the whole.
"""

import re

from divineos.core import andrew_request_repeats as repeats
from divineos.core.his_message import BLOCK_BUDGET, his_words_shares

ROUTER_WITHHOLDS_ABOVE = 10_000
_MARKER = re.compile(r"\[cut: (\d+) more characters; the whole: divineos his-words find ")


def _long(tag: str, n: int = 3500) -> str:
    return (f"{tag} i have to beg and cry and ask just for a build to even start.. " * 80)[
        :n
    ].strip()


def test_asks_that_fit_the_budget_are_all_whole():
    texts = ["a short ask", "another one, a little longer than the first"]
    assert his_words_shares(texts, budget=6000) == texts


def test_short_asks_stay_whole_and_only_the_long_ones_are_cut():
    short_a, short_b = "b" * 100, "c" * 200
    texts = [short_a, _long("one"), short_b, _long("two"), _long("three")]
    shown = his_words_shares(texts, budget=6000)
    assert shown[0] == short_a and shown[2] == short_b
    for i in (1, 3, 4):
        assert _MARKER.search(shown[i]) is not None, "a long ask that was cut must say so"


def test_order_is_kept_and_each_long_ask_still_opens_with_its_own_words():
    texts = [_long("first"), _long("second"), _long("third")]
    shown = his_words_shares(texts, budget=6000)
    assert [s.split()[0] for s in shown] == ["first", "second", "third"]
    for text, piece in zip(texts, shown, strict=True):
        assert piece.startswith(text[:200])


def test_the_kept_words_never_exceed_the_budget():
    texts = [_long(str(n)) for n in range(5)]
    shown = his_words_shares(texts, budget=6000)
    kept = sum(len(_MARKER.split(s)[0].rstrip()) for s in shown)
    assert kept <= 6000


def test_the_owed_list_with_three_long_asks_arrives_under_the_routers_line(monkeypatch):
    """Her exact case: three asks of 3,500 characters. Whole, that is 11,100 bytes and none arrives."""
    items = [
        repeats.Owed(
            request_id=n, plain=f"ask {n}", verbatim=_long(str(n)), times_asked=1, days_open=9.0
        )
        for n in range(3)
    ]
    monkeypatch.setattr(repeats, "owed", lambda: items)
    printed = repeats.surface()
    assert len(printed.encode("utf-8")) < ROUTER_WITHHOLDS_ABOVE - 2000
    assert printed.count("his words:") == 3


def test_the_owed_list_with_five_long_asks_still_arrives(monkeypatch):
    """Five long asks: the block still delivers, and every ask still opens with his own words."""
    items = [
        repeats.Owed(
            request_id=n, plain=f"ask {n}", verbatim=_long(str(n)), times_asked=2, days_open=9.0
        )
        for n in range(5)
    ]
    monkeypatch.setattr(repeats, "owed", lambda: items)
    printed = repeats.surface()
    assert len(printed.encode("utf-8")) < ROUTER_WITHHOLDS_ABOVE - 2000
    for n in range(5):
        assert f'his words: "{n} i have to beg and cry' in printed


def test_a_long_label_beside_each_ask_cannot_withhold_the_block(monkeypatch):
    """Aletheia's residual on #980 (2026-01-01): the short label beside each ask was outside the share, and
    one real label in his store is 3,661 characters. Beside long words the block was withheld again. The
    labels now count against the budget and are capped, so a long label cannot push the block over."""
    label = "he wants the circle built into the house so dropping it is not possible " * 50
    assert len(label) > 3500
    items = [
        repeats.Owed(
            request_id=n, plain=label, verbatim=_long(str(n)), times_asked=1, days_open=9.0
        )
        for n in range(5)
    ]
    monkeypatch.setattr(repeats, "owed", lambda: items)
    printed = repeats.surface()
    assert len(printed.encode("utf-8")) < ROUTER_WITHHOLDS_ABOVE - 2000
    for n in range(5):
        assert f'his words: "{n} i have to beg and cry' in printed


def test_a_label_is_cut_with_a_mark_and_his_words_are_never_the_thing_cut_for_it(monkeypatch):
    label = "a label " * 200
    items = [
        repeats.Owed(
            request_id=1, plain=label, verbatim="short ask of his", times_asked=1, days_open=1.0
        )
    ]
    monkeypatch.setattr(repeats, "owed", lambda: items)
    printed = repeats.surface()
    assert 'his words: "short ask of his"' in printed
    assert len(printed) < 1500


def test_the_budget_leaves_the_router_room_for_the_rest_of_the_table():
    assert BLOCK_BUDGET <= 6000


def test_his_owed_fits_one_screen_and_says_a_cut_row_was_cut(monkeypatch):
    """`divineos his owed` is read on a screen: a huge row is cut to the screen's share and marked.

    Found by the merge test of #980 into main (2026-12-31): #907's own test says a huge row cannot flood
    the screen, and his words-whole change printed 12,349 characters for a 6,000-character row. Both are
    kept: the screen gets 2,400 characters of his words, and the cut names the way to the whole.
    """
    from click.testing import CliRunner

    from divineos.cli import cli

    item = repeats.Owed(
        request_id=1, plain="ask", verbatim=_long("huge", 6000), times_asked=1, days_open=3.0
    )
    monkeypatch.setattr(repeats, "owed", lambda: [item])
    result = CliRunner().invoke(cli, ["his", "owed"])
    assert result.exit_code == 0
    block = result.output[
        result.output.index("## STILL OWED") :
    ]  # not the install warning before it
    assert len(block) < 3000
    assert _MARKER.search(block) is not None
    assert 'his words: "huge i have to beg and cry' in block


def test_the_door_line_with_a_very_long_first_ask_prints_a_passage_not_the_whole(tmp_path):
    """Aletheia: the door line with a long first ask deserves the same check.

    Checked by running it: the door splits every message into passages of about PASSAGE_CHARS before it prints,
    so its "first:" line is one passage of a long ask and stays small with no share needed. If the door ever
    prints a whole long message there, this fails and the share belongs on that line too.
    """
    import json

    import pytest

    pytest.importorskip("sentence_transformers")
    from divineos.core import his_words_door as door

    long_first = "then where is the circle? " + (
        "i keep asking for the circle and it is not there.. " * 90
    )
    assert len(long_first) > 4000
    corpus = tmp_path / "dad_all.jsonl"
    rows = [
        {"ts": "2026-09-07T10:00:00Z", "project": "t", "text": long_first},
        {
            "ts": "2026-09-11T10:00:00Z",
            "project": "t",
            "text": "you are still speaking to me in jargon, where is the inner circle?",
        },
    ]
    corpus.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    assert door.build_index(corpus, tmp_path / "index") > 0
    out = door.surface(
        "then where is the circle?",
        index_dir=tmp_path / "index",
        kept_out_path=tmp_path / "none.json",
    )
    first_line = next(line for line in out.splitlines() if "first:" in line)
    assert len(first_line) < door.PASSAGE_CHARS * 3
