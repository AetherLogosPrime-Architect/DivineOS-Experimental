# Carry the holds-line sort into #907, and leave the go-ahead pieces behind (draft, 2026-12-31)

Aria, 8:30 AM. Aletheia's ruling on #907 (letter 2026-12-31, "the hold stands, carry the later forms"): the two-window check is catching something real. Both of our windows run later forms of three things than the branch carries, so landing the branch would put the older forms back on main.

The three things: the one sentence saying how work answers an ask (her three commits already do it), the doorman wording that retired the "may stay unbound" line (separate carry), and my standing sort that must name the whole line which holds the instruction (commit c35cb5d0b in my window).

## What exists (looked first)

The holds-line sort exists as c35cb5d0b, with its own draft already written (a_standing_sort_names_the_line_that_holds_it_draft_2026-12-09.md) and its own tests. The look-first search for this carry found only #907 itself and one word-match (`hold`, the holding room) which is a different thing. So nothing new is being made: this moves a finished piece into the branch that is waiting for it.

## The one decision in it

c35cb5d0b was cut in my window, where a second job (a "go-ahead" sort kind, with `continues` and `go_ahead_links`) already sits beside it. The branch has no go-ahead. A cherry-pick therefore clashes in the places where the two jobs touch, and the clash is the whole of the risk. Rule for the carry: take only the pieces that belong to the holds-line sort (the table, the check, the standing_holds reader, the command option), leave every go-ahead piece behind, and change the one test that leaned on both (it asked the go-ahead kind to be refused a line; the branch has no such kind, so that case leaves with it).

## How it would fail, in his words

"you put the lock in and then the lock made the door unusable." The check refuses a standing sort whose line is not a whole line of the file. The risk is a sort that used to pass now being refused. The carried tests pin exactly that, both ways.

## Not in this piece

The doorman line that still says work answering none of his asks may stay unbound (work_item_doorman.py, the retired skip). That is its own carry, with its own test, and it is next.
