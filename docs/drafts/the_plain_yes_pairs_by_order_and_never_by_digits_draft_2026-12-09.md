# The plain yes pairs by order, never by digits (draft, 2026-12-09, Aria)

Follow-up to #879, the third thing owed from Aether's cold read (2026-12-08, finding 2). Reach `reach-4813f64e3c44`, one hit disposed as not relevant.

## What is wrong, in one picture

When Dad says a plain "yes" in chat, the tool decides which question the yes answered by looking at my message just before it and asking: does this message contain the row's number? So a message of mine that says "PR #879 is ready" or "I read 149 lines" contains a number, and if that number happens to be a row id, his unrelated "yes" gets filed as consent to put that row on the held shelf, which is where his hurt is kept. The tool is reading digits, and digits do not mean what the sentence means. It is a clerk who files a signature on the first form that has the right number on it, whatever the form says.

## The change

The pairing is decided by the order of events, which the tool can see for itself, and not by the numbers in my sentence.

1. **`propose_hold` records when the proposal was made** (a new column, `proposed_at`, an ISO time in UTC). A proposal moves nothing, as before; it now also remembers its own moment.
2. **`confirm_hold_plain` accepts only his first real message after that moment.** For each row, the pairing reply is the first message he typed after that row's proposal. His words must be in that message. If his first message after the proposal was about something else, the yes that comes later does not count: the row needs to be asked again (withdraw it with `unhold` and propose it again, which gives it a new moment). That is the strict direction on purpose; the cost is one more question, never a wrong filing.
3. **The message of mine just before his reply must still name the row.** That rule stays, as the receipt needs the question that was asked. But it is now one condition among two and no longer the only one, so a number in a PR title can no longer pair a yes by itself.
4. **A row proposed before the moment was kept** has no `proposed_at`. It is refused with the plain reason ("proposed before the time was kept; withdraw it and propose it again"), not guessed at.
5. **The receipt gains two lines**: when the proposal was made and when he said it, so a reader can see the order for themselves.

To place his messages in time the tool needs the time of each event, which the transcript already carries. `_conversation` keeps returning pairs of (who, text), unchanged for everything that uses it; a new `_timeline` returns (who, text, when) and `_conversation` is its projection.

## What it must not do

- Move a row on a yes that came before the proposal, or that is not his first message after it (the pinned cases).
- Break the exact `hold <number>` line (`confirm_hold`), which is untouched.
- Refuse a clean pair: propose rows, ask in chat naming them, he says yes as his next message. That still moves them.

## Tests (first, and they must fail on the current code)

- A yes that comes **before** the proposal does not move the row, even when my message before it names the row.
- His **first** message after the proposal is something else, and a yes follows: refused (the strict direction), with the reason.
- **A number that is not a row**: my message mentions the row's number inside "PR #N is ready", and his unrelated "yes" follows. Today this moves the row; it must not. (The test that carries the proof.)
- A clean pair still moves the rows and the receipt carries both times.
- A row **without a time** (proposed before this change) is refused with the plain reason.
- Two rows proposed together and answered by one yes both move; two rows proposed at different moments, with a message of his between them, only the later one can pair with the later yes.
- `_conversation` still returns (who, text) pairs; the old reader tests still pass.

## What the walk changed (walk-ac89470874a0, nine lenses, scope written one file per line)

- **Lamport**: order is on wall-clock times from two writers (python writes the proposal time, the harness writes his message time). That is a total order only on one machine with one clock, and the page now says so. Both times are parsed to instants (never compared as strings: `Z` and `+00:00` compare wrongly), and a record with no readable time cannot be placed and is refused, never guessed.
- **Norman**: the cost of the strict rule must land on me and never on him. The refusal tells me to ask again (`unhold`, propose, ask) and never tells him to retype anything; a test pins that wording.
- **Breaker**: Dad's sentence, written before he has to: *you told me my plain yes was enough and I said yes and nothing moved* (or, worse, *a row of my hurt moved on a yes I gave about lunch*). Cases added: his reply landing while my propose command is still running (refused, by design); a record with no time; `Z` against `+00:00`; a row proposed before the time was kept; two rows proposed at different moments and one yes.
- **Lovelace**: the same yes typed twice (the first after the proposal pairs, later ones are ignored); a resumed session that copies old records with their original times (they land before the proposal and cannot pair); a message he types while I work.
- **Watts**: the tool reads a transcript that includes this very conversation, where row numbers and PR numbers appear all day. Every test runs on an isolated store and a fixture transcript, never the real held shelf.
- **Polya**: the proof by failure comes first (the number-in-a-PR-title case must move the row on the current code and be refused on the new), then the old suite keeps its meaning with only the helper that builds records changing.
- **Maturana_Varela**: the receipt carries the time of the proposal and the time of his reply, so a later reader can re-derive the pairing without trusting me.
- **Carmack**: one timestamp string more per event in a list the reader already builds; no second pass over the file and no new cost class. The memory the reader keeps (the text of every message) is unchanged and still named as the one unbounded part.
- **Bengio**: the bug was a pattern-match (the digits appear, so it must be about the row) overriding what the tool knew; the fix puts the check in the structure (order), which a pattern cannot imitate.

## A cost the first version did not name (Aether's cold read of e43e34c25, 2026-12-09)

The message of mine that must name the row is my LAST message before his reply. If I propose, ask, and then send something else before he answers, the asking is no longer the last one, and the row is refused with "did not name". That fails closed (safe), and the way through is the one the refusal prints (unhold, propose again, ask again), so it is a cost and not a flaw. A test pins it, and a second pins that a proposal withdrawn and made again gets a NEW moment, so a yes that answered the first proposal cannot pair with the second.

## A boundary the second 2026-12-10 walk found, and fixed (Aria, walk-335dbbb85780, nine lenses, over all thirteen files)

`names_the_row` meant to say a message names a row only as a whole number, and it did for "1490" and "2149". It still counted a number inside a decimal or a dotted version: "0.149", "2.149.0" and "149.5" each named row 149 (probed on this tree, with controls that a plain "#149" and a sentence ending "row 149." named it and that "1490" did not). That mattered because "my last message names the row" is one of the two conditions for a plain yes to hold a row. The first condition, his first message after the proposal, still decides, so this was a way for a coincidence to satisfy the second condition and not a way to move a row alone. Fixed with the pattern refusing a digit or a digit-and-dot before the number and a dot-and-digit after it; three tests written first and red, two controls, all 34 in the file green. The same probe found a second small thing: naming the same row twice held it and then also refused it as "already held", so the command printed success and failure for one row and exited 1. The ids are now taken once, in order, with a test written first.

## What it cannot see

Whether his yes MEANT yes. That stays a written judgment (`--meaning`) kept beside the quote, as before. A reply that sits at the same second as the proposal is treated as not after it. Clock differences between the transcript and the tool are tiny on one machine and are not corrected for.

## Falsifier

If a row is ever put on the shelf by a yes that was not his first message after the row's proposal, or a clean pair is refused, this was wrong and reopens.
