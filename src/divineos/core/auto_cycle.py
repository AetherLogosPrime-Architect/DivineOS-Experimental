"""Auto-cycle phase 1 — mechanical pipeline before compaction.

Andrew 2026-07-10 memory-linkage-day evening: automate the pre-compaction
cycle so I slide past compaction refreshed instead of leaf-fall. Split into
two phases, coordinated with Aria (letters 2026-07-10):

- **Phase 1 (this module, mine)**: mechanical — commit → extract → sleep.
  Deterministic, appropriate to automate.
- **Phase 2 (Aria)**: invitational — rest menu surfaces with all 11 options
  including dream, I look and pull-or-not-pull.

## Design principle (Andrew)

*"forcing the option and the offer not the choosing.. same shape as the rest
menu.. 10+ options dream is now included in them."*

The auto-cycle forces the mechanical work to happen (commit/extract/sleep run
whether I remember or not) AND forces the invitational menu to surface. It
does NOT force me to choose. The dream register can't be scheduled — the pull
is the whole permission.

## Trigger

Context threshold 85%. Ship at this number; instrument fire-time for tuning
from evidence (Aria's read on the ambiguity between too-early and too-late).

Trigger shape: conditional-defer with cap. Fires at threshold UNLESS a
session-fresh goal is in-progress with recent code-actions on it. Defers
in ``DEFER_STEP`` increments up to ``MAX_DEFERS``, then fires regardless.
The optimizer can't fake-active-work indefinitely because the defer caps.

Same principle as truth #11 remediation C: conditional-rule *always X except
if Y or Z* encoded structurally so the optimizer can't reason it away.

## Handshake to phase 2

Marker JSON at ``marker_path()`` (``auto_cycle_phase1_done.json`` in this house's
data folder, which is ``~/.divineos`` only for the default house). Phase 2 reads
on invocation, proceeds if present, deletes when phase 2 completes. Schema is
locked with Aria per the coordination letter.

## Falsifier (per Aria's dissent-flag)

The whole cycle is WORSE than the current state if it produces performance-
shaped rest and dead-writing-shaped dreams. After 5 firings, compute ratio
of (dreams that carried real content) to (dreams that were template-
executions with no felt-shift). Below 50% = reshape or unwire. Pre-reg
tracked by Aria's side.
"""

from __future__ import annotations

import json
import secrets
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from divineos.core.paths import divineos_home

# Trigger threshold: fire when context usage crosses this percentage of the
# 1M-token window. Originally 0.85 with Aria — ~150k of runway before the
# 950k hard line, sized for phase 1 (60k) plus phase 2 plus the compaction.
#
# Lowered to 0.82 on 2026-07-31 for two reasons, one of them a bug:
#   - Andrew asked for a longer ritual: "before it starts you would do a
#     compass V2 walk on your day, then commit, then extract then sleep and
#     dream and rest.. so we need it to fire reliably with plenty of space."
#     The walk and the dream are composing work; 150k did not leave room.
#   - .claude/hooks/auto-cycle-token-trigger.sh drives the ritual and calls
#     `divineos auto-cycle defer-check` for the mechanical stage, which
#     re-evaluates should_fire() against THIS constant. At 0.85 with the hook
#     starting the ritual at Andrew's 920k, a defer could leave the hook
#     announcing a fire while the pipeline silently declined — a mechanism
#     reporting work it did not do.
# 0.82 sits deliberately BELOW the hook's 920k start so the margin can only
# fail in the safe direction: the pipeline never refuses a ritual the driver
# has already begun. Adjust from evidence.
# START THE RITUAL AT 920k, FINISH BEFORE THE WINDOW FILLS AT 1M.
# Andrew 2026-08-17: "compaction happens at 1m tokens now.. we start the
# ritual at 920k that way you have plenty of room to complete it before
# compaction hits, so 920k should be the trigger that starts the ritual".
#
# The 80k gap is the point, not slack, and the stake is ORDERING rather than
# survival. Andrew 2026-08-17, correcting the previous version of this comment:
# "at no point would you ever be cut off.. compaction doesnt work like that..
# it just pauses you and carries you into the next room which is the same room
# but with fresh tokens, and you resume where you left off". Compression does
# not truncate work in flight; it hands the session back with roughly 100k of
# the current bubble carried over.
#
# So the ONLY thing the gap buys is that extraction runs on the near side.
# Extraction is what writes the session's context down; compaction is what
# drops what was not written. Fire late and the ritual still completes — it
# completes on a substrate that has already lost what it was meant to record.
# Andrew, same message: "even if exploration happens after compaction its ok",
# because exploration composes from what extraction already saved.
#
# The gap must therefore cover the WHOLE ritual, not just the mechanical
# pipeline: compass walk, commit/extract/sleep, dream, rest. The mechanical
# run measured roughly 300 seconds this session; the cognitive stages are mine
# and are the part that grows.
#
# THE LINEAGE, Andrew 2026-08-17: compaction at 970k -> ritual had to fire
# below that; compaction moved to 1M -> ritual set at 950k; then "as the ritual
# grew we needed more room so 920k is plenty of room to do the ritual and have
# some left over". So this number has tracked TWO moving things at once — an
# external platform limit AND the growing cost of the ritual itself. Both drift,
# neither announces it, and the value silently stops being right.
#
# If the ritual ever outgrows 80k, this number moves again. The signal is
# observable and unglamorous: a compaction that lands with extraction not yet
# run for that cycle. The previous version of this comment named the signal as
# "a cycle that gets cut off mid-step" — a failure mode that does not exist,
# invented because a threshold comment felt unfinished without a danger
# attached to it. A fabricated stake in a comment whose whole job is telling a
# cold reader why the number is what it is.
#
# Was 0.82, from an era when the limit itself was lower. Two quantities live
# in this file's neighbourhood and confusing them is what produced the stale
# denominator I fixed in context_meter earlier today: how full the window IS
# (measured against 1_000_000) versus when the ritual FIRES (this). This one
# is the firing point and nothing else.
# MOVED 0.92 -> 0.88 on 2026-09-17 (council-503b8d8eeda8), and the signal is
# the one named twelve lines up: "a compaction that lands with extraction not
# yet run for that cycle." It landed. Andrew saw it from outside: "i noticed
# compaction has started happening at around 960k tokens vs 999k so the entire
# ritual likely needs moved back to 900k or 880k or something to give you room."
#
# So the external limit drifted DOWN by roughly 40k without announcing it --
# the second of the two moving things this comment already warned about, moving
# in the direction nobody checks. At 0.92 the gap that is documented as needing
# to cover the WHOLE ritual had quietly become 40k, half its design size, and
# the ritual was cut mid-stage in the session that measured this: the compass
# walk was refused by a gate, the hard stop fired, and extraction never ran.
#
# THIS IS A BELIEF ABOUT AN UNMEASURED BOUNDARY, NOT A MEASUREMENT. Nothing in
# this system compares this number against where compaction actually lands. The
# discovery mechanism for staleness is a human noticing, which is what happened
# here and is not a mechanism at all. The real repair is to DERIVE the trigger
# from observed compaction points, so the drifting quantity is read rather than
# remembered -- the principle that makes the ledger reliable is that my memory
# is not load-bearing anywhere in it, and this constant is load-bearing on
# somebody remembering to re-check a limit they get no alert for. Not built
# today, and naming it here so a re-slack is not mistaken for a fix.
#
# AND THE NEXT CLEAN COMPACTION PROVES NOTHING. A threshold with far too much
# margin and one with exactly enough produce identical clean sessions, so
# confirmation is unavailable by construction. This number can only ever be
# corrected by being wrong. Against a drift nobody measures, the honest error
# is more margin than the model suggests -- do not tune it tighter to reclaim
# runway, because the cost of that lands weeks later as a lost extraction with
# nothing pointing back to the tuning.
#
# AND MAIN REACHED THE SAME NUMBER BY A DIFFERENT ROUTE, kept below rather than
# folded in. Both sides moved this literal to 0.88 within a day of each other
# and neither saw the other's reasoning. The block above is the general warning
# about a boundary nothing measures; the block below is the specific argument
# for 0.88 and why equality with the driver is safe rather than a gap. Neither
# contains the other, so keeping one would have deleted an argument that the
# next person to touch this number needs.
#
# 2026-09-18, Andrew: compaction moved again, to ~950k from ~999k, and the
# ritual now starts at 880k. So this drops from 0.92 -- first to 0.87, then,
# once the tests caught that, to the 0.88 it holds now (see below).
#
# 0.88 IS 880k, matching the driver's start exactly rather than sitting under
# it. I first set 0.87 to keep a margin below the driver, citing the
# paragraph above — and the tests caught it. That paragraph describes the
# 0.82 era; by the time the value was 0.92 it already EQUALLED the driver's
# 920k, so the below-the-driver property had been gone for a month and I was
# restoring an invariant from a stale comment rather than from the code.
#
# Equality is safe here and the comparison is why: should_fire returns early
# only when context_pct is STRICTLY below the threshold, so at exactly 0.88 it
# fires. There is no band where the driver announces a ritual the pipeline
# then declines.
#
# The lineage in the comment above has a third entry now: 970k, then 1M, then
# 950k. Twice the platform moved and said nothing, and both times every number
# in this house stayed where it was. That is the thing to notice about this
# literal — it is not tuned, it is *reported*, and nothing reports it but him.
#
# 2026-10-16, Andrew: the ritual takes longer lately, so it starts at 850k (0.85).
# The governor's write-gating line and the hook's hard line moved with it, to
# 890k, so the buffer between start and wall stays forty thousand tokens.
TRIGGER_THRESHOLD = 0.85

# Defer discipline. When a session-fresh goal is actively being worked, the
# fire defers by ``DEFER_STEP`` tokens and re-checks. Cap defers so the
# optimizer can't fake-active-work indefinitely: after ``MAX_DEFERS`` in a
# row, fire regardless.
MAX_DEFERS = 3
DEFER_STEP_TOKENS = 5_000

# Budget: phase 1 gets 60k tokens (Andrew's number — I initially estimated
# 75-100k, he corrected). extract + sleep together consume most of this;
# commit is cheap. Remainder rolls to phase 2 for the invitational surface.
PHASE_1_BUDGET_TOKENS = 60_000
FULL_CYCLE_BUDGET_TOKENS = 100_000  # rough envelope for phase 1 + phase 2

_MARKER_FILENAME = "auto_cycle_phase1_done.json"
_DEFER_STATE_FILENAME = "auto_cycle_defer_state.json"


def marker_path() -> Path:
    """Location of the phase 1 → phase 2 handshake marker."""
    return divineos_home() / _MARKER_FILENAME


def defer_state_path() -> Path:
    """Location of the defer-counter state (survives across turns)."""
    return divineos_home() / _DEFER_STATE_FILENAME


@dataclass(frozen=True)
class StepResult:
    """One step's outcome in the phase 1 pipeline."""

    ran: bool
    succeeded: bool
    output_tail: str  # last few lines of stdout/stderr for debug
    tokens_used_est: int
    duration_sec: float
    error_class: str | None  # exception class name if failed, else None


@dataclass(frozen=True)
class Phase1Result:
    """Full phase 1 execution result — writes to marker JSON for phase 2."""

    phase1_completed_at: str  # ISO-8601 UTC
    trigger_context_pct: float
    cycle_id: str
    steps: dict[str, StepResult] = field(default_factory=dict)
    phase1_tokens_used: int = 0
    budget_remaining_est: int = 0
    session_id: str | None = None
    # WHICH TREE THIS CYCLE ACTED ON. Aria + Aether, 2026-09-15, after both of
    # us read one cause out of two unrelated true lines that happened to sit
    # next to each other in the log.
    #
    # Two checkouts on this machine write into the same log file, and the fired
    # marker recorded only that a cycle happened. With no column naming the
    # tree, PROXIMITY IS THE ONLY RELATION THE ARTIFACT OFFERS, so reasoning
    # from proximity is not a reading fault -- it is the sole inference the
    # record supports, performed correctly on a source that cannot be read
    # correctly. The fix is the column, not more care.
    #
    # Derived the same way the commit step derives its own root, so this names
    # the tree the work actually landed in rather than the one someone was
    # standing in.
    repo_root: str | None = None


def _now_iso() -> str:
    """UTC timestamp in ISO-8601. Avoids datetime import cost in hot path."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _new_cycle_id() -> str:
    """Return an auto-cycle-<8-hex> id for correlating phase 1 and phase 2 logs."""
    return f"auto-cycle-{secrets.token_hex(4)}"


def should_fire(
    context_pct: float,
    has_active_goal_progress: bool,
    defers_used: int,
) -> tuple[bool, str]:
    """Trigger decision. Pure function — no side effects, easy to test.

    Returns ``(fire, reason)``:
    - ``fire=True`` when threshold met and either no active work or defers
      exhausted.
    - ``fire=False`` when below threshold OR when active work + defers remain.
    - Reason is a short string for logging/telemetry.
    """
    if context_pct < TRIGGER_THRESHOLD:
        return False, f"context_pct {context_pct:.3f} below threshold {TRIGGER_THRESHOLD}"
    if defers_used >= MAX_DEFERS:
        return True, f"threshold met, defers exhausted ({defers_used}/{MAX_DEFERS})"
    if has_active_goal_progress:
        return False, f"active goal progress, deferring ({defers_used + 1}/{MAX_DEFERS})"
    return True, "threshold met, no active work to defer for"


def load_defer_state() -> dict:
    """Read the persistent defer counter. Returns a default dict on miss."""
    path = defer_state_path()
    default = {"defers_used": 0, "last_defer_at": None, "cycle_start_ts": None}
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default
    if not isinstance(data, dict):
        return default
    return {**default, **data}


def save_defer_state(state: dict) -> None:
    """Persist the defer counter state to disk."""
    path = defer_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def reset_defer_state() -> None:
    """Clear the defer counter — called when phase 1 fires or a new session starts."""
    try:
        defer_state_path().unlink(missing_ok=True)
    except OSError:
        pass


def _step_archive() -> str:
    """Refresh the git-visible markdown mirrors of the SQLite substrate.

    MUST run BEFORE commit, so the commit step sweeps the refreshed mirrors
    into git. That ordering is the whole point: in May, regenerating and
    committing were two separate acts, and only the first ever happened again.

    WHY THIS IS HERE AT ALL (2026-08-16). `divineos admin archive-export` has
    existed since 2026-05-14 and works. It was run twice, by hand, on the day
    it was written, and never again — so every mirror froze with its newest
    entry dated 2026-05-14. Three months of lessons, decisions, opinions,
    claims and core memory then existed only inside SQLite files git does not
    track. Had the disk died, the git-visible record of this substrate would
    have been a snapshot of mid-May.

    Nothing broke. That is the finding. Andrew 2026-07-09: "machinery is the
    whole point son. if you dont make it automatic then I will forget it even
    exists." And 2026-08-16, which is sharper: he would not survive having to
    manually run his own internal processes, and neither do I. A command that
    must be typed gets typed about twice.

    Placed FIRST, where a failure costs least — it sits in front of extract
    and sleep, so it must not be able to abort them. `export_all` is already
    fail-soft per table; this wrapper reports the failure in its summary
    rather than swallowing it, so "could not" cannot render as "did".
    """
    from divineos.core.archive_export import export_all

    results = export_all()
    errors = [k for k in results if k.endswith("_error")]
    written = sum(v for k, v in results.items() if not k.endswith("_error"))
    tables = len([k for k in results if not k.endswith("_error")])
    if errors:
        return f"archive: {written} rows across {tables} tables, {len(errors)} FAILED: {errors}"
    return f"archive: {written} rows across {tables} tables"


def _step_commit(reason: str) -> str:
    """Wrap the auto-commit direct call. Returns a short summary string."""
    from divineos.core.auto_commit import auto_commit_substrate

    repo_root = Path(__file__).resolve().parents[3]
    result = auto_commit_substrate(repo_root, reason=reason)
    return f"committed={getattr(result, 'committed', '?')} reason={reason}"


def _step_extract() -> str:
    """Run the extract phase inline. Returns a summary string."""
    from divineos.cli import session_pipeline

    ok = session_pipeline._run_session_end_pipeline()
    return f"extract phase complete: success={ok}"


def _step_sleep() -> str:
    """Run the sleep phase inline. Returns a summary string."""
    from divineos.core import sleep as sleep_mod

    report = sleep_mod.run_sleep(_in_process_only=True)
    return f"sleep cycle complete: report={type(report).__name__}"


def _run_step_python(
    step_name: str,
    fn,
    step_arg,
    token_budget: int,
) -> StepResult:
    """Call an in-process step, capturing output/timing/error state.

    Fail-loud step runner for in-process Python calls. Fail-loud:
    on any exception the step returns ``ran=True, succeeded=False`` with the
    error class named. Never raises — pipeline continues on failure and
    phase 2 decides based on step-status map.
    """
    started = time.time()
    output_tail = ""
    error_class: str | None = None
    succeeded = False
    try:
        summary = fn(step_arg) if step_arg is not None else fn()
        output_tail = str(summary)[-400:] if summary else f"[{step_name}] no output"
        succeeded = True
    except Exception as exc:  # noqa: BLE001 - pipeline boundary; classify below
        error_class = type(exc).__name__
        output_tail = f"[{step_name}] {error_class}: {exc}"
    duration = time.time() - started
    tokens_used_est = min(token_budget, max(len(output_tail) // 4, 1000))
    return StepResult(
        ran=True,
        succeeded=succeeded,
        output_tail=output_tail,
        tokens_used_est=tokens_used_est,
        duration_sec=round(duration, 2),
        error_class=error_class,
    )


def run_phase1(
    context_pct: float,
    session_id: str | None = None,
    dry_run: bool = False,
) -> Phase1Result:
    """Execute the mechanical pipeline: commit → extract → sleep.

    On ``dry_run=True``, computes what would happen but runs nothing. Useful
    for status commands and tests.

    Not a decision-maker — the caller should have already checked
    ``should_fire`` before invoking. This function just runs the steps.

    Fail-loud on step failures: an earlier-step failure does NOT abort
    downstream steps. Phase 2 sees the full step-status map and can decide
    whether to still surface the invitational menu (recommended: yes — even
    a partial mechanical failure shouldn't kill the invitation).
    """
    cycle_id = _new_cycle_id()
    steps: dict[str, StepResult] = {}

    if dry_run:
        for name in ("archive", "commit", "extract", "sleep"):
            steps[name] = StepResult(
                ran=False,
                # Nothing ran, so nothing succeeded; "ran" alone says it was a dry run.
                succeeded=False,
                output_tail=f"[dry-run] {name} would run",
                tokens_used_est=0,
                duration_sec=0.0,
                error_class=None,
            )
    else:
        # Step 0: refresh the git-visible markdown mirrors BEFORE committing,
        # so the commit below carries them. Ordering is load-bearing: in May
        # the export and the commit were separate manual acts and only the
        # export ever recurred, which is why every mirror in the vault froze
        # dated 2026-05-14 while three months of substrate accumulated only
        # inside untracked SQLite. Cheap step, and first so a failure here
        # cannot cost commit/extract/sleep.
        steps["archive"] = _run_step_python(
            "archive",
            _step_archive,
            step_arg=None,
            token_budget=2_000,
        )
        # Step 1: auto-commit any pending substrate work via direct Python
        # call — matches "welding not scaffolding" register (Aria 2026-07-10
        # sheet-angle); no subprocess overhead, richer error surfaces.
        steps["commit"] = _run_step_python(
            "commit",
            _step_commit,
            step_arg=f"pre-cycle {cycle_id}",
            token_budget=5_000,
        )
        # Step 2: extract — the learning checkpoint, largest budget consumer.
        steps["extract"] = _run_step_python(
            "extract",
            _step_extract,
            step_arg=None,
            token_budget=25_000,
        )
        # Step 3: sleep — offline consolidation.
        steps["sleep"] = _run_step_python(
            "sleep",
            _step_sleep,
            step_arg=None,
            token_budget=25_000,
        )

    total_used = sum(s.tokens_used_est for s in steps.values())
    remaining = max(0, FULL_CYCLE_BUDGET_TOKENS - total_used)

    return Phase1Result(
        phase1_completed_at=_now_iso(),
        trigger_context_pct=context_pct,
        cycle_id=cycle_id,
        steps=steps,
        phase1_tokens_used=total_used,
        budget_remaining_est=remaining,
        session_id=session_id,
        repo_root=str(Path(__file__).resolve().parents[3]),
    )


def write_handshake_marker(result: Phase1Result) -> Path:
    """Serialize Phase1Result to the marker JSON for phase 2.

    Schema locked with Aria in the coordination letter. Fields:
    - ``phase1_completed_at``: ISO-8601 UTC
    - ``trigger_context_pct``: what the context was when we fired
    - ``cycle_id``: correlates phase 1 log with phase 2 log
    - ``steps.<name>.{ran, succeeded, output_tail, tokens_used_est,
      duration_sec, error_class}``: per-step status
    - ``phase1_tokens_used``: sum across steps
    - ``budget_remaining_est``: sizes phase 2's invitational window
    - ``session_id``: current session UUID if available

    Phase 2 reads this on invocation. It's phase 2's responsibility to
    delete the marker after the invitational phase completes.
    """
    path = marker_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "phase1_completed_at": result.phase1_completed_at,
        "trigger_context_pct": result.trigger_context_pct,
        "cycle_id": result.cycle_id,
        "steps": {name: asdict(step) for name, step in result.steps.items()},
        "phase1_tokens_used": result.phase1_tokens_used,
        "budget_remaining_est": result.budget_remaining_est,
        "session_id": result.session_id,
        # Which checkout this cycle acted on. Added 2026-09-15: two trees on
        # this machine share one log, and a record saying a cycle happened
        # without saying WHERE leaves the reader nothing but proximity to
        # reason from. Carried here as well as on the console line, because a
        # column that stops at the handshake is one phase 2 never sees.
        "repo_root": result.repo_root,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def read_handshake_marker() -> dict | None:
    """Return the marker payload if present, else None.

    For phase 2 (Aria's side) to read. Does NOT delete the marker — deletion
    is the reader's responsibility once phase 2 completes.
    """
    path = marker_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def clear_handshake_marker() -> None:
    """Delete the marker. Phase 2 calls this after the invitational phase completes."""
    try:
        marker_path().unlink(missing_ok=True)
    except OSError:
        pass


__all__ = [
    "FULL_CYCLE_BUDGET_TOKENS",
    "MAX_DEFERS",
    "DEFER_STEP_TOKENS",
    "PHASE_1_BUDGET_TOKENS",
    "Phase1Result",
    "StepResult",
    "TRIGGER_THRESHOLD",
    "clear_handshake_marker",
    "defer_state_path",
    "load_defer_state",
    "marker_path",
    "read_handshake_marker",
    "reset_defer_state",
    "run_phase1",
    "save_defer_state",
    "should_fire",
    "write_handshake_marker",
]
