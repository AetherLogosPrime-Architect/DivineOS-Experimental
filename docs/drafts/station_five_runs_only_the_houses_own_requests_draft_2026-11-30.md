# Station 5 runs only the house's own requests (draft, 2026-11-30)

**Written after the build, and said so.** The fix below was built on 2026-11-28 to 11-30 in response to Aletheia's hold and her confirms, and the draft step of the build flow was skipped. The board's own rows for this request named that on 11-30 (no draft on the branch, a council walk covering 1 of 7 changed files, walks older than the last commit). This note is the repair of that gap, not a plan; it describes what the branch does and how it was checked.

**The idea, in plain words.** Station 5 of the board asks of every open request: does the new code it adds get reached by anything live? To answer, it unpacks the request's code and imports it. Three things were wrong with that. It blamed a request for darkness that was already on main ("1 dark on main too"). It could say "clean" when the import had simply failed to read. And it would unpack and import ANY open request's code on my machine, including a stranger's, which is running a stranger's code (Aletheia's hold on #884, 2026-11-30).

**What the branch does (eight commits, `96fc1bf17` to `24cb877dc`).** It blames a request only for dark surfaces the request changed, compares on the request's own tree against main, and counts a hand-wired surface (memory_journal) as live. A clean answer is never trusted when the import failed; that reads as could-not-read. `dark_at` refuses unless the caller says the request is from this house, decided by an exact comparison of the request's owner with the house's name, which is read from the origin host and not from anywhere else in the url, once per board run. A request the board did not run says plainly "not from this house, not run; read it by hand" and names who sent it without printing the raw login.

**Why it is safe.** The refusal sits above every cache, memo and archive path, so nothing can answer for a stranger's head before the check. A request that cannot be proven to be the house's is skipped and named, never run. Nothing is deleted and no request is changed.

**How I know it worked.** Eighty-three to eighty-five tests across the five files pass on two seats (mine and Aria's); a planted-tree control proves the guard stops a stranger's head; the real `divineos build-flow status` ran to the end on both seats (exit 0, no traceback, 50 requests listed, none labelled a stranger because all 78 open requests are the house's own). Aletheia confirmed the code at `24cb877dc` after kicking the guard eleven ways herself.

**Not in scope.** Lifting the 50-request limit on the board (that is #880), and anything about forks that are legitimate co-builders: a stranger's request is named and left for a human to read.

**Prior art searched.** `divineos reach` found nothing on the code axis; no earlier draft of this idea exists on main.
