# His words are shown whole, or the line says it was cut (2026-12-31)

His words: *"they are also badly truncated.. do you even care?"* (2026-09-10), and again on 2026-12-31 when the list of what he is owed showed his oldest asks as fragments: *"So the row of my fucking words is horribly truncated.."*.

## What is wrong

Three places in the house print his words under the label "his words" and cut them:

- `core/andrew_request_repeats.py`, in `surface()`: `item.verbatim[:100]`, the "STILL OWED TO HIM" list.
- `core/hook_surfaces.py`, around line 1662: `row.verbatim[:110]`, the lines at the top of a turn.
- `core/work_item_doorman.py`: `_ASK_WORDS_CHARS = 160`, the words printed by the door that asks which ask a piece of work answers. This one adds " ..." and the other two add nothing, so a cut and a whole sentence look the same.

A message of his of 40 words becomes half a sentence, and on two of the three nothing on the line says it was shortened.

## What changes

One function, `his_words_shown(text, limit)`, in the module that already owns how his words are cleaned (`core/his_words_corpus.py`, read before it is chosen). It returns his text whole when it fits in a generous limit (600 characters), and otherwise the first part followed by `[cut: N more characters, whole in his record]`. The three places call it. A cut is never silent, and the limit lives in one place.

What this does not do: it does not decide which of his words matter, and it does not reach the lookup that finds the long ones, which caps its own output (noted for a separate change).

## Falsifier

Any line labelled "his words" that is shorter than the message it came from and carries no cut marker.

## Order

Reach: `reach-b1f49fe92fcf` (looked first: no draft for this exists in docs/drafts; PR 975 came up and is about a different gate). Then the council walk, tests first and seen failing, then the one function and the three calls, then Aether's cold read, then Aletheia.
