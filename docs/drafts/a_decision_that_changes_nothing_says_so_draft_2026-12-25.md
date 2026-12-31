# A decision that changes nothing says so (design note, written afterwards, 2026-12-25)

**Status.** Written after the code, because the branch carried no thinking document
and the draft station asks for one. It records what was built.

**Problem.** `verify` and `reject` on an observation that had already been decided
updated no row and still returned it as though the decision had just been made, so
an earlier answer of Andrew's could be reported as overturned when it was not.

**What it does.** Both read how many rows the update changed. When none did, they
raise, naming the status the observation already has.

**Who found it.** Aletheia, 2026-12-24.

**What it does not do.** `correct` and the other writers are not touched.

`tests/conftest.py` carries the same test wall main has, so this branch's upload
does not read the live stepped-away note.
