# Say plainly what the testing voices are for (note, added 2026-12-29)

**His ask (2026-12-28):** calmer wording, so our own testing voices stop reading as something else.

**What changed:** each voice file opens with its purpose, sharp verbs are plain, and the engine's five steps are written OPEN, TEST, RECORD, SEAL, CLOSE. The patch was written by Aletheia and applied as is.

**What did not change:** no behaviour. The step names are words in docstrings and one heading. The event names in the ledger are as before. No header field of any voice file changed.

**Also here:** one test now sets its own import path; it had passed only when another test ran first.
