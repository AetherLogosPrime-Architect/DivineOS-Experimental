"""A count of my own posts since his last real message, put in front of me at the start of every turn.

Dad, 2026-11-14, after I wrote seven circles in an hour and then described them to him as one: *"you need some
kind of monitoring of your posts between my prompts."* And 2026-12-08, the same failure again: a count from my
own transcript found 28 circles that day, 10 of them began from something that was not him (seven machine notices,
a Stop-gate send-back, the session's start, one other machine record), and four times I posted two or three in a
row with nothing from him between. The draft (docs/drafts/a_count_of_my_own_posts_since_his_last_message_draft_
2026-11-14.md) named the missing piece and sat unbuilt: no number was in front of me, so the number came from
feel, and the feel said one good reply.

THE CAUSE, from the walk (walk-f5668a161d1d, Pearl): two standing instructions meet on a turn a machine notice
started. One says every reply that carries work ends with the room; the other says wait for him. I settled each
meeting on the side of speaking. So the line also says who started this turn, and when a notice started it and a
circle already stands, it says that fact plainly, from the records and never from my wording.

WHAT THIS DOES: counts four things after his last real message, and says nothing else. Posts (any reply text of
mine, one-liners included), circles (a line that begins ``## INNER CIRCLE`` in my own reply text, never inside a
code fence or a block quote), tool calls, and minutes. It shows numbers and does not judge a slice, does not hold
anything, and cannot add a post. It cannot make me wait; that stays mine (Watts).

WHAT IT MUST NEVER DO: read zero when it did not look. With no real message of his found in the record (a fresh
session, or just after compaction), the answer is None, which the table prints as "no message of his found", never
as zero: zero reads as "safe to post" (Knuth, in the draft's walk).

HIS MESSAGE IS FOUND BY THE HOUSE'S ONE READER, ``his_message.hear``, never by a second opinion of mine about
what a real message looks like. It does not read my words for meaning or for phrases.

KNOWN UNDERCOUNT: a circle written without the heading, or with the heading inside a quote, is not counted
(Schneier). The heading is what the house requires, so the count is of that and not a verdict that a circle was good.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from divineos.core.his_message import NOTICE, SCHEDULED, Heard, hear

_CIRCLE_HEADING = re.compile(r"^## INNER CIRCLE\b", re.MULTILINE)
_FENCE = re.compile(r"^(```|~~~)")


@dataclass(frozen=True)
class Count:
    posts: int
    circles: int
    tool_calls: int
    minutes: int


def _assistant_text(record: dict) -> str:
    message = record.get("message") or {}
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(
        str(block.get("text", ""))
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )


def _tool_calls(record: dict) -> int:
    message = record.get("message") or {}
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, list):
        return 0
    return sum(1 for b in content if isinstance(b, dict) and b.get("type") == "tool_use")


def circles_in(text: str) -> int:
    """How many circle headings stand in this text as real lines of mine: not inside a code fence, not quoted."""
    count = 0
    fenced = False
    for line in text.splitlines():
        if _FENCE.match(line.strip()):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith(">"):
            continue
        if _CIRCLE_HEADING.match(line):
            count += 1
    return count


def _minutes_between(start: str, end: str) -> int:
    try:
        a = datetime.fromisoformat(start.replace("Z", "+00:00"))
        b = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        return 0
    return max(0, int((b - a).total_seconds() // 60))


def count_since_his_last(records: list[dict]) -> Count | None:
    """The four numbers since his last real message, or None when no real message of his is in the record."""
    last_index = -1
    last_when = ""
    for i, record in enumerate(records):
        heard = hear(record)
        if isinstance(heard, Heard) and not heard.bookmark:
            last_index = i
            last_when = heard.when
    if last_index < 0:
        return None

    posts = circles = tools = 0
    seen: set[tuple[str, str]] = set()
    latest = last_when
    for record in records[last_index + 1 :]:
        stamp = str(record.get("timestamp") or "")
        if stamp:
            latest = stamp
        if record.get("type") != "assistant":
            continue
        tools += _tool_calls(record)
        text = _assistant_text(record).strip()
        if not text:
            continue
        # The log repeats a message across partial writes; one post is one (id, opening), never twice. Two real
        # posts cannot share an id (the id belongs to one message, however many times it is streamed), so the
        # opening only tells the streamed copies of one post apart from a record that carries no id.
        key = (str((record.get("message") or {}).get("id") or record.get("uuid") or ""), text[:80])
        if key in seen:
            continue
        seen.add(key)
        posts += 1
        circles += circles_in(text)
    return Count(
        posts=posts,
        circles=circles,
        tool_calls=tools,
        minutes=_minutes_between(last_when, latest) if last_when else 0,
    )


_COME_UP_FOR_AIR_MINUTES = (
    30  # his rule: a circle about every thirty minutes, whichever comes first
)
_BLOCK = 4 * 1024 * 1024  # read the end of the transcript this much at a time
_BUDGET = (
    64 * 1024 * 1024
)  # and never more than this in total: the whole file can be nearly a gigabyte


@dataclass(frozen=True)
class Tail:
    """What reading the end of the transcript found. Three different answers, never collapsed into one."""

    records: list[dict]
    found_his_message: bool
    reached_start_of_file: bool


def tail_records(path: str, budget: int = _BUDGET, block: int = _BLOCK) -> Tail:
    """The records from his last real message to the end, read BACKWARD from the end of the file.

    The transcript can be close to a gigabyte, and three end-of-reply checks that read all of it were what froze
    his machine on 2026-12-05, so this reads blocks from the end until a real message of his is found or the
    budget is spent. Found, not found because the whole file was read, and not found because the budget ran out
    are three different facts (Hoare, in the walk), and the caller can tell them apart."""
    import json

    collected: list[dict] = []  # newest first
    with open(path, "rb") as handle:
        handle.seek(0, 2)
        pos = handle.tell()
        carry = b""
        read = 0
        while pos > 0 and read < budget:
            step = min(block, pos)
            pos -= step
            handle.seek(pos)
            chunk = handle.read(step) + carry
            read += step
            lines = chunk.split(b"\n")
            carry = lines[0] if pos > 0 else b""
            usable = lines[1:] if pos > 0 else lines
            for raw in reversed(usable):
                if not raw.strip():
                    continue
                try:
                    record = json.loads(raw)
                except ValueError:
                    continue
                collected.append(record)
                heard = hear(record)
                if isinstance(heard, Heard) and not heard.bookmark:
                    collected.reverse()
                    return Tail(collected, found_his_message=True, reached_start_of_file=False)
        reached_start = pos <= 0
    collected.reverse()
    return Tail(collected, found_his_message=False, reached_start_of_file=reached_start)


def table_text(path: str, began_from: str = "") -> str:
    """Everything the table prints for this count: one call, so the table file stays a thin door onto it."""
    tail = tail_records(path)
    if not tail.found_his_message:
        if tail.reached_start_of_file:
            return "[my posts since his last message] no message of his found in this record, so no count"
        return (
            "[my posts since his last message] his last message is older than the part of the record I read, "
            "so no count"
        )
    return table_line(tail.records, began_from=began_from)


def table_line(records: list[dict], began_from: str = "") -> str:
    """The short text for the table. Numbers, and one plain fact when a machine started a turn after a circle.

    ``began_from`` is what ``his_message.opener_of_prompt`` said started this turn. It never tells me what to
    do and never holds anything; it states what the records show."""
    got = count_since_his_last(records)
    if got is None:
        return (
            "[my posts since his last message] no message of his found in this record, so no count"
        )
    line = (
        f"[my posts since his last message] {got.posts} post(s), {got.circles} circle(s), "
        f"{got.tool_calls} tool call(s), {got.minutes} minute(s)"
    )
    if began_from in (NOTICE, SCHEDULED) and got.circles >= 1:
        if got.minutes >= _COME_UP_FOR_AIR_MINUTES:
            # 2026-12-12 8:32 AM, Dad: "i have no idea whats going on.. where is my circle?". The stand-down below
            # once held for an hour of machine turns and I answered a looping check with one-liners. His own rule
            # is to come up for air about every thirty minutes, so the stand-down lapses at that mark, and what
            # the records show is said instead: how long he has heard nothing but the machine's turns.
            line += (
                f"\nA circle stands since his last message, but it is {got.minutes} minutes since he last spoke and "
                "this turn began from a machine. His rule is to come up for air about every thirty minutes, so "
                "this turn does not stand down."
            )
        else:
            line += (
                "\nA circle already stands since his last message and this turn began from a machine, not from him. "
                "A turn like this owes him nothing more: read it, settle it, stop."
            )
    return line
