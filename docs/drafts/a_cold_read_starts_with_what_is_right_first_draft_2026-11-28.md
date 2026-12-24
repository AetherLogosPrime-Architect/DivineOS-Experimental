# A cold read starts with what is right first (draft, 2026-11-28)

**What Dad asked.** 2026-11-27: "Yes we should make it a practice that for every issue you both point out you should look for something positive to say as well ? so what works is recognized as well as what doesnt". Recorded as goal 3 as a starter shape and not a phrase check: reach, draft, walk, Aria, build.

**Why it is worth a build and not a note.** A note I have to remember is the shelf Dad keeps naming. Tonight I wrote cold reads of Aria's two branches by hand; both happened to open on what was right, but only because I held the thought. The reads Aletheia sends me are findings first (A, B, C) and the good news is a line at the end. A reader who opens on the defect reads the rest to defend; a reader who opens on what is solid reads the rest to improve it. And a "what that part got right" line under each finding makes the reader prove they understood the part before they criticise it, which is also how a finding stays exact. His own reason is the reason: what works gets recognised, so it gets kept.

**What exists (reach `reach-440741490098`).** Nothing writes a cold read's shape: the `Reading:` header is a convention the board parses (station 4), `divineos landing --request` prints a body for a request to Aletheia, and an audit finding has fields (severity, category, description). Nothing offers the reader a starting page. NOT FOUND on the code axis; the knowledge store holds only the instruction.

**The shape (a starter, never a judge).** `divineos cold-read start <branch>` prints a draft letter, or writes it where `--out` says (it never picks a folder itself; the first draft of this note said it wrote into the letters folder, and the built command does not), with:
1. the `**Reading:** <branch>` header, already filled, because station 4 needs it and I forget it;
2. **What is right first**, pre-filled with FACTS the tool can read and not opinions: the files and lines changed, the tests the change touches, and whether the tests fail when the change is removed (the tool can run that on a throwaway copy, and says "not run" when it did not, never a quiet pass);
3. **Findings**, each as a pair of lines: the finding, and *what this part got right*;
4. **Grade and prediction**, the self-grade slot from rule 13.

It checks nothing about the words I write. If I leave a slot blank, the tool leaves it blank and says "unfilled" in the letter's own text. A semantic check that the positive is real (not "this part exists") would be a separate, later, model-read step; a phrase list is refused by rule 15.

**What this does not do.** It does not make a positive up. It does not stop a finding. It orders the page so that what is right is the first thing read and the thing each finding is anchored to.

**Decided with Aria (her letter 2026-11-28, her reasoning kept).**
- **(a) When the reader writes "what is right".** Neither before the diff (then it is the author's claim restated, not a reading) nor after the findings (rationalised). After reading and running, before the first finding. The tool cannot enforce the time; it enforces the ORDER ON THE PAGE: that slot comes first and each finding is a pair, so a finding cannot be written without its "what this part got right" line under it.
- **(b) The tests-fail-without-the-change fact: on by default whenever the change touches tests.** It is the strongest fact on the page. For a large change run only the changed test files, not the neighbours; `--no-ablation` skips it and writes "not run: <reason>" into the letter. A quiet skip is forbidden.
- **(c) Only the reads we write, at first.** Dad's words were "for every issue you both point out", which is the two of us. Aletheia is sovereign and her reads already end on what is right; a starter for her would be an offer carried by Dad, never a requirement.
- **The guard against the page becoming a ritual.** The "what this part got right" line needs something observable in it: a test name, a function, a line, a number. "This part exists" is the platitude the page exists to prevent. The tool pre-fills the SYMBOLS the change touches (functions and tests, read from the diff) so the reader has something concrete to anchor to. And the positive is about the CHANGE, not the author: "the control fails without the fix" is information, "nice work" is flattery, and Dad's reason (what works gets recognised so it gets kept) holds only for the first. A model-read check later can ask whether a line names something; never a phrase list.

**Walk and build.** Council walk (lenses opened first), tests first, then the build, in a work copy; the starter is a CLI command in the house, so it is a repo change that goes through Aletheia.

## Added 2026-12-22: the tests now tell git the truth on real repositories

Aletheia ran her own harness against this branch on 2026-12-21: fourteen real small git repositories, each compared with git's own answers, all fourteen passed. She then planted twelve faults in the page-builder and ran this PR's first fifteen tests against them: only five were caught, and seven survived (the file list and the symbols compared tip to tip, added files left in the "without the change" run, an error counted as a failure of the test, a skipped test counted as a pass, the temporary work copy never removed, and a judgement slot pre-filled with a guessed positive). Her real-repository harness caught all seven.

So `tests/test_the_starter_page_tells_git_the_truth_on_real_repos.py` is that harness written as thirteen house tests, with her permission: each builds a real repository, asks for the page, and compares what it says with what git says. They pin, in plain terms: the files named are exactly what the branch changed since it left main and nothing main did later; the symbols named are the branch's own; a test that passes without the change is called out as unable to catch it; a test that cannot load without the change counts as failing there; a skipped test is not a pass; skipping the with-and-without run needs a stated reason and the page then says why; an unknown branch is an error and never an empty page; every judgement slot stays "unfilled"; and the repository is left exactly as found (its head, its working tree, its list of work copies, its references).

This branch was also rebuilt on 2026-12-22 on top of today's main (one conflict, a list of files in the architecture page, resolved by keeping both sides). The command line itself, `divineos cold-read start`, has not been run from inside a real house checkout; that is named here so no one reads this note as saying it has.

Author: aether
