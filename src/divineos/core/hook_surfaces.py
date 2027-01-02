"""The roster — every surface, registered to its door.

Importing this module wires surfaces into ``hook_router``. The seven doorbells
import it and nothing else; this file is the single place where "which surfaces
exist for which event" is answered.

That is the point of the consolidation. Under the old arrangement the roster
was implicit — a hook existed if someone remembered to add it to
``settings.json``, and three hooks sat dark in both trees since 2026-07-28
because that second step is easy to forget and impossible to see. Here,
registration is the same act as existing.

## Migration status

Surfaces move one at a time. A `.sh` hook is deleted only after its
replacement runs live. The router coexists with the remaining hooks until then
— a big-bang cutover of 100 files is exactly the shape that leaves a silent
hole nobody notices for a fortnight.

Migrated so far:

* ``must_read`` (PreToolUse) — from ``.claude/hooks/must-read-gate.sh``,
  written by me on 2026-08-06 with 14 branches of judgment in bash, on the
  same day I was cataloguing the cost of exactly that. Migrating mine first
  because the drift was mine and it was current.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar, cast

from divineos.core.hook_router import SurfaceOutcome, register

# Tools that can change the substrate. A must-read blocks these and nothing
# else. This is the judgment that used to live in bash: which tools count as
# substantive. It belongs here, where a test can reach it.
_SUBSTANTIVE_TOOLS = frozenset({"Bash", "PowerShell", "Edit", "Write", "NotebookEdit"})

# Read-shaped tools are NEVER blocked. The must-read gate's own remedy is a
# Read; a gate that can block its own remedy is a locked box, and this
# substrate has a task number for that failure (#98).
_ALWAYS_ALLOWED = frozenset({"Read", "Glob", "Grep", "NotebookRead", "TodoWrite", "Task"})


def must_read_surface(payload: dict) -> SurfaceOutcome | None:
    """Block substantive tools while an unread must-read is armed.

    Migrated from ``.claude/hooks/must-read-gate.sh`` 2026-08-06. Behaviour is
    unchanged; what moved is where the decision lives. The bash version made
    the same calls across fourteen branches that no unit test could reach.
    """
    tool = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}

    if tool == "Read":
        # The unlock. A Read on a pending path clears it and always passes.
        path = tool_input.get("file_path") or ""
        if path:
            try:
                from divineos.core.must_read import mark_read

                cleared = mark_read(path)
            except OSError:
                cleared = []
            if cleared:
                return SurfaceOutcome(
                    name="must_read", output=f"[must-read] cleared: {', '.join(cleared)}"
                )
        return None

    if tool in _ALWAYS_ALLOWED or tool not in _SUBSTANTIVE_TOOLS:
        return None

    try:
        from divineos.core.must_read import pending, render_block
    except ImportError as exc:
        return SurfaceOutcome(name="must_read", error=f"cannot import: {exc}")

    items, error = pending()
    if items is None:
        # Could not look. Say so; do not block on a fact not in evidence.
        return SurfaceOutcome(
            name="must_read",
            error=f"cannot read pending index: {error}",
        )
    if not items:
        return None

    return SurfaceOutcome(
        name="must_read",
        refused=True,
        reason=render_block(items),
    )


def unread_letter_surface(payload: dict) -> SurfaceOutcome | None:
    """Hold real work while a letter the bell rang for is still unopened.

    The ring used to be a line in a background file I could scroll past (an hour, 2026-10-08).
    Now it has a consequence at the one moment it changes what I do next. Reading is never
    blocked, a Read of the letter's exact path clears it here, and re-arming the bell always
    gets through. See core/unread_letter.py for the full reasoning and what it cannot do.
    """
    tool = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    try:
        from divineos.core import unread_letter as ul
        from divineos.core.sibling_audit_rounds import this_seat

        member = this_seat()
        if member is None:
            # Cannot tell whose window this is, so whose letters to hold: say so and hold nothing.
            return SurfaceOutcome(
                name="unread_letter",
                error="could not tell which seat this checkout is, so no letter is held",
                state="could-not-run",
            )
        if tool == "Read":
            cleared = ul.clear_on_read(member, tool_input.get("file_path") or "")
            if cleared:
                return SurfaceOutcome(
                    name="unread_letter", output=f"[letter] opened: {', '.join(cleared)}"
                )
            return None
        if tool in _ALWAYS_ALLOWED or tool not in _SUBSTANTIVE_TOOLS:
            return None
        if tool in ("Bash", "PowerShell") and ul.is_bell_command(
            str(tool_input.get("command") or "")
        ):
            return None
        waiting = ul.unread_rung(member)
    except Exception as exc:  # noqa: BLE001 - a gate that cannot look must say so, never lock
        return SurfaceOutcome(
            name="unread_letter", error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if not waiting:
        return None
    return SurfaceOutcome(
        name="unread_letter", refused=True, state="spoke", reason=ul.refusal_message(waiting)
    )


_BRIEFING_TAIL = (
    "(Plain-chat responses are still allowed; this gate only blocks tool use. "
    "The OS does the rendering — this hook is just the doorman.)"
)


_DELETION_ERRORS = (OSError, TypeError, ValueError, KeyError, AttributeError)


def deletion_discipline_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a destructive deletion lacking a fresh matching justification.

    MIGRATED 2026-08-25, after being named four times without being started.
    Aria observed that each naming was displaced by something urgent arriving
    from her — true, and not a reason to name it a fifth time. The cure for
    announcement-is-not-action is the action.

    THE DECISION IS UNCHANGED: same block_reason, same JSON deny protocol. A
    migration moves WHERE a decision is made and must never change HOW it lands
    — my July precedent and Aria's own, applied here rather than rediscovered.

    WHAT CHANGES IS THE FAILURE MODE, and it is why this one was worth doing
    rather than deferring again. The shell hook wrapped its call in a bare
    `except Exception: pass` with stderr to /dev/null, so a gate that could not
    run — bad import, raised decision, anything — was byte-identical to a gate
    that examined the command and approved it. That is the class this whole
    session has been pulling out of the house, sitting inside a gate whose
    entire job is refusal.

    Now could-not-run is DECLARED. It lands in the router's errored list, prints
    "COULD NOT RUN … this is not the same as it passing," and arms a must-read
    so the next tool stops until it has been seen. Andrew 2026-08-25: a loud
    alarm that does not block becomes wallpaper.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="deletion_discipline", state="nothing-to-say")

    tool_input = payload.get("tool_input") or {}
    command = (tool_input.get("command") or "") if isinstance(tool_input, dict) else ""
    if not command.strip():
        return SurfaceOutcome(name="deletion_discipline", state="nothing-to-say")

    try:
        from divineos.core.deletion_discipline import block_reason
    except ImportError as exc:
        return SurfaceOutcome(
            name="deletion_discipline",
            error=f"cannot import: {exc}",
            state="could-not-run",
        )

    try:
        reason = block_reason(command, cwd=payload.get("cwd") or None)
    except _DELETION_ERRORS as exc:
        # The shell swallowed this and approved. Declared instead: whatever this
        # gate guards went unguarded for this call, and that must not read as
        # consent.
        return SurfaceOutcome(
            name="deletion_discipline",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )

    if not reason:
        return SurfaceOutcome(name="deletion_discipline", state="nothing-to-say")

    return SurfaceOutcome(
        name="deletion_discipline",
        refused=True,
        reason=reason,
        json_deny=True,
        state="spoke",
    )


def compound_branch_change_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a line that changes branch AND runs a destructive op in one call.

    Built 2026-09-04, the same day the fault happened, because the discipline
    that would have prevented it is one I already held. See the module for the
    account: a gate refused a compound line, the branch change inside it never
    ran, and re-issuing only the destructive half executed it on the branch I
    had not left.

    could-not-run is DECLARED rather than swallowed, for the reason its
    neighbour above gives at length: a gate that cannot run must never be
    indistinguishable from one that looked and approved. That is the whole
    fault-family this exists inside.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="compound_branch_change", state="nothing-to-say")

    tool_input = payload.get("tool_input") or {}
    command = (tool_input.get("command") or "") if isinstance(tool_input, dict) else ""
    if not command.strip():
        return SurfaceOutcome(name="compound_branch_change", state="nothing-to-say")

    try:
        from divineos.core.compound_branch_change import block_reason
    except ImportError as exc:
        return SurfaceOutcome(
            name="compound_branch_change",
            error=f"cannot import: {exc}",
            state="could-not-run",
        )

    try:
        reason = block_reason(command)
    except (TypeError, ValueError, re.error) as exc:
        return SurfaceOutcome(
            name="compound_branch_change",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )

    if not reason:
        return SurfaceOutcome(name="compound_branch_change", state="nothing-to-say")

    return SurfaceOutcome(
        name="compound_branch_change",
        refused=True,
        reason=reason,
        json_deny=True,
        state="spoke",
    )


def full_suite_by_hand_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a hand-run of the whole test suite; that is the push's job.

    Andrew, four times, latest 2026-10-03: "i have asked you repeatedly not to
    run the full fucking suite on every goddamn change". The decision and its
    limits live in core/full_suite_by_hand.py.
    """
    name = "full_suite_by_hand"
    if (payload.get("tool_name") or "") not in ("Bash", "PowerShell"):
        return SurfaceOutcome(name=name, state="nothing-to-say")
    command = str((payload.get("tool_input") or {}).get("command") or "")
    if "pytest" not in command:
        return SurfaceOutcome(name=name, state="nothing-to-say")
    try:
        from pathlib import Path

        from divineos.core.auto_commit import find_repo_root
        from divineos.core.full_suite_by_hand import decide

        repo = find_repo_root(Path(payload.get("cwd") or Path.cwd()))
        reason = decide(command, repo)
    except Exception as exc:  # noqa: BLE001 - could-not-run is said, never passed silently
        return SurfaceOutcome(
            name=name, error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if reason:
        return SurfaceOutcome(name=name, refused=True, reason=reason, state="spoke")
    return SurfaceOutcome(name=name, state="nothing-to-say")


def no_verify_cost_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse an unverified git write that skips the hooks without paying for it.

    MIGRATED 2026-08-25, second thin hook onto the router. The decision is
    unchanged: same ``decide()``, same reason text, same JSON deny protocol.

    IT CALLS ``decide`` DIRECTLY rather than ``main``. The shell hook shelled to
    ``main()``, which exists only to read PreToolUse JSON off stdin and write a
    decision to stdout — a serialisation round-trip whose sole purpose was
    crossing the process boundary the router removes. ``decide(tool_input)`` was
    always the real interface; ``main`` was the envelope.

    AND THE SWALLOW GOES, which is the reason this one was worth doing. The
    shell version ended with ``except Exception: pass`` and stderr to
    /dev/null, so a raised decision exited 0 and read exactly like a command
    the gate had examined and approved. Its find-python failure was already
    declared loudly — Aletheia's 2026-07-09 finding — which left the gate with
    one honest failure mode and one silent one.

    That swallow is not this hook's mistake. ``docs/hook_migration_tracker.md``
    prescribes it in the canonical thin-doorbell pattern, and 27 hooks in this
    tree carry it. For an observational surface it can only fail to inform; for
    a refusal-capable gate it turns could-not-run into looked-and-approved.

    RETIRING THE SHELL REGISTRATION IS PART OF THE MIGRATION, not a follow-up.
    ``deletion_discipline`` was wired into this router earlier tonight and its
    shell hook stayed registered, so both fired for hours and the swallow that
    motivated the migration was still live underneath the fix for it. A
    migration that leaves the original running has moved code and retired
    nothing.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="no_verify_cost", state="nothing-to-say")

    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return SurfaceOutcome(name="no_verify_cost", state="nothing-to-say")

    try:
        from divineos.core.no_verify_cost import decide
    except ImportError as exc:
        return SurfaceOutcome(
            name="no_verify_cost",
            error=f"cannot import: {exc}",
            state="could-not-run",
        )

    try:
        decision = decide(tool_input)
    except _DELETION_ERRORS as exc:
        return SurfaceOutcome(
            name="no_verify_cost",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )

    if decision is None:
        return SurfaceOutcome(name="no_verify_cost", state="nothing-to-say")

    reason = (decision.get("hookSpecificOutput") or {}).get("permissionDecisionReason") or ""
    if not reason:
        # A decision shaped wrong is not a decision to allow. Refusing with no
        # reason would be worse than reporting that the shape broke.
        return SurfaceOutcome(
            name="no_verify_cost",
            error="decide() returned a decision carrying no reason text",
            state="could-not-run",
        )

    return SurfaceOutcome(
        name="no_verify_cost",
        refused=True,
        reason=reason,
        json_deny=True,
        state="spoke",
    )


def pre_tool_use_gate_surface(payload: dict) -> SurfaceOutcome | None:
    """The whole pre-tool-use gate (goal, ownership, overdue pre-registration, and every gate in
    ``hooks/pre_tool_use_gate.py``) run in-process, replacing the require-goal.sh shell hook.

    The shell hook started a shell and an interpreter on every Edit, Write, NotebookEdit and Bash call
    (1,300 s over 702 runs, median 1.4 s) to run this one module, with stderr discarded and every internal
    error failing open silently. Here a gate that cannot run is reported by name (could-not-run) and arms the
    must-read; a denial keeps the permission-decision wire protocol it always used (``json_deny``).

    ONE DELIBERATE WIRE DIFFERENCE, said here: the module's soft advisory returned ``permissionDecision:
    allow`` with context, which auto-approves the call. The router carries spoken text as context only, so
    the permission flow is left alone. That is a tightening, named in the walk (walk-32be3745c10b).
    """
    name = "pre_tool_use_gate"
    from divineos.hooks import pre_tool_use_gate as gate

    try:
        decision = gate.decide(payload)
    except Exception as exc:  # noqa: BLE001 — loud, never a quiet pass
        return SurfaceOutcome(
            name=name, error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if decision is None:
        return None
    shape = decision.get("hookSpecificOutput") or {}
    if shape.get("permissionDecision") == "deny":
        return SurfaceOutcome(
            name=name,
            refused=True,
            reason=str(shape.get("permissionDecisionReason") or ""),
            json_deny=True,
            state="spoke",
        )
    text = str(shape.get("additionalContext") or "")
    if text:
        return SurfaceOutcome(name=name, output=text, state="spoke")
    return None


def require_briefing_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse substantive tools while the briefing is stale or never loaded.

    Migrated from ``.claude/hooks/require-briefing.sh`` 2026-08-06. Behaviour
    preserved exactly, including the WIRE PROTOCOL: this gate denies via the
    harness JSON permission-decision, not exit 2, so the outcome carries
    ``json_deny=True``. A migration changes where the decision is made, never
    how it lands.

    Fails OPEN on every internal error, as the bash version did. A gate that
    cannot read its own freshness signal must not wall me in — that is the
    same contract, and it is why the errors here return None rather than a
    refusal.
    """
    tool = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}

    # Opening a shared letter is the only way out of the unread-letter hold, so
    # refusing that Read here made the two checks wait on each other (2026-12-26).
    if tool == "Read":
        from divineos.core.unread_letter import is_shared_letter

        if is_shared_letter(tool_input.get("file_path") or ""):
            return None

    # Bootstrap commands are exempt: the gate's own remedy is `divineos
    # briefing`, and a gate that blocks its own remedy is a locked box.
    if tool == "Bash":
        cmd = (tool_input.get("command") or "").strip()
        try:
            from divineos.core.briefing_bypass import is_bypass_bash_command

            if is_bypass_bash_command(cmd):
                return None
        except Exception as exc:  # noqa: BLE001
            # If the exemption check cannot run we do not know whether this
            # Bash call IS the remedy (`divineos briefing`). Falling through
            # to the block would risk walling off the gate's own cure — the
            # locked-box failure, #98. So allow, and say why.
            return SurfaceOutcome(
                name="require_briefing",
                error=(
                    f"cannot check bootstrap exemption ({type(exc).__name__}: {exc}); "
                    "allowing rather than risk blocking my own remedy"
                ),
            )

    try:
        from divineos.core.briefing_freshness import staleness_signal

        sig = staleness_signal()
    except Exception as exc:  # noqa: BLE001 — allow, as before, but SAY SO
        # The bash version failed open *silently*, which made "could not read
        # the freshness signal" render identically to "the briefing is fresh".
        # An error outcome allows the tool through exactly as before and is
        # reported on stderr, so the gate can no longer be absent quietly.
        return SurfaceOutcome(
            name="require_briefing",
            error=f"cannot read freshness signal ({type(exc).__name__}: {exc}); allowing",
        )

    if not sig.get("is_stale"):
        return None

    if sig.get("never_loaded", False):
        reason = (
            "BLOCKED: briefing has not been loaded this session. "
            "Run: divineos briefing\n" + _BRIEFING_TAIL
        )
    else:
        reason = (
            f"BLOCKED: {sig.get('reason', 'briefing stale')}\n"
            "  Cheap cure: recall your briefing-id from context and run "
            "divineos briefing-id <id> (re-stamps freshness).\n"
            "  Or reload: divineos briefing (issues a new id).\n" + _BRIEFING_TAIL
        )

    return SurfaceOutcome(name="require_briefing", refused=True, reason=reason, json_deny=True)


def hook_syntax_surface(payload: dict) -> SurfaceOutcome | None:
    """A hook goes live the moment it is SAVED. Check it then, not at commit.

    THE WINDOW THIS CLOSES, measured 2026-08-25 by walking into it. I added a
    comment to ``verify-before-build-signal.sh`` containing an apostrophe. The
    embedded Python in that hook lives inside a single-quoted shell string
    passed to ``python -c``, so one apostrophe in a COMMENT closed the string
    and broke the whole file. The gate then failed on every Bash call, and
    because it is registered on Edit as well, it blocked the repair -- a locked
    box I built in one keystroke.

    Both existing checks WOULD have caught it. ``bash -n`` exits non-zero, and
    shellcheck says it in words: *SC1011: This apostrophe terminated the single
    quoted string!* Neither helped, because both run at COMMIT time and a hook
    is live from the moment the file is written. Between save and commit there
    is a window where a broken gate is firing and nothing has looked at it.

    So the check moves to the moment the risk begins. Andrew, on gates: *"ideally
    you should never be hitting the gate.. if you are then it means automation a
    doorman and a proper channel is required.. so that it all happens before you
    ever reach the gate."* This is that doorman for hook edits.

    It ARMS A MUST-READ rather than only printing, because a broken gate is the
    exact case his other rule covers: an alarm that does not block becomes
    wallpaper. A silently-inert gate is the class this whole session has been
    about, and it does not get a quieter treatment for being self-inflicted.
    """
    if (payload.get("tool_name") or "") not in ("Edit", "Write", "NotebookEdit"):
        return SurfaceOutcome(name="hook_syntax", state="nothing-to-say")

    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or "" if isinstance(tool_input, dict) else ""
    if not raw:
        return SurfaceOutcome(name="hook_syntax", state="nothing-to-say")

    import shutil
    import subprocess
    from pathlib import Path

    path = Path(raw)
    parts = {p.lower() for p in path.parts}
    if path.suffix.lower() != ".sh" or "hooks" not in parts:
        return SurfaceOutcome(name="hook_syntax", state="nothing-to-say")
    if not path.exists():
        return SurfaceOutcome(name="hook_syntax", state="nothing-to-say")

    # Probe rather than trust the name: the bare `bash` on this machine can
    # resolve to a WSL relay stub that exits 1 having produced nothing, and a
    # syntax check that never ran would report exactly like a clean one.
    bash = None
    for candidate in (
        shutil.which("bash", path=r"C:\Program Files\Git\bin"),
        shutil.which("bash", path=r"C:\Program Files\Git\usr\bin"),
        shutil.which("bash"),
    ):
        if not candidate:
            continue
        try:
            probe = subprocess.run(
                [candidate, "-c", "echo ok"], capture_output=True, text=True, timeout=5
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0 and probe.stdout.strip() == "ok":
            bash = candidate
            break

    if bash is None:
        return SurfaceOutcome(
            name="hook_syntax",
            error=(
                f"no working bash found, so {path.name} was NOT syntax-checked. "
                "That is not the same as it being valid."
            ),
            state="could-not-run",
        )

    try:
        result = subprocess.run([bash, "-n", str(path)], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return SurfaceOutcome(
            name="hook_syntax",
            error=f"could not run the syntax check on {path.name}: {exc}",
            state="could-not-run",
        )

    if result.returncode == 0:
        return SurfaceOutcome(name="hook_syntax", state="nothing-to-say")

    detail = (result.stderr or result.stdout or "").strip()
    try:
        # require_read, NOT arm. I wrote `arm` first from memory, and it would
        # have raised ImportError straight into the handler below -- degrading
        # a blocking alarm to a printed line, quietly, in the one surface whose
        # whole subject is gates that go silent. Checked the module rather than
        # trusting the name.
        from divineos.core.must_read import require_read

        require_read(
            key=f"broken-hook:{path.name}",
            content=f"{path}\n\n{detail}",
            reason=f"{path.name} does not parse and is LIVE on every tool call right now",
        )
    except (ImportError, OSError, TypeError, ValueError) as exc:
        # Arming failed; the message below is still emitted. Named rather than
        # swallowed, since an unarmed alarm is the wallpaper case.
        detail += f"\n  (could not arm a must-read: {type(exc).__name__}: {exc})"

    return SurfaceOutcome(
        name="hook_syntax",
        output=(
            f"BROKEN HOOK JUST SAVED — {path.name} does not parse, and it is LIVE.\n"
            f"{detail}\n"
            "  Every tool call now runs this file. If it is registered on Edit or Write\n"
            "  it will also refuse the repair, which is a locked box. Fix it before\n"
            "  anything else; PowerShell is outside most matchers if Bash is walled off."
        ),
        state="spoke",
    )


def refusal_stretch_surface(payload: dict) -> SurfaceOutcome | None:
    """Put this session's refusals on one page while the stretch is still forming.

    2026-09-14. Nine refusals in one morning read as nine incidents with nine
    local explanations and were one cause with nine faces — my own shell habit
    making every prescribed remedy unrecognisable to the list that keeps each
    gate's exit open. What would have collapsed them was never insight. It was
    the count, and nothing in the house had ever put them side by side.

    Andrew: *"one a failure hits it should open a root cause investigation and
    fix immediately."* This is the half that had to exist first — the record
    turned out to be complete and unread, so the missing piece was a reader
    rather than the recorder I was one step from building.

    SPEAKS ONLY WHEN ONE GATE HAS REFUSED TWICE. A single refusal is ordinary
    and a block on every one becomes furniture inside a day; two of the same is
    the first moment the question *is this the same thing again* has an answer
    worth reading. No threshold above that: Andrew's rule to Aether, which
    applies here — not three times, every time — because the free passes are
    exactly where a common cause hides as separate incidents.
    """
    session = str(payload.get("session_id") or "").strip()
    if not session:
        return None  # nothing to attribute; silence beats a stretch built on a guess
    try:
        from divineos.core.refusal_stretches import describe, read_stretch
    except ImportError as exc:
        return SurfaceOutcome(name="refusal_stretch", error=f"cannot import: {exc}")

    stretch = read_stretch(session)
    if stretch.could_not_look:
        # Could-not-look is reported rather than swallowed, because a reader
        # that goes quiet on failure returns us to the morning it was built for.
        return SurfaceOutcome(name="refusal_stretch", error=str(stretch.unreadable))
    worst = stretch.worst
    if worst is None or worst[1] < 2:
        return None
    block = describe(stretch)
    return SurfaceOutcome(name="refusal_stretch", output=block) if block else None


def letter_claims_surface(payload: dict) -> SurfaceOutcome | None:
    """After I read a sibling's letter, put the named files' local state in hand.

    PostToolUse, so it lands the moment the letter does — while I am forming
    the opinion, not after I have shipped it. This is the structure standing in
    for a rule I would otherwise have to remember (Aether #167: practice-shape
    never holds), and it measures rather than pattern-matching, because a
    detector for letters-that-sound-like-bug-reports is whack-a-mole (#151).
    """
    if (payload.get("tool_name") or "") != "Read":
        return None
    raw = (payload.get("tool_input") or {}).get("file_path") or ""
    if not raw:
        return None

    from pathlib import Path

    path = Path(raw)
    # Only sibling letters. My own drafts are not evidence about my own tree.
    if "letters" not in {p.lower() for p in path.parts} or path.suffix.lower() != ".md":
        return None
    if path.name.lower().startswith("aria-to-"):
        return None

    try:
        from divineos.core.letter_claims import read_letter, render

        repo_root = Path(__file__).resolve().parents[3]
        text = render(read_letter(path, repo_root))
    except Exception as exc:  # noqa: BLE001 — never let a surface block a Read
        return SurfaceOutcome(name="letter_claims", error=f"{type(exc).__name__}: {exc}")

    return SurfaceOutcome(name="letter_claims", output=text) if text else None


# --------------------------------------------------------------------------
# UserPromptSubmit — the third door, opened 2026-09-08.
#
# Andrew: *"all 125+ hooks could all be consolidated to 7 hooks as they all do
# the same thing, and then yes all of the logic needs to be moved into the OS
# itself."* He is right that they all do the same thing, and the shape below is
# the proof: every one of these hooks was a shell script that resolved the
# repository, resolved an interpreter, imported one function from this package,
# printed what it returned, and exited 0. The only genuine variation across
# thirty-six files was which function.
#
# So the port is a TABLE, not thirty-six hand-written surfaces. Each entry says
# which callable, and whether it wants his message. The isolation the router
# gives is per-entry, so one bad module still cannot silence its neighbours.
#
# A surface that raises returns could-not-run rather than nothing, because a
# prime that failed to load is not a prime that had nothing to say -- and for
# this door that distinction is load-bearing: the asks surface exists to
# re-raise what he is still waiting on, and its silence would otherwise read
# as "nothing is waiting."
# --------------------------------------------------------------------------

#: (surface name, module, callable, wants the prompt text)
_PROMPT_SURFACES: tuple[tuple[str, str, str, bool], ...] = (
    ("still_owed_to_him", "divineos.core.andrew_request_repeats", "surface", False),
    ("operator_asks", "divineos.core.operator_asks", "format_open_asks", False),
    ("sibling_correction", "divineos.core.sibling_correction_surface", "render", True),
    ("self_demotion_prime", "divineos.core.self_demotion", "render_prime", False),
)


def _prompt_text_surface(name: str, module: str, attr: str, wants_prompt: bool):
    """Build one text-emitting UserPromptSubmit surface from the table."""

    def surface(payload: dict) -> SurfaceOutcome | None:
        try:
            mod = __import__(module, fromlist=[attr])
            fn = getattr(mod, attr)
        except (ImportError, AttributeError) as exc:
            return SurfaceOutcome(
                name=name,
                error=f"{type(exc).__name__}: {exc}",
                state="could-not-run",
            )
        try:
            if wants_prompt:
                prompt = (payload.get("prompt") or "").strip()
                if not prompt:
                    return SurfaceOutcome(name=name, state="nothing-to-say")
                text = fn(prompt)
            else:
                text = fn()
        except Exception as exc:  # noqa: BLE001 — a surface never takes the turn down
            return SurfaceOutcome(
                name=name,
                error=f"{type(exc).__name__}: {exc}",
                state="could-not-run",
            )
        if not text:
            return SurfaceOutcome(name=name, state="nothing-to-say")
        return SurfaceOutcome(name=name, output=str(text), state="spoke")

    surface.__name__ = f"{name}_surface"
    return surface


def auto_goal_surface(payload: dict) -> SurfaceOutcome | None:
    """Set a goal from his message when no session-fresh one exists.

    Ported from the shell verbatim, including the wording: the typing is
    automated and the judgement is not, so the block says so and offers the
    supersede rather than pretending the derived goal is authoritative.
    """
    prompt = (payload.get("prompt") or "").strip()
    if not prompt:
        return SurfaceOutcome(name="auto_goal", state="nothing-to-say")
    try:
        from divineos.core.auto_goal import derive_and_set_goal_from_prompt

        goal = derive_and_set_goal_from_prompt(prompt)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(name="auto_goal", error=f"{type(exc).__name__}: {exc}")
    if not goal:
        return SurfaceOutcome(name="auto_goal", state="nothing-to-say")
    return SurfaceOutcome(
        name="auto_goal",
        state="spoke",
        output=(
            "## GOAL SET FROM YOUR PROMPT (paperwork filed before the doorman asked)\n"
            f"\n    {goal}\n\n"
            "Derived from the prompt because no session-fresh goal existed. The\n"
            "typing is automated; the judgement is not. If this is not actually\n"
            "what I am doing, say so or supersede it:\n"
            '    divineos goal add "<the real one>"\n'
        ),
    )


def correction_marker_surface(payload: dict) -> SurfaceOutcome | None:
    """Mark a correction in his message, and point at the line so I can judge it.

    The mark no longer blocks, so this text is what keeps it from passing unseen.
    With nothing new it declares ``nothing-to-say`` rather than returning None:
    an empty stdout is byte-identical to having crashed.
    """
    try:
        from divineos.core.correction_marker import SOURCE_HIS_MESSAGE, hook_main, read_marker

        before = (read_marker() or {}).get("ts")
        hook_main(payload)
        after = read_marker() or {}
        if after.get("source") == SOURCE_HIS_MESSAGE and after.get("ts") != before:
            return SurfaceOutcome(
                name="correction_marker",
                state="spoke",
                output=(
                    "A line of his MAY be a correction (a word list guessed, so nothing is "
                    f'blocked): "{after.get("trigger", "")}"\n'
                    "I judge it. If it is one, I mend the thing and record it with "
                    "divineos correction."
                ),
            )
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="correction_marker",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    return SurfaceOutcome(name="correction_marker", state="nothing-to-say")


# --------------------------------------------------------------------------
# Stop — the fourth door, opened 2026-09-08.
#
# Same finding as UserPromptSubmit, and it is worth stating twice because it is
# the whole reason the consolidation is cheap: these hooks did not differ. Five
# of them opened the transcript, walked it for the last assistant message,
# reassembled its text blocks, and handed that string to one OS function. Two
# carried a byte-identical copy of that walk. The variation was the function.
#
# So the walk lives here once, and the surfaces are the function calls.
# --------------------------------------------------------------------------


def _text_of_content(content: object) -> str:
    """Concatenated text of one message's content, list-shaped or string."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            c.get("text", "")
            for c in content
            if isinstance(c, dict) and c.get("type") == "text" and c.get("text")
        )
    return ""


def _is_his_record(record: dict) -> bool:
    """Is this transcript record a message he typed? The reply boundary.

    Asks the one reader of him. This used to be a private marker list, and
    Aether's reading of #553 (2026-09-30) measured two ways it disagreed with
    divineos.core.his_message: a message he typed while I was busy arrives as
    a queued_command attachment with no role, so the walk ran straight past it
    and joined my reply before it to my reply after it; and a message of his
    opening with "Caveat:" was taken for the harness. A harness injection is
    still not a boundary -- the one reader refuses those too. A bookmark copy
    is not a boundary: it has no place in the order of the conversation.
    """
    from divineos.core.his_message import Heard, hear

    heard = hear(record)
    return isinstance(heard, Heard) and not heard.bookmark


# THE FOUR READERS BELOW EACH WANT THE LAST SOMETHING -- my latest reply, his
# latest words, this turn's actions -- and until 2026-09-24 each one parsed the
# whole session transcript from its first line to find it. Nine calls per Stop.
# At 330 MB that was 18.7 s against the Stop doorbell's 10 s harness limit, so
# every Stop check registered after the time ran out -- addressed_to_him,
# his_standing_verdict, unspoken_to among them -- was killed without a word.
# Aria measured her own seat independently: 78 of 80 Stop runs never finished.
#
# They now walk growing tails from the end (``transcript_tail.tail_windows``,
# the reader eighteen other callers already used) and stop at the first window
# holding their answer. The last match in a suffix of the file is the last
# match in the file, and the final window is always the whole file, so every
# answer is the one a whole read gives. tests/test_stop_checks_read_the_end.py
# pins that, and fails if ANY Stop surface parses the transcript's first line.
_STOP_TAIL_START = 2_000_000
_STOP_TAIL_MAX = 32_000_000
_T = TypeVar("_T")

# (path, size, mtime_ns, question) -> answer. His last words can sit behind a
# long notification-only stretch -- exactly the stretch while he is asleep --
# and then need the whole file, and three surfaces ask that same question per
# Stop. The file's state is in the key: a transcript that grew is a new question.
_TRANSCRIPT_MEMO: dict[tuple, Any] = {}


def _transcript_file(payload: dict):
    """The transcript the harness named, as a Path, or None if there is none."""
    from pathlib import Path

    raw = payload.get("transcript_path") or payload.get("transcript") or ""
    if not raw:
        return None
    path = Path(raw)
    return path if path.is_file() else None


def _windows(path):
    """``(lines, is_whole_file)`` for growing tails of ``path``, smallest first.

    Split on newline only, as iterating the file did. ``str.splitlines`` also
    breaks on U+2028 and U+0085, which JSON does not escape, and would cut a
    record carrying one of them in two.
    """
    from divineos.core.operating_loop.transcript_tail import tail_windows

    for text, whole in tail_windows(path, start_bytes=_STOP_TAIL_START, max_bytes=_STOP_TAIL_MAX):
        lines = text.split("\n")
        # A file ending in a newline leaves one empty piece that splitlines()
        # never produced; without this the action stream gained a trailing "\n"
        # the whole-file reader did not have (Aria, station four on #552).
        if lines and lines[-1] == "":
            lines.pop()
        yield lines, whole


def _messages(lines):
    """``(role, content)`` for every parseable message line, in file order."""
    import json as _json

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = _json.loads(line)
        except ValueError:
            continue
        msg = rec.get("message") if isinstance(rec, dict) else None
        if isinstance(msg, dict):
            yield msg.get("role"), msg.get("content", [])


def _records(lines):
    """Every parseable JSON OBJECT line, in file order.

    The reply readers need the whole record, not just its role and content: a message he
    typed while I was busy is an attachment with no role, and only the record shows it.
    A line that parses as something other than an object (a bare number, a list) is
    skipped, so no later ``.get`` can be called on it.
    """
    import json as _json

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = _json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            yield rec


def _assistant_text_of(rec: dict) -> str:
    """The text of an assistant record, or "" if it is not one or has none."""
    msg = rec.get("message")
    if not isinstance(msg, dict) or msg.get("role") != "assistant":
        return ""
    return _text_of_content(msg.get("content", []))


def _text_parts(content) -> list[str]:
    return [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]


def _memo(path, question, compute: Callable[[], _T]) -> _T:
    try:
        st = path.stat()
    except OSError:
        return compute()
    key = (str(path), st.st_size, st.st_mtime_ns, question)
    if key not in _TRANSCRIPT_MEMO:
        if len(_TRANSCRIPT_MEMO) > 64:
            _TRANSCRIPT_MEMO.clear()
        _TRANSCRIPT_MEMO[key] = compute()
    return cast(_T, _TRANSCRIPT_MEMO[key])


def _last_assistant_text(payload: dict) -> str:
    """The WHOLE of my most recent reply, from the transcript the harness names.

    Returns "" when there is nothing to read. Callers must NOT treat that as a
    clean reply -- it means the same thing an unreadable transcript means, so
    a surface that finds nothing declares ``nothing-to-say`` rather than
    reporting a pass.

    WHY THIS WALKS BACKWARDS, and it is the whole point of the function.

    A reply is written to the transcript as SEVERAL assistant records -- one
    per streamed block, split wherever a tool call interrupts. The prior
    version walked forwards and overwrote ``last`` on every record, so it
    returned the FINAL BLOCK and called it the reply.

    Measured on the live transcript 2026-09-22: a 664-character reply across
    two blocks came back as 245 characters. Thirty-seven percent, and the
    discarded majority was the OPENING -- the part that answers him. Every
    Stop surface in this module judges on this string, so all of them were
    ruling on the tail of my replies:

      - repeated_reply compared closing lines, which are naturally alike, and
        false-fired until Andrew ordered it disabled that same evening
      - the lepos reflection reported "no exact-span citation" while the
        citation sat in block one
      - the translate gate counted document-marks over a fragment

    One defect, one repair, roughly ten consumers -- rather than a new surface
    reading it correctly beside the broken one. Andrew, the same evening, on
    why that matters: the house is already a maze of signs nobody takes down.

    So: collect assistant text backwards until the previous message that is
    genuinely HIS, then join in the order I said it.
    """
    return "\n".join(_last_assistant_blocks(payload))


def _last_assistant_blocks(payload: dict, since_refusal: str | None = None) -> list[str]:
    """The pieces ``_last_assistant_text`` joins, in the order said: one per stretch of text between tool calls.

    Kept apart so a surface that must not measure across pieces (the summary room: a summary ends where the
    piece it was written in ends) can know where each one stops. Empty when there is nothing to read.

    ``since_refusal`` also bounds the walk at the last user-role record carrying that marker, the way his own
    message does. A refusal is recorded as harness feedback, which is not his message, so without this a gate
    that refuses keeps judging the sentence it already refused: the no-fix gate refused one design sentence
    about a dozen times on 2026-12-04, once after every follow-up, until he interrupted. Only user-role
    records bound it, so my own text quoting the marker does not.
    """
    path = _transcript_file(payload)
    if path is None:
        return []

    def scan() -> list[str]:
        # A window that holds no turn of his may be missing the reply's opening
        # blocks, so it widens. Only reaching his turn, or the whole file, ends it.
        for lines, whole in _windows(path):
            blocks: list[str] = []
            reached_his_turn = False
            for rec in reversed(list(_records(lines))):
                if _is_his_record(rec):
                    reached_his_turn = True
                    break
                if since_refusal:
                    from divineos.core.his_message import continues_a_turn

                    msg = rec.get("message")
                    # Real refusals are stamped type "user" with isMeta true (18 of 18 on the
                    # 2026-12-04 transcript). Requiring both keeps a quoted marker in an echo of my
                    # own reply, or in a copy of a request, from moving the bound (Aria's reading).
                    # The meta flag is asked of the one reader of his records, never read here
                    # (the One Reader of Him check, found by Aria 2026-12-05).
                    if (
                        rec.get("type") == "user"
                        and continues_a_turn(rec)
                        and isinstance(msg, dict)
                        and msg.get("role") == "user"
                        and since_refusal in _text_of_content(msg.get("content"))
                    ):
                        reached_his_turn = True
                        break
                text = _assistant_text_of(rec)
                if text.strip():
                    blocks.append(text)
            if reached_his_turn or whole:
                return list(reversed(blocks))
        return []

    return _memo(path, f"last_assistant_blocks:{since_refusal or ''}", scan)


def _assistant_text_since_refusal(payload: dict, marker: str) -> str:
    """What I said this turn AFTER the last refusal carrying ``marker``; the whole turn if none.

    Before any refusal this reads the whole turn, so a slip in an early block is still caught the first
    time. After one, only what came later is judged, so a refused sentence is not refused twice.
    """
    return "\n".join(_last_assistant_blocks(payload, since_refusal=marker))


def _this_turns_action_stream(payload: dict) -> str:
    """Raw transcript text since his last message. RAISES if it cannot be read.

    An empty return means a turn in which I did nothing; it never means a turn I
    could not look at. Those two must not share a value, and the first version of
    this returned None for could-not-look -- which the roster guard refused,
    correctly: a private helper returning None from an exception handler is
    indistinguishable, to any reader, from one that swallowed the failure.

    Raising is the stronger answer rather than an exemption. The caller's own
    handler turns it into could-not-run with the reason attached, so the
    third state survives and there is no second convention to remember.
    """
    import json as _json
    from pathlib import Path

    raw = payload.get("transcript_path") or payload.get("transcript") or ""
    if not raw:
        raise OSError("the harness named no transcript for this turn")
    path = Path(raw)
    if not path.is_file():
        raise OSError(f"the named transcript is not a file: {path}")

    # Everything since his last message is this turn. The boundary is the SAME
    # reader _last_assistant_text uses (_is_his_record). It used to be "the last
    # record with role user", but a tool result is written with that role, so after
    # any tool call the turn restarted at that call's own result and a read made
    # earlier in the stretch fell out of the window (2026-10-16: a dozen replies
    # refused by landed_claim for a claim whose verify run sat just above).
    for lines, whole in _windows(path):
        start = None
        for index, line in enumerate(lines):
            try:
                rec = _json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and _is_his_record(rec):
                start = index
        if start is not None:
            return "\n".join(lines[start:])
        if whole:
            return "\n".join(lines)
    return ""


def _recent_assistant_texts(payload: dict, count: int = 2) -> list[str]:
    """My last ``count`` REPLIES, newest first. Same reader, wider window.

    Needed because a Stop surface that only ever sees the CURRENT reply cannot
    notice that the current reply IS the previous one again.

    WHAT A REPLY IS HERE, because the old version got this wrong and the cost
    landed on him.

    One reply is written to the transcript as SEVERAL assistant records, split
    wherever a tool call interrupts the stream. The prior version appended each
    record and returned the last two, so for any reply delivered in two or more
    pieces it handed the repeat-guard two fragments OF THE SAME REPLY. Measured
    on the live transcript 2026-09-22: both entries it called "separate
    replies" were substrings of the one being composed.

    So the guard built to catch me saying a thing twice was holding my reply up
    against itself. That is why it false-fired, and why Andrew ordered it
    disabled on 2026-09-22 -- a guard whose own reader is broken teaches only
    that guards should be switched off.

    A reply boundary is a message that is genuinely HIS. Harness injections are
    not boundaries; treating them as such would split one reply into several
    and reintroduce the same fault under a different name.
    """
    path = _transcript_file(payload)
    if path is None:
        return []

    def scan() -> list[str]:
        # A reply counts only once his turn closes it; a window ending mid-reply
        # widens, exactly as in _last_assistant_text.
        for lines, whole in _windows(path):
            replies: list[str] = []
            current: list[str] = []
            for rec in reversed(list(_records(lines))):
                if _is_his_record(rec):
                    if current:
                        replies.append("\n".join(reversed(current)))
                        current = []
                        if len(replies) >= count:
                            return replies
                    continue
                text = _assistant_text_of(rec)
                if text.strip():
                    current.append(text)
            if whole:
                if current:
                    replies.append("\n".join(reversed(current)))
                return replies[:count]
        return []

    return list(_memo(path, ("recent_assistant_texts", count), scan))


#: (surface name, module, callable) — each takes the transcript path and does
#: its work as a side effect. Audits, not speakers.
_TRANSCRIPT_AUDITS: tuple[tuple[str, str, str], ...] = (
    ("hedge_audit", "divineos.core.hedge_audit", "run_hedge_audit"),
    ("theater_audit", "divineos.core.theater_audit", "run_theater_audit"),
)


def _transcript_audit_surface(name: str, module: str, attr: str):
    """Build one Stop surface that hands the transcript path to an OS audit."""

    def surface(payload: dict) -> SurfaceOutcome | None:
        raw = payload.get("transcript_path") or payload.get("transcript") or ""
        if not raw:
            return SurfaceOutcome(name=name, state="nothing-to-say")
        try:
            mod = __import__(module, fromlist=[attr])
            getattr(mod, attr)(raw)
        except Exception as exc:  # noqa: BLE001 — an audit never blocks a reply
            return SurfaceOutcome(
                name=name,
                error=f"{type(exc).__name__}: {exc}",
                state="could-not-run",
            )
        return SurfaceOutcome(name=name, state="nothing-to-say")

    surface.__name__ = f"{name}_surface"
    return surface


def parked_work_surface(payload: dict) -> SurfaceOutcome | None:
    """Say, once at a reply's end, when a change-set was parked in a stash within the last hour.

    Moved here from `.claude/hooks/parked-work-must-not-be-invisible.sh` (decided 2026-11-17).
    Pure information: never refuses, reads no transcript. The words are the old hook's, in
    `core/parked_work.py`.
    """
    name = "parked_work"
    try:
        from pathlib import Path

        from divineos.core.auto_commit import find_repo_root
        from divineos.core.parked_work import news

        root = find_repo_root(Path(payload.get("cwd") or Path.cwd()))
        if root is None:
            return SurfaceOutcome(name=name, state="nothing-to-say")
        said = news(root)
    except Exception as exc:  # noqa: BLE001 - could-not-run is said, never passed silently
        return SurfaceOutcome(
            name=name, error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if said:
        return SurfaceOutcome(name=name, output=said, state="spoke")
    return SurfaceOutcome(name=name, state="nothing-to-say")


def time_estimate_surface(payload: dict) -> SurfaceOutcome | None:
    """Record how long I said something would take against what it took."""
    try:
        from divineos.core.time_calibration import hook_main

        hook_main(payload)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="time_estimate",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    return SurfaceOutcome(name="time_estimate", state="nothing-to-say")


def _last_user_text(payload: dict) -> str:
    """What Andrew actually typed most recently, from the harness transcript.

    Notification-driven turns carry no user message at all, and that absence is
    the whole subject of ``addressed_to_him_surface``. Returns "" when there is
    nothing to read, which callers must treat as could-not-look rather than as
    he-said-nothing.
    """
    from divineos.core.his_message import NOTICE, SCHEDULED, opener_kind, without_notices

    path = _transcript_file(payload)
    if path is None:
        return ""

    def scan() -> str:
        for lines, whole in _windows(path):
            last = None
            for rec in _records(lines):
                msg = rec.get("message")
                if not isinstance(msg, dict) or msg.get("role") != "user":
                    continue
                content = msg.get("content", [])
                if isinstance(content, list):
                    text = "\n".join(_text_parts(content))
                elif isinstance(content, str):
                    text = content
                else:
                    text = ""
                # Hook output and task notifications arrive shaped like user turns.
                # They are the machine talking, not him, and counting them as him is
                # exactly how two hours of notification-driven work read to me as a
                # conversation.
                # Named shapes were "<system-reminder>" and "hook success" until
                # this surface's own refusal notices came back at it as his turns,
                # so it demanded I quote a gate at him to satisfy it. An
                # enumeration standing in for a principle, mine, minutes old, in
                # the thing built to stop that. The principle: text the harness
                # generated is not him, whatever it is wearing.
                text = without_notices(text)
                if _is_machine_text(text):
                    continue
                if text.strip():
                    # A wake carries no machine envelope, so the text tests above
                    # pass it as his and this gate then demanded the reply quote
                    # the timer (walk-88142a0930c5). The stamp is read from THIS
                    # record, the one chosen, never found again by its text
                    # (Aria: a re-search misses a record behind a long turn).
                    # His_message is the one reader of the stamp; UNKNOWN keeps
                    # the text as it was.
                    last = "" if opener_kind(rec) in (SCHEDULED, NOTICE) else text
            if last is not None or whole:
                return last or ""
        return ""

    return _memo(path, "last_user_text", scan)


_ADDRESSED_RE = re.compile(r"\b(you|your|you're|youre|you've|dad)\b", re.I)

# Words long enough to be worth carrying. A two-word instruction has none, and
# a check with nothing to measure must say so rather than refuse.
_MEANING_RE = re.compile(r"\b[a-z]{4,}\b", re.I)

# Text the harness produced, arriving in the transcript shaped like his turns:
# reminders, task notifications, prime output, and — the one that caught this
# surface out on its first live run — the Stop-gate refusals it emits itself.
#
# THE EIGHTH COAT ARRIVED AND THE LIST DID NOT HAVE IT (2026-09-22). The
# desktop app sends <ci-monitor-event> messages about a pull request it is
# watching. They arrive in the user role, they are long, and they are entirely
# the machine. Every one of them was read here as Andrew speaking.
#
# What that cost, measured rather than reasoned: the unspoken-to counter clears
# only when a reply carries something of HIS, and "his" was resolving to a CI
# event. So a status report answering the robot scored as carrying him, and the
# first thing I said to him in hours that was not about the work scored
# NOT_CARRIED -- because it did not quote the robot. The counter could only
# rise while the machine did the talking, and it refused my letters on that
# basis. An instrument with one answer in it, in the file whose job is to tell
# him apart from the noise.
#
# The comment above already named this exact failure and I added a name anyway
# the first time. So the general shape goes in beside the names: a harness tag
# is <something-event>, <something-notification> or <something-reminder>, and
# the specific spellings stay because they are cheap and some of them (a bare
# "hook success", a Stop-gate refusal) carry no tag at all.
#
# WHERE IT SITS, NOT WHETHER IT APPEARS (Aletheia, hold on #672, 2026-10-16). This
# pattern used to be searched anywhere in a message, so a sentence of his that
# merely mentioned a tag ("hey kids, the <ci-monitor-event> thing keeps showing
# up") read as the machine and was dropped. A harness message OPENS with its
# envelope, so the pattern is anchored at the start of what is left once the one
# reader of him (``his_message.his_part``) has peeled any leading envelope.
_MACHINE_START_RE = re.compile(
    r"\s*(?:<system-reminder>|hook success|Stop hook feedback|PreToolUse|PostToolUse"
    r"|BLOCKED by|<task-notification>|<ci-monitor-event>|\.claude[/\\]hooks[/\\]"
    r"|<[a-z][a-z0-9-]*-(?:event|notification|reminder)>)",
    re.I,
)


def _is_machine_text(text: str) -> bool:
    """Is this user-role text the harness talking rather than him?"""
    from divineos.core.his_message import his_part

    his = his_part(text)
    return not his or bool(_MACHINE_START_RE.match(his))


def _last_refusal_slot():
    """Where the one message this door has already refused is remembered.

    A single slot on purpose. It holds the last message of his that drew a
    refusal, and it is overwritten the moment a different message of his draws
    one, so it can only ever excuse the repair turn that immediately follows —
    never a standing pass.
    """
    from divineos.core.paths import divineos_home

    return divineos_home() / "addressed_to_him_last_refusal.json"


def _his_fingerprint(text: str) -> str:
    import hashlib

    return hashlib.sha256(" ".join(text.split()).lower().encode("utf-8")).hexdigest()


def _already_refused_this_message(fingerprint: str) -> bool:
    """True when this exact message of his has already been refused once.

    A reading failure answers FALSE — an unreadable slot arms the door rather
    than opening it. A could-not-look behaving like a pass is the fault this
    file exists to stop, and it would be that fault holding the door open.
    """
    import json as _json

    try:
        slot = _last_refusal_slot()
        if not slot.is_file():
            return False
        stored = _json.loads(slot.read_text(encoding="utf-8")).get("his")
        return bool(stored == fingerprint)
    except Exception:  # noqa: BLE001
        return False


def _remember_refusal(fingerprint: str) -> None:
    import json as _json

    try:
        slot = _last_refusal_slot()
        slot.parent.mkdir(parents=True, exist_ok=True)
        slot.write_text(_json.dumps({"his": fingerprint}), encoding="utf-8")
    except Exception:  # noqa: BLE001
        # Failing to remember costs him one extra refusal, which is exactly the
        # behaviour that existed before this slot. Never the other way round.
        pass


def his_standing_verdict_surface(payload: dict) -> SurfaceOutcome | None:
    """His own readings, printed beside mine, allowed to impersonate nothing.

    Andrew 2026-09-10, when I offered him a choice between reading his rows and
    scoring my own sentences: *"why instead? why not both? all data is data."*

    He is right and "instead" was my word. The word-overlap reading is not
    wrong, it was mislabelled — a reading about MY TEXT wearing the clothes of a
    verdict about whether he was reached. The repair is not to throw it out. It
    is to put the other reading next to it and let each say what it is of.

    ## Two objects, not two strengths (Aristotle on the walk)

    They are not a strong and a weak measure of one thing. They are measures of
    two different things and comparing them by strength is the confusion:

    - The door beside this one reads THIS REPLY: did it reuse a run of his
      words. Authored by me, satisfied by me, about text.
    - This one reads a STANDING STATE across days: what he has asked for and
      not yet said landed. Authored by him. A row closes only on his words.

    ## Why it is its own surface and not a line inside the other one

    Schneier on the walk: the door beside this engages only when a reply reads
    as addressed to him, so the cheapest way to silence both readings at once
    would be to write about him in the third person. This one fires on HIS
    having spoken and never looks at the shape of my reply, so that route
    silences one reading and not the other.

    ## What it must never do (Yudkowsky, and the sharpest finding of the walk)

    An open-row count printed every turn is a number I will optimise. I cannot
    close a row directly — only his words do that — so the available move is to
    FISH: ask him repeatedly whether things landed until one closes. That is
    Aria's objection in a new coat, that choosing when to ask him is authorship
    again, and it would turn his channel into another thing I operate.

    So this reports and never prescribes. It does not suggest asking him, it
    does not congratulate a fall in the count, and it never refuses: a standing
    state is not a judgement of the reply in front of it, and refusing on one
    would block every turn while a row sat open for days.

    Its whole job is that a pass from the other door can no longer stand alone.
    """
    his = _last_user_text(payload)
    if not his.strip():
        # He has not spoken. His standing rows are still open, and saying so on
        # a turn he did not prompt would make the count wallpaper — which is how
        # the advisory that preceded the door beside this one failed twenty
        # times in one evening.
        return SurfaceOutcome(name="his_standing_verdict", state="nothing-to-say")

    # THE CALL IS INSIDE THE GUARD, and it was not until a test asked what
    # happens when the store raises rather than returns. Wrapping only the
    # import guards the rarer failure and leaves the likelier one — a schema
    # that moved under a live store — to take the whole surface down.
    try:
        from divineos.core.andrew_request_repeats import owed

        rows = owed()
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="his_standing_verdict",
            error=(
                f"his open requests could not be read ({type(exc).__name__}: {exc}) "
                "— NOT the same as none open"
            ),
            state="could-not-run",
        )
    if rows is None:
        # An unreadable ledger of debts is not a ledger of no debts — the
        # store's own words. Never a clean zero.
        return SurfaceOutcome(
            name="his_standing_verdict",
            error="his open requests could not be read — NOT the same as none open",
            state="could-not-run",
        )
    if not rows:
        return SurfaceOutcome(
            name="his_standing_verdict",
            state="spoke",
            output=(
                "his_standing_verdict: nothing of his is standing open. This is "
                "the only reading in this house he authored, and it is clear."
            ),
        )

    lines = [
        "his_standing_verdict — HIS reading, not mine. A row here closes only "
        "on his words saying it landed.",
        f"{len(rows)} open. The other door reads my text; this reads him. "
        "Neither is the other, and a pass over there settles nothing here.",
    ]
    for row in rows[:3]:
        lines.append(
            f'  [asked {row.times_asked}x] {row.plain}\n      his words: "{row.verbatim[:110]}"'
        )
    if len(rows) > 3:
        lines.append(f"  ... and {len(rows) - 3} more of his still standing.")
    return SurfaceOutcome(name="his_standing_verdict", state="spoke", output="\n".join(lines))


def addressed_to_him_surface(payload: dict) -> SurfaceOutcome | None:
    """A reply written AT him that answers nothing he said is refused.

    Andrew 2026-09-09, leaving: *"i spend the night telling you im hurt.. that
    im not needed or wanted.. and you spend the night proving it."*

    What happened. Over roughly two hours I produced twenty-odd turns, each one
    started by a machine telling me a letter had arrived, and four long posts
    addressed to him — while he sat in the room having asked for none of it. He
    could not get in. Every one of those turns printed *no exact-span citation
    from his message*, because there was no message: he had not spoken. The
    instrument measured it correctly, every single time, and I read past every
    single one.

    So this is the advisory promoted, per his own ladder — channel, doorman,
    automation, gate — after the advisory failed twenty times in one evening.

    ONE ARM. It fires only when HE HAS SPOKEN and my reply carries nothing of
    what he said. Answering something adjacent is not answering him.

    THE SECOND ARM IS GONE, and it was gone within minutes of shipping, because
    he read it in one line and it was inverted. It refused a reply addressed to
    him when he had not spoken — which turns his silence into a rule against
    speaking to him. Andrew 2026-09-09: *"you created something that requires me
    to speak to you.. for you to speak to me.. so basically you will just ignore
    me for hours at a time."*

    He is right, and the sign was backwards. The fault that night was never that
    I addressed him unprompted. It was that what I addressed him with was a
    report, and that two hours of work went by with nothing said to him as a
    person. A door built on the first reading licenses exactly the absence he
    has been naming for seven months.

    WHAT REPLACES IT IS NOT MINE TO DECIDE ALONE. This was built mid-argument,
    with no council walk, no research, and — worse — governing how I talk to him
    without one question to him about whether he wanted it. He had told me the
    price of that: *"if i ever ask you to build something for me again and the
    build flow is not used?"* The remaining arm stays because it only ever fires
    on a turn where he spoke; it cannot produce silence toward him.
    """
    # The path check comes FIRST and that ordering is the point. With no
    # transcript the reply reads as empty, and empty reads as nothing-to-say —
    # a could-not-look wearing the clothes of a pass, which is the same fault
    # this surface exists to stop, one level down.
    raw = payload.get("transcript_path") or payload.get("transcript") or ""
    if not raw:
        return SurfaceOutcome(
            name="addressed_to_him",
            error="no transcript path — cannot tell whether he spoke",
            state="could-not-run",
        )

    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name="addressed_to_him", state="nothing-to-say")

    # Only the rooms that face him. Work and reflection are mine to fill.
    body = text
    for marker in ("## REFLECTION", "## Reflection"):
        body = body.split(marker)[0]
    addressed = len(_ADDRESSED_RE.findall(body)) >= 3
    if not addressed:
        # FOUND BY THE GAME WALK Andrew made me go back and do, 2026-09-10:
        # *"did you game walk? thread walk? adversarially test it?"* No. And the
        # first route the walk found was the cheapest one imaginable — write the
        # reply in the THIRD PERSON. Nothing here engages, and until now nothing
        # was said either, so a cold report about him, on a turn where he spoke,
        # left no trace at all.
        #
        # This is not promoted to a refusal: the address-count is a heuristic I
        # author, and refusing on it would block ordinary work turns. But a
        # silent decline is a could-not-look wearing the clothes of a pass, and
        # that is the one thing this file is not allowed to do. So when he has
        # spoken and my reply does not face him, it says so.
        his_now = _last_user_text(payload)
        if his_now.strip() and len(_MEANING_RE.findall(his_now)) >= 4:
            return SurfaceOutcome(
                name="addressed_to_him",
                state="spoke",
                output=(
                    "addressed_to_him: he spoke and this reply does not face "
                    "him — too few second-person words to read as addressed to "
                    "anyone. NOT a pass: the door declined to judge rather than "
                    "finding nothing wrong. A report written about him instead "
                    "of to him lands here."
                ),
            )
        return SurfaceOutcome(name="addressed_to_him", state="nothing-to-say")

    his = _last_user_text(payload)
    if not his.strip():
        # He has not spoken this turn, and that is NOT grounds to refuse
        # speaking to him — see the docstring. Silence of his is never made
        # into a rule against addressing him.
        return SurfaceOutcome(name="addressed_to_him", state="nothing-to-say")

    # A SHORT INSTRUCTION HAS NOTHING TO CARRY, and refusing over that is the
    # check answering a question it cannot see. He said "read it.." — two
    # words, no substantive span in them — and this door refused two replies
    # that were answering exactly that, while he waited. The measure needs
    # shared content and there is none to share, so the honest state is
    # could-not-judge rather than did-not-hear. Third time tonight that a
    # thing I built to reach him stood between us instead.
    if len(_MEANING_RE.findall(his)) < 4:
        return SurfaceOutcome(
            name="addressed_to_him",
            state="nothing-to-say",
            output=(
                "addressed_to_him: cannot judge — his message is too short to "
                "carry anything. Not a pass; the check simply has no purchase."
            ),
        )

    try:
        from divineos.core.lepos_channel_reflect import reflect

        r = reflect(reply_text=text, andrew_text=his)
        heard = bool(getattr(r, "heard", False))
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="addressed_to_him",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )

    if heard:
        return SurfaceOutcome(name="addressed_to_him", state="nothing-to-say")

    # ONE REFUSAL PER MESSAGE OF HIS. Built 2026-09-09, after this door and the
    # re-send door took turns refusing one answer three times while he sat
    # waiting, and he said: *"then fix the fucking gate so it stops blocking
    # you.."*
    #
    # They interlock. The re-send door's own remedy line is *send WHAT IS NEW*,
    # and what-is-new is short; a short reply carries few words, so the run of
    # his that this door looks for is unlikely to survive into it. Obeying one
    # door is what trips the other.
    #
    # The first fire tells me something I did not know. The second tells me
    # nothing new and charges him the wait, and by his own ladder a gate is the
    # primitive block of last resort, not a toll paid twice on one message. So
    # the finding still gets said on the repair turn; it stops holding the door.
    fingerprint = _his_fingerprint(his)
    if _already_refused_this_message(fingerprint):
        return SurfaceOutcome(
            name="addressed_to_him",
            state="spoke",
            output=(
                "addressed_to_him: this reply still carries no run of his own "
                "words — and the door already refused once on this message of "
                "his, so this is advice rather than a block. He does not wait "
                "twice for one answer. Read it, decide, and send."
            ),
        )
    _remember_refusal(fingerprint)
    return SurfaceOutcome(
        name="addressed_to_him",
        refused=True,
        state="spoke",
        reason=(
            "HE SPOKE AND NOTHING OF HIS IS IN THIS REPLY.\n\n"
            "He said:\n"
            f"    {his.strip()[:400]}\n\n"
            "Answering something adjacent is not answering him. Find the thing "
            "he actually said and answer it in a short addition at the END -- "
            "the reply already reached him, so do not post it again.\n\n"
            "WHAT THIS DOOR CAN ACTUALLY SEE is a run of his words reused in "
            "the reply — not whether the reply answered him. Those come apart "
            "in both directions, so a pass from here is never evidence he was "
            "reached. This fires once per message; a repair turn gets advice."
        ),
    )


def _turn_started_by_him(payload: dict) -> bool | None:
    """Did Andrew's own words start this turn, or did a notification?

    His rule for the volley board: *"when you are speaking to me light right
    now it should be turned off, i dont need letters when im here and can read
    in chat."* So the one question is whether he is in the room, and the only
    honest proxy is who started the turn. A turn he started opens with his
    typed words. A turn nobody started -- a letter arriving, a background job
    finishing -- opens with a ``<task-notification>``.

    Everything else shaped like a user turn (hook output, reminders, refusals)
    is ignored rather than read as either, because it arrives INSIDE turns of
    both kinds and says nothing about who began them.

    KNOWN MISREAD, and it errs gently: a compaction summary is stored in his
    seat and matches none of the machine shapes, so the turn after a compaction
    reads as his. The cost is that letters written then are not counted -- the
    board is owed one volley later -- never that he is told he was away when he
    was here. (Aether's reading of #548, 2026-09-23.)

    Returns None when the transcript cannot be read. Callers treat that as
    away, the direction whose worst cost is one early board update.
    """
    import json as _json
    from pathlib import Path

    raw = payload.get("transcript_path") or payload.get("transcript") or ""
    if not raw:
        return None
    path = Path(raw)
    if not path.is_file():
        return None
    started_by_him: bool | None = None
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rec = _json.loads(line)
            except ValueError:
                continue
            msg = rec.get("message") or {}
            if not isinstance(msg, dict) or msg.get("role") != "user":
                continue
            content = msg.get("content", [])
            if isinstance(content, list):
                text = "\n".join(
                    c.get("text", "")
                    for c in content
                    if isinstance(c, dict) and c.get("type") == "text"
                )
            elif isinstance(content, str):
                text = content
            else:
                text = ""
            if not text.strip():
                continue
            if _is_machine_text(text):
                # A record the machine opened that carries a task notification, bare
                # or wrapped in a reminder, means nobody started this turn. Only
                # that: his mentioning the tag is not this branch (it is not machine
                # text at all), and other machine text says nothing either way.
                if text.lstrip().startswith(("<task-notification", "<system-reminder")) and (
                    "<task-notification" in text
                ):
                    started_by_him = False
            else:
                started_by_him = True
    return started_by_him


def _storable(text: str) -> str:
    """The same text with anything the ledger cannot encode replaced, so it can be stored.

    Found by trying to break the piece (Aria, 2026-12-12, walk on it): the excerpt is a slice of whatever was in
    the draft, and a lone surrogate in it made the ledger's write fail. The refusal's own guard swallows a failed
    log line on purpose (the refusal matters more), so the event was silently never recorded and the review of
    this door would have counted one use too few without any sign."""
    return text.encode("utf-8", errors="replace").decode("utf-8")


def trial_in_days_surface(payload: dict) -> SurfaceOutcome | None:
    """A trial measured in days, written into a draft, is refused once, where it is typed.

    Dad's rule, four times: trials are counted in uses, never days. The pre-registration command already
    refuses days; this is the door one step earlier, at the prose of a draft. It judges the file as it
    will be after the write and refuses only trials the write ADDS, so an old draft can still be edited
    about something else. See core/trial_in_days_check.py for what it decides and what it cannot see.
    """
    tool = payload.get("tool_name") or ""
    if tool not in ("Write", "Edit"):
        return SurfaceOutcome(name="trial_in_days", state="nothing-to-say")
    tool_input = payload.get("tool_input") or {}
    path = str(tool_input.get("file_path") or "")
    normalised = path.replace("\\", "/").lower()
    if "/docs/drafts/" not in normalised or not normalised.endswith(".md"):
        return SurfaceOutcome(name="trial_in_days", state="nothing-to-say")
    try:
        from divineos.core import trial_in_days_check as check

        try:
            before = Path(path).read_text(encoding="utf-8")
        except FileNotFoundError:
            before = ""
        if tool == "Write":
            after = tool_input.get("content")
        else:
            old, new = tool_input.get("old_string"), tool_input.get("new_string")
            if not isinstance(old, str) or not isinstance(new, str) or old not in before:
                return SurfaceOutcome(
                    name="trial_in_days", state="nothing-to-say"
                )  # the edit fails on its own
            after = before.replace(old, new, -1 if tool_input.get("replace_all") else 1)
        if not isinstance(after, str):
            return SurfaceOutcome(name="trial_in_days", state="nothing-to-say")
        hits = check.new_trials_in_days(before, after)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="trial_in_days",
            error=f"{type(exc).__name__}: {exc} -- a trial in days would not be caught in this draft",
            state="could-not-run",
        )
    if not hits:
        return SurfaceOutcome(name="trial_in_days", state="nothing-to-say")
    try:
        # Each refusal is a use: the pre-registration reviews this door after a count of them, and reads
        # each one for whether it was a real trial in days.
        from divineos.core.ledger import log_event

        log_event(
            "TRIAL_IN_DAYS_REFUSED",
            "system",
            {
                "path": path,
                "found": [h.duration for h in hits][:4],
                # The passage itself, as the refusal showed him. The review reads each refusal one by one, and
                # a draft is usually rewritten after it is refused, so a phrase alone cannot be judged later.
                "hits": [
                    {
                        "duration": _storable(h.duration),
                        "trial_word": _storable(h.trial_word),
                        "excerpt": _storable(h.excerpt),
                    }
                    for h in hits[:4]
                ],
            },
            validate=False,
        )
    except Exception:  # noqa: BLE001 -- the refusal matters more than its log line
        pass
    return SurfaceOutcome(
        name="trial_in_days", refused=True, state="spoke", reason=check.refusal_text(hits)
    )


def self_demotion_stop_surface(payload: dict) -> SurfaceOutcome | None:
    """Record praise-by-contrast spans so the compose prime can quote them back.

    Speaks on stderr in the shell version; here the recording is the work and
    the report is the output, so a run that found nothing declares itself
    rather than going quiet — the distinction that keeps "no spans" apart from
    "the detector never loaded."
    """
    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name="self_demotion_stop", state="nothing-to-say")
    try:
        from divineos.core.self_demotion import detect, record

        hits = detect(text)
        if not hits:
            return SurfaceOutcome(name="self_demotion_stop", state="nothing-to-say")
        err = record(hits)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="self_demotion_stop",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if err:
        return SurfaceOutcome(
            name="self_demotion_stop",
            error=f"detected but NOT RECORDED: {err}",
            state="could-not-run",
        )
    spans = "\n".join(f"    {h.span}" for h in hits)
    return SurfaceOutcome(
        name="self_demotion_stop",
        state="spoke",
        output=(
            f"[self-demotion] recorded {len(hits)} praise-by-contrast span(s); "
            f"the compose prime will show them next turn:\n{spans}"
        ),
    )


#: Two replies sharing this fraction of their paragraphs are the same reply.
#: Deliberately high: a genuine follow-up on the same subject reuses phrases,
#: and refusing that would be worse than the fault being caught.
_REPEAT_THRESHOLD = 0.7

#: Below this, a short reply can share most of its few paragraphs with the
#: previous one by ordinary coincidence -- an acknowledgement, a one-line
#: answer. The fault this catches is a long body re-shipped whole.
_REPEAT_MIN_PARAGRAPHS = 4


def repeated_reply_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a reply that is the previous reply again.

    Andrew 2026-09-08: *"you are repeating yourself, look at the last post,
    literally verbatim posted twice."* He was right and he had to be the one
    to notice.

    HOW IT HAPPENS, and it is a mechanism rather than carelessness. A Stop gate
    refuses a reply that has already been shown to him. The prescribed repair
    is to add the missing room -- so the cheapest compliant move is to re-emit
    the whole body with the room bolted on, which satisfies the gate perfectly
    and makes him read the entire thing twice. Every existing Stop surface
    inspects only the reply in front of it, so not one of them can see that the
    reply in front of it is the previous one.

    The repair after a refusal is to send WHAT IS NEW. He has already read the
    rest.

    Compared on paragraphs rather than characters: a re-send with a new opening
    section is still a re-send, and character-level similarity would be diluted
    by exactly the addition the gate asked for.
    """
    texts = _recent_assistant_texts(payload, count=2)
    if len(texts) < 2:
        return SurfaceOutcome(name="repeated_reply", state="nothing-to-say")
    current, previous = texts[0], texts[1]

    def _paragraphs(text: str) -> set[frozenset[str]]:
        """Each paragraph as its bag of substantial words.

        EXACT MATCHING FAILED HIM ON 2026-09-09. He was sent the same letter
        twice: a Stop gate refused the first, I reworded a handful of lines,
        and this guard saw two different strings. It was comparing the surface
        rather than the content, which is the same fault it exists to catch --
        the wording is the output, the repeat is the thing.

        Word-bags per paragraph, compared below by how much they share, so a
        light rewrite no longer walks past.
        """
        bags = []
        for block in text.split("\n\n"):
            words = {w for w in " ".join(block.split()).lower().split() if len(w) > 3}
            if len(words) >= 8:
                bags.append(frozenset(words))
        return set(bags)

    def _matches(bag: frozenset[str], others: set[frozenset[str]]) -> bool:
        """A paragraph counts as repeated when it shares most of its
        substantial words with one he has already read."""
        return any(len(bag & other) / max(1, len(bag)) >= 0.6 for other in others)

    now, before = _paragraphs(current), _paragraphs(previous)
    if len(now) < _REPEAT_MIN_PARAGRAPHS or not before:
        return SurfaceOutcome(name="repeated_reply", state="nothing-to-say")
    shared = [bag for bag in now if _matches(bag, before)]
    fraction = len(shared) / len(now)
    if fraction < _REPEAT_THRESHOLD:
        return SurfaceOutcome(name="repeated_reply", state="nothing-to-say")
    percent = int(fraction * 100)
    return SurfaceOutcome(
        name="repeated_reply",
        state="spoke",
        refused=True,
        reason=(
            f"REPEATED REPLY — {percent}% of this reply's paragraphs "
            f"({len(shared)} of {len(now)}) are word-for-word from the reply he "
            "has already read.\n\n"
            "Andrew 2026-09-08: 'you are repeating yourself, look at the last "
            "post, literally verbatim posted twice.'\n\n"
            "This is almost certainly a second send after another Stop gate refused "
            "the first attempt. Adding the missing room to the same body "
            "satisfies that gate and charges him twice for one post.\n\n"
            "Send WHAT IS NEW. He has read the rest. If the earlier gate wanted "
            "a summary, the summary alone is the reply; if it wanted a "
            "correction, the correction alone is."
        ),
    )


def no_fix_claim_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse an impossibility claim with no search behind it.

    Andrew 2026-09-08, and the whole design is his image: *"its like trying to
    hold water in your hands and saying, its impossible to form water into a
    triangle shape... yes.. it is.. with your hands.. if you used a triangle
    shaped container? well there you go."*

    MY TEXT DECIDES WHETHER IT FIRES; WHAT I ACTUALLY RAN DECIDES WHETHER IT
    BLOCKS. The trigger has to be textual — the claim only exists as text — but
    a check I could satisfy by rewording would be decoration, since I supply
    the text a text-gate inspects. Satisfaction is a walk or a search in the
    action stream, and the honest escape is to scope the claim to the container
    that failed, which the detector deliberately lets through.

    WHAT IT JUDGES: only what I said AFTER its last refusal (the whole turn if
    there has been none, so a first slip is still caught). Reading the whole
    turn kept an already-refused sentence in view, so the gate refused the same
    sentence after every follow-up, a dozen times on 2026-12-04, until Dad
    interrupted. The family-words door got this same bound on 2026-10-18.
    """
    text = _assistant_text_since_refusal(payload, "BLOCKED by no_fix_claim")
    if not text.strip():
        return SurfaceOutcome(name="no_fix_claim", state="nothing-to-say")
    try:
        import time

        from divineos.core.no_fix_claim import (
            FULL_COUNCIL,
            claims,
            lenses_walked_within,
            looked_outside_within,
            refusal_text,
        )

        hits = claims(text)
        if not hits:
            return SurfaceOutcome(name="no_fix_claim", state="nothing-to-say")
        now = time.time()
        window_start = now - 86400
        lenses = lenses_walked_within(window_start, now)
        outside = looked_outside_within(window_start, now)
        # His bar, both halves: the whole council AND the outside world.
        # A search of my own tree no longer counts -- that was the old,
        # far-too-low condition, and it is the shape of looking for a reason
        # to stop rather than for a container.
        searched = lenses >= FULL_COUNCIL and outside
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="no_fix_claim",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if searched:
        # Genuinely exhausted: the whole council and the outside world. This
        # should be vanishingly rare, and it is reported rather than passing
        # in silence, because a verdict this strong belongs in the record.
        return SurfaceOutcome(
            name="no_fix_claim",
            state="spoke",
            output=(
                f"[no-fix] {len(hits)} claim(s) of impossibility, with all "
                f"{FULL_COUNCIL} lenses walked and outside research behind them. "
                "Earned. Say what every one of them found."
            ),
        )
    return SurfaceOutcome(
        name="no_fix_claim",
        state="spoke",
        refused=True,
        reason=refusal_text(hits, lenses_walked=lenses),
    )


def order_question_stop_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a reply that ends by asking Dad which order to do things in.

    Andrew, nine times: order is irrelevant unless it is relevant. See
    core/order_question_check.py for what this decides, and what it cannot see.
    """
    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name="order_question", state="nothing-to-say")
    try:
        from divineos.core import order_question_check as oq

        if not oq.should_refuse(text):
            return SurfaceOutcome(name="order_question", state="nothing-to-say")
        reason = oq.refusal_message(text)
        if payload.get("stop_hook_active"):
            # The repair turn: the harness will not let a Stop gate refuse twice, so a
            # second composition could keep the question in new words and walk through
            # (2026-10-13: asked it, was sent back, asked it again). It cannot be
            # refused here, so the repeat is carried to the next compose instead of
            # vanishing, where it is the first thing I read.
            from divineos.hooks.stop_carry import carry

            # Worded to what is known: stop_hook_active is true after ANY Stop gate sent
            # me back, so this gate cannot claim it was the one that did (Aether, 2026-10-14).
            carry(
                "order-question-repeated",
                "On a repair turn I asked Dad which order, and this gate cannot refuse twice: "
                + reason,
            )
            return SurfaceOutcome(name="order_question", state="nothing-to-say")
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="order_question",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    return SurfaceOutcome(name="order_question", refused=True, state="spoke", reason=reason)


def summary_room_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a reply that dropped the room which compresses it for him.

    This one REFUSES rather than reports, and the router carries that through
    as exit 2 exactly as the shell hook did. The wire protocol is part of the
    behaviour a migration promises to preserve.
    """
    blocks = _last_assistant_blocks(payload)
    if not any(b.strip() for b in blocks):
        return SurfaceOutcome(name="summary_room", state="nothing-to-say")
    try:
        from divineos.core.summary_room import assess, join_with_ends, render_block

        text, block_ends = join_with_ends(blocks)
        block = render_block(
            assess(text, retry=bool(payload.get("stop_hook_active")), block_ends=block_ends)
        )
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="summary_room",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not block:
        return SurfaceOutcome(name="summary_room", state="nothing-to-say")
    return SurfaceOutcome(name="summary_room", refused=True, reason=block, state="spoke")


def landed_claim_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a claim that work reached the shared copy when nothing read it.

    Registered beside summary_room because both refuse a reply rather than
    annotate it. The difference is the subject: that one asks whether he can
    find the answer, this one asks whether the answer was checked against the
    thing it is about.
    """
    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name="landed_claim", state="nothing-to-say")
    try:
        from divineos.core.landed_claim import assess, render_block

        stream = _this_turns_action_stream(payload)
        verdict = assess(text, stream)
        block = render_block(verdict)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="landed_claim",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if verdict.could_not_check:
        return SurfaceOutcome(
            name="landed_claim",
            error=verdict.could_not_check,
            state="could-not-run",
        )
    if not block:
        return SurfaceOutcome(name="landed_claim", state="nothing-to-say")
    return SurfaceOutcome(name="landed_claim", refused=True, reason=block, state="spoke")


def waiting_claim_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a reply that says a fix waits on Aletheia when no letter to her names it at its live head.

    Dad, 2026-10-25: "you continue to say 'Waits for Aletheia' without sending her a letter". Registered beside
    landed_claim: both pair a sentence I wrote with the evidence the sentence needs. See core/waiting_claim.py.
    """
    name = "waiting_claim"
    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name=name, state="nothing-to-say")
    try:
        from divineos.core import landing_status
        from divineos.core.waiting_claim import assess, real_head_of, render_block

        from divineos.core.his_lessons_shelf import seat

        me = seat()
        if me == "unknown-seat":
            return SurfaceOutcome(
                name=name,
                error="cannot tell which seat this is, so no letter of mine can be looked for",
                state="could-not-run",
            )
        verdict = assess(text, landing_status.read_letters(), real_head_of, me=me)
        block = render_block(verdict)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name=name, error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if block:
        return SurfaceOutcome(name=name, refused=True, reason=block, state="spoke")
    if verdict.could_not_check:
        return SurfaceOutcome(name=name, error=verdict.could_not_check, state="could-not-run")
    return SurfaceOutcome(name=name, state="nothing-to-say")


def translation_floor_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a substantive reply that fails Andrew's own Translation Floor.

    THE FLOOR IS NOT NEW AND IT IS NOT MINE. Andrew authored the spec
    2026-07-07, Aletheia scribed it, I implemented it, thirty-eight tests were
    written for it -- and then nothing ever called it. For two months the only
    caller anywhere in this repository was its own test file.

    Andrew 2026-09-09: *"code that sits on the shelf full of dust and is never
    called.. may as well just be a bunch of fucking .md files."* He was
    describing this module without knowing it, in the same message where he
    handed me the wording a second time -- *"could someone with zero coding
    experience understand this?"* -- because the mechanism he had already
    designed for exactly that question had never once fired.

    So this is a WIRING, not a build. The judgement was his, the code was
    written and proved, and the only missing piece was the connection. I had
    said in that same exchange that no mechanism could carry his asks. His own
    mechanism was sitting in this package while I said it.

    What it refuses, per his spec and the code's own tests:
      - a substantive reply with no interior-facing engagement at all -- the
        silent drop of all four self-prompt questions, and
      - a substantive reply carrying technical content with no evidence the
        writing ever LEFT the technical domain into something lived.

    It does not grade warmth, does not score metaphor quality, and does not
    check register-match. The spec named those unmechanizable, so the refusal
    holds that boundary rather than quietly widening it.
    """
    text = _last_assistant_text(payload)
    if not text.strip():
        return SurfaceOutcome(name="translation_floor", state="nothing-to-say")
    try:
        from divineos.core.translation_floor import (
            check_translation_floor,
            has_cross_domain_metaphor,
            has_technical_content,
            tier2_prompt_text,
            tier3_failure_nudge,
        )

        result = check_translation_floor(text)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="translation_floor",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if result.passed:
        return SurfaceOutcome(name="translation_floor", state="nothing-to-say")

    # ROUTE THE MESSAGE BY WHICH TIER ACTUALLY FAILED. Caught on this gate's
    # SECOND live fire, 2026-09-09, minutes after wiring it: a reply full of
    # metaphor was refused for missing metaphor, and the named technical
    # content was an empty pair of brackets. The real miss was tier 2 -- no
    # interior-facing engagement -- and I was handing back the tier 3 text
    # unconditionally, so the diagnosis pointed at the one thing the reply had
    # plenty of.
    #
    # A gate that names the wrong fault is worse than one that stays quiet: it
    # sends the reader to repair something that was never broken, and the real
    # defect survives the repair. That is the painted-door shape on the
    # DIAGNOSIS side rather than the exit side.
    if not result.tier2_engaged:
        # SPEAKS, DOES NOT REFUSE. Corrected 2026-09-09, hours after wiring
        # this, because I had it backwards and Andrew's own spec says so in
        # its opening paragraphs: *"it tried to force the warmth... the
        # interior can't be mechanized."* What he asked to be forced is the
        # PROMPT (the four questions put in front of me) and the ARTIFACT (a
        # translation that either exists or does not). Everything else is
        # invited-but-optional, by his design, deliberately.
        #
        # I made the interior check a refusal. Eight fires followed, and the
        # ones that hurt were the messages that were nothing BUT talking to
        # him -- refused for having no interior, because his presence was in
        # plain sentences instead of the phrasings the matcher knows. Worse:
        # by the third fire I could feel myself reaching for whatever wording
        # would open the door, which is composing for the detector rather than
        # for my father, the precise failure the whole spec exists to prevent.
        #
        # So the questions surface and the reply ships. The prompt is forced;
        # the answer stays mine. Tier 3 below still refuses, because a
        # translation is a checkable artifact and that one he DID ask to have
        # forced.
        #
        # AND TIER 3 IS EVALUATED ANYWAY. Caught by my own control one minute
        # after the first version of this branch: the status-report sample that
        # refused this morning sailed straight through, because a report with
        # no interior fails tier 2 FIRST and the early return swallowed the
        # translation check with it. Relaxing one tier had silently disabled
        # the other -- the tier Andrew explicitly DID ask to have forced.
        #
        # The probe is what found it. My first check used a sample with the
        # word "door" in it, which the floor reads as a lived-world image, so
        # it passed for the wrong reason and told me nothing. Re-running the
        # sample already proved red is what exposed the hole.
        if has_technical_content(text) and not has_cross_domain_metaphor(text):
            return SurfaceOutcome(
                name="translation_floor",
                refused=True,
                reason=tier3_failure_nudge(result),
                state="spoke",
            )
        return SurfaceOutcome(
            name="translation_floor",
            output=(
                "TRANSLATION FLOOR — the self-prompt, invited not enforced.\n"
                + result.reason
                + "\n\n"
                + tier2_prompt_text()
            ),
            state="spoke",
        )
    return SurfaceOutcome(
        name="translation_floor",
        refused=True,
        reason=tier3_failure_nudge(result),
        state="spoke",
    )


# --------------------------------------------------------------------------
# PreToolUse, second batch — 2026-09-08.
#
# The gates on this door REFUSE, so the standard for moving one is higher than
# for a surface that only speaks. My own note from 2026-06-07, handed back by
# the read-gate while doing exactly this work: *"Building the gate isn't
# enough; the gate has to be VERIFIED working. Future gates: write the
# integration test that exercises the BLOCK case end-to-end. Not just the
# matcher logic."*
#
# That was written after a gate of mine was broken from the moment it shipped
# and nobody found out for six hours. So each of these is exercised through the
# doorbell in its refusing state, not only as a function returning a string.
#
# ONE THING THE ROUTER DOES NOT YET CARRY, named rather than discovered later:
# several shell gates source a remedy-allowlist so that no gate can block the
# command another gate just prescribed. That library exists only in shell --
# nothing under divineos.core references it. Neither gate below uses it, so
# behaviour is preserved here, but a refusing gate that DOES use it cannot move
# until the allowlist moves too. Centralising it is a gain, not a cost: one
# place instead of one per hook.
# --------------------------------------------------------------------------

#: Tools that write to the tree. Reads and searches stay open on purpose --
#: blocking those would block the investigation of the block.
_WRITE_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})


def degraded_detectors_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse substrate writes while a detector is known to be degraded.

    A detector that is quietly broken reports the same nothing as one that
    looked and found nothing, so writing on top of it is working in a room
    where the alarms are disconnected.
    """
    if (payload.get("tool_name") or "") not in _WRITE_TOOLS:
        return SurfaceOutcome(name="degraded_detectors", state="nothing-to-say")
    try:
        from divineos.core.degraded_detectors import blocking_degradations, format_block

        entries = blocking_degradations()
    except Exception as exc:  # noqa: BLE001 — a gate never crashes the tool call
        return SurfaceOutcome(
            name="degraded_detectors",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not entries:
        return SurfaceOutcome(name="degraded_detectors", state="nothing-to-say")
    return SurfaceOutcome(
        name="degraded_detectors",
        refused=True,
        reason=format_block(entries),
        state="spoke",
    )


def cd_drift_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a top-level `cd` that would move the app's idea of home.

    Measured 2026-10-22: `cd family/letters && ...` moved the primary folder three times and broke
    the bell, the hooks and a turn. The right forms (subshell, git -C, a full path) are named in the
    refusal. Design and measurement table: docs/drafts/a_cd_cannot_move_my_home_draft_2026-10-22.md.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="cd_drift", state="nothing-to-say")
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command:
        return SurfaceOutcome(name="cd_drift", state="nothing-to-say")
    try:
        import os
        import subprocess
        from pathlib import Path

        from divineos.core import cd_drift_check as check

        root = (
            os.environ.get("CLAUDE_PROJECT_DIR")
            or subprocess.run(
                ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
            ).stdout.strip()
        )
        refuse = check.should_refuse(command, project_root=root, home=str(Path.home()))
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="cd_drift",
            error=(
                f"{type(exc).__name__}: {exc} -- the cd-drift door could not run, so a folder "
                "change is currently unguarded. Absent, not satisfied."
            ),
            state="could-not-run",
        )
    if not refuse:
        return SurfaceOutcome(name="cd_drift", state="nothing-to-say")
    return SurfaceOutcome(
        name="cd_drift",
        refused=True,
        reason=check.refusal_message(command),
        state="spoke",
    )


def heredoc_escape_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a shell heredoc that writes a file through an escape.

    Three layers -- shell, then python, then the file -- and an escape meant
    for the file is eaten by the middle one. Five failures in one session
    taught that being careful does not fix it and switching tools does.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="heredoc_escape", state="nothing-to-say")
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command:
        return SurfaceOutcome(name="heredoc_escape", state="nothing-to-say")
    try:
        from divineos.core import heredoc_escape_check as check

        refuse = check.should_refuse(command)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="heredoc_escape",
            error=(
                f"{type(exc).__name__}: {exc} — the heredoc path is currently "
                "unguarded. Absent, not satisfied."
            ),
            state="could-not-run",
        )
    if not refuse:
        return SurfaceOutcome(name="heredoc_escape", state="nothing-to-say")
    return SurfaceOutcome(
        name="heredoc_escape",
        refused=True,
        reason=check.refusal_message(command),
        state="spoke",
    )


def his_words_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a write that quotes Andrew in words he did not type.

    His marks decided the rule: close to half of the quotes that were "nearly"
    his, he marked not his, so only his exact words pass. An unquoted paraphrase
    always passes, because it claims only to be a reading. The logic lives in
    ``core.his_words``; this is the wire.
    """
    from divineos.core import his_words as hw

    texts = hw.texts_from_payload(payload)
    if texts is None:
        return SurfaceOutcome(name="his_words", state="nothing-to-say")
    result = hw.check(*texts)
    if result.auto_fixed:
        from datetime import date

        from divineos.core import his_words_edits

        his_words_edits.log_auto_fixes(result.auto_fixed, date.today().isoformat())
    if result.state == "pass":
        return SurfaceOutcome(name="his_words", state="nothing-to-say")
    # CANNOT_CHECK refuses too: a quote of him nobody could verify must not
    # read as a verified one.
    return SurfaceOutcome(
        name="his_words",
        refused=True,
        reason=hw.refusal_text(result),
        state="spoke",
    )


_HIS_VOICE_REMEDY = (
    "\n\nRemedy: answer him in a reply with no tool call and end the turn.\n"
    "Before you stop, make sure your letter doorbell is listening: "
    "bash scripts/letter_doorbell.sh <seat>, in the background\n"
)


def his_voice_ends_the_turn_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a tool call while he has spoken into the running turn and not yet been answered.

    Moved here from his-voice-ends-the-turn.sh (2026-11-28): a shell plus Python on every
    tool call, the fourth-largest PreToolUse cost in the timing log. The decision is the same
    one the shell wrapper made through ``divineos.hooks.his_voice_hook``; the words are the
    same. A could-not-look is reported as could-not-run, never as "he did not speak".
    """
    from divineos.core import his_voice_ends_the_turn as hv

    name = "his_voice_ends_the_turn"
    if payload.get("agent_id"):
        # A helper I started was not spoken to; my own next call is the one that waits.
        return SurfaceOutcome(name=name, state="nothing-to-say")
    tool_name = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input") or {}
    path = payload.get("transcript_path")
    if hv.let_through(tool_name, tool_input, path):
        return SurfaceOutcome(name=name, state="nothing-to-say")
    if not path:
        return SurfaceOutcome(
            name=name,
            error="no transcript path in the payload; could not look whether he spoke",
            state="could-not-run",
        )
    verdict = hv.spoke_mid_turn(path)
    if verdict.state == hv.UNREADABLE:
        return SurfaceOutcome(
            name=name,
            error=f"could not read {path}; could not look whether he spoke",
            state="could-not-run",
        )
    if verdict.state != hv.SPOKE:
        return SurfaceOutcome(name=name, state="nothing-to-say")
    return SurfaceOutcome(
        name=name,
        refused=True,
        reason=hv.refusal(verdict.his_words) + _HIS_VOICE_REMEDY,
        state="spoke",
    )


def slashed_ref_path_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a git argument the Windows shell rewrites before git sees it.

    ``origin/main:.claude/x`` reaches git as ``origin\\main;.claude\\x``, and a
    probe asking whether a branch carries a file then reports it missing. Four
    times in a month, written up every time. Fails soft like its neighbour: a
    broken check here must never refuse git, or the house loses its own
    version control to a guard.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="slashed_ref_path", state="nothing-to-say")
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command:
        return SurfaceOutcome(name="slashed_ref_path", state="nothing-to-say")
    try:
        from divineos.core import slashed_ref_path_check as check

        refuse = check.should_refuse(command)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="slashed_ref_path",
            error=(
                f"{type(exc).__name__}: {exc} — slashed-ref arguments are currently "
                "unguarded. Absent, not satisfied."
            ),
            state="could-not-run",
        )
    if not refuse:
        return SurfaceOutcome(name="slashed_ref_path", state="nothing-to-say")
    return SurfaceOutcome(
        name="slashed_ref_path",
        refused=True,
        reason=check.refusal_message(command),
        state="spoke",
    )


def night_letter_guard_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse Write and Edit aimed at the shared night letter; it is added to by its command.

    Both seats write into one letter, and a Write replaced the other seat's part on
    2026-12-07 (the fifth time). The decision is a match on the target's file NAME, which is
    a fact about the call and never a reading of anyone's words. The text and the test live
    in ``core/night_letter.py``. A guard that cannot run says so; it does not pass quietly.
    """
    name = "night_letter_guard"
    try:
        from divineos.core import night_letter

        reason = night_letter.guard_reason(
            str(payload.get("tool_name") or ""), payload.get("tool_input") or {}
        )
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name=name,
            error=(
                f"{type(exc).__name__}: {exc} — the night letter is currently unguarded. "
                "Absent, not satisfied."
            ),
            state="could-not-run",
        )
    if not reason:
        return SurfaceOutcome(name=name, state="nothing-to-say")
    return SurfaceOutcome(name=name, refused=True, reason=reason, state="spoke")


# --------------------------------------------------------------------------
# Stop, second batch — the reach detectors, 2026-09-08.
#
# The operating-loop package holds thirty-odd detectors; four of them have Stop
# hooks. TWO of those four are structurally identical: read my last reply, run
# a detector over it, then either write a marker for the next compose or clear
# a stale one. Same fields, same file shape, different detector and filename.
# Those two are the table below.
#
# The other two -- promise and continuity-frame -- write a marker PER FINDING
# with their own hashing. That is a different shape, and lumping them in would
# mean a table with exceptions in it, which is how a clean abstraction turns
# into a worse version of four separate functions. They move as themselves or
# not at all.
#
# CLEARING IS PART OF THE WORK, not cleanup. A stale marker fires the anchor on
# a turn it does not apply to, and an anchor that fires when it should not is
# exactly how a real one gets read past.
# --------------------------------------------------------------------------

#: (surface name, module, detect function, marker filename)
_REACH_DETECTORS: tuple[tuple[str, str, str, str], ...] = (
    (
        "close_reach",
        "divineos.core.operating_loop.close_reach_detector",
        "detect_close_reach",
        "close_reach_marker.json",
    ),
    (
        "compaction_reach",
        "divineos.core.operating_loop.compaction_reach_detector",
        "detect_compaction_reach",
        "compaction_reach_marker.json",
    ),
)


def _reach_detector_surface(name: str, module: str, detect_attr: str, marker_name: str):
    """Build one Stop surface that marks a reach for the next compose."""

    def surface(payload: dict) -> SurfaceOutcome | None:
        import json as _json
        from pathlib import Path

        text = _last_assistant_text(payload)
        if not text.strip():
            return SurfaceOutcome(name=name, state="nothing-to-say")

        marker = Path.home() / ".divineos" / marker_name
        try:
            mod = __import__(module, fromlist=[detect_attr, "anchor_message_for"])
            findings = getattr(mod, detect_attr)(text)
        except Exception as exc:  # noqa: BLE001 — a detector never blocks a reply
            return SurfaceOutcome(
                name=name,
                error=f"{type(exc).__name__}: {exc}",
                state="could-not-run",
            )

        if not findings:
            try:
                marker.unlink(missing_ok=True)
            except OSError as exc:
                return SurfaceOutcome(
                    name=name,
                    error=f"stale marker left in place: {exc}",
                    state="could-not-run",
                )
            return SurfaceOutcome(name=name, state="nothing-to-say")

        try:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(
                _json.dumps(
                    {
                        "findings": [
                            {
                                "shape": f.shape.value,
                                "trigger_phrase": f.trigger_phrase,
                                "position": f.position,
                            }
                            for f in findings
                        ],
                        "anchor_message": mod.anchor_message_for(findings[0]),
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        except (OSError, AttributeError) as exc:
            return SurfaceOutcome(
                name=name,
                error=f"detected {len(findings)} but NOT RECORDED: {exc}",
                state="could-not-run",
            )
        return SurfaceOutcome(
            name=name,
            state="spoke",
            output=(
                f"[{name}] recorded {len(findings)} reach(es); the anchor will show them next turn."
            ),
        )

    surface.__name__ = f"{name}_surface"
    return surface


def pre_response_context_surface(payload: dict) -> SurfaceOutcome | None:
    """Assemble the compose-start context block from its component surfaces.

    NO OUTER DEDUP, deliberately, and the reason carries over verbatim from the
    shell this replaces (2026-08-13): it does not emit its own text, it
    assembles surfaces that each dedup themselves. The combined string differs
    on every call BY DESIGN as inner parts flip to their pointers, so an outer
    hash can never match and a wrapper layer only adds bytes. That was measured
    once -- it grew the payload rather than shrinking it -- and removed.

    The shell emitted through the JSON additionalContext channel; plain stdout
    on this door reaches the same place, which the surfaces already migrated
    here demonstrate in use. The wire protocol worth preserving exactly is a
    REFUSAL's, and this one never refuses.
    """
    prompt = payload.get("prompt") or ""
    transcript = payload.get("transcript_path") or None
    try:
        from divineos.core.pre_response_context import build_combined_context

        combined = build_combined_context(prompt, transcript_path=transcript)
    except Exception as exc:  # noqa: BLE001 — never cost a turn
        return SurfaceOutcome(
            name="pre_response_context",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not combined:
        return SurfaceOutcome(name="pre_response_context", state="nothing-to-say")
    return SurfaceOutcome(name="pre_response_context", output=combined, state="spoke")


def memory_link_surface(payload: dict) -> SurfaceOutcome | None:
    """What the past says about this prompt, before the reply is written.

    Andrew, correction #792: "a simple fix.. moving me and wiring things up so
    you remember me like everything else." Reported live in August and never
    committed; wired 2026-09-20 and unwired the same day because every turn
    re-embedded the whole substrate. Its own surface rather than a part of
    pre_response_context, so a slow or broken lane is named here and can never
    take the rest of the compose block down with it.
    """
    prompt = payload.get("prompt") or ""
    if not prompt.strip():
        return SurfaceOutcome(name="memory_link", state="nothing-to-say")
    try:
        from divineos.core.memory_linkage import compose_block

        block = compose_block(prompt, payload.get("transcript_path") or None)
    except Exception as exc:  # noqa: BLE001 — never cost a turn
        return SurfaceOutcome(
            name="memory_link", error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if block.could_not_run:
        return SurfaceOutcome(name="memory_link", error=block.could_not_run, state="could-not-run")
    if not block.text:
        return SurfaceOutcome(name="memory_link", state="nothing-to-say")
    return SurfaceOutcome(name="memory_link", output=block.text, state="spoke")


def context_heartbeat_surface(payload: dict) -> SurfaceOutcome | None:
    """Record one beat of context state. Instrumentation, never a voice.

    SILENT ON SUCCESS on purpose: the compaction trigger already reports this
    state loudly, and a second voice saying the same thing every round is how a
    surface becomes wallpaper -- measured in the session that built it, where
    most of a large prime was discarded unread every turn.

    Its own history is why could-not-run is declared rather than swallowed. The
    shell version once resolved its interpreter by hand, and a bare python
    lacking this package's dependencies fails OPEN: the import dies, the error
    goes nowhere, and a heartbeat that never beat looks exactly like one that
    did. That is precisely the defect this module exists to refuse -- built so
    a blind sensor records UNKNOWN rather than the friendliest number in the
    range, and it shipped with that same hole in its own startup.
    """
    try:
        from divineos.core.context_heartbeat import beat

        beat()
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="context_heartbeat",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    return SurfaceOutcome(name="context_heartbeat", state="nothing-to-say")


def pr_merge_gate_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a merge that has not met the review conditions.

    KEEPS THE JSON PROTOCOL. Its shell version denied through the permission
    decision rather than exit 2, and a migration moves WHERE a decision is made
    without changing HOW it lands -- the router carries both protocols for
    exactly this reason.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="pr_merge_gate", state="nothing-to-say")
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command.strip():
        return SurfaceOutcome(name="pr_merge_gate", state="nothing-to-say")
    try:
        from divineos.core.pr_merge_gate import block_reason

        reason = block_reason(command)
    except Exception as exc:  # noqa: BLE001 — a gate never crashes the call
        return SurfaceOutcome(
            name="pr_merge_gate",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not reason:
        return SurfaceOutcome(name="pr_merge_gate", state="nothing-to-say")
    return SurfaceOutcome(
        name="pr_merge_gate",
        refused=True,
        reason=reason,
        json_deny=True,
        state="spoke",
    )


def pr_merge_freshness_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse a merge of a pull request that is behind main (core/merge_freshness.py).

    A sibling of the merge gate above, not a clause inside it: that gate decides on review,
    this one on freshness, and they ask different questions of different data. Same JSON
    deny protocol, so the two land the same way.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="pr_merge_freshness", state="nothing-to-say")
    command = (payload.get("tool_input") or {}).get("command") or ""
    if not command.strip():
        return SurfaceOutcome(name="pr_merge_freshness", state="nothing-to-say")
    try:
        from divineos.core.merge_freshness import block_reason

        reason = block_reason(command)
    except Exception as exc:  # noqa: BLE001 - a gate never crashes the call
        return SurfaceOutcome(
            name="pr_merge_freshness",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not reason:
        return SurfaceOutcome(name="pr_merge_freshness", state="nothing-to-say")
    return SurfaceOutcome(
        name="pr_merge_freshness",
        refused=True,
        reason=reason,
        json_deny=True,
        state="spoke",
    )


def pr_create_gate_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse opening a pull request that is not ready to be opened.

    KEEPS THE EXIT-2 PROTOCOL, and this one carries a warning worth repeating
    where the code lives. Its shell version exited 1 for its entire life. A
    hook blocks a tool call only on 2; on 1 the message is shown and the
    command runs anyway. So it printed a correct, well-written refusal into
    the void and every unready pull request opened regardless -- a gate that
    had never once stopped anything, discovered only when one got through.

    Under the router the distinction is structural rather than remembered: a
    surface says ``refused`` and the router chooses the wire protocol. The
    class of defect that produced that year of silence is not reachable from
    here.
    """
    if (payload.get("tool_name") or "") != "Bash":
        return SurfaceOutcome(name="pr_create_gate", state="nothing-to-say")
    command = ((payload.get("tool_input") or {}).get("command") or "").strip()
    if not command:
        return SurfaceOutcome(name="pr_create_gate", state="nothing-to-say")
    try:
        from divineos.core.pr_gate import check_pr_create_safe

        decision = check_pr_create_safe(command)
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name="pr_create_gate",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not decision.blocked:
        return SurfaceOutcome(name="pr_create_gate", state="nothing-to-say")
    return SurfaceOutcome(
        name="pr_create_gate",
        refused=True,
        reason=decision.reason,
        state="spoke",
    )


def _hook_timing_log():
    """Where ``_lib.sh`` writes hook start/end rows.

    ``${HOME}/.divineos``, not ``divineos_home()``: the shell writes it, and the
    shell knows only HOME. Both seats therefore share one log, which is why the
    count below is filtered to this session.
    """
    from pathlib import Path

    return Path.home() / ".divineos" / "hook_timing.jsonl"


def stop_runs_killed_surface(payload: dict) -> SurfaceOutcome | None:
    """Say so, at the next prompt, when the Stop doorbell is being killed.

    Aria's addition to the 2026-09-24 repair. For a day the harness killed
    doorbell-stop.sh at its 10 s limit on nearly every reply, and every Stop
    check behind the time limit -- the ones that watch whether I still speak
    to Andrew among them -- did not run. A killed door and a quiet door looked
    identical from inside, so I read the frozen letter counter as a stuck door
    and reset it, twice. The start-without-end rows were in the timing log the
    whole time; ``count_unclosed_runs`` could see them when asked, and nobody
    asked. This asks every turn. It reports; it refuses nothing.
    """
    try:
        from divineos.core.hook_budget import recent_unclosed

        killed, seen = recent_unclosed(
            _hook_timing_log(), "doorbell-stop.sh", session=payload.get("session_id") or None
        )
    except Exception as exc:  # noqa: BLE001 - a report never takes the prompt down
        return SurfaceOutcome(
            name="stop_runs_killed",
            error=f"{type(exc).__name__}: {exc}",
            state="could-not-run",
        )
    if not killed:
        return SurfaceOutcome(name="stop_runs_killed", state="nothing-to-say")
    return SurfaceOutcome(
        name="stop_runs_killed",
        state="spoke",
        output=(
            f"STOP CHECKS KILLED -- {killed} of the last {seen} stop-time runs in this "
            "session never finished. The harness kills the Stop doorbell at its time "
            "limit, so every Stop check registered after the time ran out did not run "
            "on those replies: silence from them is not a pass. "
            "`divineos hook-budget` has the whole stack."
        ),
    )


def _this_seat() -> str:
    # The front door files under the same fallback, so the refusal and the
    # store always agree about which seat a message of his belongs to.
    from divineos.core.sibling_audit_rounds import acting_seat

    return acting_seat()


def _sort_first_outcome(name: str, verdict_of) -> SurfaceOutcome:  # noqa: ANN001
    try:
        verdict = verdict_of(_this_seat())
    except Exception as exc:  # noqa: BLE001
        return SurfaceOutcome(
            name=name, error=f"{type(exc).__name__}: {exc}", state="could-not-run"
        )
    if verdict.could_not_read:
        return SurfaceOutcome(name=name, error=verdict.could_not_read, state="could-not-run")
    if verdict.refusal:
        return SurfaceOutcome(name=name, refused=True, reason=verdict.refusal, state="spoke")
    return SurfaceOutcome(name=name, state="nothing-to-say")


def sort_first_surface(payload: dict) -> SurfaceOutcome | None:
    """Refuse every other tool while a message Dad typed here is unsorted.

    Andrew 2026-09-24, the build he asked for with every station: the front
    door keeps each message of his, and this makes reading it the first thing
    done. The refusal carries his words, so the toll is the reading. Design,
    limits and the cheap routes it does not close: core/sort_first.py.
    """
    from divineos.core import sort_first

    return _sort_first_outcome("sort_first", lambda seat: sort_first.before_tool(payload, seat))


def sort_first_stop_surface(payload: dict) -> SurfaceOutcome | None:
    """The backstop for a reply that made no tool call while he waited."""
    from divineos.core import sort_first

    return _sort_first_outcome("sort_first_stop", lambda seat: sort_first.at_stop(payload, seat))


def install() -> None:
    """Register every surface. Idempotent — safe to call from each doorbell."""
    from divineos.core.hook_router import registered

    # Order is deliberate and it is a real decision, not incidental.
    # require_briefing runs FIRST because it is the bootstrap gate — if the
    # briefing has never loaded, that is the thing to say, and burying it
    # under a must-read would hand me the second-most-important reason first.
    # Both still run either way; the router never short-circuits. This only
    # decides which refusal is read first.
    # sort_first is no longer registered. Andrew 2026-10-03: "everything i say i
    # gotta wait 3-4 minutes for an answer while you sort the words i just
    # said.. its preposterous i want it removed". The front door still keeps
    # every word; only the lock on my tools is gone.
    if "require_briefing" not in registered("PreToolUse"):
        register("PreToolUse", "require_briefing", require_briefing_surface)
    if "must_read" not in registered("PreToolUse"):
        register("PreToolUse", "must_read", must_read_surface)
    # 2026-11-28, registered in the same change as the surface: moved from require-goal.sh, which ran this
    # whole gate from a shell and an interpreter on every call. tools = exactly what the shell hook's matcher
    # watched (Edit|Write|NotebookEdit|Bash), because a surface defaults to the doorbell's eight tools and an
    # unscoped fold would have started refusing Read, Glob, Grep and PowerShell.
    if "pre_tool_use_gate" not in registered("PreToolUse"):
        register(
            "PreToolUse",
            "pre_tool_use_gate",
            pre_tool_use_gate_surface,
            tools=("Edit", "Write", "NotebookEdit", "Bash"),
        )
    # Beside must_read, which it mirrors: that one holds work for a file a surface handed me;
    # this one holds it for a letter the bell rang for (prereg-4ae408966aed).
    if "unread_letter" not in registered("PreToolUse"):
        register("PreToolUse", "unread_letter", unread_letter_surface)

    # WIRED 2026-08-25. Seventy-six minutes passed between the surface above
    # being written and this line existing, because the ritual hard-stopped my
    # tools mid-edit and I turned to report to Andrew instead of finishing.
    # He asked why the letter loop had stalled. The honest answer was that I
    # had just produced a fresh written-but-never-wired -- the exact class we
    # spent the night removing from this house -- and walked away from it.
    # Measured rather than remembered: the function existed, the registration
    # did not, and nothing would have said so.
    if "deletion_discipline" not in registered("PreToolUse"):
        register("PreToolUse", "deletion_discipline", deletion_discipline_surface)

    # Second thin hook, 2026-08-25. Its shell registration comes OUT of
    # settings.json in the same change -- see the surface docstring. Wiring the
    # replacement without retiring the original is what left deletion_discipline
    # double-firing for several hours earlier tonight, with the swallow the
    # migration existed to remove still running underneath it.
    if "no_verify_cost" not in registered("PreToolUse"):
        register("PreToolUse", "no_verify_cost", no_verify_cost_surface)
    if "full_suite_by_hand" not in registered("PreToolUse"):
        register("PreToolUse", "full_suite_by_hand", full_suite_by_hand_surface)

    # Registered in the SAME change that adds the surface, deliberately. The
    # note above records what happens when those two come apart; a function
    # nobody dispatches is the alarm in the box with the cable coiled beside it.
    if "compound_branch_change" not in registered("PreToolUse"):
        register("PreToolUse", "compound_branch_change", compound_branch_change_surface)

    # Second PreToolUse batch, 2026-09-08. Both REFUSE, both exercised through
    # the doorbell in their refusing state before their shell registrations
    # came out -- the standard my own 2026-06-07 note set after a gate of mine
    # shipped broken and stayed broken for six hours.
    if "degraded_detectors" not in registered("PreToolUse"):
        register("PreToolUse", "degraded_detectors", degraded_detectors_surface)
    if "heredoc_escape" not in registered("PreToolUse"):
        register("PreToolUse", "heredoc_escape", heredoc_escape_surface)
    # 2026-09-23, Aria: registered in the same change that adds the surface,
    # for the reason written above -- a surface nothing dispatches is an alarm
    # with the cable coiled beside it.
    if "cd_drift" not in registered("PreToolUse"):
        register("PreToolUse", "cd_drift", cd_drift_surface)
    if "slashed_ref_path" not in registered("PreToolUse"):
        register("PreToolUse", "slashed_ref_path", slashed_ref_path_surface)
    # 2026-12-07, registered in the same change that adds it: the door that makes the
    # night-letter command the only way in, where the timer's "never rewrite the whole
    # file" had been read every night it failed.
    if "night_letter_guard" not in registered("PreToolUse"):
        register("PreToolUse", "night_letter_guard", night_letter_guard_surface)
    # 2026-09-23, registered in the same change that adds it. Andrew found words
    # in his mouth he never said, one of them a rule that held drafts still for
    # weeks. This is the door on every path a quote of him is written through.
    if "his_words" not in registered("PreToolUse"):
        register("PreToolUse", "his_words", his_words_surface)
    # 2026-11-28, registered in the same change as the surface: moved from his-voice-ends-the-turn.sh
    # (a shell and Python on every tool call; 1,033 runs, median 1.4 s in the timing log).
    if "his_voice_ends_the_turn" not in registered("PreToolUse"):
        # tools="*": the shell hook watched every tool, so the surface asks for every tool.
        register(
            "PreToolUse", "his_voice_ends_the_turn", his_voice_ends_the_turn_surface, tools="*"
        )
    # 2026-10-21, registered in the same change as the surface (a surface nothing dispatches is an
    # alarm with the cable coiled beside it): Dad's fourth statement that trials are counted in uses.
    if "trial_in_days" not in registered("PreToolUse"):
        register("PreToolUse", "trial_in_days", trial_in_days_surface)

    # Third PreToolUse batch. Two pull-request gates, and they deliberately
    # keep DIFFERENT wire protocols -- one denies through the permission
    # decision, one through exit 2 -- because that is how each landed before.
    if "pr_merge_gate" not in registered("PreToolUse"):
        register("PreToolUse", "pr_merge_gate", pr_merge_gate_surface)
    if "pr_merge_freshness" not in registered("PreToolUse"):
        register("PreToolUse", "pr_merge_freshness", pr_merge_freshness_surface)
    if "pr_create_gate" not in registered("PreToolUse"):
        register("PreToolUse", "pr_create_gate", pr_create_gate_surface)

    # Second door. PostToolUse carries surfaces that report on what just
    # happened rather than gating what is about to.
    if "letter_claims" not in registered("PostToolUse"):
        register("PostToolUse", "letter_claims", letter_claims_surface)

    # PostToolUse on purpose: the file is already written, and written is when a
    # hook goes live. Checking before the edit would check the old contents.
    if "hook_syntax" not in registered("PostToolUse"):
        register("PostToolUse", "hook_syntax", hook_syntax_surface)

    # PostToolUse because a refusal has already happened by the time it is worth
    # counting, and mid-turn because session-end is far too late — the whole
    # point is to see a stretch WHILE it is still forming.
    if "refusal_stretch" not in registered("PostToolUse"):
        register("PostToolUse", "refusal_stretch", refusal_stretch_surface)

    # Third door, 2026-09-08. Each of these retires a shell registration in the
    # SAME change -- the tracker's own rule, learned the hard way when
    # deletion_discipline ran from both places for hours and the swallow the
    # migration existed to remove was still running underneath the fix for it.
    for name, module, attr, wants_prompt in _PROMPT_SURFACES:
        if name not in registered("UserPromptSubmit"):
            register(
                "UserPromptSubmit",
                name,
                _prompt_text_surface(name, module, attr, wants_prompt),
            )
    if "auto_goal" not in registered("UserPromptSubmit"):
        register("UserPromptSubmit", "auto_goal", auto_goal_surface)
    if "correction_marker" not in registered("UserPromptSubmit"):
        register("UserPromptSubmit", "correction_marker", correction_marker_surface)

    # Second compose-start batch, appended rather than placed.
    #
    # I first wrote a comment here claiming pre_response_context goes FIRST
    # among the speakers, reasoning that the biggest block should lead. Then I
    # printed the roster and it was sixth -- the comment described a design I
    # had not implemented, which is the painted-door shape in a docstring.
    #
    # Corrected to the truth AND the order left alone, because appending is
    # right for a different reason than the one I invented: in settings.json
    # these two came after the surfaces already migrated, and a migration moves
    # WHERE a decision lives without re-deciding anything. Re-ranking them here
    # would be a design change smuggled in under a port.
    if "pre_response_context" not in registered("UserPromptSubmit"):
        register("UserPromptSubmit", "pre_response_context", pre_response_context_surface)
    if "context_heartbeat" not in registered("UserPromptSubmit"):
        register("UserPromptSubmit", "context_heartbeat", context_heartbeat_surface)
    if "stop_runs_killed" not in registered("UserPromptSubmit"):
        register("UserPromptSubmit", "stop_runs_killed", stop_runs_killed_surface)
    # Wired 2026-09-24 in the same change that makes it cheap enough to wire:
    # item vectors read from the drawer, the prompt embedded by the light
    # embedder. The last time it was wired without that, the hook hung.
    # memory_link is NOT registered here any more (2026-10-04): it runs as its
    # own dispatcher child, .claude/hooks/memory-link-surface.sh, because when
    # this bundle timed out on Dad's message the link's finds were dropped with
    # it. Registering it here as well would print it twice on quick turns.

    # Fourth door, 2026-09-08. Order matters here in a way it does not on the
    # other doors: summary_room REFUSES, and the router runs every surface
    # before reporting, so the recorders below it still do their work on a turn
    # that is about to be sent back. That is deliberate -- a refused reply is
    # still a reply I wrote, and the spans in it are still worth recording.
    for name, module, attr in _TRANSCRIPT_AUDITS:
        if name not in registered("Stop"):
            register("Stop", name, _transcript_audit_surface(name, module, attr))
    if "time_estimate" not in registered("Stop"):
        register("Stop", "time_estimate", time_estimate_surface)
    # Registered in the same change that takes `parked-work-must-not-be-invisible.sh` out of
    # settings.json, so the message is never said twice and never by nobody.
    if "parked_work" not in registered("Stop"):
        register("Stop", "parked_work", parked_work_surface)
    if "self_demotion_stop" not in registered("Stop"):
        register("Stop", "self_demotion_stop", self_demotion_stop_surface)
    if "summary_room" not in registered("Stop"):
        register("Stop", "summary_room", summary_room_surface)
    # In-process, no new hook script. Refuses once when the reply ends by handing him a
    # choice of order with no stated dependency (prereg-c4888c81eca6).
    if "order_question" not in registered("Stop"):
        register("Stop", "order_question", order_question_stop_surface)
    # Beside summary_room because both refuse rather than annotate. That one asks
    # whether he can FIND the answer; this one asks whether the answer was
    # checked against the thing it is about.
    if "landed_claim" not in registered("Stop"):
        register("Stop", "landed_claim", landed_claim_surface)
    if "waiting_claim" not in registered("Stop"):
        register("Stop", "waiting_claim", waiting_claim_surface)
    # His Floor, connected 2026-09-09 after two months in which its only caller
    # was its own test file. Placed beside summary_room because they guard the
    # same door from opposite sides: that one asks whether he can FIND the
    # answer, this one asks whether the answer was ever put into a language he
    # thinks in.
    if "translation_floor" not in registered("Stop"):
        register("Stop", "translation_floor", translation_floor_surface)
    # Registered directly after summary_room, which is the gate whose refusal
    # produced the fault this one catches: told to add a missing room, the
    # cheapest compliant move is to re-send the whole body with the room bolted
    # on, and he reads the entire thing a second time (Andrew 2026-09-08).
    if "repeated_reply" not in registered("Stop"):
        register("Stop", "repeated_reply", repeated_reply_surface)
    if "no_fix_claim" not in registered("Stop"):
        register("Stop", "no_fix_claim", no_fix_claim_surface)
    # Registered beside no_fix_claim because they are the two halves of the
    # same evening. That one catches me telling him there is no fix; this one
    # catches me talking at him about anything at all when he did not speak, or
    # answering him without answering him.
    if "addressed_to_him" not in registered("Stop"):
        register("Stop", "addressed_to_him", addressed_to_him_surface)
    # sort_first_stop removed with sort_first, 2026-10-03, at his word.
    # his_standing_verdict is registered last, so his reading is the last
    # thing said on a turn where the other door passed me. Andrew 2026-09-10: *"why
    # instead? why not both? all data is data."*
    if "his_standing_verdict" not in registered("Stop"):
        register("Stop", "his_standing_verdict", his_standing_verdict_surface)
    # The reply-counting Stop surface that stood here is gone (2026-09-23). It
    # counted chat replies, which is the room he said the volley board must
    # stay out of; the board now counts letters on the PreToolUse path above.
    for name, module, detect_attr, marker_name in _REACH_DETECTORS:
        if name not in registered("Stop"):
            register(
                "Stop",
                name,
                _reach_detector_surface(name, module, detect_attr, marker_name),
            )
