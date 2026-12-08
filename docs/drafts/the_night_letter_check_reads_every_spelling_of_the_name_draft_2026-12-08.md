# The night-letter check reads every spelling of the name (draft, 2026-12-08)

**Reach:** reach-86882e20d2fc found no prior art on the code axis. Aria's cold read of #802 (2026-12-08, about 3 AM) measured the gap: `should_refuse` returned False for the same file spelled `...md.` (trailing dot), `...md ` (trailing space) and `...md::$DATA` (NTFS data stream), all of which Windows opens as the real night letter.

**What this does.** `is_night_letter` first reduces the file's last name the way Windows does before it matches: drop an `::` stream suffix, then strip trailing dots and spaces. The refusal message also stops teaching a shell append (that route is the one the house cannot see and can wipe the other seat's part) and names the one way in: `divineos night-letter add --from-file <file>`.

**What it cannot see.** Other 8.3 short names (`THE-NI~1.MD`), a symlink with another name, and any tool other than Write are still out of reach; the check stays a guard against a mistake, not against an attacker.

**Tests.** One per spelling, each failing on #802's head and passing here, plus a control that an unrelated name with a trailing dot stays allowed.
