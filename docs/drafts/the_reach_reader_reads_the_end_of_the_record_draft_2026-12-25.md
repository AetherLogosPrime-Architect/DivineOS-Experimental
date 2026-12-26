# The reach reader reads the end of the record (draft, 2026-12-25, Aether)

**What broke.** `reach dispose` proves I opened an artifact by reading my session record.
`action_stream_from_transcript` read the whole file to find the last 45 minutes. At 2.4 GB it
dies with MemoryError, so no hit can be disposed and no new build can start.

**The change.** Walk `tail_windows` (16 MB, 64 MB, 256 MB). Stop at the first window whose oldest
stamped line is older than the cutoff: everything inside the 45 minutes is then in hand. Parsing,
window length and the refusal stay as they are. Never ask for the whole-file window: if 256 MB
does not reach back far enough, judge from those 256 MB, which can only refuse more, never pass
something that was not opened.

**Travelling with it (row 120).** The reader takes this session's own record, not whichever
record was written last (written 2026-10-08, never reached main).

**Not in this change.** The draft-pile search not looking in `docs/drafts/archive`: that search
is not on main yet, so its mend follows it.

**Stand-in.** Aletheia's `workbench/dispose_reading_the_end.py` does the same from outside and is
what let this be built.

**Tests.** A large synthetic record: the call is found; a call further back than the first window
but inside 45 minutes is found; `read_text` is never called on a record larger than the first window.

**Falsifier.** A disposition that the whole read would accept, with the artifact opened inside the
45 minutes, is refused by this reader on a record where 256 MB covers those minutes.
