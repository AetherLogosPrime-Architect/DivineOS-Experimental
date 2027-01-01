# His words are shown whole, or the line says it was cut (2026-12-31)

His words: *"they are also badly truncated.. do you even care?"* (2026-09-10), and again on 2026-12-31 when the list of what he is owed showed his oldest asks as fragments: *"So the row of my fucking words is horribly truncated.."*.

## What was wrong

Printers of his words under the label "his words" cut them by their own slice, and on most of them nothing on the line said so. On main:

- `core/andrew_request_repeats.py`, `surface()`: `item.verbatim[:100]`, the "STILL OWED TO HIM" list. No marker.
- `core/hook_surfaces.py`: `row.verbatim[:110]`, the lines at the top of a turn. No marker.
- `core/his_words_door.py`: `first.text[:160]`, the "first:" line of "He has asked this before". No marker.
- `cli/his_words_commands.py`: the lookup `his-words find` cut each message at 600 and the "Nearest" hit at 500. No marker. This one is the door to the whole, so a pointer to "the whole in his record" would have pointed at a cut.

Measured from his store on 2026-12-31: of 18 open asks, 13 are longer than 100 characters, 8 longer than 160, one is 3,702 characters. A limit of 600, which my first draft proposed, would have cut the ask that matters most (Aether's read caught it).

## What changed

One function, `his_words_shown(text, limit=None)`, in `core/his_message.py`. Whitespace collapsed, nothing else changed. With no limit it returns his message whole (the lookup does). A block of several asks uses `his_words_shares` (below). A cut ends with `[cut: N more characters; the whole: divineos his-words find "<his first five words>"]`. The four printers above call it with no limit.

WHY `his_message.py` AND NOT `his_words_corpus.py`: the whole text of `his_words_corpus.py` is hashed into the door's cleaner stamp. Adding a function there retired the embedded index and marked the kept-out list as made under another cleaner, which would have brought back the lines kept out of the door on 2026-12-31. Found by running the neighbours of the first version, which failed. `his_message.py` is hashed only through named cleaning functions, and this is not one of them.

The invariant the tests pin: shown length plus the count in the marker equals the length of his message. The tests run the owed list and the lookup on a message of his longest size (3,702 characters) and require it whole, and scan the four files for a slice of his text coming back.

## A block has a budget (Aletheia's hold on #980, 2026-12-31)

Whole and unlimited was wrong for a block of several asks. The router withholds any table part over 10,000 bytes, whole. She ran it on a copy: three of his asks at 3,500 characters made the STILL OWED block 11,100 bytes and none of it arrived, only its name. Main showed a hundred characters of each; the first version of this change could have shown nothing of him.

`his_words_shares(texts, budget=BLOCK_BUDGET)` in `core/his_message.py`: the block gets 6,000 characters, split fairly. The shortest ask is given what it needs, and what is left is shared by the rest, so a short ask is never cut to pay for a long one. A long ask is cut with the same marker that names the way to the whole. Order is kept. The owed list (up to 5 asks) and the standing-verdict lines (up to 3) use it. The lookup command still prints whole: it is the way to the whole, and it is one message at a time.

The door's "first:" line was checked by running it: the door splits every message into passages of about 400 characters before printing, so that line shows one passage of a long ask and needs no share. A test pins that, and fails if the door ever prints a whole long message there.

Two things the merge of this branch into main taught (its merge test, 2026-12-31 night): (1) #907's `divineos his owed` is read on one screen and its own test says a huge row cannot flood it, so the command gives the block a screen-sized share (2,400 characters) and a cut row says so and names the way to the whole; the block's default stays 6,000. (2) The marker's lookup key was his first five words, and a message with no spaces has one 6,000-character "word", which made the marker itself 6,000 characters; the key is now at most 60 characters. Both have tests.

Her residual on the signed head (2027-01-01): the short label beside each ask was outside the share, and one real label in his store is 3,661 characters, which withheld the block again beside long words. Labels are now capped at 300 characters (an ellipsis, since a label is my summary and not his words) and the labels printed are taken out of the block's budget before his words are split; a floor of 600 characters keeps his words from being squeezed to nothing. Tests: five long labels beside five long asks stay under the router's line, and a long label never costs his short ask its place.

Related and not this change: Aletheia's second letter (his table is cut to a preview, 2026-12-31) is the same fault in the router's packing, where his words fall off the visible preview behind parts about us. Aether takes that one.

## Not covered, named

- `core/briefing_dashboard.py` prints `said[:110]`; on reading, that line prints my own obligation's excerpt, not his words, so it is not a printer of him.
- `core/ask_after_his_words.py` (cut at 400, with "...") and `core/work_item_doorman.py` (`_ASK_WORDS_CHARS = 160`) exist only in the window trees, not on main. They are left for their own carry, and the same function applies.
- A repo-wide scan for any line that prints his text through a slice (the Breaker lens: "an enumeration is complete only by luck") is owed as a follow-up; the four-file scan here is a list of what is known.
- One neighbouring test, `test_his_words_door.py::test_nothing_close_is_silent_not_wallpaper`, stopped the first push (the push gate, 2026-12-31). Proven not mine: run on a clean copy of main at afab42c34 it fails the same way. It read the real kept-out list in his home folder, whose cleaner stamp differs from the code's, so the door printed the stale-list note instead of silence. Fixed in this branch: that test, and the two beside it that also call the door, now pass their own empty kept-out file.

## Falsifier

Any line labelled "his words" that is shorter than the message it came from and carries no cut marker.

## Order

Reach `reach-b1f49fe92fcf`; walks `walk-6549af420f49` (thin, nine findings) and `walk-e1e0d7b9a838` (each lens's methods and questions answered, eight lenses); test written first and seen failing; Aether's read of the design (dropped the 600) and of the diff (this draft line corrected on his read); Aletheia next.
