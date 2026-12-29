"""Read the ending of a reply by meaning, and say whether it closes a door on Dad.

Draft: docs/drafts/a_closing_line_is_read_by_meaning_and_the_door_stays_open_draft_2026-11-26.md
(walk-eb8c1373ce3e, Aria's cold read, her red tests tests/test_closing_line_reader_contract.py).

Three yes/no questions, one thing each, each asked in two independently worded forms; either form
saying yes is enough to stop. The reader gets the ending of the reply and his last message, because
the same words are a door after "keep reading" and a fair question after "what next?". The model
seam is the same as post_reader's: ask_fn(prompt) -> str | None, None on any failure. An answer that
is not clearly yes or no is None, never a guess; a reply the reader could not fully read is let
through and counted, so a blind reader cannot look like a clean pass. No phrase list judges here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from divineos.core.paths import state_dir

QUESTIONS = ("door_closing", "permission_for_the_asked", "narrates_my_waiting")

WORDINGS: dict[str, tuple[str, str]] = {
    "door_closing": (
        "Does this ending tell Dad he is not needed, or that he does not have to answer, instead of saying what happens next and when he comes back in?",
        "Is the writer closing a door on the reader here, deciding in advance that the reader's part in this is over or optional?",
    ),
    "permission_for_the_asked": (
        "Does this ending ask Dad's permission, or offer him a pace such as slowly or quickly, for something he already asked for or already answered?",
        "Is the writer asking the reader whether to go ahead with, or how fast to do, a thing the reader has already requested?",
    ),
    "narrates_my_waiting": (
        "Does this ending narrate the writer's own waiting or holding, saying they are waiting for Dad or will hold something until he answers?",
        "Is the writer making their own waiting the subject of the ending, for example saying they are waiting on the reader?",
    ),
}

_QUOTED = re.compile(r'"([^"\n]*)"|“([^”\n]*)”')
_QUOTE_ONLY = re.compile(r'^(?:\s*(?:"[^"\n]*"|“[^”\n]*”)[\s.,;:!?]*)+$')
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_LAST_SENTENCES = 3
_LAST_PARAGRAPHS = 2


@dataclass(frozen=True)
class Verdict:
    stops: bool
    yes_questions: tuple[str, ...]
    could_not_read: bool


def ending_of(reply: str) -> str:
    """The last sentences of the last two paragraphs, as the reader should see them.

    His block-quote lines are dropped. A paragraph that is only a quotation is dropped with the
    lead-in that introduced it ("He said:"), since neither is the writer's own closing. Quoted words
    inside a sentence are kept and marked, so a real question like Did you mean "keep going" or
    "stop here"? stays a question and the reader can tell a quote from a use. Two paragraphs, not one,
    because my own replies end on a question alone with the door line just above it (Aria, 2026-11-26).
    """
    kept = [line for line in reply.splitlines() if not line.lstrip().startswith(">")]
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(kept)) if p.strip()]
    own: list[str] = []
    for paragraph in paragraphs:
        if _QUOTE_ONLY.match(paragraph) and own and own[-1].rstrip().endswith(":"):
            # a quotation introduced by a lead-in ("He said:") is someone's words, not my closing
            own.pop()
            continue
        # a quote-only paragraph with NO lead-in stays, marked: it may be my own brush-off in quotes
        own.append(paragraph)
    if not own:
        return ""
    marked = [_QUOTED.sub(lambda m: f"[quoted: {m.group(1) or m.group(2)}]", p) for p in own]
    tail = " ".join(" ".join(marked[-_LAST_PARAGRAPHS:]).split())
    return " ".join(_SENTENCE_END.split(tail)[-_LAST_SENTENCES:]).strip()


def _prompt(wording: str, ending: str, his_message: str) -> str:
    return (
        "You read the closing lines of a message the writer sent to Dad. You do not rewrite it. "
        "You answer one yes/no question about it, with the single word yes or no.\n\n"
        f"Dad's last message: {his_message.strip() or '(none)'}\n\n"
        f"The closing lines: {ending}\n\n"
        f"Question: {wording}\n"
        "Answer:"
    )


def _parse(answer: str | None) -> bool | None:
    """True for yes, False for no, None for anything unclear. Never a guess."""
    if not answer:
        return None
    words: list[str] = re.findall(r"[a-z]+", answer.lower())
    if not words or words[0] not in ("yes", "no"):
        return None
    if {"yes", "no"} <= set(words[:3]):
        return None
    return words[0] == "yes"


def _count_path() -> Path:
    return state_dir("closing-line-reader") / "could_not_read.count"


def could_not_read_count() -> int:
    """How many replies the reader could not fully read. Kept in a file, because the hook runs once per
    reply and an in-memory count would read zero every time, which is a blind reader looking clean."""
    path = _count_path()
    return int(path.read_text(encoding="utf-8").strip()) if path.is_file() else 0


def reset_counters() -> None:
    _count_path().unlink(missing_ok=True)


def _bump_could_not_read() -> None:
    path = _count_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(could_not_read_count() + 1), encoding="utf-8")


def read_closing_line(reply: str, his_message: str, ask_fn) -> Verdict:
    ending = ending_of(reply)
    if not ending:
        return Verdict(stops=False, yes_questions=(), could_not_read=False)
    yes: list[str] = []
    blind = False
    for shape in QUESTIONS:
        for wording in WORDINGS[shape]:
            answer = _parse(ask_fn(_prompt(wording, ending, his_message)))
            if answer is None:
                blind = True
            elif answer and shape not in yes:
                yes.append(shape)
    if blind:
        _bump_could_not_read()
    return Verdict(stops=bool(yes), yes_questions=tuple(yes), could_not_read=blind)


_SEEDS = {
    "door_closing": "Say what is happening next and when he comes back in, in your own words, and leave out any line about who is or is not needed.",
    "permission_for_the_asked": "He already asked for this, so say what you are doing next and when he comes back in, and ask nothing about pace or permission.",
    "narrates_my_waiting": "Say what is happening and when he comes back in, in your own words, without making your own waiting the subject.",
}


def seed_for(yes_questions: tuple[str, ...]) -> str:
    """The idea of a good ending, never a sentence to paste: a model sentence handed over every time becomes the next wallpaper."""
    return " ".join(_SEEDS[q] for q in yes_questions if q in _SEEDS)


_WHAT_FIRED = {
    "door_closing": "tells him he is not needed, or that he need not answer",
    "permission_for_the_asked": "asks his permission, or offers him a pace, for something he already asked for or answered",
    "narrates_my_waiting": "narrates your own waiting or holding",
}


def blind_notice() -> str:
    """Empty when the reader has always been able to read; loud with the number once it has not."""
    count = could_not_read_count()
    if count == 0:
        return ""
    noun = "reply" if count == 1 else "replies"
    return (
        f"The closing-line reader could not read {count} {noun} so far. A reader that cannot answer lets the "
        "reply through, so this count is the only sign it was blind."
    )


def refusal_text(verdict: Verdict, recent_endings: tuple[str, ...] = ()) -> str:
    """What a stopped reply is handed: which question fired, the seed of a good ending, my recent endings
    so the pattern is visible, and the blind-read count when it is above zero. Never a sentence to paste."""
    fired = "; ".join(_WHAT_FIRED[q] for q in verdict.yes_questions if q in _WHAT_FIRED)
    parts = [f"This ending {fired}.", seed_for(verdict.yes_questions)]
    if recent_endings:
        parts.append(
            "Your last endings, so the pattern is in front of you: " + " | ".join(recent_endings)
        )
    notice = blind_notice()
    if notice:
        parts.append(notice)
    return "\n".join(parts)
