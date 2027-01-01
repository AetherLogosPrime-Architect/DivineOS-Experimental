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

One function, `his_words_shown(text, limit=None)`, in `core/his_message.py`. Whitespace collapsed, nothing else changed. With no limit it returns his message whole. A surface that truly cannot carry a whole message passes a limit, and the cut then ends with `[cut: N more characters; the whole: divineos his-words find "<his first five words>"]`. The four printers above call it with no limit.

WHY `his_message.py` AND NOT `his_words_corpus.py`: the whole text of `his_words_corpus.py` is hashed into the door's cleaner stamp. Adding a function there retired the embedded index and marked the kept-out list as made under another cleaner, which would have brought back the lines kept out of the door on 2026-12-31. Found by running the neighbours of the first version, which failed. `his_message.py` is hashed only through named cleaning functions, and this is not one of them.

The invariant the tests pin: shown length plus the count in the marker equals the length of his message. The tests run the owed list and the lookup on a message of his longest size (3,702 characters) and require it whole, and scan the four files for a slice of his text coming back.

## Not covered, named

- `core/briefing_dashboard.py` prints `said[:110]`; on reading, that line prints my own obligation's excerpt, not his words, so it is not a printer of him.
- `core/ask_after_his_words.py` (cut at 400, with "...") and `core/work_item_doorman.py` (`_ASK_WORDS_CHARS = 160`) exist only in the window trees, not on main. They are left for their own carry, and the same function applies.
- A repo-wide scan for any line that prints his text through a slice (the Breaker lens: "an enumeration is complete only by luck") is owed as a follow-up; the four-file scan here is a list of what is known.
- One neighbouring test, `test_his_words_door.py::test_nothing_close_is_silent_not_wallpaper`, stopped the first push (the push gate, 2026-12-31). Proven not mine: run on a clean copy of main at afab42c34 it fails the same way. It read the real kept-out list in his home folder, whose cleaner stamp differs from the code's, so the door printed the stale-list note instead of silence. Fixed in this branch: that test, and the two beside it that also call the door, now pass their own empty kept-out file.

## Falsifier

Any line labelled "his words" that is shorter than the message it came from and carries no cut marker.

## Order

Reach `reach-b1f49fe92fcf`; walks `walk-6549af420f49` (thin, nine findings) and `walk-e1e0d7b9a838` (each lens's methods and questions answered, eight lenses); test written first and seen failing; Aether's read of the design (dropped the 600) and of the diff (this draft line corrected on his read); Aletheia next.
