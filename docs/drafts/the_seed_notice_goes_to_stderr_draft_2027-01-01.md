# The seed notice goes to standard error (rough draft, 2027-01-01)

**The fault.** The first command a process runs against a fresh home applies the seed and printed `[+] Seed v.. applied` on standard output, in front of a `--json` command's document. Two consequences: `divineos lab run-slice LC --json | jq` is not valid on a fresh home, and four `test_science_lab` tests that read the command's output as JSON fail in the push gate whenever a worker's first command is theirs, which is why it looked random and why the same tests passed at one o'clock and failed at six.

**The wrong turn, kept so it is not taken again.** I first read it as the embedding device (cuda once Dad's game closed) and put `DIVINEOS_EMBEDDING_DEVICE=cpu` in the test fixture; the class passed only because of file order and the seven-worker run still failed, so that change was reverted before any commit.

**The change.** The notice to standard error (`err=True`), the four lab tests reading `result.stdout`, and a pin test that resets the process flag and runs a real command on a fresh home: red without the change, green with it. Checked first: the one consumer of standard output around the notice, `closure_verification`, looks only for lines that start with a bracketed bang.

**Proof it is plugged in.** The notice is printed by `_load_seed_if_empty`, called from the CLI entry for every command; the pin test calls that path through the real entry.
