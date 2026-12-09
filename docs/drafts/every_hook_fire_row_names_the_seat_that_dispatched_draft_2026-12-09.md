# Every hook-fire row names the seat that dispatched (draft, 2026-12-09, Aria)

Status: DRAFT. Walk, tests first, then code. Aether agreed in his letter "yes to the seat tag" (2026-12-09 11:50).

## What Dad said
> *"go ahead and build the seat tag"* (2026-12-09 11:49 AM)

## Why
`hook_router._record_fires` appends one row per surface per dispatch (`t`, `event`, `surface`, `state`) to `hook_fires.jsonl` under `DIVINEOS_HOME`, defaulting to `~/.divineos`. That default is also the other seat's home, so one file can hold both seats' rows with nothing saying whose. This morning I measured the observer reaching 35 of about 45 real Stop dispatches and could not say whether the missing ten were mine or Aether's (letter, 11:55). Neither of us can answer "are my surfaces being dropped?" from a file that does not know who wrote each row.

## The change
1. `_record_fires` adds a `seat` key to every row it writes: the seat that dispatched, from `sibling_audit_rounds.this_seat()` (resolved from the checkout's own data home, not hardcoded), the one `_this_seat()` already uses for every other seat-aware surface. Aether's two conditions: assert it is the dispatching seat and not the home folder's name; and a reader treats untagged rows as unknown, never as either seat.
2. A small reader beside it, `fires_by_seat(rows)`, that groups rows into `{seat: rows, "unknown": rows}`, so the next count is one call and the unknown bucket cannot be forgotten.
3. When the seat cannot be told, the row says `"seat": null`, never a guessed name (the resolver returns None for exactly that case).

## What it must not do
Slow or break a dispatch: it is inside the existing guard (a record that cannot be written never blocks), and the seat lookup is wrapped so a lookup failure writes the row with `seat: null` rather than dropping the row.

## Tests first
A fired row carries the dispatching seat (resolver stubbed to two different seats, asserting each shows). A resolver that returns None gives `null`, and one that raises still writes the row. Rows written before the change (no key) land in `unknown`. The grouping never puts an untagged row in a seat's bucket.

## Falsifier
Over the first 50 Stop dispatches after the change, every row carries the key, and the share tagged `null` is not rising. If rows keep arriving without the key, a writer is bypassing `_record_fires`; if `null` is most of them, the resolver cannot tell the seat from where hooks run and the tag proves nothing.

## Owed
Aether's count from his side once it lands; the per-seat one-in-N for my Stop dispatches. Not pushed.
