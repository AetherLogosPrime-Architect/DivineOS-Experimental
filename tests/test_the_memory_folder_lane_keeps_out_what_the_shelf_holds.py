"""The memory-folder lane hands the hurt hold a source it already covers (#869, after #875).

My notes quote him, so the lane that makes every note reachable must not become a second door around the
hold that keeps his hurt words out of the turn. The lane does not hold anything itself: its items carry the
source tag "wall", and the hold covers sources by that tag (#875 adds "wall" to the held sources). Two facts
are pinned, so the lane and the hold cannot drift apart without a test saying so:

1. every item the lane builds carries the source "wall";
2. once the hold exists on the tree, "wall" is one of the sources it covers. Until #875 lands the hold does
   not exist and this check is skipped, never passed: the merge order (#875, then #889, then this) is what
   makes the second fact checkable at all.
"""

from __future__ import annotations

import importlib.util

import pytest

from divineos.core import memory_linkage_retriever as retriever


def test_every_note_the_lane_builds_carries_the_wall_source(tmp_path, monkeypatch) -> None:
    folder = tmp_path / "memory"
    folder.mkdir()
    (folder / "MEMORY.md").write_text("an index, never an item", encoding="utf-8")
    (folder / "a-note.md").write_text(
        "---\nname: a-note\ndescription: a note about bread\n---\n\nthe bread rose well\n",
        encoding="utf-8",
    )
    (folder / "another-note.md").write_text(
        "---\nname: another-note\ndescription: a note about tea\n---\n\nthe tea was strong\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(retriever, "_memory_files_dir", lambda: folder)
    monkeypatch.setattr(retriever, "_embed_text_impl", lambda text: [1.0, 0.0])

    items = retriever._load_memory_files()

    assert {item.id for item in items} == {"memory-a-note", "memory-another-note"}
    assert {item.source for item in items} == {"wall"}


@pytest.mark.skipif(
    importlib.util.find_spec("divineos.core.pain_hold") is None,
    reason="the hurt hold (#875) is not on this tree yet; the merge order is #875, #889, then #869",
)
def test_the_hurt_hold_covers_the_wall_source_the_lane_uses() -> None:
    from divineos.core import pain_hold

    assert "wall" in pain_hold.HELD_SOURCES


def _real_notes_through_the_real_retrieve(tmp_path, monkeypatch, notes: dict[str, str]):
    """Real files, the real loader, the real retrieve loop; only the embedder and the turn's topic are fixed
    (every note and the turn point the same way, so similarity is the same for all and cannot be what drops one)."""
    import numpy as np

    from divineos.core import memory_linkage_retriever_v2 as v2

    folder = tmp_path / "memory"
    folder.mkdir()
    for name, body in notes.items():
        (folder / f"{name}.md").write_text(
            f"---\nname: {name}\ndescription: a note called {name}\n---\n\n{body}\n",
            encoding="utf-8",
        )
    seen: list[str] = []
    monkeypatch.setattr(retriever, "_memory_files_dir", lambda: folder)

    def embed(text):
        seen.append(text)
        return np.array([1.0, 0.0])

    monkeypatch.setattr(retriever, "_embed_text_impl", embed)
    items = retriever._load_memory_files()
    v2._reset_v2_state_for_tests()
    v2._inject_test_cache({"wall": items})
    monkeypatch.setattr(v2, "_embed_topic", lambda _topic: np.array([1.0, 0.0]))
    try:
        payloads = v2.retrieve_v2("a turn about bread and tea")
    finally:
        v2._reset_v2_state_for_tests()
    return payloads, items, seen


def test_a_note_holding_a_held_phrase_is_loaded_but_never_handed_back_by_the_real_retrieve(
    tmp_path, monkeypatch
) -> None:
    """Aether's read of #869, question 1: the lane's items carry the wall source and the hold covers it, but
    nothing showed ONE real note holding a held phrase going through the real retrieve and being dropped. The
    control is the clean notes beside it: they arrive, so the held one is out because it is held and not because
    nothing came back at all."""
    # Three clean notes and one held: the wall lane returns about five, so the held note must not be dropped
    # by the cap instead of by the hold (a first draft with six clean notes passed with the hold REMOVED).
    notes = {f"clean-{n}": f"a plain note number {n} about bread" for n in range(3)}
    notes["holds-his-words"] = (
        "he wrote that this which always fails and I kept the line in my note"
    )
    payloads, items, _ = _real_notes_through_the_real_retrieve(tmp_path, monkeypatch, notes)

    assert any(i.id == "memory-holds-his-words" for i in items)  # the note IS in the cache
    arrived = {p.id for p in payloads}
    assert any("clean-" in a for a in arrived), arrived  # the control: clean notes do arrive
    assert "memory-holds-his-words" not in arrived, arrived


def test_a_held_phrase_far_down_a_long_note_still_holds_it_though_only_the_opening_is_embedded(
    tmp_path, monkeypatch
) -> None:
    """Aether's question 2: only the first _NOTE_EMBED_CHARS of a note are embedded, said out loud as a constant,
    and the item keeps the WHOLE note so the hold still reads a phrase that sits past the cut."""
    long_body = (
        "an ordinary line about bread. " * 400
    ) + " and then which always fails sits far below"
    notes = {f"clean-{n}": f"a plain note number {n} about bread" for n in range(3)}
    notes["long-one"] = long_body
    payloads, items, seen = _real_notes_through_the_real_retrieve(tmp_path, monkeypatch, notes)

    assert retriever._NOTE_EMBED_CHARS == 2000
    assert (
        max(len(s) for s in seen) <= retriever._NOTE_EMBED_CHARS
    )  # the embedder never saw more than the cap
    long_item = next(i for i in items if i.id == "memory-long-one")
    assert "which always fails" in long_item.content  # the item kept the whole note
    arrived = {p.id for p in payloads}
    assert any("clean-" in a for a in arrived), arrived  # the control: clean notes do arrive
    assert "memory-long-one" not in arrived, arrived  # and the hold dropped the long one
