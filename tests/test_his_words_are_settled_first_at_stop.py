"""The front door's settle runs behind the Stop router, and runs before anything else there.

The Stop doorbell has one time budget for all its surfaces. Settling is a side effect on
his record, so it must be the first thing run: whatever is first has happened even if the
harness cuts the doorbell later.
"""

from divineos.core import hook_router, hook_surfaces


def _surface(name):
    return lambda payload: None


def test_a_run_first_name_goes_ahead_of_what_was_registered_earlier():
    hook_router.clear("Stop")
    hook_router.register("Stop", "earlier", _surface("earlier"))
    hook_router.register("Stop", "front_door_settle", _surface("front_door_settle"))
    hook_router.register("Stop", "later", _surface("later"))
    assert hook_router.registered("Stop") == ["front_door_settle", "earlier", "later"]
    hook_router.clear("Stop")


def test_the_real_install_puts_settle_first_at_stop():
    hook_router.clear()
    hook_surfaces.install()
    assert hook_router.registered("Stop")[0] == "front_door_settle"


def test_every_run_first_name_is_really_registered():
    hook_router.clear()
    hook_surfaces.install()
    for event, names in hook_router.RUN_FIRST.items():
        for name in names:
            assert name in hook_router.registered(event), (event, name)


def test_the_surface_settles_the_transcript_it_is_handed(monkeypatch):
    from divineos.core import front_door

    seen = []
    monkeypatch.setattr(front_door, "settle", lambda path, seat: seen.append((path, seat)) or {})
    outcome = hook_surfaces.front_door_settle_surface({"transcript_path": "t.jsonl"})
    assert [path for path, _ in seen] == ["t.jsonl"]
    assert not outcome.refused


def test_no_transcript_is_said_and_not_counted_as_settled():
    outcome = hook_surfaces.front_door_settle_surface({})
    assert outcome.state == "could-not-run"
    assert not outcome.refused


def test_a_record_that_could_not_be_read_is_not_counted_as_settled(monkeypatch):
    from divineos.core import front_door

    monkeypatch.setattr(front_door, "settle", lambda path, seat: None)
    outcome = hook_surfaces.front_door_settle_surface({"transcript_path": "t.jsonl"})
    assert outcome.state == "could-not-run"
