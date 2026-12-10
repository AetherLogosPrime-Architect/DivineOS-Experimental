"""The standing line: how many of his kept messages I have not sorted. Never refuses, never claims anything was read.

Dad, 2026-12-09: the effort fix is due today and is my main focus. The door keeps every message of his
(``front_door``), but nothing showed me how many of them I had not sorted, and the sort lock that once refused my
tools has been unplugged since 10-03 because of the wait it put on him. This is the other shape, agreed with Aria:
a line on the table I read every turn. It costs him nothing and refuses nothing.

Design and walk: docs/drafts/the_circle_as_structure_aether_own_flow_draft_2026-12-08.md (walk-4dd44669a291).

"Unsorted" is a concrete thing here: a message the store holds with no sort row (``his_asks.pending``). The count
starts at a one-time cutoff so a real new message is a real signal, and the older pile (thousands, from before the
line existed) is shown beside it as held and never marked read, so it cannot be forgotten and cannot look done.
A store that cannot be read says so in words. An empty line would read as nothing waiting, and absence must
never look like zero.
"""

from __future__ import annotations

from datetime import datetime, timezone

from divineos.core import his_asks
from divineos.core.paths import state_dir

_FIRST_WORDS = 90
_COULD_NOT = "Could not look at his kept messages, so I do not know how many are unsorted."


def cutoff_path():
    return state_dir("unsorted-line") / "cutoff.txt"


def cutoff() -> str:
    """The moment this line began for this seat. Written once, never moved."""
    path = cutoff_path()
    if path.is_file():
        text = path.read_text(encoding="utf-8").strip()
        if text:
            return str(text)
    stamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(stamp, encoding="utf-8")
    return stamp


def _said(kept) -> str:
    return str(getattr(kept, "said_at", None) or "")


def _words(kept) -> str:
    text = " ".join(str(getattr(kept, "his_text", None) or "").split())
    return text if len(text) <= _FIRST_WORDS else text[:_FIRST_WORDS].rstrip() + "..."


def table_line(seat: str, pending_fn=None) -> str:
    """One line for the table, or an empty string when nothing is waiting and the store was readable."""
    try:
        kept = (pending_fn or his_asks.pending)()
    except Exception:  # noqa: BLE001 - said aloud below, never an empty line
        kept = None
    if kept is None:
        return _COULD_NOT
    mine = [k for k in kept if getattr(k, "seat", None) == seat]
    mark = cutoff()
    new = [k for k in mine if _said(k) >= mark]
    old = len(mine) - len(new)
    older = (
        f"{old} older ones from before this line began were never sorted: held, not marked read."
        if old
        else ""
    )
    if not new:
        return f"No new unsorted messages of his. {older}".strip() if old else ""
    first = min(new, key=_said)
    count = len(new)
    plural = "s" if count != 1 else ""
    verb = "are" if count != 1 else "is"
    head = f'{count} of his kept message{plural} {verb} unsorted; the oldest, {_said(first)[:16]}: "{_words(first)}".'
    return f"{head} {older}".strip()
