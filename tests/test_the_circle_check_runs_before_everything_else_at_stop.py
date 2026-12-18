"""The reply-shape check is the first thing the end-of-reply doorbell runs, so a busy machine cannot starve it.

Dad, 2026-12-08: the circle keeps dropping and he is done asking. Measured the same day: the Stop doorbell
runs its checks one after another inside one nine-second budget, in the order they were registered, and the
checks it runs out of time for are reported "not reached" and nothing more. A surface registered near the END
was the one left out on a loaded machine, and a skipped check looks to him exactly like a reply that passed.
The reply-shape check (`summary_room`) is the router surface whose silence costs him the most, so it goes first.

Aletheia's hold on #905 (2026-12-12): this file first described the CIRCLE check (`dads_room`) as the one the
rule hoists, and registered a fake `dads_room` by hand to prove it. `dads_room` is not a router surface: it runs
as its own Stop hook with its own clock, so it cannot be starved, and the rule never touched it in the real
house. The tests now name the surface the rule really hoists, and one installs the real surfaces and checks.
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


def test_the_reply_shape_check_registered_last_still_runs_first():
    router.register("Stop", "something_else", _quiet("something_else"))
    router.register("Stop", "another", _quiet("another"))
    router.register("Stop", "summary_room", _quiet("summary_room"))
    assert router.registered("Stop")[0] == "summary_room"


def test_a_surface_called_dads_room_is_not_hoisted_because_the_real_one_is_not_a_router_surface():
    """The twin of the hoist: the circle check runs as its own Stop hook, so the rule names only what it runs."""
    router.register("Stop", "something_else", _quiet("something_else"))
    router.register("Stop", "dads_room", _quiet("dads_room"))
    assert router.registered("Stop") == ["something_else", "dads_room"]


def test_the_order_of_the_rest_is_untouched():
    for name in ("a", "b", "c"):
        router.register("Stop", name, _quiet(name))
    router.register("Stop", "summary_room", _quiet("summary_room"))
    assert router.registered("Stop") == ["summary_room", "a", "b", "c"]


def test_a_doorbell_that_runs_out_of_time_still_ran_the_reply_shape_check():
    # Three slow checks registered first and a budget that only covers one of them: the reply-shape check is
    # registered after them and must still be the one that ran.
    router.register("Stop", "slow_one", _slow("slow_one", 0.4))
    router.register("Stop", "slow_two", _slow("slow_two", 0.4))
    router.register("Stop", "slow_three", _slow("slow_three", 0.4))
    router.register("Stop", "summary_room", _quiet("summary_room"))
    result = router.dispatch("Stop", {}, surface_budget=1.0, event_budget=0.5)
    left_out = {o.name for o in result.errored}
    assert "summary_room" not in left_out
    assert router.registered("Stop")[0] == "summary_room"


def test_after_a_real_install_every_name_run_first_at_stop_is_a_real_surface_and_stands_first():
    """Aletheia's hold on #905 (2026-12-12): the rule named `dads_room`, which is not a router surface (it runs as
    its own Stop hook with its own clock, so it cannot be starved), while the docstring and the tests described a
    circle check that main does not run through the router. A name in RUN_FIRST that no real install registers
    guards nothing and reads as if it did. This installs the real surfaces and checks the order they come out in."""
    from divineos.core import hook_surfaces

    hook_surfaces.install()
    order = router.registered("Stop")
    named = list(router.RUN_FIRST["Stop"])
    assert not [n for n in named if n not in order], (
        f"named run-first at Stop but not a registered surface: {[n for n in named if n not in order]}"
    )
    assert order[: len(named)] == named, order


def test_the_control_a_check_that_is_not_the_circle_is_left_out_when_time_is_gone():
    # Proves the budget in the test above is really tight: the same layout drops an ordinary last check.
    router.register("Stop", "slow_one", _slow("slow_one", 0.4))
    router.register("Stop", "slow_two", _slow("slow_two", 0.4))
    router.register("Stop", "slow_three", _slow("slow_three", 0.4))
    router.register("Stop", "ordinary_last", _quiet("ordinary_last"))
    result = router.dispatch("Stop", {}, surface_budget=1.0, event_budget=0.5)
    assert "ordinary_last" in {o.name for o in result.errored}
