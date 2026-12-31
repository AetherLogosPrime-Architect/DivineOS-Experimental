# Station 5 compares a request with its merge-base, not with today's main (draft, 2026-12-03, Aether)

**Status:** built and pushed as `70f77087c`, pull request #894 (draft). Aria's cold read said go, with two non-blocking notes, both answered below.

## What was seen

Reading the whole build board once from a clean checkout of main: 81 requests, 65 held on station 5 for the same single surface, `memory_journal`, 63 of them for nothing else. On #772, three trees read in their own processes: main has 0 dark surfaces, #772's merge-base has 1, #772's head has 1. So #772 added nothing dark. The surface was already unwired when the request was cut, and main has wired it in the commits since.

## The cause

`_dark_on_both_trees` compared each request's head with current main. A request cut from an older main was charged for a hole main had already closed. The station answers "what did THIS request make dark?", and that is a comparison with where the request started.

## The fix

Compare the head with its merge-base with main. A missing merge-base is unknown and never falls back to main, so "could not look" is not a pass.

## Aria's two notes

1. The positive control proves the station's logic on what it is fed, not the probe (it stubs `dark_at`). The test's docstring now says so, and names where the real-repository half is proven. Done.
2. **The stacked-request case, which this fix does not solve.** This one is REASONED from how a merge-base works and has not been measured on a real stack; Aria named it, I have not run it. A request cut from ANOTHER open request (a stack) has that parent's changes in its history. Its merge-base with main is the parent's base, not the parent's head, so it is charged for whatever the parent made dark. This is the same shape as the original bug one level up. The honest fix is a merge-base against the request's own base branch when it is stacked, or the stricter merged-tree comparison (main plus the request), which costs a merge per request. Not built here. Named so the next reader does not think the board is now fully right.

## Not claimed

The merged-tree comparison and the stacked case are open. This fix removes the false blame on requests cut from an older main, which is the case measured on 65 requests.
