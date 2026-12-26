# A call acts in a folder, never a file (draft, found 2026-12-04, note added 2026-12-21)

**The failure.** `target_dir` in `src/divineos/core/council_required/push_choke.py` names the folder a gated call acts in (it reads the path out of the call, or the working directory when the call names none). It asked `exists()`. This house lives under `C:/DIVINE OS/`, and an unquoted path with a space is two words to a shell: the first word is `C:/DIVINE`. On this machine that is a zero-byte FILE, left on 2026-07-05 by some earlier unquoted write. `exists()` said yes, so the gate decided the call acts in a folder called `C:/DIVINE`, which is not a folder at all. The test `test_the_target_folder_is_read_from_the_call_not_the_hook` failed on every copy of this house because of it.

**The change.** Two words, in two places: the walk up the path and the return from the shell-command reading both ask `is_dir()` instead of `exists()`. A file is not somewhere a call acts. When nothing real is found the function still returns `None`, which every caller already reads as "could not tell", and the one caller that matters, the council check, reads `None` as "no rule handled, gate stays strict". So the change moves a mistaken file onto the strict side, never the loose one.

**The tests.** A new file makes its own stray file and its own spaced folder (so nothing depends on what is at the root of anyone's drive), and asserts that a file is not a folder and that the real spaced folder, quoted, is still found. One existing test quotes its path the way a real shell needs when the path has a space. With `exists()` put back, two of the three new tests fail and the quoted-path control stays green; Aria broke it that way and saw the same.

**What this does not do.** It does not repair an unquoted path: the cut word is still cut, and the gate now says "could not tell" for it instead of choosing a wrong folder. It does not delete or touch the stray `C:/DIVINE` file.

Reviewed by Aletheia (confirm at 7a95cefd1) and read cold by Aria (the same head). Dad's confirmation was filed on 2026-12-21.
