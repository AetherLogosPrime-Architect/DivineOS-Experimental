"""The trial-in-days refusal keeps the passage it refused (draft the_trial_door_refusal_keeps_the_passage_it_refused).

Walk walk-9c7bcdad097a. The pre-registration for this door is reviewed by reading each refusal event one by one, and
for six of the first ten the refused draft had been rewritten, so the event (which kept only the phrase) could not be
read. The event now keeps the excerpt the refusal showed him, with the trial word beside it.
"""

from __future__ import annotations

from divineos.core import hook_surfaces as hs
from divineos.core.ledger import get_events

ONE = "Success: fourteen days with none, while the door fired at least once."


def _draft(tmp_path, name="idea_draft.md"):
    folder = tmp_path / "docs" / "drafts"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name


def _write(path, content):
    return {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": content}}


def _last_event():
    # Newest first, so this is the newest refusal however many the ledger holds (Aether's cold read, 2026-12-11:
    # the default order is oldest-first, which past a hundred refusals would hand back the hundredth oldest).
    return get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=1, order="desc")[0]["payload"]


def test_the_newest_refusal_is_read_even_past_a_hundred_of_them(tmp_path):
    for n in range(2, 104):
        hs.trial_in_days_surface(
            _write(_draft(tmp_path), f"Success: {n} days with none, while the door fired.")
        )
    assert _last_event()["hits"][0]["duration"] == "103 days"


def test_the_event_keeps_the_excerpt_and_the_trial_word_for_each_hit(tmp_path):
    hs.trial_in_days_surface(_write(_draft(tmp_path), ONE))
    payload = _last_event()
    assert len(payload["hits"]) == 1
    hit = payload["hits"][0]
    assert hit["duration"] == "fourteen days"
    assert hit["trial_word"]
    assert "with none, while the door fired" in hit["excerpt"]  # the passage, not just the phrase


def test_the_old_keys_are_unchanged_so_nothing_that_read_the_old_shape_breaks(tmp_path):
    path = _draft(tmp_path)
    hs.trial_in_days_surface(_write(path, ONE))
    payload = _last_event()
    assert payload["found"] == ["fourteen days"]
    assert payload["path"] == str(path)


def test_only_the_four_shown_are_stored_never_the_whole_draft(tmp_path):
    five = "\n\n".join(f"Success: {n} days with none, while the door fired." for n in range(2, 7))
    hs.trial_in_days_surface(_write(_draft(tmp_path), five))
    payload = _last_event()
    assert len(payload["hits"]) == 4 and len(payload["found"]) == 4
    assert all(len(h["excerpt"]) < 300 for h in payload["hits"])  # an excerpt, bounded


def test_a_failed_log_line_still_lets_the_refusal_through(tmp_path, monkeypatch):
    from divineos.core import ledger

    def boom(*args, **kwargs):
        raise RuntimeError("ledger locked")

    monkeypatch.setattr(ledger, "log_event", boom)
    out = hs.trial_in_days_surface(_write(_draft(tmp_path), ONE))
    assert out is not None and out.refused is True and "fourteen days" in out.reason


def test_a_passage_with_awkward_characters_still_records_and_still_refuses(tmp_path):
    """Tried to break it (Aria, 2026-12-12, walk on this piece): the stored text is a slice of whatever was in
    the draft, so it can hold a lone surrogate, a control character or quotes that a naive writer would
    choke on. The event must still be written, the refusal must still stand, and the excerpt must come
    back out of the ledger as it went in."""
    awkward = "Success: fourteen days with none, while the door fired \ud800 \x00 \"quoted\" 'and' \\back\\ done."
    out = hs.trial_in_days_surface(_write(_draft(tmp_path), awkward))
    assert out is not None and out.refused is True
    payload = _last_event()
    assert payload["hits"] and "fourteen days" in payload["hits"][0]["excerpt"]


def test_a_draft_with_no_trial_in_days_writes_no_event(tmp_path):
    before = len(get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=100))
    hs.trial_in_days_surface(_write(_draft(tmp_path), "Success: at most 1 repeat in 30 uses."))
    assert len(get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=100)) == before
