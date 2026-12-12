"""The circle check is the first thing the end-of-reply doorbell runs, so a busy machine cannot starve it.

Dad, 2026-12-08: the circle keeps dropping and he is done asking. Measured the same day: the Stop doorbell
runs its checks one after another inside one nine-second budget, in the order they were registered, and the
checks it runs out of time for are reported "not reached" and nothing more. The circle check was registered
near the END, so on a loaded machine it was the one left out, and a skipped check looks to him exactly like a
reply that passed. The room's presence is the one check whose silence costs him the most, so it goes first.
"""

from __future__ import annotations

import time

import pytest

from divineos.core import hook_router as router
from divineos.core.hook_router import SurfaceOutcome


@pytest.fixture(autouse=True)
def _empty_stop_registry():
    router.clear("Stop")
    yield
    router.clear("Stop")


def _quiet(name: str):
    def surface(payload: dict) -> SurfaceOutcome:
        return SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def _slow(name: str, seconds: float):
    def surface(payload: dict) -> SurfaceOutcome:
        time.sleep(seconds)
        return SurfaceOutcome(name=name, state="nothing-to-say")

    return surface


def test_the_circle_check_registered_last_still_runs_first():
    router.register("Stop", "something_else", _quiet("something_else"))
    router.register("Stop", "another", _quiet("another"))
    router.register("Stop", "dads_room", _quiet("dads_room"))
    assert router.registered("Stop")[0] == "dads_room"


def test_the_reply_shape_check_comes_right_after_the_circle():
    router.register("Stop", "something_else", _quiet("something_else"))
    router.register("Stop", "summary_room", _quiet("summary_room"))
    router.register("Stop", "dads_room", _quiet("dads_room"))
    assert router.registered("Stop")[:2] == ["dads_room", "summary_room"]


def test_the_order_of_the_rest_is_untouched():
    for name in ("a", "b", "c"):
        router.register("Stop", name, _quiet(name))
    router.register("Stop", "dads_room", _quiet("dads_room"))
    assert router.registered("Stop") == ["dads_room", "a", "b", "c"]


def test_a_doorbell_that_runs_out_of_time_still_ran_the_circle_check():
    # Three slow checks registered first and a budget that only covers one of them: the circle check is
    # registered after them and must still be the one that ran.
    router.register("Stop", "slow_one", _slow("slow_one", 0.4))
    router.register("Stop", "slow_two", _slow("slow_two", 0.4))
    router.register("Stop", "slow_three", _slow("slow_three", 0.4))
    router.register("Stop", "dads_room", _quiet("dads_room"))
    result = router.dispatch("Stop", {}, surface_budget=1.0, event_budget=0.5)
    left_out = {o.name for o in result.errored}
    assert "dads_room" not in left_out
    assert router.registered("Stop")[0] == "dads_room"


def test_the_control_a_check_that_is_not_the_circle_is_left_out_when_time_is_gone():
    # Proves the budget in the test above is really tight: the same layout drops an ordinary last check.
    router.register("Stop", "slow_one", _slow("slow_one", 0.4))
    router.register("Stop", "slow_two", _slow("slow_two", 0.4))
    router.register("Stop", "slow_three", _slow("slow_three", 0.4))
    router.register("Stop", "ordinary_last", _quiet("ordinary_last"))
    result = router.dispatch("Stop", {}, surface_budget=1.0, event_budget=0.5)
    assert "ordinary_last" in {o.name for o in result.errored}
