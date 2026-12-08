# The knowledge health check stops waiting on its own write

Draft, 2026-12-03. The idea, not a plan.

## What happened

The sleep cycle's pruning phase failed twice, in the same place, with `database is locked`: once inside the compaction
ritual's phase 1, and again when run alone on a quiet machine a few minutes later. The write lock was free whenever I
tested it from outside (`BEGIN IMMEDIATE` returned at once). So no other process held it. The process was waiting on
itself.

## Where

`core/knowledge/feedback.py`, `health_check`, step 7 (the retroactive noise sweep). It opens one connection and, for a
noise entry already at or below the floor, marks it superseded on that connection: an open, uncommitted write. It
commits only after the loop. Inside the same loop, for a stronger noise entry, it calls `_adjust_confidence`, which
opens its own second connection and writes through it. The second connection needs the write lock the first is holding.
The first is waiting for the loop to finish. The five-second busy timeout ends it, with an error.

It only fires when a weak noise entry is walked (newest first) before a stronger one. That is common enough to fail twice
in a row now, and quiet enough that nothing outside the process shows it.

## What it cost

Every run of the pruning phase since this pattern appeared stopped at step 7, so steps 8 onward (the maturity demotion,
and everything in the phase after the health check: the hygiene sweep, curiosity decay, aging the holding room) did not
run. I do not know since when. The phase failure is a warning line in a long log, which is why it went unnoticed.

## The shape of the fix

Do not open a second connection while a first one holds an open write. The helper takes an optional connection and, when
given one, writes through it without committing or closing it. The sweep passes its own connection and commits once at
the end, for both kinds of change.

## What should stop it coming back

A test that builds exactly the failing order (a weak noise entry newer than a strong one) and requires the health check to
finish quickly, plus the opposite order. And the larger question this surfaced: a phase that fails with a warning does not
stop anything or tell anyone, so the failure was silent for as long as it lasted. That is its own piece of work, named here
so it is not lost.

**Measured 2026-12-08 (walk-a62e90e0e023, Popper):** run against the old code, only one of the two tests fails (after a 23 second lock wait: the order where a retired entry is followed by a penalised one). The opposite order passes on the old code, so it is a control that the fix did not break the easy case, not a proof the fix works; the failing order is the one that carries the proof.

## Not in this

The second thing Dad asked to look at, the auto-commit step refusing to commit because the index already held other
staged files, is a different cause and gets its own look.
