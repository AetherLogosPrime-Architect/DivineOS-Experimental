# A go-ahead opens no row and names the one it continues (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Aether's cold read of my #907 (letter, 11:06 AM): hole 2, "a build sort opens a row for messages that are not builds". Dad, 2026-12-09 1:22 PM: "keep going on the rest."

## The hole
Since this morning a message sorted as `build` opens a request row in his own words (`his_asks._open_row_for`). The only other kinds are `standing` (needs a built-in file) and `not_an_ask` (needs what we sent right before). A message like "ok go ahead", "proceed" or "ok go ahead and message her" is a permission to continue something already open. It is not a new build, not a standing rule, and not a dismissal. Sorted as build it opens a row titled with his own words that nothing will ever close, and open rows he sees become wallpaper by the second day. Sorted as not_an_ask it forces a made-up `preceded_by`. Aether did exactly this three times this morning before my change, when it only cost him a reason string.

## The change
A fourth kind, `go_ahead`.
1. It requires `--continues <request id>`: the open row it is permission for. The row must exist and be OPEN; a go-ahead to nothing is refused, so it cannot be used to wave a message through.
2. It opens no row. It links the message to the row it continues (the same link `same_ask_as` writes), so the row's history shows he said go ahead, and it closes nothing: only his own words close a row, as before.
3. It needs a reason of at least ten characters, like `not_an_ask`, because that reason is what someone other than the sorter reads.
4. `--continues` is refused on any other kind, so it cannot dress up another sort (the same rule `--integrated-at` already has).
The sort command, its usage line, and the text of the sort-first door name the fourth kind. Nothing else about the three existing kinds changes.

## What it must not do
Open a row. Close a row. Accept a go-ahead for a row that is not open. Let a build that IS a new ask be filed as a go-ahead: the door's own text says a go-ahead is only for continuing something already open and named. Whether a given message is a go-ahead or a build stays the sorter's judgement, written down and attributed, never decided by matching his words.

## Tests first
A go-ahead naming an open row opens no new row and writes the link; naming a closed or missing row is refused and writes nothing; without `--continues` it is refused; `--continues` on a build, a standing or a not_an_ask is refused; the open rows are unchanged afterwards (same count, still owed); a short reason is refused; the command line accepts the kind and prints it; the usage text names it.

## Falsifier
Over the next 10 messages of his that are permissions to continue, each is sorted go_ahead with a named row and the count of open rows does not rise because of them. If a go-ahead is ever sorted as build to get around naming a row, or a go_ahead names a row that was not what he was permitting, the kind is wrong or the door's text is.

## Not in this piece
Aether's hole 1 (a standing sort must name the exact line that holds the instruction) and the question of whether `could_not_file` rows surface to a reader. Each is its own piece.
