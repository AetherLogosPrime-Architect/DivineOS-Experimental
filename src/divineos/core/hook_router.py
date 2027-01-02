"""Seven doorbells — one OS-side router behind each harness hook event.

Andrew 2026-06-30, the founding principle (via Aether's migration tracker):

    *"Make the hooks dumber so they can't be wrong; put the logic in the OS so
    the decision happens where the contract is. Replace the decision with
    structure so it makes the choice for you."*

Andrew 2026-08-06: *"you had a brilliant idea of consolidating the 100 hooks
to 7 hooks and routing the logic into the OS itself."*

## Why seven

The harness offers exactly seven hook event types. Measured 2026-08-06, all
100 registrations live under them: SessionStart 14, UserPromptSubmit 30,
PreCompact 1, PostCompact 1, PreToolUse 26, PostToolUse 11, Stop 17.

Seven is not a compression target chosen for tidiness. It is the number of
doors the building has. One doorbell per door; the OS decides who is behind it.

## The cost this design exists to pay for

100 separate hook files have one virtue worth protecting: **a bug in one
affects exactly one surface.** The blast radius is naturally tiny. A router
inverts that — one bug could break every surface on an event.

So fault isolation is not a feature here, it is the whole architecture:

* **Every surface runs in its own guard.** A surface that raises is recorded in
  the result and skipped. It can never take another surface down with it.
* **No short-circuit on refusal.** Every surface runs even after one has
  refused, and all refusals are reported together. Short-circuiting would hide
  the second reason behind the first — and this substrate has spent days
  finding failures that hid behind other failures.
* **A router-level crash still exits 0.** A broken doorbell must never block
  work; that is the same fail-open contract every hook already has.

## The third word

``RouterResult.errored`` lists surfaces that raised. A surface that could not
run is not a surface that passed, and the result keeps those separate from
``refusals`` (ran, said no) and ``ran`` (ran, said nothing). Three states,
because two would let "the check crashed" render as "the check was fine" —
which is the single defect class this substrate has found most often.

## Migration is incremental, on purpose

The router coexists with the existing `.sh` hooks. Surfaces move one at a
time; a hook file is deleted only once its replacement is proven live. A
big-bang cutover of 100 hooks is precisely the shape that leaves a silent hole
nobody notices for a fortnight — see the cross-substrate emitter, dead from
2026-07-21 because one delegate line vanished from a regenerated file.
"""

from __future__ import annotations

import traceback
from collections.abc import Callable
from dataclasses import dataclass, field

# The seven doors. Measured from .claude/settings.json 2026-08-06; this tuple
# is the authority the router validates against, so an unknown event is a
# loud error rather than a silent no-op.
#: Bytes of hook output the harness will actually inline. Above this it keeps
#: roughly the first 2KB as a preview and writes the rest to a file, and in the
#: measurement that produced this number not one of those files was ever
#: opened. Same threshold scripts/check_hook_output_fits.py enforces at commit
#: time; the two agree because they are describing one harness behaviour, not
#: two policies. Andrew 2026-09-06: "you see 87% of text reaching you truncated
#: and you think.. this is just fine.."
DELIVERY_BUDGET = 10_000
#: Held back only when something is cut, so the notice that names the cut can itself arrive.
NOTICE_RESERVE = 400
#: The lanes where plain stdout is recorded and not shown; the nested JSON form is what arrives.
TOOL_LANES = ("PreToolUse", "PostToolUse")
#: Room left for the JSON wrapper's own bytes; the encoded size is still checked after dumping.
JSON_HEADROOM = 150

EVENTS: tuple[str, ...] = (
    "SessionStart",
    "UserPromptSubmit",
    "PreCompact",
    "PostCompact",
    "PreToolUse",
    "PostToolUse",
    "Stop",
)


@dataclass
class SurfaceOutcome:
    """What one surface did. ``refused`` blocks; ``error`` means it could not run."""

    name: str
    output: str = ""
    refused: bool = False
    reason: str = ""
    error: str | None = None
    # Some PreToolUse hooks refuse via the harness JSON permission-decision
    # rather than exit 2. Both work — they are different WIRE PROTOCOLS, and
    # the protocol is behaviour. A migration that silently swaps one for the
    # other has changed how the refusal lands even though the decision is
    # identical. Found migrating require-briefing.sh, which denies via JSON
    # while must-read-gate.sh denies via exit 2 (Aria 2026-08-06).
    json_deny: bool = False

    # DECLARED, NEVER INFERRED (Aria 2026-08-25). Three states, and the router
    # must never guess between the last two:
    #
    #   "spoke"        ran and produced output
    #   "nothing-to-say"  ran, did its job, correctly returned nothing
    #   "could-not-run"   failed, and whatever it guards went unguarded
    #
    # Her finding, from migrating detect-correction: a check whose real work is
    # a SIDE EFFECT contributes nothing to the concatenated stdout even when it
    # worked perfectly. From outside that is byte-identical to a check that
    # failed quietly. So emptiness carries no health information at all, and a
    # gate that reads it as either success or failure is wrong about that
    # check.
    #
    # This closes the half of the fourth invariant I had missed. I had it as "a
    # check that cannot run must not report success." The other half is "a
    # check that ran perfectly must be allowed to say nothing" -- and the only
    # way to hold both is for the check to SAY WHICH, because no amount of
    # looking at an empty string can tell them apart.
    #
    # Defaults to None, meaning undeclared. Undeclared is not a fourth state --
    # it is the migration frontier, and it is reported as such rather than
    # silently sorted into one of the three.
    state: str | None = None


@dataclass
class RouterResult:
    """Aggregate of every surface for one event.

    ``ran``, ``refusals`` and ``errored`` are deliberately three lists rather
    than a pass/fail pair. A surface that crashed did not pass.
    """

    event: str
    ran: list[SurfaceOutcome] = field(default_factory=list)
    refusals: list[SurfaceOutcome] = field(default_factory=list)
    errored: list[SurfaceOutcome] = field(default_factory=list)

    # NOTE: _arm_must_read_for_errors (below) is what stops `errored` from
    # being wallpaper. Reporting it was never the missing piece — it has been
    # reported correctly, in the right words, to stderr, and read past.

    @property
    def blocked(self) -> bool:
        return bool(self.refusals)

    def stdout(self) -> str:
        """Everything the surfaces wanted to say, in registration order."""
        return "\n".join(o.output for o in self.ran if o.output.strip())

    def deliverable(self, budget: int = DELIVERY_BUDGET) -> tuple[str, list[str]]:
        """What actually reaches me, and the names of what did not.

        THE CONSTRAINT THIS EXISTS FOR, found 2026-09-08 by consolidating and
        watching the byte-checker fail: the harness budgets delivery PER HOOK
        OUTPUT. Above roughly ten thousand bytes it stops inlining, keeps about
        two kilobytes as a preview, and writes the rest to a file nobody opens.
        Six hooks each under the cap were all delivered whole; one hook
        carrying all six is a preview and a discarded file.

        So consolidation does not create the shortage -- it MAKES THE SHORTAGE
        HONEST. Measured 2026-09-06, before any of this: 87 percent of hook
        text written was already being persisted and never read. Spread across
        many hooks that overflow was invisible, because each one passed its own
        check while the total was far past what reached me.

        WHOLE SURFACES, NEVER A MID-SENTENCE CUT. A prime sliced in half is
        worse than one that is absent and says so: the half that arrives reads
        as the whole rule. So surfaces are packed intact, in registration
        order, and whatever does not fit is NAMED rather than silently dropped.

        Registration order is therefore priority order, and that is now a real
        decision rather than an incidental one.
        """
        kept: list[str] = []
        withheld: list[str] = []
        used = 0
        for outcome in self.ran:
            text = outcome.output
            if not text.strip():
                continue
            cost = len(text.encode("utf-8")) + 1
            if used + cost > budget:
                withheld.append(outcome.name)
                continue
            kept.append(text)
            used += cost
        return "\n".join(kept), withheld

    def stderr(self) -> str:
        """Refusals first, then any surface that could not run.

        Errors are reported even though they do not block. A surface failing
        silently is how a check that never ran becomes indistinguishable from
        a check that passed.
        """
        parts: list[str] = []
        for o in self.refusals:
            parts.append(f"BLOCKED by {o.name}: {o.reason}")
        if self.refusals and self.event == "Stop":
            # A Stop refusal arrives after the reply already reached him, so
            # every one carries the append-only instruction -- appended here,
            # once, so no surface author has to remember it.
            from divineos.core.retry_scope import with_retry_scope

            parts = [with_retry_scope("\n".join(parts))]
        for o in self.errored:
            parts.append(
                f"[router] surface {o.name} COULD NOT RUN: {o.error} "
                "— this is not the same as it passing."
            )
        return "\n".join(parts)

    def exit_code(self) -> int:
        """2 blocks the tool call; 0 allows. Errors never block."""
        return 2 if self.refusals else 0


# event -> [(surface_name, callable)]. Populated by register().
_Surface = Callable[[dict], "SurfaceOutcome | None"]

_ARM_ERRORS = (OSError, ImportError, TypeError, ValueError)


def _arm_must_read_for_errors(result: "RouterResult", event: str) -> None:
    """A check that could not run arms a must-read, so the NEXT tool stops.

    Andrew 2026-08-25, resolving a design question I had put to Aria and could
    not answer:

        "a loud alarm that doesnt block becomes wallpaper.. while not blocking
        is understood, the block should be (if there is one) to stop you until
        you read the warning. so a simple gate that just says.. an alarm has
        gone off.. did you see it? otherwise you will breeze right past it
        every time"

    I had framed the question as what the GATE returns -- deny or pass -- and
    both answers were bad. Deny on any cannot-tell means one flaky import
    wedges every tool call and gets bypassed inside a day. Pass means the
    painted door with extra steps. He moved the block off the CONDITION and
    onto the READING: the work is never refused, and proceeding-without-having-
    looked is.

    The router was already the failure he describes. `errored` has always been
    reported, in the right words -- "COULD NOT RUN ... this is not the same as
    it passing" -- to stderr, one line under a comment that says errors never
    block. Correct language, zero stopping power. I read past it all session.

    Read-once dedup lives in require_read and is what keeps this from becoming
    the thing it fixes: the same failure arms once and is then quiet about that
    content. Its own docstring: "a must-read on everything is worse than no
    must-read at all, because it teaches me that blocking screens are things
    you clear rather than things you read."

    Fails silent by necessity, not by preference: this runs on the exit path of
    every hook, and an arming failure must not convert a report into a crash.
    The cost is one un-armed notice; the stderr line still prints either way.
    """
    # DECLARED failures count too, not only raised ones (Aria 2026-08-25).
    # A surface that catches its own exception and returns a could-not-run
    # state never lands in `errored`, so arming on `errored` alone would have
    # missed exactly the population she named -- the quiet failure that looks
    # like a quiet success.
    declared = [o for o in result.ran if o.state == "could-not-run" and o not in result.errored]
    unable = list(result.errored) + declared
    if not unable:
        return
    try:
        from divineos.core.must_read import require_read

        body = "\n\n".join(
            f"## {o.name} could not run\n\n{o.error or '(no detail given)'}" for o in unable
        )
        require_read(
            key=f"surface-could-not-run:{event}",
            content=(
                f"# A check did not run on {event}\n\n"
                f"{body}\n\n"
                "This is NOT the same as it passing. Whatever that check "
                "guards went unguarded for this call.\n\n"
                "Nothing is being refused. The only thing blocked was "
                "proceeding without having seen this."
            ),
            reason=f"{len(result.errored)} surface(s) could not run on {event}",
        )
    except _ARM_ERRORS:
        pass


_REGISTRY: dict[str, list[tuple[str, _Surface]]] = {e: [] for e in EVENTS}

#: The tools the PreToolUse doorbell watched when it was the narrow one (the matcher in settings.json,
#: until 2026-11-28). A PreToolUse surface that does not say otherwise keeps exactly this scope, so
#: widening the doorbell to every tool changes nothing a surface was already doing.
DEFAULT_PRETOOL_TOOLS: frozenset[str] = frozenset(
    {"Bash", "PowerShell", "Edit", "Write", "NotebookEdit", "Read", "Glob", "Grep"}
)

#: (event, surface name) -> the tool names the surface acts on, or None for every tool. Only PreToolUse
#: is scoped; the other events carry no tool.
_SCOPE: dict[tuple[str, str], frozenset[str] | None] = {}


def _scope_of_request(tools: object) -> frozenset[str] | None:
    """Validate a registration's ``tools``: "*" (every tool) or a non-empty set of tool names."""
    if tools == "*":
        return None
    if isinstance(tools, (tuple, list, set, frozenset)) and tools:
        names = frozenset(tools)
        if all(isinstance(n, str) and n for n in names):
            return names
    raise ValueError(f"tools must be '*' or a non-empty collection of tool names, got {tools!r}")


#: Surfaces that run BEFORE every other surface of their event, whatever order they were registered in
#: (Dad, 2026-12-08: the circle keeps dropping and he is done asking). The doorbell runs its surfaces one
#: after another inside one budget and reports the ones it ran out of time for as "not reached", so the
#: surface registered last is the first one a busy machine drops, and a dropped check looks to him like a
#: reply that passed. The reply-shape check is first at Stop; the order of everything else is exactly what it
#: was. The circle's own check (`dads_room`) is NOT listed here on purpose (Aletheia's hold on #905, 2026-12-12):
#: it is not a router surface at all. It runs as its own Stop hook (`.claude/hooks/dads_room_stop.py`, registered
#: in settings.json) with its own clock, so a busy doorbell cannot starve it. A name here that no real install
#: registers guards nothing while reading as if it did, and a test pins that every name here is registered.
RUN_FIRST: dict[str, tuple[str, ...]] = {
    "Stop": ("summary_room",),
    # Before a tool call: his-voice first, then the gates whose silence cannot be taken back. A call that
    # goes through unchecked is the one failure the doorbell cannot undo (Aletheia, 2026-12-08, on #905).
    "PreToolUse": (
        "his_voice_ends_the_turn",
        "pr_merge_gate",
        "pr_merge_freshness",
        "pr_create_gate",
    ),
}

#: The gates where "could not check this in time" is a REFUSAL, not a pass. For most surfaces a late or broken
#: check is reported by name and the call goes ahead, which costs a missed catch and nothing more. These
#: three guard a merge or a pull request being opened: once it has happened it cannot be taken back, and
#: "I could not check this merge, run it again" costs one retry. A merge that went through unchecked costs
#: main. The list is short and named here, in code the reviewers read, so the guard does not set its own list.
DENY_IF_NOT_REACHED: dict[str, frozenset[str]] = {
    "PreToolUse": frozenset({"pr_merge_gate", "pr_merge_freshness", "pr_create_gate"}),
}


def _could_not_check(event: str, name: str, why: str) -> SurfaceOutcome:
    """What a surface that could not run becomes: a refusal if it guards something irreversible, else a report."""
    if name in DENY_IF_NOT_REACHED.get(event, frozenset()):
        return SurfaceOutcome(
            name=name,
            refused=True,
            state="spoke",
            reason=(
                f"{name} could not check this call ({why}), and it guards something that cannot be taken "
                "back, so the call was held rather than passed. Nothing was run. Run the same command again."
            ),
        )
    return SurfaceOutcome(name=name, error=why, state="could-not-run")


def register(event: str, name: str, fn: _Surface, tools: object = None) -> None:
    """Attach a surface to an event. Order of registration is order of run, except for ``RUN_FIRST``.

    ``tools`` (PreToolUse only) says which tools the surface is about: "*" for every tool, or a
    collection of names. Left out, it is the eight tools the doorbell always watched.
    """
    if event not in _REGISTRY:
        raise ValueError(f"unknown hook event {event!r}; known: {', '.join(EVENTS)}")
    if any(n == name for n, _ in _REGISTRY[event]):
        raise ValueError(f"surface {name!r} already registered for {event}")
    if event == "PreToolUse":
        _SCOPE[(event, name)] = DEFAULT_PRETOOL_TOOLS if tools is None else _scope_of_request(tools)
    elif tools is not None:
        raise ValueError(f"tools is a PreToolUse scope; {event} carries no tool")
    first = RUN_FIRST.get(event, ())
    if name in first:
        # Behind the priority surfaces that stand before it in the list, ahead of everything else.
        ahead = sum(
            1 for n, _ in _REGISTRY[event] if n in first and first.index(n) < first.index(name)
        )
        _REGISTRY[event].insert(ahead, (name, fn))
    else:
        _REGISTRY[event].append((name, fn))


def scope_of(event: str, name: str) -> frozenset[str] | None:
    """The tools a PreToolUse surface acts on (None means every tool)."""
    return _SCOPE[(event, name)]


def registered(event: str) -> list[str]:
    """Surface names attached to ``event``, in run order."""
    return [n for n, _ in _REGISTRY.get(event, [])]


def clear(event: str | None = None) -> None:
    """Drop registrations. Tests only — never called from a doorbell."""
    if event is None:
        for e in _REGISTRY:
            _REGISTRY[e] = []
        _SCOPE.clear()
    else:
        _REGISTRY[event] = []
        for key in [k for k in _SCOPE if k[0] == event]:
            del _SCOPE[key]


#: Seconds the whole doorbell for an event may spend before it stops starting surfaces and SAYS which it
#: did not reach. Each is smaller than that event's doorbell limit in .claude/settings.json (a test holds
#: the two apart), so the doorbell finishes and reports instead of being cut dead with nothing said. A
#: surface the harness cut was reported only as "a hook didn't answer in time" (measured 2026-11-28: the
#: Stop doorbell ran past its 10 s limit on 13 of 39 stops, up to 105 s).
#:
#: CALIBRATED FROM THE TIMING LOG, NOT GUESSED (corrected 2026-11-28, the hour the first guess went live). The
#: first numbers (4 s a surface, 7 s an event) cut checks that used to run: every doorbell is a fresh process
#: where imports are cold, the PreToolUse doorbell's own p99 is 8 s, and the Stop doorbell's MEDIAN is 8.6 s
#: against its 10 s limit. A budget exists to make the harness's cut visible, never to shorten the window the
#: harness already gave, so each event budget sits one second under its doorbell's limit.
EVENT_BUDGET_S: dict[str, float] = {
    "SessionStart": 4.0,
    "UserPromptSubmit": 9.0,
    "PreCompact": 240.0,
    "PostCompact": 8.0,
    "PreToolUse": 9.0,
    "PostToolUse": 18.0,
    "Stop": 9.0,
}

#: Seconds one surface may take. A surface that overruns is reported could-not-run, never a pass, and the
#: ones after it still run (Aria's 2026-08-24 invariants: deny is not fail-open; one failure takes no other).
#: Six seconds leaves three for the rest of a nine-second doorbell; a surface that needs longer than that is
#: itself the finding.
SURFACE_BUDGET_S: dict[str, float] = {event: 6.0 for event in EVENTS} | {
    "SessionStart": 4.0,
    "PreCompact": 240.0,
    "PostToolUse": 10.0,
}


def _run_within(fn: _Surface, payload: dict, seconds: float):
    """Run one surface in a worker thread. Returns ("ok", outcome), ("raised", exc) or ("late", None).

    A thread cannot be killed, so a late surface is abandoned (daemon: it cannot hold the process open).
    That is the honest limit: the doorbell stops waiting and says so; whatever the surface was doing may
    still finish in the background.
    """
    import threading

    box: dict = {}

    def target() -> None:
        try:
            box["outcome"] = fn(payload)
        except Exception as exc:  # noqa: BLE001 — isolation IS the design
            box["raised"] = exc

    worker = threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(max(seconds, 0.0))
    if worker.is_alive():
        return "late", None
    if "raised" in box:
        return "raised", box["raised"]
    return "ok", box.get("outcome")


def dispatch(
    event: str,
    payload: dict,
    *,
    surface_budget: float | None = None,
    event_budget: float | None = None,
) -> RouterResult:
    """Run every surface for ``event``. One failure never stops the rest.

    This function is the load-bearing piece the whole consolidation rests on,
    so it does the least possible: iterate, isolate, collect. No surface can
    see another's result, and none can prevent another from running.

    Each surface has a time budget and the doorbell has one for the whole event. A surface that overruns,
    and every surface the doorbell ran out of time for, is reported could-not-run BY NAME: late is never
    a pass, and never silent.
    """
    import time

    result = RouterResult(event=event)
    per_surface = SURFACE_BUDGET_S.get(event, 4.0) if surface_budget is None else surface_budget
    total = EVENT_BUDGET_S.get(event, 7.0) if event_budget is None else event_budget
    deadline = time.monotonic() + total
    if event not in _REGISTRY:
        result.errored.append(SurfaceOutcome(name="<router>", error=f"unknown event {event!r}"))
        return result

    # IS THIS COMMAND SOMEBODY'S WAY OUT? Asked ONCE, here, rather than by each
    # gate about itself. Nineteen gates each knew their own exit and none knew
    # anyone else's, so gate A blocked the command gate B had just prescribed
    # and neither was wrong from inside its own scope. Andrew 2026-08-18: "no
    # gate should ever be blocking its own remedy."
    #
    # The shell version skipped the whole hook. This suppresses REFUSALS only
    # and lets reporting surfaces still speak -- a deliberate difference, named
    # rather than smuggled. Refusing is the only thing a gate does that can
    # deadlock me; a surface that merely says something cannot trap anyone, and
    # silencing it would lose information for no safety gained.
    remedy = False
    if event == "PreToolUse" and (payload.get("tool_name") or "") == "Bash":
        try:
            from divineos.core.remedy_allowlist import is_remedy

            remedy = is_remedy((payload.get("tool_input") or {}).get("command") or "")
        except Exception:  # noqa: BLE001 — fail toward gates-behave-normally
            remedy = False

    tool = str(payload.get("tool_name") or "")
    for name, fn in _REGISTRY[event]:
        if event == "PreToolUse":
            scope = _SCOPE.get((event, name), DEFAULT_PRETOOL_TOOLS)
            # A payload that does not name its tool keeps every gate on: a check that cannot tell
            # which tool this is must not read that as "not mine" (could-not-look is never a pass).
            if tool and scope is not None and tool not in scope:
                continue  # not this surface's tool: it was never asked, so it cannot refuse
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            cannot = _could_not_check(
                event,
                name,
                f"not run: the {event} doorbell was out of time ({total:g} s) before it reached this surface",
            )
            (result.refusals if cannot.refused else result.errored).append(cannot)
            continue
        how, value = _run_within(fn, payload, min(per_surface, remaining))
        if how == "late":
            cannot = _could_not_check(
                event,
                name,
                f"exceeded its time budget ({min(per_surface, remaining):g} s) and was left behind",
            )
            (result.refusals if cannot.refused else result.errored).append(cannot)
            continue
        if how == "raised":
            if name in DENY_IF_NOT_REACHED.get(event, frozenset()):
                result.refusals.append(
                    _could_not_check(event, name, f"{type(value).__name__}: {value}")
                )
            else:
                result.errored.append(
                    SurfaceOutcome(
                        name=name,
                        error=f"{type(value).__name__}: {value}",
                    )
                )
            continue
        outcome = value
        if outcome is None:
            continue
        if outcome.error is not None:
            result.errored.append(outcome)
        elif outcome.refused:
            if remedy:
                # Somebody's prescribed exit. The refusal is DOWNGRADED to a
                # report rather than dropped -- the gate's claim was not wrong,
                # it simply may not stand in front of another gate's remedy,
                # and a silent allowlist rots into an unexamined hole.
                from divineos.core.remedy_allowlist import note_pass_through

                note_pass_through(
                    outcome.name, (payload.get("tool_input") or {}).get("command", "")
                )
                result.ran.append(
                    SurfaceOutcome(
                        name=outcome.name,
                        state="spoke",
                        output=(
                            f"[remedy] {outcome.name} would have refused this, but the "
                            "command is a way out some gate prescribed, so it stands aside."
                        ),
                    )
                )
                continue
            # No break. Every surface still runs; every refusal is reported.
            result.refusals.append(outcome)
        else:
            result.ran.append(outcome)
    return result


@dataclass(frozen=True)
class CollapsePolicy:
    """How one UserPromptSubmit surface may be collapsed when it repeats.

    ``kind`` is "residual" (a rule rides it: collapse, keep ``residual``),
    "info" (information only: collapse bare, ``why`` says so) or "never"
    (always delivered whole, ``why`` says why). ``why`` must be a real
    sentence -- an exemption that costs nothing becomes the hollow escape.
    """

    kind: str
    why: str
    residual: str = ""


COLLAPSE_POLICY: dict[str, CollapsePolicy] = {
    "self_demotion_prime": CollapsePolicy(
        kind="residual",
        why=(
            "Carries a rule about promises. It was the same 3,239 characters on "
            "twelve turns running, so it collapses, but the one question it "
            "exists to ask survives every collapse."
        ),
        residual=(
            "Before any promise to him: does it name the structure that will "
            "carry it? A promise without one is the only thing wrong with it."
        ),
    ),
    "still_owed_to_him": CollapsePolicy(
        kind="residual",
        why=(
            "His open asks, verbatim. Printed identically every turn it became "
            "the wallpaper he named; collapsed, the list returns whole whenever "
            "any row changes, and the fact that rows are open never disappears."
        ),
        residual="His asks are still open in the ledger; the list re-emits whole when one changes.",
    ),
    "operator_asks": CollapsePolicy(
        kind="info",
        why=(
            "A listing of open asks recorded elsewhere. Information about state; "
            "suppressing a repeat costs that turn's copy and nothing else."
        ),
    ),
    "sibling_correction": CollapsePolicy(
        kind="info",
        why=(
            "Retrieval keyed to the prompt, so it changes whenever the matches "
            "change; an identical repeat is the same retrieval and adds nothing."
        ),
    ),
    "memory_link": CollapsePolicy(
        kind="info",
        why=(
            "What the past says about this prompt, retrieved from the prompt and "
            "the recent turns, so it changes whenever they do. An identical "
            "repeat is recall already read this session; collapsing it loses no "
            "memory of him."
        ),
    ),
    "auto_goal": CollapsePolicy(
        kind="never",
        why=(
            "Fires once to set a goal from his message and then goes quiet; it "
            "does not repeat, and collapsing an action notice could hide one."
        ),
    ),
    "correction_marker": CollapsePolicy(
        kind="never",
        why=(
            "Announces that his message was filed as a correction. Each one is "
            "a distinct event about a distinct message and must arrive whole."
        ),
    ),
    "pre_response_context": CollapsePolicy(
        kind="never",
        why=(
            "Already dedups each of its own parts internally with residuals; "
            "collapsing it again at the router would hide which part changed."
        ),
    ),
    "context_heartbeat": CollapsePolicy(
        kind="never",
        why=(
            "Reports the live context level, which is the one thing that must "
            "never read as unchanged when it has moved toward the threshold."
        ),
    ),
    "stop_runs_killed": CollapsePolicy(
        kind="never",
        why=(
            "An alarm that the Stop checks are being killed before they finish, "
            "so their silence is not a pass. A collapsed alarm about checks not "
            "running is the same silence it exists to break."
        ),
    ),
}


def _collapse_repeats(result: "RouterResult") -> None:
    """A surface that says exactly what it said last turn says so in one line.

    Andrew, 2026-09-23, after being shown the measurement: *"yes and it has
    sat like that.. for months.. after me telling you to fix it.."*

    Measured that day on twelve of his messages: he typed 2,588 characters and
    the prompt hooks put 207,494 beside them, so he was 1.2% of what reached
    me. Most of the rest was byte-identical to the turn before -- one prime
    alone was the same 3,239 characters twelve times running. By my own
    recorded law (knowledge afca38e1), identical content every turn becomes
    furniture whatever its quality, so the repetition was not reinforcement.
    It was volume, and the volume was drowning him.

    ``context_dedup`` already did this, but only for surfaces that remembered
    to call it. So the router does it -- but not blindly. Aria 2026-08-17 and
    the dedup contract test hold the lesson: a surface carrying a RULE that is
    collapsed to a hash line takes the rule with it, and the next reply is
    composed without it. So every surface on his turns is classified in
    ``COLLAPSE_POLICY``: collapse keeping a residual (a rule), collapse bare
    (information only, with the sentence saying so), or never. A surface that
    is not classified is delivered whole, AND ``test_hook_router`` fails until
    it is classified -- so a new surface can neither forget dedup nor be
    collapsed without anyone deciding what of it must survive.

    WHAT IS KEPT: anything that changed re-emits in full, because a change is
    information; and ``on_compaction`` clears the memory, so a pointer never
    points at text the compaction ate. Text that is already a dedup pointer is
    left alone rather than wrapped in a second one.
    """
    try:
        from divineos.core.context_dedup import should_emit
    except ImportError:
        return  # fail-soft: without dedup the surfaces arrive whole, as before
    for outcome in result.ran:
        policy = COLLAPSE_POLICY.get(outcome.name)
        if policy is None or policy.kind == "never":
            continue
        text = outcome.output
        if not text.strip() or "re-emit suppressed" in text:
            continue
        emit, pointer = should_emit(
            f"router:{outcome.name}", text, residual=policy.residual or None
        )
        if not emit and pointer:
            outcome.output = pointer


def _pack(result: "RouterResult", budget: int, tool_lane: bool) -> tuple[str, list[str]]:
    """Pack the surfaces; on a tool lane the notice naming a cut rides inside the same text."""
    out, withheld = result.deliverable(budget)
    if tool_lane and withheld:
        out, withheld = result.deliverable(budget - NOTICE_RESERVE)
        names = ", ".join(name[:32] for name in withheld[:8])
        notice = f"[router] {len(withheld)} surface(s) withheld, over the delivery budget: {names}."
        out = f"{out}\n{notice}" if out else notice
    return out, withheld


def _wrapped(event: str, out: str, deny: dict | None = None) -> str:
    """One JSON object: additionalContext carries the text, the deny sits beside it when there is one.

    ensure_ascii is off because the default turns every em dash into six bytes. Safe through the doorbell:
    the launchers export PYTHONIOENCODING=utf-8.
    """
    import json as _json

    body: dict = {"hookEventName": event}
    if deny:
        body.update(deny)
    if out:
        body["additionalContext"] = out
    return _json.dumps({"hookSpecificOutput": body}, ensure_ascii=False)


def main(event: str, payload: dict) -> int:
    """Doorbell entry point. Prints, returns the exit code, never raises.

    A router that crashes must not block work — same fail-open contract the
    hooks already carry.
    """
    import sys

    try:
        result = dispatch(event, payload)
    except Exception:  # noqa: BLE001 — a broken router must never wall me in
        print(f"[router] dispatch crashed for {event}:", file=sys.stderr)
        print(traceback.format_exc()[:800], file=sys.stderr)
        return 0

    if event in ("UserPromptSubmit", "PostToolUse"):
        # PostToolUse text now reaches me, and a page that says the same thing on every tool call is noise.
        _collapse_repeats(result)

    # Plain stdout on the tool lanes is recorded as a successful hook and never shown to the model; the nested
    # additionalContext form arrives (measured 2026-11-28). With an exit-2 refusal stdout is ignored, so that
    # one case stays plain.
    json_refusals = [o for o in result.refusals if o.json_deny]
    tool_lane = event in TOOL_LANES
    budget = DELIVERY_BUDGET - (JSON_HEADROOM if tool_lane else 0)
    out, withheld = _pack(result, budget, tool_lane)
    wire = None
    if tool_lane and (out or json_refusals) and (json_refusals or not result.refusals):
        reasons = "\n\n".join(f"{o.name}: {o.reason}" for o in result.refusals)
        deny = (
            {"permissionDecision": "deny", "permissionDecisionReason": reasons}
            if json_refusals
            else None
        )
        wire = _wrapped(event, out, deny)
        # JSON escapes newlines and quotes, so the encoded size is what has to fit, not the raw text.
        for _ in range(3):
            over = len(wire.encode("utf-8")) - DELIVERY_BUDGET
            if over <= 0:
                break
            budget -= over + 64
            out, withheld = _pack(result, budget, tool_lane)
            wire = _wrapped(event, out, deny)
        if len(wire.encode("utf-8")) > DELIVERY_BUDGET:
            print(
                f"[router] the {event} wire is {len(wire.encode('utf-8'))} bytes, over the delivery budget of "
                f"{DELIVERY_BUDGET}, and could not be brought under it by repacking.",
                file=sys.stderr,
            )
    if wire is not None:
        print(wire)
    elif out:
        print(out)
    if withheld:
        # NAMED, never silently dropped. An absent surface that says its own
        # name can be gone and looked for; a surface cut mid-sentence reads as
        # the whole rule and is worse than missing. This line is deliberately
        # tiny -- it is competing for the same budget it is reporting on.
        print(
            f"\n[router] {len(withheld)} surface(s) withheld, over the delivery "
            f"budget: {', '.join(withheld)}. Not silent, not delivered.",
            file=sys.stderr,
        )

    # A refusal from a surface that used the JSON permission-decision protocol
    # must still speak JSON. Migrating a hook changes WHERE the decision is
    # made, never HOW it lands — the wire protocol is part of the behaviour
    # the migration promises to preserve.
    #
    # If several surfaces refuse and any of them wants JSON, the JSON carries
    # every reason. Losing the exit-2 reasons here would be the short-circuit
    # this router exists to avoid, moved one layer out.
    if json_refusals:
        if not tool_lane:
            reasons = "\n\n".join(f"{o.name}: {o.reason}" for o in result.refusals)
            print(
                _wrapped(
                    event,
                    "",
                    {"permissionDecision": "deny", "permissionDecisionReason": reasons},
                )
            )
        # Errors still reported; they never block.
        errs = "\n".join(
            f"[router] surface {o.name} COULD NOT RUN: {o.error} "
            "— this is not the same as it passing."
            for o in result.errored
        )
        if errs:
            print(errs, file=sys.stderr)
        return 0

    _arm_must_read_for_errors(result, event)

    err = result.stderr()
    if err and event == "Stop" and result.refusals:
        # A send-back is not a prompt, so the table never shows me the count on it, and the game-walk of the
        # count named that as its leak: the turns the gates cause are the turns the line was missing from.
        # The same one function the table calls, appended to the same send-back; a failure here costs the
        # line and nothing else (Aether's walk-60485cd4f39c, carried by walk-8cb195c256b6).
        try:
            from divineos.core.my_posts_since_his_last import table_text

            path = payload.get("transcript_path")
            if path:
                err += "\n\n" + table_text(str(path), began_from="notice")
        except Exception:  # noqa: BLE001 -- the send-back must still arrive whole
            pass
    if err:
        print(err, file=sys.stderr)
    return result.exit_code()
