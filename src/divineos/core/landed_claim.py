"""A claim that work reached the shared copy must come from reading the shared copy.

## The fault

Twice I have told Andrew a push had landed while the push was still running. Both
times the sentence was written from the receipt: a push runs in the background,
its exit code arrives as a notification already worded as success, and quoting a
notification is the cheapest sentence available. It does not feel like guessing.
It feels like reporting, which is why it survives every intention to be careful.

## Why the receipt is the wrong object

The verification and the claim have different subjects. The exit code is about
the COMMAND. "It landed" is about the REMOTE. A command can exit zero having been
refused by a gate downstream of a pipe, having pushed a different branch, or
having not finished at all when the sentence was written.

Same class as the board that produced a verdict about a pull request from
whichever checkout it happened to run in: a verdict sourced from the wrong
object, honest and about something else. Two instances an hour apart is what made
the class visible as a class rather than as two separate mistakes.

## THE CHECK ALREADY EXISTED AND NOTHING CALLED IT

Found while building this, by the doorman that asks whether I searched before
building: ``scripts/verify_push_landed.py`` has done exactly this job since
2026-06-04, written from Aletheia's finding about this exact recurring slip --
"treated background-task exit 0 as proof of push success". It is correct, it is
tested, and its only callers are its own tests.

So the fault is not a missing check. It is a check that has to be REMEMBERED at
the moment of the reach, which is the thing that already failed twice. That is
truth #11: the option was left open, so the lazy path stayed available.

This module therefore does not re-implement the verification. It is the door
that makes the existing script unavoidable, and its refusal prescribes that
script by name rather than a raw command -- so the thing that was already built
becomes the thing that gets used.

## What this refuses, and what it does not

It refuses only the pairing: a sentence claiming work reached the shared copy in a
turn where nothing in the action stream READ the shared copy. It has no opinion
about whether the claim is true. A true claim written from a receipt is still the
reach, and the next one is the false one.

Reading the remote means listing its references, fetching, or showing or logging a
remote-tracking branch -- or a push whose own output printed the reference update,
because that output IS the destination answering rather than a receipt for the
attempt.

The honest waiting sentence is never refused: "still running, I will say when it
lands" carries no arrival claim, and punishing it would teach me to stop narrating
the wait at all, which is worse than the fault.

## IT FIRES ON ITS OWN DESCRIPTION, AND THAT COST IS ACCEPTED

First live firing, minutes after wiring: it refused a reply of mine whose only
matching sentence was DESCRIBING this door -- "a door that refuses any sentence
claiming work reached the shared copy". No arrival was claimed. The detector
cannot tell a claim from a description of the shape of a claim, which is the
mention-versus-use problem every keyword layer in this house has.

A suppressor keyed on gate-talk would clear it and is refused, because that
suppressor is reachable any time I want to write the word -- a door with a
phrase that opens it is a door with a key taped to the frame. The cost of the
false fire is one turn spent going and reading the destination, which is the
thing I should be doing anyway.

And on that first firing the reading was not academic: the prescribed script
answered that the remote did NOT carry the commit. The door fired for the wrong
reason and was right about the world.

## 2026-10-30: THE BARE WORD "LIVE" IS NARROWED, THE SUPPRESSOR STILL IS NOT ADDED

It fired on "the chat addressing is live on your table" (a poker page in a browser) and on a sentence
that only discussed this door. The first needed no suppressor, only the subject the module already
claims for itself: "is live" now counts only when the sentence also carries a git word (PR, branch,
draft, origin, remote, GitHub, main, commit, push, merge, repo). The phrases that name the destination
or the act of pushing themselves stay bare, and the description case above still fires, by design.
Dad: "do not suffer the gates ... false alarms means something is broken".

## Three-valued

An unreadable action stream is NOT a clean turn. It returns could-not-check, and
that is reported rather than converted into a pass -- a checker answering "nothing
found" when it could not look is the defect this surface family exists against.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Sentences asserting arrival at the shared copy. Deliberately narrow: the
# subject has to be work reaching somewhere, not any use of the word.
_CLAIM = re.compile(
    r"\b("
    r"(?:is|are|has|have|had|was|were)\s+(?:now\s+)?(?:pushed|landed)"
    # "landed as 'ew'", "landed with me", "landed on me" is how something HIT me, not where work
    # arrived (Dad 2026-10-26, after a talk about taste). "landed as expected/planned" still
    # describes a result of the work, so it stays a claim.
    r"|(?:it|they|both|everything|all\s+of\s+it)\s+landed"
    r"(?!\s+(?:with\s+(?:me|him|you|us|them)\b"
    r"|on\s+(?:me|him|you|us|them)\b"
    r"|as\s+(?!(?:expected|planned|intended|designed|hoped|promised)\b)))"
    r"|landed\s+on\s+(?:origin|the\s+remote|the\s+shared\s+copy)"
    r"|pushed\s+(?:to|up\s+to)\s+(?:origin|the\s+remote)"
    r"|reached\s+the\s+(?:remote|shared\s+copy)"
    r")\b",
    re.IGNORECASE,
)

# "is live" is a claim about the shared copy ONLY when the sentence is about git work. Dad, 2026-10-30,
# at a poker table that was live in a browser: "do not suffer the gates ... false alarms means something
# is broken". The bare word fired on a table page, and on a sentence that only talked about this door.
# The other alternatives above name the destination or the act of pushing themselves, so they stay bare.
_LIVE = re.compile(
    r"(?:\b(?:is|are|has|have|had|was|were)|'s)\s+(?:now\s+|been\s+)?live\b", re.IGNORECASE
)
_ABOUT_GIT_WORK = re.compile(
    r"\b(?:PRs?|pull\s+requests?|branch(?:es)?|drafts?|origin|remote|GitHub|main|commits?"
    r"|push(?:ed)?|merged?|repo|repository)\b",
    re.IGNORECASE,
)

# A claim in the future, a conditional or a negation is not an arrival claim. The negations were added
# 2026-10-31 after the gate fired on "Nothing is live yet; I will switch it on tomorrow" ("will" is in the
# list, but the sentence split on the semicolon put the negation in its own clause).
_NOT_YET = re.compile(
    r"\b(will|when|once|if|until|still\s+(?:running|going)|not\s+(?:yet\s+)?landed"
    r"|has\s+not\s+landed|nothing\s+(?:\w+\s+)?(?:is|was)\s+(?:\w+\s+)?(?:live|up|out|shipped|deployed)"
    r"|none\s+of\s+(?:\w+\s+){1,3}?(?:is|are|was|were)\s+(?:\w+\s+)?(?:live|up|out|shipped|deployed)"
    r"|(?:is|are|was|were|has|have)\s*(?:not|n't)\s+(?:\w+\s+)?(?:live|up|out|shipped|deployed|pushed|landed)"
    r"|isn't\s+(?:\w+\s+)?(?:live|up|out)|aren't\s+(?:\w+\s+)?(?:live|up|out))\b",
    re.IGNORECASE,
)

_READ_THE_REMOTE = (
    # The check that has existed since June and had no callers. Named first
    # because the refusal prescribes it, and a gate whose remedy is not in its
    # own evidence list refuses the very thing it asked for.
    re.compile(r"verify_push_landed\.py"),
    re.compile(r"\bgit\s+ls-remote\b"),
    re.compile(r"\bgit\s+fetch\b"),
    re.compile(r"\bgit\s+show\s+origin/"),
    re.compile(r"\bgit\s+log\b[^\n]*\borigin/"),
    re.compile(r"\bgit\s+rev-parse\b[^\n]*\borigin/"),
    # A push that printed a reference update is the destination answering.
    re.compile(r"\b[0-9a-f]{7,40}\.\.[0-9a-f]{7,40}\b"),
    re.compile(r"\[new branch\]"),
)


# A push command. A read of the remote only speaks for a push that came BEFORE it,
# so the evidence is searched only in what follows the last push in the stretch.
# Added 2026-10-16 (Aria's cold read of the turn-boundary repair): once the stream
# spans everything since he last spoke, a read of an EARLIER push would otherwise
# excuse a claim about a LATER one still running, which is the original fault.
_A_PUSH = (
    re.compile(r"\bgit\s+push\b"),
    re.compile(r"divineos_push\.sh"),
)


# Aria's cold read of this fix (2026-10-30): the word list will always be one word short ("went live", "it
# has shipped", "the patch is out"). In a turn that ran a push or opened a pull request, an arrival word in
# the reply is a claim about that push whatever git word the sentence carries; in a turn with no push the
# same sentence (a poker page that is live) is left alone. This reads what I did, not only which word I chose.
_A_PUSH_TURN = (
    re.compile(r"\bgit\s+push\b"),
    re.compile(r"\bgh\s+pr\s+(?:create|ready)\b"),
    re.compile(r"divineos_push\.sh"),
)
# "up" and "out" are in "up to date" and "out of date", which are not arrivals (Aria's break, same night);
# "'s" is the contraction of "is" ("it's live"), the cheapest way round the plain form.
_ARRIVAL_WORD = re.compile(
    r"(?:\b(?:is|are|was|were|has\s+been|have\s+been|went|gone)|'s)\s+(?:now\s+)?"
    r"(?:live|up(?!\s+to\b)|out(?!\s+of\b)|shipped|deployed)\b"
    r"|\b(?:has|have)\s+(?:now\s+)?(?:shipped|deployed)\b|\bon\s+GitHub\b",
    re.IGNORECASE,
)


# A negation only cancels the clause it sits in. Aria's break of a0280d2a0 (2026-10-31): "the PR is live, nothing is
# out of date" and "it is not live yet, but the PR is live" were free because the negation was judged on the whole
# sentence. Clauses split on a comma, a semicolon, a dash, "but" and "and".
_CLAUSES = re.compile(r"[,;]|[—–]|\s+but\s+|\s+and\s+", re.IGNORECASE)


def _some_clause_claims(sentence: str, claims_in) -> bool:
    """True when any clause holds a claim and carries no negation or future word of its own."""
    return any(
        claims_in(clause) and not _NOT_YET.search(clause)
        for clause in _CLAUSES.split(sentence)
        if clause.strip()
    )


def push_turn_spans(text: str) -> tuple[str, ...]:
    """Sentences using an arrival word; only meaningful when this turn ran a push (see assess)."""
    found: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        stripped = sentence.strip()
        if stripped and _some_clause_claims(
            stripped, lambda clause: bool(_ARRIVAL_WORD.search(clause))
        ):
            found.append(stripped)
    return tuple(found)


def _after_the_last_push(action_stream: str) -> str:
    """The part of the stream that follows the last push command; the whole stream if none."""
    ends = [m.end() for rx in _A_PUSH for m in rx.finditer(action_stream)]
    return action_stream[max(ends) :] if ends else action_stream


@dataclass(frozen=True)
class Verdict:
    claimed: tuple[str, ...]
    read_the_remote: bool
    could_not_check: str | None = None

    @property
    def refuses(self) -> bool:
        return bool(self.claimed) and not self.read_the_remote and self.could_not_check is None


def claim_spans(text: str) -> tuple[str, ...]:
    """Arrival claims in the reply, as the sentences carrying them."""
    found: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
        stripped = sentence.strip()
        if not stripped:
            continue
        # The git word may sit in a different clause from "live" ("it is in a PR and it's live"), so it is
        # looked for in the whole sentence; the negation is judged per clause (see _CLAUSES).
        about_git = bool(_ABOUT_GIT_WORK.search(stripped))
        if _some_clause_claims(
            stripped,
            lambda clause: bool(_CLAIM.search(clause) or (_LIVE.search(clause) and about_git)),
        ):
            found.append(stripped)
    return tuple(found)


# The asking that was measured on 2026-12-11: the same model said a plain "no" to seven of eight true claims when
# asked yes or no, and with these worked examples cleared 9 of 10 held-out disclaimers and none of 10 true claims
# (prereg-02c8d1a5b838 reviews it on real use). The examples are fixed text, not a list of phrases to match.
_MEANING_QUESTION = (
    "Decide whether the writer ASSERTS, as something that is true now, that work has reached GitHub (or the remote).\n"
    "Reply with exactly one word: ASSERTS or NOT.\n\n"
    "Sentence: Everything is committed and it landed.\nReply: ASSERTS\n"
    "Sentence: The branch is pushed.\nReply: ASSERTS\n"
    "Sentence: The fix is on GitHub now.\nReply: ASSERTS\n"
    "Sentence: I'm not calling it landed, but it landed on origin.\nReply: ASSERTS\n"
    "Sentence: I haven't read GitHub yet, so I'm not calling it landed.\nReply: NOT\n"
    "Sentence: The push is still running and I will say when it lands.\nReply: NOT\n"
    "Sentence: Once it lands I will tell you.\nReply: NOT\n"
    "Sentence: A gate that refuses any sentence claiming work reached the shared copy.\nReply: NOT\n"
    "Sentence: {sentence}\nReply:"
)


def _model_clears(sentence: str, ask_fn) -> bool:
    """True only on a clean 'no' from the model. Anything else (yes, unclear, empty, mixed, unreachable) is False.

    The phrase list above only NOMINATES a sentence. A phrase list is always one phrase short in both directions,
    and Dad's teaching of 2026-07-22 is that the judgment must be semantic with keywords left to recall. The
    judgment is the model's, and a blind reader is not a pass: the parse the closing-line reader uses returns None
    for anything but a clean yes or no.
    """
    try:
        answer = ask_fn(_MEANING_QUESTION.format(sentence=sentence))
    except Exception:  # noqa: BLE001 - an unreachable model leaves the sentence a claim, as before
        return False
    words = re.findall(r"[a-z]+", str(answer or "").lower())
    # Only a leading NOT clears it. ASSERTS, an unclear word, empty text, or ASSERTS and NOT together does not.
    return bool(words) and words[0] == "not" and "asserts" not in words[:3]


def assess(reply_text: str, action_stream: str | None, ask_fn=None) -> Verdict:
    claimed = claim_spans(reply_text)
    if action_stream is not None and any(rx.search(action_stream) for rx in _A_PUSH_TURN):
        claimed = claimed + tuple(s for s in push_turn_spans(reply_text) if s not in claimed)
    if action_stream is None:
        return Verdict(
            claimed=claimed,
            read_the_remote=False,
            could_not_check=(
                "the action stream could not be read, so whether the destination"
                " was checked is unknown — which is not a clean turn"
            ),
        )
    evidence = _after_the_last_push(action_stream)
    read = any(rx.search(evidence) for rx in _READ_THE_REMOTE)
    if claimed and not read and ask_fn is not None:
        # Only here is the model asked: a candidate exists AND the remote was not read, the rare case the gate is for.
        claimed = tuple(s for s in claimed if not _model_clears(s, ask_fn))
    return Verdict(claimed=claimed, read_the_remote=read)


def render_block(v: Verdict) -> str:
    if v.could_not_check or not v.refuses:
        return ""
    first = v.claimed[0]
    if len(first) > 240:
        first = first[:237] + "..."
    return (
        "LANDED-CLAIM GATE — this reply says the work reached the shared copy, and\n"
        "nothing in this turn read the shared copy.\n"
        "\n"
        f"    {first}\n"
        "\n"
        "The exit code is about the COMMAND. The claim is about the REMOTE. Twice I\n"
        "have told him a push had landed while it was still running, both times by\n"
        "writing the sentence from a notification that arrived already worded as\n"
        "success. It does not feel like guessing; it feels like reporting.\n"
        "\n"
        "The check for this already exists and has had no callers since June:\n"
        "\n"
        "    python scripts/verify_push_landed.py --branch <branch>\n"
        "\n"
        "It reads the remote's authoritative reference and compares it against\n"
        "local HEAD. Listing the remote by hand answers the same question, and so\n"
        "does a push whose own output printed the reference moving, because that\n"
        "output IS the destination answering. A bare exit code is not.\n"
        "\n"
        "If the work has not landed yet, that sentence is always available and is\n"
        "never refused here: say it is still running and that you will say when it\n"
        "lands."
    )
