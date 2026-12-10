# Four state files are written whole or not at all (draft, 2026-12-10, Aria)

Author: Aria

**In plain words, for Dad.** Some small files the house keeps its place in were being saved the plain way: the whole page is written in one go, so if something cuts in halfway, a half-written page is left behind. When the house reads a half page it does not say "this is broken", it says "nothing here", and that is the dangerous direction: a note saying a detector is broken reads back as "no detector is broken", and a list of reasons for deleting something reads back as an empty list. This request saves four of those files the careful way instead: write a whole new page beside the old one, then swap it in, so a reader sees the old page or the new page and never half of either. It was written on 2026-12-08 in three small steps (the branch name says "two" files; it is four), and tonight it gets its page and its walk.

## What it changes

Four modules that wrote JSON state with a plain `write_text` now write it through `atomic_write_text(..., per_process=True)`: `degraded_detectors._save` (a bad file read as `{}`, "no detector is broken"), `deletion_discipline._save` (read as `[]`, every earlier justification gone), `context_heartbeat.beat` (read as `None`, "never seen"), and `must_read` (its index, its read log, and its content file, whose `if not path.exists()` guard would trust a half-written file forever). The temporary name carries the process id because hooks are separate processes that overlap; the heartbeat's append to its log stays a plain append, which is right, since a cut last line there is a gap and not a lie. The writer is on main already (checked by Aether's read), so this depends on nothing unmerged.

## Aether's cold read (2026-12-10, at `3b46284cd`, his letter "my cold read of 906")

Source diff of all four, not the test body, nothing run. He found it right, and named two things: **(1)** a whole write stops a torn file and does **not** stop a lost update: `must_read._record_read` and `require_read` read the file, add an entry and write it back with no lock, so two overlapping hooks can each read the same list, each add their own entry, and one entry is lost whole and cleanly (a pending read vanishing from the index, the gate forgetting by another road); **(2)** the branch name says two files and the title and diff say four. Both are right and both are on this page. The lost update is no longer only a reading: it is reproduced by a strict expected-fail test (two overlapping records, one entry lost). Whether a lock is its own small request is a decision and not made here.

## What the 2026-12-10 walk found (walk-10402822686d, nine lenses, over all six files)

1. **The swap can refuse, and two of the four callers do not catch it.** Measured on this machine with a reader holding the target open, as an overlapping hook does while it reads the index: `atomic_write_text` retried for 0.50 seconds, then raised `PermissionError`, and left a stray `state.json.<pid>.tmp` beside the target. A plain write did not fail that way. `degraded_detectors` and `context_heartbeat` catch it (they swallow `OSError`); `deletion_discipline._save` and `must_read` do not, so there the refusal is loud. That is not wrong (loud beats torn), but it was an accident of what each file already caught, so four tests now pin which caller does what. The stray temp files are the writer's own documented tolerance ("callers are responsible for tolerating stale `.tmp` files") and nothing cleans them.
2. **The same fault is still written 67 times in 45 files**, counted with the pattern `\.write_text\(json\.dumps` over `src/divineos`. This request closes four. A note on a page stops nothing, so a ratchet test now fails if that count goes UP (a ceiling of 67, not an equality, so converting a file never breaks another branch; lower the ceiling when you convert). A control plants three plain writes and checks the counter sees exactly them. Which of the 45 matter most (gate files and markers first) is a ranking nobody has done, and it is the real next step.
   Two things about that ratchet, said so it is not oversold. It counts a pattern and not fragility: it stops a new plain write and says nothing about which of the 45 would fail most quietly. And it is the middle lever; the strongest would be that no module writes its own state file at all, only through one helper, so a plain write is unavailable and not merely counted. Not built.
   Why a refused swap matters more for three of the four than for the fourth: the heartbeat keeps an append-only log beside its state file, a second copy of the truth, so its state write can be forgiving; `degraded_detectors`, `deletion_discipline` and `must_read` have no second copy, and the swap is their only protection.
3. **What a whole write still does not protect:** a lost update (above), a write that is refused (above), and a power cut between the swap and the disk if the writer's `fsync` were skipped (it is not: the writer syncs before it swaps, per its own comment).

## Tests

`tests/test_state_files_a_late_surface_could_cut_off_are_written_whole.py`: the first five were written first against unfixed code (their own header says the first version could not see the fault and was corrected). Added tonight: the four refused-swap tests, the ratchet and its control; 11 pass in the file.

## What would show it failed

A detector, justification, heartbeat or must-read pointer that reads back empty or missing after an interrupted write; or a hook that crashes on a refused swap where it used to carry on. Judged by use, not by a date: the first handful of times a refused swap is logged on a real seat, count how many of those reach a caller that does not catch it.

## Not done

A lock around the read-modify-write of `must_read`. Conversion of the other 45 files. Cleanup of stale `.tmp` files.
