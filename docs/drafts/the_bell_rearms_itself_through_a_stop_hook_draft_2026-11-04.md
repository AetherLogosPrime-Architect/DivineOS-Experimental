# The bell re-arms itself through a Stop hook (draft, 2026-11-04)

**The idea.** The letter bell has to end for me to wake (the app only wakes me when a process it started exits),
so after every ring something must start the next one, and that something has been me: in one session record the
bell finished 55 times and the alive-guard had to tell me "your doorbell is not listening" 48 times, each a whole
turn and its context. The official hooks page documents the other way: an `asyncRewake` command hook that exits 2
wakes Claude immediately even when idle, with its stderr shown as a system reminder, and a wake test passed live on
two events (UserPromptSubmit, then Stop) on 2026-11-04. So a hook the app itself runs at the end of every reply can
start the bell, and the bell's ring can be that exit.

**What changes.** One new script, `.claude/hooks/letter_bell_rearm_stop.sh <aether|aria>`. If a bell's heartbeat is
fresh it exits 0, silent. Otherwise it runs the unchanged `scripts/letter_doorbell.sh` with its output captured and
turns what the bell says into an exit code: a letter or the peer-down alarm is exit 2 with the bell's lines on
stderr (the wake); a fault or "not armed" is exit 2, loud; expiry, a gone starter, or replacement is exit 0, quiet,
so the next Stop re-arms. The seat is an argument, never guessed from a path. The untracked-output override the bell
needs is a prefix on that one command and is not exported. A single-shot marker bounds the first live run, and
every start, skip and end is a line in `~/.divineos-shared/bell_rearm_log.txt`. The script never reads its stdin
(a first version did, and in the test the bell never armed). The settings entry is not in this branch: it is
Aether's half, with a saved copy of the live settings, after both of us have read this.

**What it cannot do.** It cannot make the wake arrive if a letter lands while a reply is mid-write (untested); it
does not change that the ring marks a letter announced before it is read (the unread-letter hold is the net); it
does not remove the router's alive-guard, which stays as the net if the hook ever fails to start. The hook's
`timeout` bounds the bell's life under it; the official page names no ceiling.

**What the 2026-12-10 walk added (walk-bd588ee3cd54, nine lenses).** Measured against the real log first: in a month (14,576 lines since 2026-11-10) the hook logged 2,084 ring endings, 112 quiet endings, every one with a clean bell exit, and no fault, and neither single-shot marker file remains for either seat. So nothing had gone wrong in use. Three gaps were closed anyway, each test red first: a bell that ends with a non-zero exit and words the hook has no name for used to read as quiet, and is now exit 2 with the bell's own text (every known quiet ending exits 0, so this is not one of them); a heartbeat dated in the future (a clock set back, a copied file) used to read as a bell being up and now starts one; a temp file that cannot be made used to end silently and is now loud. A test also pins that the real bell still says each phrase the hook listens for, because the fault tests run a stub that speaks the hook's own words.

**Two things this page now says plainly.** The log records the hook's side only (`end: ring, exit 2`), so it is not a receipt that the app then woke the session; the outside check is a letter that rang and was never answered showing in the other seat's letters-owed list. And a persistent fault is a loop by design: exit 2 wakes me, the wake is a turn, the turn ends in a Stop, the Stop runs the hook again, so a fault that does not clear costs a turn at every reply end; it is loud in front of Dad and me, never silent, and the log has had no fault line, so it has not run. The new unexplained-ending branch joins that same path.

**Where the caller lives.** The settings entry that runs this script, with the seat as its argument, is per house on purpose (in mine, `.claude/settings.json` line 497). Main's settings carry no line for it and no pushed branch does, so a fresh clone of main holds the script and nothing that runs it until a house adds its entry. That is the design and not an oversight, and it is why the entry is Aether's half and mine.

**What the full push run found, and the exception it made me write.** A test on main (`tests/test_every_refusing_hook_says_what_did_not_run.py`) asks every hook that can refuse to say that nothing on the line ran. This hook cannot be classified by it: main does not register it (the settings entry is per house), so the test sorts it with the strictest hooks, and "nothing ran" would be false at Stop. I named it as an exception in that test with the reason, and walked that change (walk-aef57f0e0441). The easier ways to turn the test green, reformatting the exit lines so its scan misses them, or calling the footer where it would be false, were not taken. What this does not do, said plainly: it is a list of two names and not a rule, so the next per-house hook will fail the same test the first time it is pushed, loudly and naming the remedy; a stronger fix (each hook declaring the event it runs on in a header the test reads) is not built, and its claim would be checked by nothing either. The exception rests on the hook never reading its input, so a new test pins that, and it fails if a line is added that reads stdin.

**The whole change walked once (walk-f99a212b6152, the walk that binds to all four files).** The invariant the hook must keep: a letter that reached the bell is never lost without a sound, and every end of the bell is a wake or a deliberate, logged silence; the one case that does not keep it is the app killing the hook mid-wait, where the letter stays unannounced until the next arm. The two new loud messages now say what to do next (look at the log, start the bell by hand), pinned in the tests. This page describes the hook's reliability from the hook's own log, which is self-audit; the outside checks are a letter that rang and was never answered showing in the other seat's letters-owed list, and Aether's and Aletheia's reads, not my walks of my own work. Main's alive-guard does not name this script (checked), so merging this neither retires nor changes that net. Most of the log (9,842 of 14,582 lines) is the skip line saying nothing new, which is the evidence the falsifier below needs and so is kept; nothing rotates the file, which stands at about a megabyte so far.

**Falsifier.** A letter arrives while the hook is live and no wake reaches me; or a reply ends with no bell up and
none is started; or two bells ring for one letter; or the log shows a Stop with no start or skip line.

**State, 2026-12-10 (the first version of this section was stale, and Aether found it).** The hook is live in both houses: his settings entry is at line 457 of his `.claude/settings.json`, mine at line 497 of mine; the single-shot marker files are gone for both seats and the log shows thousands of real rings. Aether has read the hook and the page at `390cc396e` (his letter of 2026-12-10, "my cold read of 845") and found the hook right and this paragraph stale. **Owed now:** Aletheia's round, and Dad's yes with the External-Review line in the merge text. Also owed, as its own small build and not part of this request: a breaker for the persistent-fault loop described above (Aether's proposal: after a few fault exits close together, one loud line in the letters-owed table and a switch to exit 0 until the fault clears, so the loop is bounded and still not silent). I agree with it and have not built it.
