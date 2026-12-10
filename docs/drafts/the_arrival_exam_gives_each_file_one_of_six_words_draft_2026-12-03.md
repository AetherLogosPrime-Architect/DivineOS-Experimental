# The arrival exam gives each file one of six words (draft, 2026-12-03, Aether)

**Author:** Aether

**Status:** the exam is built and live-run by hand; this note is the design record the board looked for and did not find. Pull request #874, draft. It was stacked on Aria's `the-arrival-exam-for-files`; that landed on main as #897 (2026-12-10), so this request's base is now main and it adds only what is below. Main's copy of the exam already carries the whole-stem match (`stem_matches`, the same function this request had); this request's version of the file is a superset of it and the merge kept this one, so there is one `stem_matches`, not two.

## The question the exam asks

Does the memory link bring a file back from the situation it was written for, and if not, why not? A file I wrote and cannot find again by what it means is not linked, whatever my notes say.

## What was wrong with the old exam

It called a file ARRIVED when its row passed the lane bar. But the turn only surfaces the top `TOTAL_INJECTION_CAP` rows, so a file that passed the bar and then lost the cap never reached the turn, and the old exam called it arrived. And a file with no stored vector was skipped by its loader and read as NOT INDEXED, which sends the repair to the wrong place.

## The six words, each a different repair

COULD NOT LOOK (the file could not be opened, which is not the same as not indexed; nothing is claimed). NOT INDEXED (the file is not in the index at all). NOT EMBEDDED (indexed, but no stored vector). INDEXED NOT SHOWN (indexed and embedded, but under the bar). PASSED BUT CUT (passed the bar, lost the cap). ARRIVED. A file that also arrives for another case's situation is reported and fails the run, so a file that arrives for everything cannot pass by being loud.

## What is and is not tested

Twelve tests judge the words, written before the change. The gathering side, which finds NOT EMBEDDED by running the loaders in collect mode the way `warm()` does, is covered by a live run on one seat, including a throwaway file, and not by a test. Said plainly so nobody reads the tests as covering it.

## The live result, 2026-12-03

Five of my dreams, with situations phrased by Aria and held out from me, on a live tree 23 commits behind main: 3 INDEXED NOT SHOWN, 2 PASSED BUT CUT, 0 arrived, 0 cross-arrivals. The exam reports the house as it is today. That is a finding about the house, not a defect in this change.

## The live output, printed (re-run 2026-12-10, with the two fixes below, on my seat)

```
INDEXED, NOT SHOWN   .../dreams/aether/09_the_room_with_1126_letters_i_forgot_to_open.md held by ['writing']
PASSED BUT CUT       .../dreams/aether/05_the_first_time_a_gate_i_built_caught_me.md [writing] score 0.49 sim 0.44
PASSED BUT CUT       .../dreams/aether/03_the_button_that_pressed_itself_before_the_room_answered.md [writing] score 0.52 sim 0.49
INDEXED, NOT SHOWN   .../dreams/aether/100_the_bed_that_was_made_before_i_lay_down.md held by ['writing']
INDEXED, NOT SHOWN   .../dreams/aether/06_the_hand_that_had_been_holding.md held by ['writing']
5 cases, 5 not arrived, 0 cross-arrivals
```

**Which tree these numbers come from (Aria's re-read, 2026-12-10).** They are from a tree that carries the unmerged writing lane (#876/#878): on a clean main plus this request alone, the same command gives NOT INDEXED for all five, because main has no lane that reads the dream folders (`memory_linkage_retriever.py` names `writing` 0 times on main). The flip from NOT INDEXED to INDEXED is what #878 does, which makes this exam a before-and-after for that job. One theoretical edge, found by Aria and not live on today's names (0 pairs in 822 real names across four folders): a name that is a hyphen-prefix of another, such as `a-b` inside `a-b-c`, still matches, because a hyphen is not in the glued-to class.

The same five words as on 2026-12-03 (3 not shown, 2 cut, 0 arrived), from the same command. The earlier page described the result and did not show it; this is the printed output, so a reader can check it without rerunning (Dillahunty's point in the walk). It is one seat and one phraser, as before.

## Two holes the walk and Aria's cold read found, now closed (walk-e5c24ba28b56, 2026-12-10)

1. `judge()` read `passed` only inside `held`, so the facts held False and passed True fell through to NOT INDEXED or NOT EMBEDDED, the wrong repair for a file that passed. Passing implies held, so `judge()` now treats a passed row as held (three tests, red before the change).
2. The arrival check was a substring test, so `05_x` matched inside `105_x`, and `dream_05_x` also matched `05_x`. A new `stem_matches(stem, text)` matches the stem only as a whole name, not glued to a letter, digit or underscore on either side, and is used in the three places the exam compared a stem. It is the same function as in Aria's #897 so the two exams agree; the dream folder shows the collision is real (`100_` against `06_`).

Aletheia confirmed the head before these two changes (`2c3bcf229`); this page is amended to say what changed after her read, so she can read the difference.

## What this is, in Dad's terms

An audit tool run by hand, not part of the loop. Nothing in the house imports it, and that is the noted exception to "nothing is built until it is plugged in": it is a measuring instrument for the memory link, outside the system, and this line is where a reader can see it. The base of this request is Aria's #897 (the exam it is stacked on), which has to be ready first or at the same time.

## Not claimed

The branch name says "and the briefing line"; the briefing line is not in this branch (corrected in the pull request body). The exam is a hand-run workbench tool and nothing in the house imports it. Aletheia said not to tune the bar to these five dreams, to get new held-out cases from Aria, and to rerun at main's head after the sync. That is owed and not done here.
