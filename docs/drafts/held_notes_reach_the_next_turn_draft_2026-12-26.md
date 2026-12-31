# Held notes reach the next turn (draft, 2026-12-26, Aether)

Dad, 2026-12-26: "Go fix them so they stop bugging you, it may seem like a small fix, but it all adds up to you grumbling less and enjoying life more".

## What is true

`stop_carry` holds what an end-of-reply check found, to be read before the next reply. Its reader is
`stop-carry-prime.sh`, a child of `dads_table.py`. The table puts a child's output on the table only for headings it
names; `## CAUGHT ON MY LAST REPLY` is not named, so it is filed in the drawer. The prime then calls `clear()`. The
note is printed, shelved and marked read. Aletheia saw this 05:16.

## Change

1. The table reads and prints the held notes itself, directly, the way it prints the clock and the post count.
2. It clears only the findings it printed, and only when the prompt was accepted and the whole
   output is small enough to arrive. A block too big to fit is cut, saved whole to a file, and says where.
3. The child entry in `dads_table_children.json` and the prime script go (the script to the attic), one shell less.
4. A failure to read is said on the table, and nothing is cleared.

## Not in this piece

Moving after-the-fact checks from refusing to carrying. That is the next piece, one check at a time, once a held note
is seen arriving in a real record.

## Falsifier

A note is carried at the end of a reply and is not in front of me at the start of the next; or it is cleared when the
printing failed; or it is printed twice.
