# A change that only touches tests has nothing to run in a window (rough draft)

**Found:** 957 only gives two slow tests more time. No test of it fails without it, so the both-windows check answers "nothing can show it" and it can never be stamped. Aletheia ruled 2026-12-29: sound if narrow.

**Change (core/both_houses.py):**
- `hold` returns "" when every changed path is under tests/ or is a document.
- `job_files` asks git for names with `--no-renames`, so a code file moved into tests/ (or renamed to .md) still shows its old path and is held.

**Stays held:** anything under src, scripts, .claude, or a settings file.

**Not covered here:** a removed or skipped test passes this check; the two readers and the full run are what catch it.

**It loosens a guard**, so it goes to Andrew for his yes like any change.
