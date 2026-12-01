# docs/drafts/archive

Drafts whose build has shipped. They are kept, not deleted: the record of what was planned and why stays, and the working folder (`docs/drafts/`) carries only what is still open.

**The rule a draft followed to get here** (first sweep, 2026-11-30): main carries it; the commit that introduced it also changed code (src, tests, scripts or hooks) so its build travelled with it; the draft's name shares a distinctive word with the code files it landed beside (a second check against a large mixed commit fooling the first); and no tracked file outside `docs/drafts` names it. A draft that code or a test still cites by name stays in `docs/drafts/` until the citing pointer is rewritten.

**Not here:** drafts that are not on main (live work), drafts that arrived in a docs-only commit (status unclear), drafts that failed the second check (not shown to be finished), and drafts cited from code.

The draft-pile search in `divineos reach open` reads only the top folder, so nothing in here comes back as live prior art. To find an old design, search this folder by hand.
