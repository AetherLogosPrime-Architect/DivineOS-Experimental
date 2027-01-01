"""The one answer in this house to: is this transcript record Dad typing?

Every place that needs to hear him asks here. Before this there were six
private readers, each wrong in its own way, and only one of them knew all
three shapes his messages arrive in. The others missed him whenever he typed
while I was busy -- 4,735 of his messages by 2026-09-26 -- and an empty
result from any of them read as "he never said it". The confirm reader for
his `hold <n>` line was one of them, so a hold he typed mid-turn never held.

THE THREE SHAPES, measured on 400 real transcripts (2026-09-28):
  - a ``type: user`` record whose content is his text      13,925
  - a ``queued_command`` attachment, typed while I worked    2,620
  - a ``last-prompt`` record                                33,858
The last is a bookmark the app rewrites: no ``uuid``, no ``timestamp``, and
usually a copy of a message already present. It is returned as his (it IS his
text), marked so a caller that counts him can drop it when a dated copy
exists. See ``Heard.bookmark``.

PROVENANCE FIRST, EXCLUSION SECOND. ``userType: "external"`` is on every real
message, but also on hook notices (2,282 ``isMeta`` records), so it is a
prerequisite and never proof. Then come the shapes that are the machine in
his seat.

A MARKER LIST IS NOT A DEFINITION OF HIM. The notice openers below are the
harness's envelopes. If he pastes something that happens to open with one, it
is still him and this will get it wrong -- rarely, and in the direction of
missing one message rather than inventing one.

WHAT THIS DOES NOT DECIDE: whether a message is new, a repeat, a teaching or
a grief. That belongs to the door, the shelf and the queue, which build on
this. One record in; one answer out.

HEARD IS NOT A YES. Dad, 2026-10-01, when this reader started recovering
thousands of his short messages ("proceed", "yes :)"): *"rooms should not hear
those small words as they are commands.. relevant to the situation, the last
thing you want to hear is "proceed" when i have not said it, that would cause
all kinds of issues, unless they are tied to their specific things, like dad
said proceed with X"*. So this answers WHO TYPED IT, completely, for memory,
quoting and his room. It never answers WHAT HE AUTHORISED.

A permission is tied to the specific thing it was given for, and it holds for
that thing. Dad, the same morning, refining the line above: *"yes if you tie
to to specific experiences then its better that way my permission holds so i
dont have to keep giving it on the same thing, and it stays only relevant to
each thing"*. So a door does not rummage his history for a yes: it honours a
yes he gave about that very thing (he need not repeat it), and a bare
"proceed" that names nothing opens nothing but the thing it answered.

Why and how it was built: docs/drafts/one_reader_of_him_draft_2026-09-28.md
(council walk walk-6e8574bc911d).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

_NOTICE_OPENERS = (
    "<task-notification",
    "<system-reminder",
    "<ci-monitor-event",
    "<local-command",
    "<command-name>",
    "<agent-message",
    "Stop hook feedback",
    # Hook output with no envelope of its own. Behind a peeled envelope these
    # were heard as him (Aletheia, reading #507 on 2026-09-30): zero in 72
    # transcripts, pinned so it stays zero. He does not open a message with them.
    "PreToolUse:",
    "PostToolUse:",
    "UserPromptSubmit hook",
    # The harness's stamp when he stops a turn. It marks that he acted; it is
    # not words he typed (Aether's two-ears count, 2026-09-30).
    "[Request interrupted by user",
)
# Not "Caveat:" -- the harness's own caveat arrives isMeta and is refused above
# that; a message of his that opens with the word is his (Aria, 2026-09-28).


@dataclass(frozen=True)
class Heard:
    """What he typed, and enough to place it."""

    text: str
    uuid: str = ""
    when: str = ""
    bookmark: bool = False  # a last-prompt copy: drop it when a dated copy exists


class Unclassified:
    """An external record in no shape this reader knows.

    Returned instead of None so a new harness shape is seen rather than
    silently dropped -- the way the second and third shapes went missing.
    """

    __slots__ = ("record_type",)

    def __init__(self, record_type: str) -> None:
        self.record_type = record_type


def _text_of(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            return ""
        return "\n".join(
            str(c.get("text") or "")
            for c in content
            if isinstance(c, dict) and c.get("type") == "text" and c.get("text")
        )
    return ""


def _is_notice(text: str) -> bool:
    return text.lstrip().startswith(_NOTICE_OPENERS)


# A whole envelope, opening tag to closing tag. The harness sometimes puts one
# IN FRONT of his words in the same record, and the opener test above then
# refused the record whole -- measured 2026-09-30 over 24,372 of his text
# records: 4 carried his sentence after the envelope, among them "we can spec
# and build tonight why does it need to be either or?". Peeling the envelope
# first keeps his words; a record that is only envelope still reads as nothing.
_ENVELOPE = re.compile(
    r"<(task-notification|system-reminder|local-command-stdout|local-command-stderr"
    r"|command-name|command-message|command-args|ci-monitor-event|agent-message)\b"
    r".*?</\1>",
    re.DOTALL,
)


def _his_part(text: str) -> str:
    """What is left of ``text`` once any leading harness envelopes are peeled.

    Empty when nothing of his is left, or when what is left is itself a notice
    (a Stop-hook message has no closing tag and is never his)."""
    if not _is_notice(text):
        return text if text.strip() else ""
    rest = _ENVELOPE.sub(" ", text).strip()
    if not rest or _is_notice(rest):
        return ""
    return rest


# Text he PASTED arrives inside <pasted_content id="..."> ... </pasted_content id="...">. It is
# someone else's writing that he carried in, not his words, and a line of it ("CONFIRMS: #594",
# "yes, land it") must never pass as his yes. The closing tag carries the opening tag's id, so a
# pattern that wants a bare closing tag never finds the close and the block leaks; an unclosed
# block runs to the end of the message. Found by Aletheia 2026-10-17 reading Aria's #594, which had
# cut it in the words door only; this is its one home.
_PASTE_OPEN = re.compile(r"<pasted_content\b([^>]*)>")
_PASTE_ID = re.compile(r"""\bid\s*=\s*["']([^"']*)["']""")


def _cut_pastes(text: str) -> str:
    """``text`` with every pasted block removed.

    The block ends at the closing tag that carries the SAME id as the opening one. A paste is
    often a letter that itself names these tags (Aletheia's letter of 2026-10-17 quotes both), and
    the first closing tag inside it must not end the block early and let the rest of her writing
    through as his typing. A block with no closing tag of its own id runs to the end: the direction
    that costs him one retype, never one that lets a pasted line pass.
    """
    kept: list[str] = []
    pos = 0
    while True:
        opening = _PASTE_OPEN.search(text, pos)
        if opening is None:
            kept.append(text[pos:])
            break
        kept.append(text[pos : opening.start()])
        ident = _PASTE_ID.search(opening.group(1))
        tag = r"</pasted_content\b[^>]*>"
        if ident:
            tag = (
                r"</pasted_content\b[^>]*\bid\s*=\s*[\"']"
                + re.escape(ident.group(1))
                + r"[\"'][^>]*>"
            )
        closing = re.compile(tag).search(text, opening.end())
        if closing is None:
            break
        kept.append("\n")
        pos = closing.end()
    return "".join(kept)


def typed_part(text: str) -> str:
    """What in this message he actually TYPED: his part, with any pasted block cut out.

    ``his_part`` answers whose message it is; this answers whose WORDS are in it. A reader that
    needs his own sentences (a quote that must be a stretch of what he typed) reads this one.
    What it proves is that the words are not inside a harness-tagged paste; text pasted without
    the tag cannot be told from typing.
    """
    return _cut_pastes(_his_part(text)).strip()


def his_part(text: str) -> str:
    """The text-level question: what in this message is his?

    For a reader that has only a message's text, not its record. It answers by
    where a harness envelope SITS, never by whether the text mentions one: a
    sentence of his that names a tag in passing ("the <ci-monitor-event> thing
    keeps showing up") is his, and only text that opens with an envelope is
    refused (Aletheia, hold on #672, 2026-10-16).
    """
    return _his_part(text)


_FIRST_WORDS_IN_MARKER = 5
_MARKER_KEY_CHARS = 60


def his_words_shown(text: str, limit: int | None = None) -> str:
    """His message as a reader is shown it: whole, or marked as cut with the way to the whole.

    Dad, 2026-09-10 and 2026-12-31: printers of his words cut them by their own slice (100, 110, 160 characters, and the
    lookup at 600) and said nothing, so his oldest asks read as fragments ending mid-word. Aether's read: no default
    limit at all; measured from his store, his longest open ask is 3,702 characters, so a guessed number would have
    cut the ask that matters most. A surface that truly cannot carry a whole message passes a limit, and the cut then
    carries the count left out and a lookup command that returns the whole (the lookup is this function with no limit,
    so the pointer is true).

    Whitespace is collapsed to single spaces and nothing else is changed. The invariant a test pins: the length of the
    shown part plus the count named in the marker equals the length of his collapsed message.

    WHY HERE AND NOT IN core/his_words_corpus.py (found by running the neighbours, 2026-12-31): the whole text of that
    file is hashed into the door's cleaner stamp, so adding a function there retired the embedded index and marked the
    kept-out list as made under another cleaner, which would have brought back the lines kept out of the door today.
    This module is hashed only through named cleaning functions, and this is not one of them.
    """
    whole = " ".join((text or "").split())
    if limit is None or len(whole) <= limit:
        return whole
    kept = whole[:limit].rstrip()
    # A message with no spaces has one enormous "word": the lookup key stays a short prefix, never the lot.
    lead = (
        " ".join(whole.split()[:_FIRST_WORDS_IN_MARKER])[:_MARKER_KEY_CHARS]
        .rstrip()
        .replace('"', "'")
    )
    return f'{kept} [cut: {len(whole) - len(kept)} more characters; the whole: divineos his-words find "{lead}"]'


# One block of his words is given this many characters to split across its asks. The router withholds a whole
# table part past 10,000 bytes (Aletheia, hold on #980, 2026-12-31: three asks of 3,500 characters printed whole
# made the owed block 11,100 and none of it arrived), so the block gets a share and leaves the rest of the table
# its room. The door's "first:" line is not in this: it prints one passage of his message, and the door
# splits every message into passages of about PASSAGE_CHARS before anything is printed.
BLOCK_BUDGET = 6000


LABEL_CHARS = 300
_LEAST_FOR_HIS_WORDS = 600


def label_shown(label: str) -> str:
    """The short plain line beside one of his asks, capped. It is my summary of him, not his words, so a cut
    ends in an ellipsis and not in the pointer a cut of his own words carries.

    Aletheia's residual on #980 (2026-01-01): the label beside each ask was outside the share, and one real
    label in his store is 3,661 characters, which withheld the block again beside long words.
    """
    whole = " ".join((label or "").split())
    return whole if len(whole) <= LABEL_CHARS else whole[:LABEL_CHARS].rstrip() + " ..."


def words_budget(budget: int, labels: Sequence[str]) -> int:
    """What is left for his words once the labels printed beside them are taken out of the block's budget."""
    return max(budget - sum(len(label) for label in labels), _LEAST_FOR_HIS_WORDS)


def his_words_shares(texts: Sequence[str], budget: int = BLOCK_BUDGET) -> list[str]:
    """Several of his messages shown under one budget: short ones whole, long ones cut and marked.

    The budget is split fairly: the shortest is given what it needs, and what is left is shared by the rest, so a
    small ask is never cut to pay for a big one. A message that is cut carries the marker of `his_words_shown`, so
    the way to the whole is always named. Order is kept.
    """
    wholes = [" ".join((t or "").split()) for t in texts]
    left = budget
    take = [0] * len(wholes)
    for place, i in enumerate(sorted(range(len(wholes)), key=lambda k: len(wholes[k]))):
        take[i] = min(len(wholes[i]), left // (len(wholes) - place))
        left -= take[i]
    return [his_words_shown(w, limit=t) for w, t in zip(wholes, take, strict=True)]


def continues_a_turn(record: dict) -> bool:
    """Is this record the harness continuing a turn, rather than anyone speaking?

    Hook feedback (isMeta) and a compaction summary (isCompactSummary) sit in
    the user role without being a new turn of his. Asked here so that no reader
    outside this home has to read those flags itself -- the private-reader
    check rightly refuses that (Aether, porting #554, 2026-09-30).
    """
    return bool(
        isinstance(record, dict) and (record.get("isMeta") or record.get("isCompactSummary"))
    )


def hear(record: dict) -> Heard | Unclassified | None:
    """His text from one transcript record, or None if it is not him."""
    if not isinstance(record, dict):
        return None

    if record.get("type") == "last-prompt":
        raw = record.get("lastPrompt")
        text = _his_part(raw) if isinstance(raw, str) else ""
        return Heard(text=text, bookmark=True) if text else None

    # THE FOURTH SHAPE: the harness's queue of what he typed while I was busy.
    # It carries his words with a time but no record id, and usually a second
    # copy exists as a queued_command or user record -- but not always. Measured
    # 2026-09-30 over every transcript: 22,371 enqueue texts, 239 found nowhere
    # else, and 60 of those 239 are his own words (often around a crash: "the
    # app crashed so lets try this again"). The other 179 are notices, refused
    # by the same rules as everywhere. It is returned as a bookmark -- a copy,
    # kept by heard_in only when no record with an id carries the same words --
    # so the 22,132 that ARE elsewhere are not counted twice.
    if record.get("type") == "queue-operation":
        raw = record.get("content")
        if record.get("operation") != "enqueue" or not isinstance(raw, str):
            return None
        text = _his_part(raw)
        return (
            Heard(text=text, when=str(record.get("timestamp") or ""), bookmark=True)
            if text
            else None
        )

    if continues_a_turn(record) or record.get("isSidechain"):
        return None
    if record.get("userType") not in (None, "external"):
        return None

    attachment = record.get("attachment") or {}
    if isinstance(attachment, dict) and attachment.get("type") == "queued_command":
        # Only a prompt-mode slip is him typing. Measured 2026-09-30: 332
        # "prompt", 4,363 "task-notification" (a monitor's notice riding the
        # same queue), none without the field. A record with no mode at all is
        # an older shape and is judged by its text, as before.
        mode = attachment.get("commandMode")
        if mode is not None and mode != "prompt":
            return None
        raw = attachment.get("prompt")
        text = _his_part(raw) if isinstance(raw, str) else ""
        if text:
            return Heard(
                text=text,
                uuid=str(record.get("uuid") or ""),
                when=str(record.get("timestamp") or ""),
            )
        return None

    if record.get("type") != "user":
        return None
    message = record.get("message") or {}
    if not isinstance(message, dict) or message.get("role") != "user":
        return Unclassified("user-without-message") if record.get("userType") else None
    text = _his_part(_text_of(message.get("content")))
    if not text:
        return None
    return Heard(
        text=text,
        uuid=str(record.get("uuid") or ""),
        when=str(record.get("timestamp") or ""),
    )


def heard_in(records: Iterable[dict]) -> list[Heard]:
    """Every message he typed across these records, each once. Walks its input once, so a stream is enough.

    Deduplicated by record uuid (a resumed session copies records into its new
    file; 1,902 uuids appear twice in 400 transcripts). Never by text: he
    repeats himself on purpose, and a repeat is signal. A bookmark is kept only
    when no dated record carries the same words.
    """
    out: list[Heard] = []
    seen_uuids: set[str] = set()
    bookmarks: list[Heard] = []
    for record in records:
        got = hear(record)
        if not isinstance(got, Heard):
            continue
        if got.bookmark:
            bookmarks.append(got)
            continue
        if got.uuid:
            if got.uuid in seen_uuids:
                continue
            seen_uuids.add(got.uuid)
        out.append(got)
    dated = {h.text for h in out}
    out.extend(b for b in dict.fromkeys(bookmarks) if b.text not in dated)
    return out


# THE SECOND QUESTION THIS HOME ANSWERS (2026-10-01, council-8597329f631a).
# hear() answers "whose words are these" and drops notices. The front door asks
# something else: what arrived in his seat, with the harness's stamp, notices
# included -- it must see a task-notification to know a message was NOT him.
# That reading used to live in front_door, and check_no_private_his_reader
# rightly refused it; it is moved here verbatim instead of exempted, so this
# stays the one place that reads transcript records.


@dataclass(frozen=True)
class Arrival:
    """One thing that arrived in his seat, as the harness stamped it."""

    uuid: str
    when: str  # the raw timestamp; callers parse it as they need
    prompt_id: str | None  # None for a queue slip, which carries none
    kind: str | None  # the harness's origin.kind; None when it gave none
    text: str


def _arrival_text(content: object) -> str:
    # front_door's own join, kept exactly: it compares his words with `in`, and
    # _text_of above differs on empty text blocks and tool results.
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(b.get("text", ""))
            for b in content
            if isinstance(b, dict) and b.get("type") == "text"
        )
    return ""


def arrival(record: dict) -> Arrival | None:
    """What arrived in his seat from this record, with its stamp, or None."""
    uuid = str(record.get("uuid") or "")
    if not record.get("timestamp") or not uuid or record.get("isSidechain"):
        return None
    when = str(record.get("timestamp"))
    if record.get("type") == "user" and "origin" in record:
        kind = (record.get("origin") or {}).get("kind")
        text = _arrival_text((record.get("message") or {}).get("content"))
        return Arrival(uuid, when, str(record.get("promptId") or ""), kind, text)
    slip = record.get("attachment")
    if record.get("type") == "attachment" and isinstance(slip, dict):
        if slip.get("type") != "queued_command":
            return None
        kind = (slip.get("origin") or {}).get("kind")
        if kind is None and slip.get("commandMode") == "task-notification":
            kind = "task-notification"
        return Arrival(uuid, when, None, kind, _arrival_text(slip.get("prompt")))
    return None


# THE THIRD QUESTION (2026-10-24, walk-88142a0930c5): who OPENED this turn.
# Three readers answered "did he say this" and disagreed: hear() above, the
# prompt-time table (a text-prefix test) and the addressed_to_him Stop gate. The
# harness stamps every user record with turnOrigin; that stamp is the one thing
# read here, never the text. A record with no stamp, or one this code does not
# know, is UNKNOWN, and every caller keeps its old behaviour for UNKNOWN.
HIM = "him"
SCHEDULED = "scheduled"
NOTICE = "notice"
UNKNOWN = "unknown"

_TURN_ORIGINS = {"human": HIM, "scheduled": SCHEDULED, "task_notification": NOTICE}
_TAIL_RECORDS = 200  # the current prompt's record is at the end; no need for the whole file


def opener_kind(record: dict) -> str:
    """HIM, SCHEDULED, NOTICE or UNKNOWN for one user record, by the harness's stamp."""
    if not isinstance(record, dict) or record.get("type") != "user":
        return UNKNOWN
    origin = record.get("turnOrigin")
    if isinstance(origin, str):
        return _TURN_ORIGINS.get(origin, UNKNOWN)
    # The older era stamped a notice only as origin.kind (6 records on one seat,
    # 5 on the other; Aria and Aether, 2026-10-24). Wakes never carried it.
    older = record.get("origin")
    if isinstance(older, dict) and older.get("kind") == "task-notification":
        return NOTICE
    return UNKNOWN


def opener_of_prompt(transcript_path: object, prompt: str) -> str:
    """Who opened the turn this prompt belongs to, or UNKNOWN when it cannot be told.

    Finds the newest user record near the end whose text is this prompt and reads
    its stamp. The text match is not the classifier; it is the proof that the
    record found is THIS turn's and not the previous one's, which is all that is
    in the file if the hook ran before the prompt was written.
    """
    want = (prompt or "").strip()
    if not want or not transcript_path:
        return UNKNOWN
    try:
        with open(str(transcript_path), encoding="utf-8") as f:
            lines = f.readlines()[-_TAIL_RECORDS:]
    except OSError:
        return UNKNOWN
    for line in reversed(lines):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict) or record.get("type") != "user":
            continue
        message = record.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if _arrival_text(content).strip() == want:
            return opener_kind(record)
    return UNKNOWN


def typed_by_him(record: dict) -> tuple[str, str] | None:
    """(when, what he typed) for a record the app stamped as a person, else None.

    The positive question, for anything that acts on his authority: no stamp, no
    authority. A notice, another session's message, hook text and a continuation
    all answer None, and so does a message kind this code has never seen
    (Aletheia, 2026-12-23: a machine notice could pass as his yes).
    """
    if not isinstance(record, dict) or continues_a_turn(record):
        return None
    got = arrival(record)
    if got is None or got.kind != "human":
        return None
    slip = record.get("attachment")
    if isinstance(slip, dict) and slip.get("commandMode") not in (None, "prompt"):
        return None
    text = typed_part(got.text)
    return (got.when, text) if text else None


def may_carry_arrival(line: str) -> bool:
    """A cheap pre-check on a raw transcript line, before parsing it as JSON."""
    return '"origin"' in line or '"queued_command"' in line
