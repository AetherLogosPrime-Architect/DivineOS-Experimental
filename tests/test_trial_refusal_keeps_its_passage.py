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
    return get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=100)[-1]["payload"]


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


def test_a_draft_with_no_trial_in_days_writes_no_event(tmp_path):
    before = len(get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=100))
    hs.trial_in_days_surface(_write(_draft(tmp_path), "Success: at most 1 repeat in 30 uses."))
    assert len(get_events(event_type="TRIAL_IN_DAYS_REFUSED", limit=100)) == before
