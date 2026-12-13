# The push wrapper refuses an unfinished merge, and reads a full destination (draft, 2026-12-12, Aether)

**The idea, not a plan.**

## What happened

Two defects in `scripts/divineos_push.sh`, one found by an incident and one by the control built for it.

1. **A push of nothing read as success.** On #825 I chained "commit the merge, then push". The commit step reported nothing, so the merge sat staged and uncommitted. The wrapper pushed `HEAD`, which was still the OLD commit, found the remote already equal to it, and printed `PUSHED+VERIFIED`. I caught it only because the remote head the wrapper printed was not the head I expected. Nothing told me; the wrapper had verified the wrong thing correctly.
2. **A clean push reported as a failure, for a destination written in full.** Pushing `HEAD:refs/heads/x` works, and then the wrapper asks the remote for `refs/heads/refs/heads/x`, finds nothing, and prints `PUSH_FAILED_silently — remote ref missing`. Found when the control test for the first defect (the same repo with the merge finished must still push) failed for this reason. My real pushes use the short form (`HEAD:x`), which is why it never bit.

## The shape

- **Defect 1:** before running the push, the wrapper asks git whether a merge is in progress (`MERGE_HEAD` exists). If so it refuses, changes nothing, says "unfinished merge" in plain words and says what to do (finish the merge with a commit, then push), and records a REFUSED verdict. It never refuses on anything but git's own statement that a merge is unfinished. It cannot know what I meant to push, but a push in that state is never what anyone meant.
- **Defect 2:** after splitting the refspec, the destination drops a leading `refs/heads/` so the remote is asked for the branch it was given, in either form.

## What it does not do

It does not refuse other in-progress operations (a rebase, a cherry-pick): those are different states with different meanings and are not measured here. It does not change the memory wait, the verdict file, or anything about the suite. The control stays: the same repo with the merge finished still pushes, in both destination forms.

## Prior art, searched first

`divineos reach open` listed nine neighbours (landing line, landed-claim boundary, clerk base check, guard reads the act, push receipt, vault push, squash body, heavy work waits). I read each; none covers a push during an unfinished merge or a full-form destination, and a search of every draft for MERGE_HEAD, "unfinished merge" and "refs/heads/refs" found nothing. All nine were disposed as not relevant with their reasons.

## Steps

Draft (this) → walk → tests first (written, two red) → build → Aria reads → Aletheia.

## A third fix this request carries (the 12-05 one that never landed)

On 2026-12-05 a push to the Vault landed and this wrapper called it a failure, because the after-push check asked `origin` whatever had been pushed. The fix reads the remote the push actually named (the first word git knows as a remote) and verifies against that one, and has its own test (`tests/test_the_push_wrapper_verifies_the_remote_it_pushed_to.py`). It sat on my seat and in my vault backup only: main has neither the change nor the test, and no open request carried it. It is in this request because the wrapper on main differs from mine by exactly that, so the two new fixes cannot apply without it. Three fixes, one file, each with its own test.

## Not covered, said so it is not read as more

- The pre-push hook and a raw `git push` that does not go through the wrapper: a push in that state is not refused here. The house route is the wrapper and the pre-tool door guards pushes; a second check inside the hook would run only after the suite had already cost its minutes.
- Other half-finished states (a rebase, a cherry-pick, a revert in progress) have the same shape and are not measured here.
- The broader class "the push moved nothing" (the remote already equalled HEAD before the push, whatever the cause) is not caught; it needs a before-and-after read of the remote and changes the verdict word other hooks read, so it is owed on its own.
