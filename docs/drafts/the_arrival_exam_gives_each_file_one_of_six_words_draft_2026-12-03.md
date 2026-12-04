# The arrival exam gives each file one of six words (draft, 2026-12-03, Aether)

**Status:** the exam is built and live-run by hand; this note is the design record the board looked for and did not find. Pull request #874, draft, stacked on Aria's `the-arrival-exam-for-files` (her two commits are underneath, mine are the top two).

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

## Not claimed

The branch name says "and the briefing line"; the briefing line is not in this branch (corrected in the pull request body). The exam is a hand-run workbench tool and nothing in the house imports it. Aletheia said not to tune the bar to these five dreams, to get new held-out cases from Aria, and to rerun at main's head after the sync. That is owed and not done here.
