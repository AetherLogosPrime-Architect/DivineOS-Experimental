# The watcher test waits for looks, not seconds, and its stand-ins no longer die of old age (draft, 2026-12-21)

## What was wrong

`tests/test_push_watcher_sees_a_planted_fault.py` plants a real fault (it kills one stand-in worker) and checks that the push watcher names it, then plants nothing and checks it names nothing. On a quiet machine it passed. On a busy one, such as a push running the whole suite beside it, it failed, and it was the test that blocked my #919 push. I had two wrong explanations before the right one, and I measured each.

1. **A fixed four-second pause after the kill**, and a 30-second ceiling from the repository's pytest settings (`timeout = 30`, pyproject line 89) while the quiet run itself takes 24 to 27 seconds. Under load the watcher had not finished its first look, or had finished one, when the test ended the run. Old test, 16, 24 and 32 busy loops beside it: failed 3 of 3 each.
2. **My first fix waited a fixed 120 seconds for the looks it needed**, and still failed 3 of 3 at 24 busy loops. I read that as the watcher stopping, and I was wrong: I ran the watcher by itself beside 40 busy loops with its output kept in a file and it was healthy, making a look every 25 to 30 seconds and never exiting.
3. **The real cause, found by that probe:** every stand-in process in the test (the hook, the test run, the workers) was started with `time.sleep(60)`. A look takes 10 to 35 seconds when the machine is starved, so the scenario outlived 60 seconds, the hook stand-in exited by itself, and the watcher did exactly what it is built to do and stopped, because its parent was gone. The test then waited for looks that could never come. A stand-in that dies of old age is an unplanted fault.

## What changed (one test file; no change to the watcher)

- The stand-ins live 1,800 seconds unless the test kills them, which its cleanup always does.
- The plant waits for looks: it waits until the watcher has recorded the worker present, kills the helper, waits until the watcher has recorded that it ended, then waits three more looks (the report's own check is clamped to the last look, so the full eight-look settle window was never needed and cost twenty quiet seconds in each of four tests).
- The waits fail on a stall, not on a total time: no new look for 300 seconds (the watcher writes a heartbeat every four looks and a look can take 35 seconds, so 140 seconds between lines is health), with a 900-second ceiling. The four scenario tests carry a 1,200-second pytest timeout mark instead of the 30-second default.
- A control: a test that the waits can fail. A log with no looks in it must fail all three waits and say which, and the same waits must pass on a log that says so.

## Aletheia's hold, and what it added (2026-12-21 03:55)

Making the stand-ins live 1,800 s turned a one-minute leak into a half-hour one, and she reproduced it: after two runs of the file she found sixteen stand-ins alive, their parents dead, each asleep for the full lifetime. On Windows killing a parent does not kill its child, and the cleanup only killed the hook, the decoy, the watcher and the worker numbers: the hook's own child (the test run) was reached by none of them, because the scenario kills the hook early ON PURPOSE (so the watcher sees its parent go) and after that nobody owns the run. An orphan also holds a handle on the folder it started in, so a work copy around this test could not be deleted until they were stopped. I found 28 of my own left by the many runs of the night, and stopped them by number.

The fix, three parts: the hook's descendants are written down before the hook is killed; the cleanup walks and kills whole trees (`_kill_tree`); and every scenario starts its stand-ins with a unique marker in their command line and, after cleanup, asserts that no live process carries it (killing any it finds, so a leak cannot outlive the failure that reports it). Two controls: the check can SEE a running stand-in, and the tree kill removes a parent's child too. Proof: after clearing the leftovers of earlier intermediate versions, one whole run left **zero** stand-ins alive (before the descendants fix, the new check itself failed every scenario with one process left, which is how I know it bites).

## Proof, counted on one test, the killed-helper one

| machine | old test | new test |
|---|---|---|
| quiet | passes in 20 s (2 of 2) | passes in 23 s; the whole file in 95 s (6 passed, 4 skipped on Windows) |
| 16 busy loops on 16 cores | failed 3 of 3 (first round of measurements) | passes 1 of 1 (84 s) |
| 24 busy loops on 16 cores | fails 3 of 3 | passes 1 of 1 (98 s) |
| 40 busy loops on 16 cores | fails 2 of 2 | passed 1 of 1 (395 s) with the longer first shape of the wait; not re-run after the wait was cut to three looks |

The last row is honest about what it is: the 40-loop pass was measured before the wait after the plant was shortened from the full settle window to three looks, so it is evidence for the stall-and-lifetime fix and not for the final constant. The first shape of the new test needed 50 s quiet and about 200 s at 24 loops; the final shape needs 23 s and 98 s.

## What this does not claim

- It does not claim the watcher is fast under load: it is not, and the report says how often it looked. A push on a starved machine produces a watcher report with few looks, and the existing "blind spot" line already prints that measured interval.
- A different real-world load (the suite's own worker count, memory pressure) was not tried; busy loops are the load I could name and count.
- The old test passes quietly because it never reached the settle window; this one reaches three looks past the plant. If the watcher's settle rule changes, the number is `_LOOKS_AFTER_THE_PLANT` in the test.
