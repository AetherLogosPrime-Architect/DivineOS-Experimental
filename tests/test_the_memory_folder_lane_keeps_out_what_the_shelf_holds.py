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
