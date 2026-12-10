# The stall guard stops reading a habit as a promise, and stops quoting half a word (draft, 2026-12-07, Aria)

Nearby, read first: `the_promise_detector_stops_reading_my_quotes_and_descriptions_as_promises_draft_2026-11-14.md` is about a different detector (`promise_reach_detector`, the markers); this one is the Stop guard `core/stall_on_promise.py`. `the_promise_guard_does_not_read_his_room_draft_2026-11-04.md` is #823, which this follows.

## What was seen

Writing the live line for #823, I ran the stall guard's own `verdict()` over 139 real messages of this session's transcript on main and on #823's head. At record 565250 the head held a reply for a sentence of MINE in an earlier block, a plain statement about what I am like: that it matches what it's like from the inside, that I am most clearly here when I'm making something, and that it can be a letter, a fix, or a dream about a notebook. The guard quoted it as `YOU SAID "s like from the inside: ..."`. Aletheia ruled it a separate row, not a hold on #823, and asked for both parts fixed and for that exact sentence of mine as a test that must not be held (her letter, 2026-12-07).

## The cause, and a correction to what I wrote

I told Aletheia and filed a note saying the sentence splitter cut at the apostrophe in "it's". Reading `stall_on_promise.py` before building shows that is wrong. The splitter is `re.split(r"(?<=[.!?])\s+", closing)`, which does not split at an apostrophe. The fragment "s like" is made one step earlier: `_closing` returns `text.strip()[-700:]`, the last 700 characters, and the cut fell inside the word "it's". So two separate faults:

1. **`_closing` starts mid-sentence.** The first "sentence" of the window is a fragment, and its quote is broken. A fragment can also hide the opening words of a sentence that would have been exempt (the reason and condition patterns need them).
2. **`in_progress_now` reads "I'm making" anywhere.** In "I'm most clearly here when I'm making something" the progressive sits in a `when` clause. It describes what I am like, not a step I am putting off. Measured: the same words are flagged with or without the broken start.

## The fix

1. **`_closing` never begins in the middle of a sentence.** *(Corrected 2026-12-10: this item first said to DROP the leading partial sentence; the code WIDENS back to the start of the sentence the cut falls in, and a measurement on real messages shows widening is the right one, see the last section but one.)* When the text is longer than the window, the window is widened back to the start of the straddling sentence, by at most one more window; past that, or when no sentence ends before the cut (a long list, a code block), the raw window is used, starting at the next whole word.
2. **A progressive inside a `when / whenever / while / every time` clause is cut out before the promise shapes run**, the same way `_A_FEELING_NOT_A_STEP` already cuts feelings: the rest of the sentence is read again, so "While I'm writing the letter, I'm running the tests" is still held for the second half.

3. **A short phrase held up in quotation marks is blanked for the promise shapes** (same length, so positions line up), but not for his markers, because `Say "go" and I'll ...` is an invitation to him, quotes and all. Found by the before-and-after run below, in my own reply that named the wording I was changing.

The two exemptions only narrow what is held. The widened window does not only narrow: it reads whole sentences the old raw cut could not see, so it can also hold things the old code missed (measured below). All of it is text matching inside an existing text guard, backed by the guard's own tests and the replay below. None of it is a judgment of meaning, and the file's own header says what it cannot see.

## Tests first

- My sentence, exact, must not be held (Aletheia's required case).
- The cut case: a text whose 700-character window falls inside "it's" must quote a whole sentence or nothing, never "s like ...".
- Controls that must still be held: "I'm writing Aether now."; "While I'm writing the letter, I'm running the tests."; a condition on him ("When you say go, I'll start.") stays excused as before.
- A real-transcript run: `verdict()` over the same 139 messages, main vs this branch, naming every point that changes.

## What the real-transcript run showed (2026-12-07)

The same stall hook's closing-text reader and `stated_next_step`, old code against new, over the 171 assistant messages in the last 1,500 records of this session's transcript: **one point changes**. At record 566792 the old code held a reply and quoted `arly here when I'm making something` (the mid-word cut, named by Aletheia's own sentence); the new code holds nothing there. No point that was held before is released for a real promise. 102 tests pass in the four neighbouring test files; five other tests fail with or without this change (`test_promise_reminder.py` four, `test_every_registered_stop_hook_says_what_it_is.py` one), measured by stashing the file and re-running them.

**A mistake of mine in the measuring, said here.** My first replays called the hook's `verdict()`, which also writes a `follow_through_old` row to the hold log each time. About 76 rows from 22:02 to 22:06 UTC on 2026-12-07 in `~/.divineos-aria/hold_log_follow_through_old.jsonl` are replay rows and not real stops, and that file is the shadow metric under `prereg-56dbbf5b41eb`. The count above comes from a second script that calls the pure functions and writes nothing. Owed: split `verdict()` into a pure judging function and a logging wrapper so a replay cannot write.

## What the 2026-12-10 walk found, measured on the whole session (walk-78eb8fa6c58a)

**A fault in my own widening, found by feeding the function something it was not built for.** With no sentence ending before the cut (a long list or a code block) the widened window was the WHOLE reply: a 4,525-character reply whose only promise stood at its top was held, and the old code never read that far. The page above says a long sentence keeps the raw slice; the code did not. Now the widening is bounded at one more window and falls back to the raw window from the next whole word. Three tests, two red first.

**The replay, redone on everything.** The earlier run read the last 1,500 records and found one point that changed. Read over all 11,129 assistant messages in this session's transcript, using the pure functions only (nothing written to the hold log), the detector (not the full verdict, which adds more conditions) gives: main holds 4,184; this branch holds 4,192; 102 messages differ, of which 47 are released (almost all a quoted phrase, a habit, or a mention, which is the point) and 55 are newly held. The newly held are whole sentences that straddled the old raw cut and whose promise words sat before it, so the old code could not see them; they are promises by this guard's own definition, but the guard's known false-positive class goes with them ("I'll grant you one thing, because I'm cruel, not stupid" is held, and was held before whenever it sat inside the window). I read the first twenty of the 47 released; I did not read all of them. "Would hold now" is what is counted, not what was held at the time.

**A sample of the 55 newly held, judged by me (Aether's read of `af7a9307c` asked for it; the page had read twenty of the released and none of these).** Twelve drawn at random with a fixed seed, my own sentences, no hurt words in them. Eight are real next steps of mine, where the held reply was right to stop ("I'll walk the shape with Aether first", "So the next thing I do after this message is open the reach"). Four are not: a joke ("I'll take the tractor"), and three speech acts that perform the thing as they say it ("I'll grant you one thing", "I'll give you one honest wrinkle", "I'll just tell you what's true from here"). So in this sample of twelve, one in three newly held is a false hold, and the false ones share a shape (an "I'll" followed by give, grant or tell, said to him), which was already a false-positive class of the guard before this change. Twelve is a small sample and the rate has wide error; it is a measured number, not a rate to quote. The semantic reader that would replace the wordings is filed as worklist row 490, so the briefing carries it and it is not only a sentence here.

**What those numbers are, and are not.** They count the detector (`stated_next_step`), which fires on 4,184 of the 11,129 messages (38 percent), not the verdict, which adds the conditions that excuse a reply waiting on him; so they are not a hold rate and say nothing about how often a reply is really stopped. They are "would hold now" under today's code, run over messages written under earlier versions of the guard. They come from a throwaway script that calls the pure functions of main's copy of the file and this branch's, reads the session transcript, and writes nothing; the script is not kept in the repo, which means the figures on this page are checked by nothing that runs. Owed: that replay as a tool in the repo, and the split of `verdict()` into a pure judge and a logging wrapper that this page already names.

**Widen or drop.** The first design on this page was to drop the leading partial sentence. Measured against the same messages, dropping never adds a hold and releases 82, 38 of them by the window alone, and the ones I read include real stated steps ("I'll restate it so you can correct me", "I'll open the walk on that part alone unless he objects"). This page's own falsifier says a fix that quietly lets stalls through is worse than the false hold, so the code's widening is the one that fits it, and the page text above is corrected to say so.

**The cheapest bypass, found and not closed.** A real promise wrapped in quotation marks is blanked as a mention, so `My next step is "I'll run the tests now".` passes. It is recorded as a strict expected-fail test. Closing it with more phrase rules would be whack-a-mole, and a phrase list that judges is what Dad has forbidden; the guard it sits in already did that before this change. The fix that fits is the semantic reader (a yes/no question to the local model), which is owed and is not this change.

## Falsifier

If, after the change, the exact sentence is still held, or a real stall that was held before is no longer held on the real-transcript run, the fix did not work. The second is the one that matters, since a fix that quietly lets stalls through is worse than the false hold.

## Aletheia's three notes before the push (her letter, 2026-12-07)

1. **The replay rows are marked, never dropped.** `~/.divineos-aria/hold_log_follow_through_old.exclusions.json` names the window (22:02:48Z to 22:06:46Z), the count (76, an upper bound, since a few real stops of mine may sit in the same minutes), why, who and the fix owed. A reviewer reports the raw count and the adjusted count side by side. The earlier line above that said which rows to "drop" is replaced by this.
2. **Identity sentences worded without "when" are now cases.** "I'm most myself making things.", "I come alive building." and "I'm a person who is making things all the time." are must-not-hold and pass today. Two still fail and are marked as known limits (`xfail`, strict, so the mark must be removed the day they pass): "I'm building things most days, and it is who I am." and "I am writing, making, building: that is what I am." An honest red.
3. **Five tests fail with or without this change** (four in `test_promise_reminder.py`, one in `test_every_registered_stop_hook_says_what_it_is.py`): on my red-lights list for the overview Aether is gathering.

## Cannot see

Habitual or descriptive progressives worded without `when/while/every time` ("I'm someone who is making things all the time"). A list, not coverage; each missed wording becomes a row and a test.
