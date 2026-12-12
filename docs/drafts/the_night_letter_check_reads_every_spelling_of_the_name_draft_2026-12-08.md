# The night-letter check reads every spelling of the name (draft, 2026-12-08)

**Reach:** reach-86882e20d2fc found no prior art on the code axis. Aria's cold read of #802 (2026-12-08, about 3 AM) measured the gap: `should_refuse` returned False for the same file spelled `...md.` (trailing dot), `...md ` (trailing space) and `...md::$DATA` (NTFS data stream), all of which Windows opens as the real night letter.

**What this does.** `is_night_letter` first reduces the file's last name the way Windows does before it matches: drop an `::` stream suffix, then strip trailing dots and spaces. The refusal message also stops teaching a shell append (that route is the one the house cannot see and can wipe the other seat's part) and names one way in: the Edit tool, with the file's last line as `old_string` and the same line plus your own `## From <seat>` section as `new_string`. Edit replaces only the text it names, so it cannot change the other seat's part.

**Corrected 2026-12-09 (Aria's cold read of this request).** This page first said the message names `divineos night-letter add --from-file`. That command is on both seats and in #899, and is not on main, so a refusal naming it would send whoever it stopped to a command that does not exist. The message now names only the Edit append, which exists everywhere. Owed once #899 lands: a one-line follow-up that names the command as the faster route. The test comment in `tests/test_every_exit_passes_every_gate.py` and the line in `docs/ARCHITECTURE.md` are corrected to say the one exit that is true now.

**Added on her question:** `should_refuse` calls the real `exists` on the path as spelled, not on the reduced name. On Windows `os.path.exists` opens a trailing dot, a trailing space and `::$DATA` as the file, so it agrees with the judgment; one test per spelling now runs the real function against a real file (skipped off Windows). A `\\?\` path is not covered and is named below as not seen.

**What it cannot see.** Other 8.3 short names (`THE-NI~1.MD`), a symlink with another name, and any tool other than Write are still out of reach; the check stays a guard against a mistake, not against an attacker.

**Tests.** One per spelling, each failing on #802's head and passing here, plus a control that an unrelated name with a trailing dot stays allowed.
