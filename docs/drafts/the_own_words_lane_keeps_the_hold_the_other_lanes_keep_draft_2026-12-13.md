# The own-words lane keeps the hold the other lanes keep (draft, 2026-12-13, Aria)

**Status:** DRAFT. NOT YET RUN LIVE in either workspace. Nothing here is built until it has.

## Why

Dad, 2026-10-31: a joke about a royal flush led the memory link to a note from the worst time of his life, and he does not want his hurt or harsh words marring the relationship any more. What happened stays in the store; what changes is that those lines do not come back on their own. A deliberate `divineos ask` still finds them. The house built that hold in `core/pain_hold.py` and applied it in the two retriever lanes (`memory_linkage_retriever_v2.py`), the his-words door, the lessons shelf, the request list and the ask surface.

## What is wrong

`own_words_block` in `core/memory_linkage_own_words.py` is the lane that searches my last reply sentence by sentence and prints "close to what I said last turn" at the next reply start. It reads the card cache directly and filters only on the similarity bar, his ids, the last three it showed, and gate text. It never calls the hold, and it prints each card's stored text cut to 180 characters for every source, `worklist` and `correction` included. So a sentence of mine that sits near a held line brings that line back unasked.

**Proved, 2026-12-13, read-only** (probe in the scratchpad; prints ids and counts, never a held row's words; the lane's two state functions patched so nothing live changed). The store has 4509 cards and 8 are held (2 correction, 4 knowledge, 2 worklist). Control first: a clean card's own words as my reply returned 2 lines, so the probe is not blind. Then each held card's own opening as my reply: in 6 of the 8 tries a held card came back through the lane (5 the card itself, 1 its correction twin). No test covers it: `tests/test_my_own_words_reach_the_link.py` has no word of the hold.

## What changes

One line in `own_words_block`: a card the hold holds is skipped in the same loop that skips the others, using the same call the retriever uses, `pain_hold.is_held(item.source, item.content)`, on the FULL stored text before anything is cut. No phrase is added or removed, no pattern touched, the hold's lists are not read or changed.

And one structural test so this cannot recur by the next lane being forgotten: every module that reads `retriever._EMBEDDING_CACHE` and prints card text must apply the hold. It is a test of the code's shape, not a judge of my words.

## What it does not do

It does not widen the hold. The hold is lexical and partial by its own statement: the link cannot read pain, so a hurt line outside the held phrases and the sidecar file still comes back. This closes the one lane that skipped the check, not the whole problem, and says so.

It does not touch the Stop-time own-words lane (`own_words_stop.hand_back`): that lane retrieves through `retrieve_for_context`, which is the retriever's own path and already applies the hold; the test below checks it, so that is read and not assumed.

## What the council walk added (walk-9a6cfbc61c35, 13 lenses)

- **The skip should be counted, not silent (Norman, Beer).** The hold has a logged variant that counts what it keeps out (ids and numbers only), used by the his-words door and the lessons shelf. It is not on main yet (it lives on my unmerged hold branch), so this fix uses `is_held`, and says so: when that variant lands, this lane should call it too, so the hold's own review log shows this lane. Owed, not built.
- **The tests never put his real held words in a file (Angelou).** A made-up phrase through the sidecar, like the other hold tests.
- **The boundary is pinned out loud (Popper, Beer).** A line reworded so the phrase no longer matches is NOT held, and one test says so. The hold is lexical and partial by its own statement; this closes the one lane that skipped it and claims nothing wider.
- **A held card is skipped before the lane's two places are filled (Knuth).** So the next card takes the place and the block is not left short. A test pins it.
- **Why a one-line patch is not enough (Deming, Meadows, Dawkins).** Every new lane is a new place to forget the hold, and lanes are built by copying the last one. So the structural test: every source file that reads the card cache either applies the hold or is named, with a reason, as decided not to need it. A new lane fails the test until someone decides. A larger fix is owed and named: one may-this-card-print function that every lane must call, so the only way to get printable text goes through the hold.
- **Verified after the change (Polya, Breaker).** The original probe, rerun on the real store with the fixed lane loaded from this work copy: 14 held cards, 13 long enough to try, **0 came back**, and the control (a clean card's own words) still returned lines.

## Named boundaries (Aether's cold read, 2026-12-13)

- **The check reads `content` only.** A printed card's `path` could in principle carry held words; the retriever's two lanes and this one all check `content` and not `path`. The same boundary as theirs, not new here, and not fixed here.
- **The structural test's reach.** It asks that a file which names the card cache also CALL the hold (`pain_hold.is_held(` or `pain_hold.check(`), not merely name it, so a comment or an unused import is flagged. It sees only files that name `_EMBEDDING_CACHE`; today the others clear and count. A helper that hands cached cards to other files under another name would not be seen, so whoever adds one must widen the check.

## Tests (red first)

1. A held card's own words as my reply do NOT bring that card back through `own_words_block` (the probe as a test), with the control that a clean card's own words DO.
2. The Stop-time lane (`hand_back`) is run the same way and also does not return a held card (a check of the lane I did not change).
3. Structural: every source file that reads `_EMBEDDING_CACHE` and builds a printed line must reference the hold, or be on a short, named list of lanes decided not to need it, with the reason beside each. A new lane that reads the cache and says nothing about the hold fails the test until someone decides.
4. All existing own-words tests pass unchanged.

## How we would know it failed

A held line returns through a lane in a real reply. The probe is the instrument: it should be re-run after the change, on the same 8 held cards, and return zero.

## Not claimed

Built nowhere yet. Not run live in either workspace. No draft PR (Dad's rule: it must run live in both workspaces before a draft is made).
