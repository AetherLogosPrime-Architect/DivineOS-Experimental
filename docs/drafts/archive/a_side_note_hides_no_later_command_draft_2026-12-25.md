# A side note hides no later command (design note, written afterwards, 2026-12-25)

**Status.** Written after the code, because the branch carried no thinking document
and the draft station asks for one. It records what was built.

**Problem.** The reader of command chains could be made to judge only the first
command: a "#" comment, once lines were joined, swallowed everything after it.

**What it does.** Comments are dropped the way the shell drops them, before lines
are joined. A "#" that cannot be placed (with `${` or `$'`) holds the command.
An escaped space before "#" makes a word, not a comment.

**Who found what.** Aletheia: the first hole and the escaped space. Aria: `${...}`
and `$'...'`.

**What it does not do.** Other shell-reading holes that are also on main are not
touched.

`tests/conftest.py` carries the same test wall main has, so this branch's upload
does not read the live stepped-away note.
