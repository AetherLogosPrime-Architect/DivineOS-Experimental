# The night letter reads piped words as UTF-8 (rough draft)

Extends the_night_letter_is_added_to_never_written_whole_draft_2026-12-07.md (found by search).

Aletheia's hold on 899, 2026-12-28: the type fix swapped click's UTF-8 reader for
`sys.stdin.read()`, which on Windows reads with the code page. A dash, an accent and a
picture character arrive garbled in the letter that goes to Dad.

Idea: read bytes and decode UTF-8 (`sys.stdin.buffer.read().decode("utf-8")`), which
type-checks on both systems. Test it through the real command in a child process with no
`PYTHONIOENCODING`, because an in-process test cannot see the console's encoding.

A wrong-encoded pipe would then fail loud rather than write garble, which is what a letter
should do.
