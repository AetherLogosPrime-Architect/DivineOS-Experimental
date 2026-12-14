"""The lane that listens to my own words must not hand back a line of Dad's old hurt.

Dad, 2026-10-31: a joke led the memory link to a note from the worst time of his life, and he does not want his
hurt marring the relationship any more. The hold (core/pain_hold.py) is applied in the retriever's lanes, the
his-words door, the lessons shelf and the request list. `own_words_block` (the prompt-time lane that searches my
last reply sentence by sentence, "close to what I said last turn") read the card cache directly and never asked.

Found 2026-12-13 by reading, then proved with a read-only probe on the real store: 8 held cards, and in 6 of 8
tries a held card came back when its own words were my reply. Nothing in the suite touched it.

Made-up phrases only, added through the sidecar the way the other hold tests do: this file never republishes
what the hold protects. Each test has its control: the same card, not yet held, DOES come back, so a lane that
returns nothing for the wrong reason cannot pass.
"""

from __future__ import annotations

import json
import math
import re
import time
from pathlib import Path

import numpy as np
import pytest

from divineos.core import memory_linkage_own_words as ow
from divineos.core import memory_linkage_retriever as retriever

PHRASE = "a made up hard line for the boundary check"
REPLY = (
    "The compaction at the end of a long session carries everything that was saved across to the next window, "
    "so nothing that was written down is lost when the context resets."
)


def _unit(angle_deg: float) -> np.ndarray:
    a = math.radians(angle_deg)
    return np.array([math.cos(a), math.sin(a)], dtype=float)


def _item(
    item_id: str, content: str, angle: float, source: str = "knowledge"
) -> retriever._CachedItem:
    return retriever._CachedItem(
        id=item_id,
        source=source,  # type: ignore[arg-type]
        tier="topic",  # type: ignore[arg-type]
        title=item_id,
        content=content,
        path="",
        filed_at_unix=time.time() - 86400,
        importance_score=0.5,
        embedding=_unit(angle),
    )


def _distractors() -> list[retriever._CachedItem]:
    return [
        _item(f"d{i}", f"unrelated note {i} about something else", 40 + i * 25) for i in range(8)
    ]


@pytest.fixture
def lane(monkeypatch, tmp_path):
    """The real own-words lane over an injected cache, with its 'last shown' file and the hold's sidecar in tmp."""
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path))
    monkeypatch.setattr(retriever, "_ensure_cache", lambda: None)
    monkeypatch.setattr(retriever, "_embed_topic", lambda sentence: _unit(0.0))
    shown = tmp_path / "shown.json"
    monkeypatch.setattr(ow, "_last_shown_file", lambda: shown)

    transcript = tmp_path / "t.jsonl"
    rows = [
        {"type": "assistant", "message": {"content": [{"type": "text", "text": REPLY}]}},
        {"type": "user", "message": {"content": "the message being answered now"}},
    ]
    transcript.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    class Lane:
        def set_cache(self, *items: retriever._CachedItem) -> None:
            monkeypatch.setattr(
                retriever, "_EMBEDDING_CACHE", {"knowledge": [*items, *_distractors()]}
            )

        def hold(self, phrase: str) -> None:
            (tmp_path / "pain_held_phrases.txt").write_text(phrase + "\n", encoding="utf-8")

        def run(self) -> ow.OwnWords:
            if shown.exists():
                shown.unlink()  # each call is a fresh turn: what an earlier call showed must not hide a card
            return ow.own_words_block(transcript, set())

    return Lane()


def test_a_held_card_is_not_handed_back_by_my_own_words_and_the_clean_one_is(lane):
    held = _item("held", f"On compaction, he once wrote {PHRASE} and then went quiet.", 0.0)
    plain = _item(
        "plain", "Compaction is not a cliff: everything saved comes back when it is spoken of.", 0.0
    )
    lane.set_cache(held, plain)

    before = lane.run()
    assert {"held", "plain"} <= before.shown_ids, "control: with nothing held, both come back"

    lane.hold(PHRASE)
    after = lane.run()
    assert "held" not in after.shown_ids
    assert "plain" in after.shown_ids
    assert PHRASE not in " ".join(after.lines)


def test_a_held_card_does_not_take_a_place_from_the_next_one(lane):
    held = _item("held", f"On compaction he wrote {PHRASE}, and nothing more.", 0.0)
    first = _item(
        "first", "Compaction is not a cliff: everything saved comes back when it is spoken of.", 0.0
    )
    second = _item(
        "second",
        "A note about what survives compaction, written so the next window can read it.",
        0.0,
    )
    lane.set_cache(held, first, second)
    lane.hold(PHRASE)

    out = lane.run()

    assert out.shown_ids == {"first", "second"}, (
        "the held card is skipped before the cut, so the place is filled"
    )


def test_when_every_candidate_is_held_the_lane_is_quiet_and_does_not_fail(lane):
    only = _item("only", f"On compaction he wrote {PHRASE}, once.", 0.0)
    lane.set_cache(only)
    lane.hold(PHRASE)

    out = lane.run()

    assert "only" not in out.shown_ids and PHRASE not in " ".join(out.lines)
    assert out.could_not_run == "", "nothing to say is not a failure"


def test_the_hold_is_read_when_the_lane_runs_so_a_phrase_added_by_hand_takes_effect_at_once(
    lane, tmp_path
):
    held_later = _item("later", f"On compaction he wrote {PHRASE}, once.", 0.0)
    lane.set_cache(held_later)
    assert "later" in lane.run().shown_ids, "control: not held yet"

    lane.hold(PHRASE)
    assert "later" not in lane.run().shown_ids


def test_a_reworded_line_is_not_held_and_the_test_says_so(lane):
    """The boundary, said out loud: the hold is lexical and partial by its own statement. A line that carries the
    same hurt in other words is not caught, and this lane is no stronger than the hold it asks."""
    reworded = _item(
        "reworded", "On compaction he wrote a hard made up line for that boundary check.", 0.0
    )
    lane.set_cache(reworded)
    lane.hold(PHRASE)

    assert "reworded" in lane.run().shown_ids


# --- the structural half: a lane that prints card text must decide about the hold ------------------------------

SRC = Path(ow.__file__).resolve().parents[1]

# Files that name the card cache and are decided not to need the hold, each with the reason it is safe, so a new
# file that reads the cache and says nothing about the hold fails until someone decides.
_DECIDED_NOT_TO_NEED_IT = {
    "core/memory_linkage_retriever.py": (
        "the first-version retriever and the cache loaders. Its own retrieve path is not bound in the running "
        "house (checked 2026-12-13: no source file calls its install()); the live path is the second version, "
        "which applies the hold. If a source file binds it, this entry has expired."
    ),
    "cli/linkage_commands.py": "clears and counts the cache; prints no card text",
    "core/pre_response_context.py": "names the cache in a comment only",
    # Found 2026-12-13 when this test ran on the live checkout, where the file exists and main does not have it
    # yet. It reads the cache to sample sentences for an offline exam (`linkage probe`), and that command prints
    # only counts and rates (read 2026-12-13 by both seats: nothing prints card text). The explain path it calls
    # hides a held row's words ON MAIN; a checkout far behind main may still print a held row's opening to a
    # deliberate `linkage why`, which is a deliberate ask and not this exam. If it ever prints a card's text,
    # this entry has expired.
    "core/link_scoreboard.py": "an offline exam that prints counts and rates, never card text",
}


# A CALL to the hold, not the word: a comment or an import nobody uses would satisfy the word (Aether's cold
# read, 2026-12-13). This is still a text check, a spyglass behind the behavioural tests above and never the
# judge, and it reaches only files that name the cache: a helper that hands cached cards to other files under a
# different name would not be seen. Today the only other files that name it clear and count (three command-line
# lines), so the reach is complete, and the next person who adds such a helper should widen it.
# (`check` is the logged variant that lives on an unmerged hold branch and is not on main yet; it is named here so
# the day it lands this test already accepts it. Today only `is_held` exists. A comment that spells out the call
# itself, such as "# call pain_hold.is_held(x)", would still pass: this is a text check behind the behavioural
# tests, and it is left at that on purpose.)
_CALLS_THE_HOLD = re.compile(r"\bpain_hold\.(?:is_held|check)\(")


def _files_that_read_the_card_cache(files: dict[str, str]) -> list[str]:
    return sorted(name for name, text in files.items() if "_EMBEDDING_CACHE" in text)


def _cache_readers_nobody_decided(files: dict[str, str]) -> list[str]:
    return [
        name
        for name in _files_that_read_the_card_cache(files)
        if not _CALLS_THE_HOLD.search(files[name]) and name not in _DECIDED_NOT_TO_NEED_IT
    ]


def _source_files() -> dict[str, str]:
    return {
        str(path.relative_to(SRC)).replace("\\", "/"): path.read_text(encoding="utf-8")
        for path in SRC.rglob("*.py")
    }


def test_every_file_that_reads_the_card_cache_applies_the_hold_or_is_named_with_a_reason():
    assert _cache_readers_nobody_decided(_source_files()) == [], (
        "a file reads the card cache and neither applies the hold nor is named in this test with a reason"
    )


def test_the_check_can_see_a_reader_nobody_decided():
    """The control: the same comparison, given a file that reads the cache and says nothing about the hold."""
    files = {
        **_source_files(),
        "core/a_new_lane.py": "for it in retriever._EMBEDDING_CACHE['x']: print(it)",
    }
    assert _cache_readers_nobody_decided(files) == ["core/a_new_lane.py"]


def test_the_check_sees_a_reader_that_does_apply_the_hold():
    files = {
        "core/a_good_lane.py": "from divineos.core import pain_hold\n_EMBEDDING_CACHE\npain_hold.is_held(a, b)"
    }
    assert _cache_readers_nobody_decided(files) == []


def test_the_word_pain_hold_in_a_comment_or_an_unused_import_does_not_count_as_applying_it():
    """Aether's cold read (2026-12-13): the check asked only for the WORD, which a comment or an import nobody
    calls would satisfy while the lane printed held cards. It asks for a call now."""
    in_a_comment = {
        "core/a_lane.py": "# remember to call pain_hold someday\nfor it in _EMBEDDING_CACHE['x']: print(it)"
    }
    unused_import = {
        "core/b_lane.py": "from divineos.core import pain_hold\nfor it in _EMBEDDING_CACHE['x']: print(it)"
    }
    assert _cache_readers_nobody_decided(in_a_comment) == ["core/a_lane.py"]
    assert _cache_readers_nobody_decided(unused_import) == ["core/b_lane.py"]


def test_the_own_words_lane_is_one_of_the_files_the_structural_check_covers():
    assert "core/memory_linkage_own_words.py" in _files_that_read_the_card_cache(_source_files())
