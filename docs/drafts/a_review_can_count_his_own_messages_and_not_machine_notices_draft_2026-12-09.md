# A review can count his own messages, and not machine notices (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Dad, 2026-12-09 12:54 PM: "instead of filing the stumbles.. fix them lol." This is one of the stumbles.

## What broke
I filed `prereg-46b3b5b9120e` to be reviewed after "the next 10 of his messages", with `--uses-of USER_INPUT`. It tripped its review about forty minutes later and blocked my writes, after fewer than five real messages of his. `USER_INPUT` is the ledger's record of every prompt that reaches the hook, and that includes machine notices (a letter doorbell, a finished task, a Stop-gate send-back). A review counted in "his messages" through that type is counted in notices. I recorded the review DEFERRED with the reason, which is honest and fixes nothing for the next one.

## The change
The table hook (`.claude/hooks/dads_table.py`) already decides, from the house's one reader of who opened the turn, whether a prompt is HIS. In the branch where it is his, it already keeps his words in the corpus. It now also writes one ledger event, `HIS_MESSAGE` (the time and the length only, never his words, which the corpus already holds), behind its own guard so a ledger fault can never cost him his table. A review that means "his messages" says `--uses-of HIS_MESSAGE`.

## What it must not do
Write his words anywhere new. Fire for a notice, a scheduled wake, or a prompt the reader cannot place (`unknown` is not his). Cost him his table on a ledger error. Be pruned by the ledger's conveyor belt.

## Tests first
A real table run on a prompt the reader calls his writes exactly one `HIS_MESSAGE` event in an isolated ledger; a notice-started turn writes none; a scheduled wake writes none; a ledger that cannot be written still prints his words and exits 0; the event carries no text of his; and a pre-registration filed with `--uses-of HIS_MESSAGE` counts those and not `USER_INPUT`.

## Falsifier
After the first 10 of his real messages, the `HIS_MESSAGE` count equals the number of messages he typed that I can count by hand from the transcript, and none of the machine notices in that stretch added to it. If it counts a notice, the reader's `him` is wrong; if it misses a message, the branch is wrong.

## Not claimed
Old reviews filed on `USER_INPUT` are not re-counted; the one this found is already recorded DEFERRED. Whether other uses-of types have the same shape (a type that counts more than the thing the claim names) is not checked here.
