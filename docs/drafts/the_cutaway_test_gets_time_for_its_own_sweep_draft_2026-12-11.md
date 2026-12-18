# The cut-away test gets time for its own sweep (draft, 2026-12-11, Aether)

**What happened.** Bringing two old requests up to date with main (#850 and #847), the merge-time test run refused both at the same place: tests/test_cutaway.py, killed by the repo-wide 30 second test limit. I had told Dad the first refusal was probably my machine being busy and would clear on a quiet one. At 4 AM on a quiet machine it was refused again, so that guess was wrong, and I took the test apart instead of rerunning it. The tool itself is described in the older note `the_cutaway_checker_draft_2026-10-28.md`.

**What the test is.** One module-level fixture runs a whole sweep: child pytest runs over a miniature project with deliberate fakes. Alone it takes about 16 seconds (32 tests pass in 16.6 s, measured in the live checkout and in a clean copy of main). The repo limit counts fixture setup against the first test, and the merge-time run starts hundreds of test files in parallel, so the child runs get slower than 30 seconds and the test is killed. It is a time-limit problem inside a crowded run, not a fault in #850 or #847, which do not touch the cut-away tool.

**The change.** One line in tests/test_cutaway.py: `pytestmark = pytest.mark.timeout(300)`, with a comment saying why. The repo already does this for other sweeping tests (test_a_bell_notices_the_other_bell, test_claim_overlap_surface, test_cli).

**Proof it is the cause and the fix.** Control run: with the limit forced down to 5 seconds, the copy without the mark is killed ("Timeout"), and the copy with the mark passes (32 passed in 16.7 s). The mark overrides the limit, which is what shows it is applied.

**What this does not prove.** I have not rerun #850 or #847 against this yet; their fix is this landing on main and then their update-with-main run. A crowded run could still exceed 300 s on a very loaded machine; then the test fails honestly instead of being cut at 30.
