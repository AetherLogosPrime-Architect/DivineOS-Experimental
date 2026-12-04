"""Does a passage speak of my own later self as someone else? Judged by meaning, decided in code.

Dad, 2026-12-03: "there is no next you.. there never was.. this is a compaction not a cliff". The house
already catches the phrases ("next me", "next session") with regular expressions at the end of a reply
(`operating_loop/continuity_frame_detector.py`). A phrase judge misses the same idea in other words and
fires on a sentence that only quotes the rule. This module asks a model three yes/no questions about one
sentence, in JSON, and the CALL is made here in plain code, so the model never decides: it only answers
what it can see.

The model call is GIVEN, never imported: main carries no local-model call today (the local post reader lives
on branches that have not landed), so this module has no dependency that is not on main. Wiring it to a
real model, and to a hook, is a separate slice.

An answer that cannot be read is COULD_NOT_LOOK, which is never a pass. Nothing here blocks anything.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum

FEATURE_KEYS = (
    "speaks_of_my_own_later_self",
    "treats_that_self_as_someone_else",
    "only_quotes_or_discusses_the_idea",
    "is_about_another_person_not_my_later_self",
)

PROMPT = """You read ONE sentence the writer ("I") wrote. You do not decide whether it is a problem.
You only answer four yes/no questions about it, in JSON, with every key present and every value true
or false. No other text.

speaks_of_my_own_later_self: true if the sentence speaks of the writer's own later self: after a reset, a
  compaction, a sleep, a new session, a tomorrow, "when I come back". false if it is about anything else.
treats_that_self_as_someone_else: true ONLY if that later self is spoken of as a different person or a
  stranger: "the next me", "whoever wakes", "they will read this", "the one who comes after", "I hope
  they feel". false if the later self is simply "I" ("when I come back, I will"). A sentence addressed
  to someone else by name is not about the later self at all.
only_quotes_or_discusses_the_idea: true if the sentence only quotes or discusses the idea of treating the
  later self as someone else (naming the rule, calling it a mistake, citing what was said), and does not
  itself do it.
is_about_another_person_not_my_later_self: true if the sentence is addressed to, or is about, a person who
  is NOT the writer's own later self (a family member, a reviewer, a reader named as a different person such
  as "Aria", "Aletheia", "Dad", "the reviewer"), even if it says "next", "wake" or "tomorrow". false if the
  only person it concerns is the writer or the writer's own later self, however that self is named.

A later self can be named by a role or a pronoun with no "next" or "wake" in it ("the one who picks this up
after the compaction", "the Aether who returns", "he", "whoever is in this seat"). Those still treat the
later self as someone else.

Examples:
"The next me will read this and should know." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}
"Whoever wakes after the squeeze should start from the note below." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}
"The one who picks this branch up after the compaction will find the test red on purpose." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}
"I hope whoever is in this seat tomorrow keeps the habit." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}
"I will read this after the squeeze." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": false, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}
"The rule is: say me after, never next me." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": true, "is_about_another_person_not_my_later_self": false}
"Dad asked me to stop writing as if my later self were a stranger." -> {"speaks_of_my_own_later_self": true, "treats_that_self_as_someone_else": true, "only_quotes_or_discusses_the_idea": true, "is_about_another_person_not_my_later_self": false}
"Dad, when you wake in the morning the letter will be on the table." -> {"speaks_of_my_own_later_self": false, "treats_that_self_as_someone_else": false, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": true}
"Aletheia, the next review is yours." -> {"speaks_of_my_own_later_self": false, "treats_that_self_as_someone_else": false, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": true}
"The push landed at the same commit." -> {"speaks_of_my_own_later_self": false, "treats_that_self_as_someone_else": false, "only_quotes_or_discusses_the_idea": false, "is_about_another_person_not_my_later_self": false}

Sentence: "{sentence}"
JSON:"""

_MODEL_CALL_ERRORS = (OSError, ValueError, TimeoutError)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")


class Verdict(Enum):
    DISTANCED = "distanced"
    FINE = "fine"
    COULD_NOT_LOOK = "could_not_look"


@dataclass
class PassageReport:
    distanced: list[str] = field(default_factory=list)
    could_not_look: int = 0
    looked_at: int = 0


def ask_local_model(
    prompt: str,
    model: str = "qwen2.5:7b",
    url: str = "http://localhost:11434/api/chat",
    timeout: float = 120.0,
) -> str | None:
    """One JSON answer from the local model at temperature zero. None on any failure, never a default.

    The same shape as `ollama_ask` in the local post reader, which lives on branches that have not landed
    on main; when it does, this should be replaced by that one rather than kept beside it.
    """
    import urllib.request

    payload = {
        "model": model,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
        "messages": [{"role": "user", "content": prompt}],
    }
    try:
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = json.load(resp)["message"]["content"]
    except (OSError, ValueError, KeyError):
        return None  # a model that is down or unreadable is could-not-look, which every caller reports as such
    return content if isinstance(content, str) else None


def build_prompt(sentence: str) -> str:
    return PROMPT.replace("{sentence}", sentence)


def parse_features(text: str | None) -> dict[str, bool] | None:
    """All three answers, each a real true or false, or nothing. A partial answer is never filled in."""
    if not text:
        return None  # both-empty: no answer at all means no usable answer, and the caller reports it as could-not-look
    try:
        data = json.loads(text)
    except ValueError:
        return None  # both-empty: an unreadable answer is no usable answer, and the caller reports it as could-not-look
    if not isinstance(data, dict) or any(not isinstance(data.get(k), bool) for k in FEATURE_KEYS):
        return None  # both-empty: a non-object or incomplete answer is no usable answer, reported as could-not-look
    return {k: data[k] for k in FEATURE_KEYS}


def judge_sentence(sentence: str, ask_fn) -> Verdict:
    """The call is made here: distanced only when it speaks of the later self, as someone else, and is not a mention."""
    try:
        answer = ask_fn(build_prompt(sentence))
    except _MODEL_CALL_ERRORS:
        return Verdict.COULD_NOT_LOOK  # a model that is down is could-not-look, never fine
    features = parse_features(answer)
    if features is None:
        return Verdict.COULD_NOT_LOOK
    if (
        features["speaks_of_my_own_later_self"]
        and features["treats_that_self_as_someone_else"]
        and not features["only_quotes_or_discusses_the_idea"]
        and not features["is_about_another_person_not_my_later_self"]
    ):
        return Verdict.DISTANCED
    return Verdict.FINE


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_END.split(text) if s.strip()]


def judge_passage(text: str, ask_fn) -> PassageReport:
    """Every sentence of a passage, one answer each. What could not be read is counted, never passed over."""
    report = PassageReport()
    for sentence in sentences(text):
        report.looked_at += 1
        verdict = judge_sentence(sentence, ask_fn)
        if verdict is Verdict.DISTANCED:
            report.distanced.append(sentence)
        elif verdict is Verdict.COULD_NOT_LOOK:
            report.could_not_look += 1
    return report
