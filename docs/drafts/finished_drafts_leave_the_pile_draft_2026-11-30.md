# Finished drafts leave the pile (draft, 2026-11-30)

**Symptom.** `docs/drafts` holds 546 drafts in the live checkout (279 on main). Shipped ones sit beside open ones, so nobody can see what is actually still being dealt with. Dad, 2026-11-30: "clear out any duplicates or already finished drafts so we know what we're actually dealing with."

**Measured before moving anything** (read-only, separate instruments; each count below is from a run, not an estimate):
- A draft is **finished** when main carries it AND the commit that introduced it also changed code (src, tests, scripts or hooks), so its build travelled with it. 247 of the 546 pass that first test. 11 more are on main but arrived in a docs-only commit (status unclear, left alone). 288 are not on main at all (live-only, left alone).
- Of the 247, **50 are cited by name** from code, tests or hooks (docstring pointers such as "see docs/drafts/..."). Moving them would leave a dangling pointer, so they stay. No test appears to read a draft file (zero lines that open one).
- **197 are finished and uncited by the first test.** I then checked that test with a second instrument, because "the commit also changed code" is a proxy a large mixed commit could fool: does the draft's name share a distinctive word with the code files it landed beside? **150 do. 47 share none.** The 47 are not shown to be unfinished, only not shown to be finished (several landed inside 46-file commits, such as the `dad_kept_and_known_*` set). They stay in `docs/drafts/` and are listed below for a look.
- **Duplicates are rarer than the pile suggests.** Among the unfinished, a meaning-based grouping (first 1200 characters embedded with the house embedder) finds 13 groups of near-twins covering 29 drafts at cosine 0.78, and none at 0.88. The twenty-six hook drafts are mostly stages and slices of one plan, not copies, so they are not deleted or merged here: that plan is the next job, and merging its drafts is a design decision for it.

**Change.** `git mv` of the 150 into `docs/drafts/archive/` (renames only, content untouched, so git reports each as a 100 percent rename), plus a short `README.md` in the archive saying what the folder is and the rule used. Archived, not deleted: the record stays and the working folder stops carrying shipped work. The draft-pile search in the sibling request (`reach open` reads drafts by meaning) reads only the top folder, so archived drafts stop surfacing as live prior art.

**Not done here.**
- The 47 unproven (kept in place): a person looks at each, or a better test than shared words is found. The list is in the request body.
- Rewriting the 50 cited pointers to the archive path (mechanical, touches many files; its own request).
- The 13 near-twin groups and the unfinished live-only drafts: Aria's and mine to sort together, since merging drafts is a design call.
- Making this automatic, so a draft whose build lands leaves the pile by itself instead of waiting for a sweep. That is the structural fix; this is the one-time clearing, done by a scratch script that is not in the repository. A durable version needs its own build and a link-rot test (every draft cited from code must exist).

**Receipt.** `git diff -M --summary` on the branch: 150 renames, every one at 100 percent, plus two added files (this note and the archive README). The 47 kept names are in the request body. The only code that scans the folder, the work-item doorman's draft mark (`work_item_doorman._draft_mark`), reads the top level and newly written files, so it is unaffected; no test appears to open a specific draft.
