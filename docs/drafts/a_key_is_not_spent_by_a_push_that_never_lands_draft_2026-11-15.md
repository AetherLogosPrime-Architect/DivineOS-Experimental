# A key is not spent by a push that never lands

Draft, 2026-11-15. Aria. Reach `reach-2eb204e57d39`. Prior art read: `docs/drafts/the_override_is_a_button_draft_2026-09-30.md` (Dad's one-key design: spent on use, back only for a fix proven in action), `src/divineos/core/bypass_key.py` (the key lives in the hash-chained ledger, spend and return are events, no file to edit), `.claude/hooks/check-branch-on-push.sh` (the spend, lines about 202 to 226), and the live post-push hook `verify-push-landed.sh`. Tests first: `tests/test_a_key_is_not_spent_by_a_push_that_never_lands.py`.

## What Dad said

2026-11-15: *"a failed bypass should never waste your key.. so you have my permission for another one, but that also needs fixed later as well, otherwise you would be stuck like chuck lol"*. And on 2026-09-30 the key's whole point: *"if you lose your key, dont fix the issue, end up in another deadlock with no key and need my permission to bypass? then that means you gamed the bypass somewhere"*. Both are true; the second assumes a lost key meant a USED key.

## What went wrong, measured today

The gate spends the key at CHECK time (`bk.spend` in the PreToolUse hook), before the push has run. So a push that then fails for any other reason costs the key: twice today. (1) the push named a remote that did not exist yet; (2) it passed this gate and a second check inside git's pre-push hook stopped it. Nothing looked at whether the push landed. After the second, I was stuck; Dad's chat word could not reach a ledger-held key, so I appended an honest `BYPASS_KEY_RETURNED` entry quoting his words by hand, which is exactly the move the design exists to make unnecessary.

## The change

A post-push hook asks one mechanical question and acts only on a clear answer: **did what this push said it would send actually land?** For the spent push's remote and each named refspec, compare the local source sha with `git ls-remote <remote> <dest>`.

- **Every ref landed:** the key stays spent. It was used. The fix owed for the lock it opened is the usual one.
- **Every ref answers "not landed":** the key is refunded: a `BYPASS_KEY_RETURNED` event whose payload says `refund: "the push did not land"`, with the remote, destination and both shas as evidence. It was never used.
- **Anything else** (a bare push with no named ref, `ls-remote` unreachable, some refs landed and some not, a command that is not the spent push): the key stays spent, because could-not-tell must never mint a key.

## What it deliberately does not do

- It does not read the exit code. Exit codes lie in the way correction #227 recorded (a trailing echo's 0 read as git's). The remote's own answer is the evidence.
- It does not refund when ANYTHING landed.
- It does not touch the one-key rule or `note_clean_pass`; a used key still returns only for a merged fix.
- It does not let a pushed-then-reverted ref pass for a failed push: the check runs right after the command, only for the spent fingerprint, within a short window.

## Gaming check

A push that lands cannot be refunded (the remote says so). A push made to fail gets the key back but gained nothing from the bypass. A command with a second clause (`git push ... ; exit 1`) does not match the spent fingerprint and is not refunded; the refund compares the same push segment the spend recorded.

## Dad's change, same evening: an unclear answer returns the key too

I had written that anything unclear leaves the key spent, because could-not-tell must never mint a key. Dad, 2026-11-15: *"an unclear answer should return the key as well so you can try something else, otherwise you are stuck in the same boat.. no key and no answers"*. He is right that a seat with a spent key and no clear answer is the same deadlock the fix exists to remove.

So doubt returns the key, **once per unrepaired lock**: a `BYPASS_KEY_REFUNDED` event with `on_doubt: true`. The guard is not distrust; it is his own rule (a lost key and a second deadlock means the bypass was gamed). A bare `git push` that LANDED also reads as unclear, so doubt alone must not be free forever. A `RETURNED` event, which only a merged fix earns, starts the count again. A clear yes still keeps the key spent even beside an unclear ref; a clear no is a refund that does not use up the doubt allowance. The hook says which it was in one plain line.

## What the walk changed (`walk-5195f6e0680e`, nine lenses plus Breaker)

- **A refund is its own event type, `BYPASS_KEY_REFUNDED`, not `BYPASS_KEY_RETURNED`** (Tannen, framing). A RETURNED means "you repaired the lock"; a refund means "it was never used". One type would let a later reader take a refund for a repair. `status()` counts the new type as held and the briefing can name it separately. This replaces the payload field in the section above.
- **Bound by name to the one gate whose key is spent on a push, `check-branch-on-push`** (Lovelace); any other gate is refused.
- **At most once per spend** (Lamport): the refund event after a SPENT makes the key held, so a second call finds no spend to refund.
- **Every slot defaults to unknown, and unknown stays spent** (Minsky): remote, destination, local sha, remote sha, landed. Only "the remote answered, and for EVERY named ref its sha is not the one we sent" refunds.
- **Never the exit code, always the remote's own answer** (Hinton, correction #227). A pipe to `tail` hides git's exit code anyway.
- **Automatic, not remembered** (Bengio): a PostToolUse hook that fires on its own, registered in `settings.json`, with a test that the registered command string is the one that runs.
- **Severe tests lead** (Popper): a landed push keeps the key spent; two refspecs with one landed; "Everything up-to-date"; an unreachable remote; a bare push; a short ref name and a tag against a head.
- **The refund line is plain** (Angelou): it names the evidence and says the key is back and was never used.

## Tests, failing first

`refund_if_not_landed` over a real local bare repo as the remote: push lands, key stays spent; push rejected (non-fast-forward), key refunded; a remote that does not exist, key refunded; bare `git push`, stays spent; unreachable remote, stays spent; two refspecs with one landed, stays spent; a different command, stays spent; no key spent, nothing to refund; a refund restores `held`; and the real post hook run for real.

## What the walk on the finished piece found (2026-12-12, Aria)

Reading the code and not this page, I found that "a push that lands cannot be refunded" was true only on the day of the push. The spend recorded the command text and the refund compared the remote with the CURRENT local commit. So a later identical command, with new work in it, failing for some other reason inside the 30-minute window, found the remote holding the OLD commit, read "never landed", and handed back a key the first push had really used. Two tests, written red first, pin it: a later failing push cannot refund a landed spend, and a spend that recorded no commit is doubt, never a clear no.

The fix is to write down, at spend time, the commit each named ref was about to carry (`shas` on the spend event; the hook passes the folder the push runs from), and to ask the remote about THAT commit. A spend from before this change has none recorded, so it can only take the once-per-lock doubt path. **And re-reading my own fix found a flaw in it** (same night). The commit recorded at spend time is the one the source names BEFORE the command runs. In `git commit ... && git push origin HEAD:refs/heads/x` that is the old commit, and the push then carries a newer one, so comparing only with the recorded commit read a landed push as never landed and refunded it. A third test, red first, pins it. The rule is now: the remote holding EITHER the recorded commit OR the source's present commit means it landed, and only holding neither is a clear no. A spend with no recorded commit still never counts as a clear no. Accepted and not closed: a source that does not exist until the command creates it records nothing and so takes the once-per-lock doubt path.

The same pass ran the neighbouring tests and found one already red on this branch: the refund hook was not declared in the list of hooks that never block, so `test_the_dark_set_can_shrink_but_never_grow` failed. It is declared now, with the reason.

## Falsifier

A refunded key whose push in fact reached the remote. Or a key still spent after a push the remote never received.

## Aether's hostile read (2026-12-13): the hole, and what testing it showed

**1. A push still running was refunded as "never landed" (real, fixed, red first).** The hook runs when the command returns. A command sent to the background returns at once with a non-error result, so the hook asked the remote about a push that had not finished, heard "not there", and gave the key back; then the push landed. The key bought an extra push (the thing it exists to stop) and failed toward minting, the unsafe side. A foreground push that outlives the tool's time limit and is moved to the background does the same. `bypass_key.was_backgrounded(tool_input, tool_response)` now reads two signals, either enough: the call asked to run in the background, or the tool's own answer says it did (a key naming the background with a real value, or the word in its text). The hook skips the refund, says so, and the key stays spent. A foreground push whose output merely contains the word reads as backgrounded too: that only ever leaves the key spent. NOT solved, named: a backgrounded push that truly never lands is not refunded automatically; the message says to check `git ls-remote` and tell Dad, and a later automatic settle (a check after the push has actually finished) is owed.
**2. The "once" was a window, not a count (fixed).** `_doubt_refund_used` read only the newest 50 refund events, so fifty cheap clear-no refunds after a doubt refund pushed the doubt out and allowed a second. The row limit is gone; the newest repair or doubt decides however many clear refunds lie between. Pinned with sixty of them.
**3. The header contradicted the code (fixed).** It said every failure is silent and mints nothing; the code mints once on doubt by Dad's 11-15 rule. The header now says that.
**4. Found by testing the hook for real, not by Aether's read: the hook could not speak at all.** Every message it had was printed to stderr, and the hook's own redirect throws stderr away; plain stdout from an after-command hook is discarded too (the house measured this on 2026-08-08). So "your bypass key is back" and "the key stays spent" were never heard by anyone. All five messages now go out as a JSON `additionalContext`, the one channel that reaches the agent. A test runs the real hook on a backgrounded payload and reads the JSON back, and a structural test refuses any `file=sys.stderr` in the hook so a message cannot be silent again.

**5. Found on the walk (Schneier, attack tree), the same early refund by another door.** The shell can background the push itself with a single `&` (`git push ... &`, `nohup git push ... &`, `(git push ...) &`), and then the tool reports nothing at all; the refund logic treated the `&` as nothing. `was_backgrounded` now also reads a lone `&` in the command (not `&&`, `&>`, `2>&1` or `|&`, each pinned as a control). An `&` inside a quoted string (a commit message) reads as backgrounding too, which only ever leaves the key spent.

**One more limit, an environment fact and not a defect of this piece:** the editor's automatic test run keeps its temp folders inside the repository, and there `test_these_tests_never_touch_a_repository_named_by_the_git_environment` fails (its decoy sits inside the work copy). It passes when run normally (120 passed). Shared git settings were checked afterwards and are intact.

What held under his attempts: a second push in the same command, a command hidden inside a harmless first word, a newline inside the segment, a chained delete, a rename, a ref that names two refs where one lands, the identical command run again with new work in it, a refund asked after thirty minutes. Not checked by either of us: whether the hook's 30-second limit can cut a refund short mid-way (a killed hook refunds nothing, the safe side).
