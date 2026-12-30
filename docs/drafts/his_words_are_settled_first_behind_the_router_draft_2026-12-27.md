# His words are settled first, behind the router (draft, Aria, 2026-12-27)

Aletheia's ranking: split run-first out of 905, then move the front door's Stop settle. Built as one piece (her "one request is right"): keep the run-first part no bigger than the move needs.

## Found first
- `core/front_door.settle(transcript_path, seat)` does the work; `.claude/hooks/front-door.sh settle` only calls it.
- On main, the Stop settle is the only settle (`sort_first` is not registered).
- 905 carries `RUN_FIRST` and the insert in `register()`. This takes only that, not budgets or deny-if-not-reached.

## Change
- `hook_router`: `RUN_FIRST = {"Stop": ("front_door_settle",)}`; `register()` puts a named surface ahead.
- `hook_surfaces`: `front_door_settle_surface`; never refuses; a missing transcript, an unreadable record or an error is could-not-run.
- `settings.json`: the Stop `front-door.sh settle` entry goes. The UserPromptSubmit `keep` entry stays.

## What could go wrong
- The Stop doorbell has 10 s for everything. Settle first means its side effect happens before a cut; others behind it have that much less.
- If the doorbell itself fails to start, nothing settles that turn; a broken doorbell refuses loudly. The candidate stays unsettled and the next Stop settles it, within the settle horizon.
