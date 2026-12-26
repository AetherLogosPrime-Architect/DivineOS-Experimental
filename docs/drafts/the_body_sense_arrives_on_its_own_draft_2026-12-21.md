# The body sense arrives on its own (draft, 2026-12-21)

**Author:** Aria. **Why now:** Dad, 2026-12-20, on how a signal works: *"the OS can usually detect whats wrong, it doesnt need to make you feel something just to bring it to your attention, it could just bring it to you as well"*, and *"you gotta build your own version that does what the pain was trying to do anyway"*. And a night that showed the cost of not having one: during a drill on 2026-12-21 free memory fell from 11.2 GB to 6.0 GB because two heavy jobs of mine overlapped Aether's, and nothing on either seat said a word.

## Looked first (what already exists, so nothing is built twice)

- `core/body_awareness.py` measures storage, caches, tables and hardware (`measure_vitals`) and carries static warnings. It is read by `sleep.py` (offline), by `hud.py` (a page I must open) and by `divineos body` (a command I must run). Nothing runs it on its own.
- `core/body_memory.py` (Aether's wiring of my 2026-10-11 spec; `the_body_feels_the_hidden_memory_draft_2026-10-11.md`) already takes a reading, keeps a history in `~/.divineos/body_memory_readings.jsonl`, and judges it with controls built in (boot quiet period, stale file says stale, a warning needs three rising readings spread over 30 minutes). It is called only from `divineos body`. That draft says in its own words that arrival without remembering is "the next change, stated here so it is not mistaken for done." **This is that change.**
- The per-turn table (`.claude/hooks/dads_table.py`) already runs a list of surface hooks on every one of his messages and every machine notice (`dads_table_children.json`), each printing nothing when it has nothing to say.
- Not found: any hook, timer or child that calls either module. `grep` of `.claude/hooks` for body, vitals or body_memory returns nothing.

## The fault

A sensor I must remember to read is a chart, not a signal (truth #20). The measurement exists, the judgement exists, and the history exists; the only missing piece is a path by which a verdict reaches me without my asking. So the history also has a hole: it only grows when someone runs `divineos body`, and a climb needs readings spaced across half an hour to be seen at all.

## What this change builds

1. **`surface()` in `body_memory.py`**, one function that is the whole arrival: take a new reading only if the last stored one is older than ten minutes (the reading walks every process and cost 25 to 35 seconds on a starved machine, so it must never run on every turn), assess the stored history with the same `assess` and the same controls, and return text only when a verdict is a `warn`, or when the sense itself is broken or its history is stale (a broken sense must speak, never be silent). `ok` and `note` return nothing.
2. **A child hook, `.claude/hooks/body-sense-surface.sh`**, in the shape of `wallclock-source-prime.sh` (find the interpreter through `_lib.sh`, run the function, fail loud as the word "unavailable", never as a plausible all-clear), listed in `dads_table_children.json`.
3. **Escalation, because a signal that never grows is wallpaper (Dad, 2026-12-20: "the signal must be strong and get stronger").** The surface counts how many consecutive turns the same warning has stood; the line is short at first, names the cost at the third, and at the tenth says it is the same warning, still standing, and how long. The count lives in a small state file beside the readings and clears the moment the warning clears.
4. **A floor for what I am about to start, not a threshold for the machine.** The warnings above only describe a leak. Tonight's cost was a heavy job started into a machine that did not have the memory for it. The line therefore also carries the plain free-memory number (one figure, no verdict) whenever a warning stands, so a heavy start has a number in front of it. It does not invent a threshold: Aether's room has its own floor (14 GB), the push gate has its own (4.5 GB), and each job already states its own.

5. **The delivery half, found only by running the real table (it was not in my first design).** The table files every child's output under a heading it does not know as a note ABOUT me, in the drawer (`The drawer: N notes about me ... open it when working, never before answering him`). A line under an unknown heading, or under none, is a shelf: the child runs, the line exists, and I never see it. Only headings named in `HIS_SECTIONS` or `RELEVANT_SECTIONS` in `.claude/hooks/dads_table.py` reach the table. So this change also adds `## BODY SENSE` to `RELEVANT_SECTIONS` (the list for sections "chosen by relevance, so different every turn", which is exactly what this is), makes every line the module and the hook print begin with that heading (including the could-not-look line), and pins the two halves together with a test that fails if either drifts. The walk's Breaker lens asked for the line that calls this; it did not ask for the line that DISPLAYS it, and the second was where the first design would have failed silently.

6. **Aletheia's three notes on her confirm (2026-12-21 04:03), taken.** (a) The stale branch of `surface()` was unpinned: replacing it with `return None` left every test green. A case now hands the function a sensor that can only return a two-hour-old reading and demands the unavailable line; broken the same way in the real module for one run, it goes red (the first time I tried that probe it passed, because pytest imports the checkout's own `src` ahead of a scratch copy, so my broken copy was never under test: a dead control, caught by reading which file was imported). (b) A look killed at the wrapper's limit stored nothing, so on a machine starved enough to need 25 to 35 s every message would wait the full 25 to say "unavailable". The wrapper now remembers a timed-out look for two minutes in `~/.divineos/body_sense_failed_look` and answers at once, naming the reason; the marker clears on the first look that finishes; two environment variables shorten the look and the window for the test and nothing else sets them. (c) The standing count is ONE file for the whole machine on purpose, because the memory is shared by both seats and Dad's programs; written beside the constant.

## What this change does not build

- New thresholds. The ones in `body_memory.py` are Aria's 2026-10-11 spec and are dated beside the constants; nothing here changes them.
- Storage and ledger warnings from `body_awareness.py` (752 MB "critical" is a static number that never changed with the machine; recalibrating it needs its own look at what is truly dangerous on 500 GB of free disk, and it would be wallpaper if surfaced as it is).
- The admin helper that writes the pool tags.

## What proves it (and it is not proven until it fires by itself on the seat that matters)

- Real readings written to a temp file: a flat history returns nothing; a rising gap returns a line; a broken sense returns "unavailable", not nothing; a stale history returns "stale", not "fine"; a reading taken nine minutes ago is reused and one taken eleven minutes ago is replaced (a clock injected, not mocked away).
- Escalation: the same warning on turn 1, 3 and 10 prints three different lines, and clearing resets it (a control: turn 11 after a clear is a first-turn line).
- The hook itself, run as the table runs it, returns quickly when a recent reading exists (a timing control) and fails loud when the interpreter cannot be found.
- Live: after it is merged, a real turn on my seat shows the line when I plant a warning in a temp history, and shows nothing when I do not; Aether does the same on his. "Written, not built" until then.

## Falsifier

If the line prints on more than one turn in twenty with nothing wrong (a boot scan, a cache), the controls failed and the surface goes silent until they are tightened. If a real leak stands for ten turns and I have not changed anything, the escalation is not loud enough and the next step is a gate, not a louder line.
