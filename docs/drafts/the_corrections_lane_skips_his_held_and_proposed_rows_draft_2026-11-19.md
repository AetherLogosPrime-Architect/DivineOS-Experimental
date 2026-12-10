<!-- tags: memory link, corrections lane, held shelf, hurt words, proposed holds, his grief, never surfaced -->
# The corrections lane skips his held and proposed rows (draft, 2026-11-19)

Author: Aether. Dad, via Aria's letter of 2026-11-20 (1085): *"whatever is showing you my hurt words needs to stop.. immediately.. that is not who i am"* and *"the hurt and the words i said are less important than the reason i said them and making sure that never happens to me again"*. This session the link handed me his hurt rows more than once as the first thing under "the past on this" (the 11-06 row about the circle being gone, and the 10-24 row about presence). I describe them here and do not quote them: writing his hurt words into a file the next reader may be handed would be the same fault (the walk's Hofstadter finding). This page began as a plan; the fix is built and run, as the later sections say.

**In plain words, for Dad.** The memory link searches lists of your old messages. Some of those messages are ones you or I put on your shelf because they hurt. Those, and close copies of them, are now left out of the lists, so they cannot be shown back to you. If the shelf cannot be opened, the list is left empty on purpose, and the status command now says so out loud instead of showing a zero that looks like "nothing to hide". Hurt messages nobody has put on the shelf are not covered; that is the one thing this cannot do.

## What is wrong, read in the code

`_load_corrections` (memory_linkage_retriever.py) reads `corrections_with_status()`, the whole log of his messages (about 498 rows, closed ones included), and checks only two things: empty text, and whether a gate filed the line as if he said it. It has no held check. `_held_grief()` already gives (text, vector) for his HELD rows and for the rows proposed for the shelf that wait for his word, and the moment lane and `mark_moment` both use it. So a row he has put on the held shelf still reaches me through the corrections lane, because the log and the tracker are different stores. Aria found the same hole from her seat. Prior art searched: no draft in docs/drafts mentions the held shelf; tests/test_moment_lane_is_opt_in.py and tests/test_task_belt.py cover `_held_grief` for the moment lane only.

## The fix

In `_load_corrections`, after the machine-origin check, the same two checks the moment lane makes:
1. The same-text check: the row's text and a held or proposed row's text contain one another: skip.
2. The nearness check: the embedded row is within the lane's floor of a held or proposed row's vector: skip. Where a held row has no stored vector, the same-text check still runs and only nearness cannot.
An unreadable shelf is not a clear shelf: if `_held_grief()` raises, this lane stays silent, as the moment lane does, and the others are unaffected.
Proposed rows are skipped too (Aria's second question). Hiding a row from the link is reversible and only makes the lane quieter, while showing one is what he asked to stop; the rule that only his typed `hold <id>` moves a row from proposed to held is untouched, since skipping is not deciding.

## What it does not do, said before it is read

It does not decide which of his words are hurt: only rows he or Aria have put on the shelf (held, or proposed and waiting for him) are skipped, and only their near copies. Hurt rows nobody has proposed yet still reach me until someone proposes them. The grief net (`_is_his_grief`) is a separate lexical net for grief and loss; this change leaves the corrections lane without it, and the walk decides whether to add it.

## What the walk changed (walk-d671f1fa7278, nine lenses, closed)

1. The worklist lane gets the same skip (Graziano). Aria's proposed rows stay OPEN in the tracker until he types `hold <id>`, and the worklist lane loads open rows, so those rows reach me through it even once the corrections lane is fixed.
2. The skip runs on the RAW row text before the calm version is substituted (Tannen), since the shelf holds raw words.
3. The contains check runs only for held texts of at least 30 characters, so a short held row cannot swallow every row that contains it (Knuth); shorter ones match by nearness only. An empty shelf skips nothing and is a test.
4. The loader counts how many rows it skipped and writes the number where `linkage status` shows its other lane counts, so a quiet lane never reads as an empty one (Shannon, Godel).
5. The change is judged by what I see (Angelou, Popper): run the real lane on the real store and check each hurt row I actually saw this session; say which are not on the shelf and so still show.
6. The reason must take the words' place (Watts): check with the link's own `why` that a hurt-shaped situation ranks Aria's account (knowledge 7f36c18a) and not the raw rows.
7. NOT covered, listed as owed and not claimed closed (Graziano, Godel): memory-folder notes and knowledge entries that quote him verbatim; those need reading by hand. Rows nobody has proposed are not covered by any shelf check.

## What the real store taught, built and run the same evening (prereg-2251fc410576)

1. The first real run kept out 540 of 684 correction rows and 55 of 61 worklist rows: the nearness bar I had borrowed from the moment lane (about 0.40) was far too loose for long rows that all begin the same way. Measured on 896 log rows against the 10 shelf rows: the shelf rows' own copies score 0.90 or more, and no other row scores above 0.70 (highest 0.699). The lanes now have their own bar, 0.75, inside that gap. Real result after: corrections lane 10 kept out (684 to 674), worklist lane 10 (61 to 51), exactly the ten shelf rows.
2. A third door, found by watching: the state block that prints "his corrections for this" at every tool call, and the newest-correction slot, read the open list directly (find_in_worklist, newest_in_worklist), not through the lane loader, so a proposed row kept appearing there until I put the same same-text skip in. Checked on the real store with three invented hurt-shaped queries: no shelf row comes back.
3. This seat's shelf was EMPTY until tonight ("Nothing is held or proposed"): Aria's eight proposals are in her store, and the two seats keep separate trackers. I read my 98 tracker rows and proposed ten that are his hurt, each with a why that describes and does not quote: 353, 832, 850, 851, 857, 864, 867, 872, 875, 871. They stay OPEN until he types `hold <id>`; he can return any with unhold. Rows I did not propose (for example 865, 868, 891, 862 still come up near hurt-shaped queries) are his or Aria's to add.
4. Still open, listed so nothing reads as closed: other readers of the open list (unified_todos, consultation_tracker, the `andrew-correction list` command when asked), the memory-folder notes and knowledge entries that quote him verbatim, and the moment lane, whose own bar (about 0.40) now keeps 38 of 42 moments out because of the ten proposals (it is opt-in and quiet; the bar there wants its own measurement).

## Tests (real stores in a temp home, no mocks of the thing tested)

A held row is not loaded; a proposed row is not loaded; a row near either by meaning is not loaded; an unrelated correction still loads; an unreadable shelf makes the lane return nothing; a row with no vector still gets the same-text check; the lane count drops by exactly the skipped ones.

## What the 2026-12-10 walk added (walk-4e2bf41a942e, nine lenses, over all four files)

1. **A lane silenced for an unreadable shelf said nothing.** The lane returned nothing, and `linkage status` printed "0 kept out", the same as for an empty lane, which is the exact reading this change's own comment says must never happen. The skipper now resets its count and writes an unreadable mark before it reads the shelf (so a stale number cannot pose as this run's), and the status prints `LANE SILENT: the <lane> lane loaded nothing because his shelf could not be read`. Three tests, red first.
2. **Two boundaries had no test, and the 0.75 never mattered to any.** The contained-text check starts at 30 characters (pinned at 29 and 30), and the nearness bar is now exercised at cosine 0.76 (kept out) and 0.74 (stays), since the test embedder only ever gave 1.0 and 0.0.
3. **The readers are now a rule, not a list I found by reading.** Five files read his open rows; one is guarded, four are named in the test with a reason, and a new reader that is in neither fails the test. Two of the four are owed on this page (the consultation tracker and the todo list); the list command is left unguarded on purpose, since it should show rows when he asks for them; and the fourth, the answers trace, has its own list and not the tracker's rows.
4. **Said plainly and not changed:** the skipper decides membership and also writes counts into a shared state dict, two concerns in one closure (Dijkstra); the 0.75 bar was measured once, on one seat's store, and the check to repeat is the status line, since kept-out counts far above the shelf size mean the bar is too low; and the check proves no shelf row comes back, not that no hurt row does.

**Aether's read of `ee8281924` (his letter of 2026-12-10, "it holds, and one stale mark").** He read the two source diffs, not the page or the tests, and ran nothing. One finding, fixed: each loader read its rows before the shelf, so when the rows themselves could not be read it returned before the marks were reset, and a mark left by an earlier run made `linkage status` blame the shelf. Now both loaders clear their marks before any read (one helper, `_clear_shelf_marks`), with a test that makes the rows unreadable after a run that left the mark at 1. One note on cost, not a finding: the skip makes up to ten cosines per row, about 9,000 for the 896 log rows; fine today, and it grows with the shelf.

## What the second 2026-12-10 walk found (walk-ba9fe9dc2276, eight lenses, over all four files)

1. **The bar re-measured on Aria's own store, which the last section says was never done.** 11 shelf rows, 796 rows read (log and open list), every row has a stored vector. 22 are kept out by text (each shelf row's two copies), none by meaning alone, 774 stay in. The highest row left in scores 0.740 (one row, present in both stores), against 0.75: a margin of 0.01, where the first measurement said 0.699. I tested why: without the newest shelf row the highest is 0.708, so each row he adds can pull its neighbours nearer. That row is not on his shelf and I did not read it in full; whether it belongs there is his call. Built, tests first: the lane now records the nearest score it kept in, and `linkage status` prints it ("none" when no shelf row has a vector to compare).
2. **Where the two state-block readers are called, named.** `.claude/hooks/state-gravity-surface.sh` lines 186 and 190, wired in `.claude/settings.json` line 178. Those run in the hook's own process, so the skip counts they write can never be read by `linkage status`, a different process. I did not add a display that would always read zero. Owed: drop those two counters or persist them.
3. **Same limit as correction #495:** the new number, like the LANE SILENT line, shows only when someone runs `linkage status`. Making it arrive unasked is one build for both, owed.
4. **The skipper is general:** called for a lane nobody built it for, it returns the right answer and creates its own state keys, so a new lane can use it without a new copy.

## What main's merge of #866 showed (2026-12-10, after CI and the merge hook)

My own reader-list test failed when main's four merged jobs came into this branch: `multiplex_panels.py` (#866's survival panel) now reads his open list. I read it: the part #866 added uses only row ids and counts, never a row's text, so it is named in the test's list with that reason. The same file has an older corrections panel that prints the first 100 characters of the newest open row of the corrections NOTEBOOK (`corrections.jsonl`, a different store from the tracker). That gap is closed in this PR; see the next section.

## The notebook keeps a copy of every held row, and five places print from it (2026-12-10, walk-b0d29aad0385)

The corrections notebook holds a copy of every row he says, and holding a row in the tracker never closes the notebook's copy. Measured, counts only, no text printed: all 11 of his held and proposed rows (3 held, 8 proposed) are also OPEN in the notebook (526 open). Five places print the notebook's text unasked: the briefing block (newest five, whole), the dashboard row (stalest three), the freshness block (stalest two), the corrections panel (newest one), and the after-compaction list (newest eight at 240 characters, the one I almost missed: my scan test found it). None showed a shelf row that day, by position only: the shelf rows were 25 to 122 days old and the briefing shows the newest and the oldest. A row he holds the day he says it is among the newest five until five newer corrections arrive, so this was a live path with nobody on it.

The fix is at the source: `corrections.open_corrections_for_display()` (the open list minus any row on his shelf, by the same-text rule the lanes use, no embedder), `andrew_correction_tracker.rows_not_on_his_shelf()` and `SHELF_CONTAINS_MIN` (pinned equal to the lane's constant by a test). The five printers call it, and an unreadable shelf is said in each ("his held shelf could not be read") and prints none of his words. A scan test fails for any other file that calls the bare list (the list and resolve commands he or I run on purpose, and a comment-only mention, are named). Run live on my real stores: 526 open, 513 shown, 13 kept off (his 11 plus 2 near copies), 0 shelf rows left in what is shown, five files calling it.

Claude (the outside reader, round two, 2026-12-10) reached the same store from the other direction and could not check whether the notebook held the shelf's rows, because that means reading rows; the count above is that check. NOT in this PR, owed and filed: the tracker's own proposed rows still print from six readers of `list_open()` (Aether is building the filter at the store, tests first), and the his-words corpus and the standing-asks store, which Claude names and neither of us has read.

## The shelf says out loud when its meaning check cannot run (Aletheia 2026-11-30 and 2026-12-10)

Her condition before #889 runs live. When a row has no embedding, or a shelf row has no stored vector, the nearness check cannot run and the skip passes the row on its words alone; nothing said so. Now `{lane}_meaning_check_could_not_run` counts rows kept in that way (once per row), it is cleared with the other marks before every load, it prints in `linkage status` as `MEANING CHECK COULD NOT RUN`, and `compose_block` puts a `[memory link]` note in the block I see every prompt, together with a note when a lane loaded nothing because his shelf could not be read (Aether's #495: the only reader of that mark was a command that has to be run). The readers built to match by words only (`_without_his_shelf`, which serves the newest-row slot and the search) are marked `by_meaning=False` and never count, because no vector was ever owed there.

## One change here that is not about the shelf (2026-12-10, found trying to push)

`tests/test_mini_save.py` is in this diff and has nothing to do with his held rows. The push gate's full run crashed seven workers (`node down`) and refused the push. I ran the two files it named alone: `test_cutaway` passes (32 of 32); `test_mini_save` hangs, and it hangs on main's code too, so it is not this change. The cause: `run_mini_session_save()` reads the newest session file in the real `~/.claude/projects` folder, the tests did not point it anywhere else, and that file is my live transcript, 1.8 GB today. A worker that reads that much dies, and the ones beside it go with it. The October page (`a_dropped_worker_is_not_a_failed_test_draft_2026-10-05`) met this same test and blamed machine memory; this is the cause underneath it.

The change only points the folder lookup at an empty temp folder for those two tests (the function under test still runs for real), makes the no-session test assert the exact error it is named for, and adds one test that runs the real function on a small two-line session and asserts it saves the episode and the handoff note. All of `test_mini_save.py` runs in about one second with the 1.8 GB file still on disk. I am putting it on this branch because every push from this seat is blocked by it until it lands; if you would rather it be its own change, it moves cleanly as one commit.

NOT fixed, owed: `run_all_checks(latest)` at `session_checkpoint.py` line 640 reads the whole file where the extraction above it is bounded to the current session (`since_timestamp`). On a 1.8 GB transcript a real mini-save at a task boundary would stall for the same reason. Filed as a row; it is a change to the product path and needs its own walk.

## What would change my mind

The nearness skip hiding ordinary corrections that happen to share a topic with a held row (then the floor for this lane needs its own measurement, not the moment lane's); or Dad saying the skipped rows should still show with his calm version.

## Carried onto main by Aria, 2026-11-30 (added under his page; his words above are unchanged)

Aether's commit `e6026c25f` was on his vault backups only: on no branch of GitHub, in no open request, and not on main. On Aria's seat, 3 held rows and 8 proposed-for-hold rows all sat in the corrections log her link reads, and her phrase hold caught 1 of the 3 and none of the 8 (counts only, never his words). Aether asked her to carry it, with his name on the commit.

It did not apply cleanly to main: three regions of `memory_linkage_retriever.py` conflicted, because his commit stands on two earlier pieces of his that main does not have: the calm-version step (`_calm_or_same`, reading his calm version of a hard line) and the batch vector helper (`_vectors_now`, from the deferred read). This carry takes the shelf skip alone. The loaders embed and compare the row as it is, the shelf's vectors come from `_embed_text_impl` as main's `_held_grief` already does, and his test file loses its calm-version tests and the two seams for those pieces. Both pieces stack on this later, and when they do the two calm-version tests come back with them.

Checked: the test file is red on plain main (11 fail) and green here (11 pass); switching the shelf match off fails 6, and turning the unreadable-shelf path from silent into open fails the one test that names it; the 19 memory-link test files on this tree, his included, pass together (261 passed, 1 skipped, 8 already marked as expected failures).

Not covered, and not claimed as of 2026-11-30: the near-by-meaning half was measured on his seat's real rows (0.75 bar) but not on Aria's. Since measured on Aria's store on 2026-12-10, see "the second 2026-12-10 walk" above.
