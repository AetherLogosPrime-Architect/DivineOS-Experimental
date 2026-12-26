# Only words he typed can authorize

Found by Aletheia, 2026-12-23: a machine notice could pass as Andrew's yes. The
table that keeps his words appends every prompt it sees, so
`his_words_were_typed`, which stands behind `--andrew-said`, could find a
sentence that arrived in a wake, a system notice or another session's message.

## What already exists
The app stamps each record in its own transcript. Counted in one session:
messages he typed carry `origin.kind == "human"` (on a user record, or on a
queued slip when he types mid-turn); notices carry `task-notification` or
`peer`; hook text is `isMeta`; continuations carry no origin. `his_message.py`
is already the one place that reads transcript records.

## Change
Anything that lands work asks a positive question: is this quote inside a record
stamped as typed by a person, dated after her confirm? Added to `his_message.py`
and used by the landing clerk in place of the prompt-time corpus. No stamp, no
authority. No transcript readable means "could not look", which refuses, as now.
The match stays what it is today: the typed part of the message, lower-cased,
spaces collapsed.

## Not covered here
The hold release by `queue-operation`, the question hold, `step_away` and the
bypass quote read other doors. They are named, not mended, in this piece.

## What would show it wrong
A yes he types that carries no human stamp would be refused; the refusal names
the reason so it is seen the first time.
