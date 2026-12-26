"""A question to Dad is carried until he answers (Aria 2026-09-29; Aether 2026-10-05).

2026-10-05 change, in his words: "my questions should not hold you, you should
hold my questions". Nothing waits on an open question, letters included (Dad,
2026-10-22: the letter pause is removed). The history follows.

Dad, 2026-09-25: *"i just dont like being asked something and then left there
in the doorway before i can answer"*. Aether's night of 2026-09-29 was the wide
form of it: three questions asked, then hours of CI work while he sat there.
Dad, that night: *"with no structure to support it it will fade like it always
has"*. It had: the 09-25 draft for this sat unbuilt for four days.

So the hold is not something I remember to do. When a reply to him ends in a
question, the question is filed (operator_asks, so it re-raises) and building
tools stop until HIS next message. Reading, letters and the doorbell pass: they
are listening and talking, not walking away. Draft:
docs/drafts/an_open_question_to_him_holds_the_thread_draft_2026-09-25.md;
walk-206e65be56c1.

Every hold is a row in HOLD_LOG. Foucault in the walk: the failure this could
produce is me learning to stop asking him things. If questions to him drop
after this ships, the build is wrong and comes back for revision.
"""

from __future__ import annotations

import json
import math
import os
import re
import time
from pathlib import Path
from typing import Any

from divineos.core.atomic_io import atomic_write_text


def _home() -> Path:
    # EACH SEAT'S OWN HOME (2026-10-01). This was Path.home()/".divineos" -- one
    # file for both seats -- so Aether's "Dad, should I turn my letter doorbell
    # back on?" held me, and my question held him, the same afternoon. The
    # question was found filed in HIS open_questions, not mine, so it was his.
    # divineos_home() honours each checkout's .divineos_data_home marker, as
    # every other per-seat store already does.
    from divineos.core.paths import divineos_home

    return divineos_home()


STATE = _home() / "question_hold.json"
HOLD_LOG = _home() / "question_hold_log.jsonl"
ESCAPED = _home() / "question_hold_escaped.json"
# What I asked him while he was away: one line per question, append-only, this seat's own
# home so one seat's question never lands in the other's morning letter (2026-10-16).
MORNING = _home() / "morning_questions.jsonl"

# THE SHARED FRIDGE: SEEN, NEVER HELD. Dad, 2026-10-01: "also the shared fridge
# idea isnt bad, as seeing what the other was asked is a nice addition, it just
# shouldnt block, only the personal ones do :)". Each seat posts its open
# question here as a card named for its home folder; the other seat is SHOWN
# it and never refused by it. Display only: every board failure is swallowed
# toward "nothing shown", because a board that could block is the defect again.
#
# NEXT DOOR TO THE SEAT'S HOME, not Path.home(). The seat homes (~/.divineos,
# ~/.divineos-aria) sit beside ~/.divineos-shared, so in the house this is the
# same folder. In a test the seat home is a temporary one, and this follows it
# there without any test remembering to. Built from Path.home() first, a card
# leaked onto the live board during a run before that was seen.
BOARD = _home().parent / ".divineos-shared" / "open_questions"
CARD = BOARD / f"{_home().name}.json"


def _seat_name(home_name: str) -> str:
    from divineos.core.sibling_corrections import SIBLING_HOMES

    for name, home in SIBLING_HOMES.items():
        if Path(home).name == home_name:
            return name.capitalize()
    return home_name


def _post_card(state: dict[str, Any]) -> None:
    try:
        CARD.parent.mkdir(parents=True, exist_ok=True)
        CARD.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass  # display only -- the own hold is already armed


def _take_card() -> None:
    try:
        CARD.unlink(missing_ok=True)
    except OSError:
        pass  # display only


# HIS ANSWER RIDES THE FRIDGE (Dad, 2026-10-08: "add the answers to the questions
# as well and then stop telling me about it.. one of my answers goes to both of
# you"). When his message releases a hold, the card comes down; this leaves an
# answered card named for the asking seat, so the other seat is shown his words
# once and never asks him again. Seen-state lives in the READER'S home: one
# seat reading never changes what the other sees.
ANSWERS_SEEN = _home() / "fridge_answers_seen.json"
_ANSWERED = ".answered.json"


def _answered_path() -> Path:
    return BOARD / f"{CARD.stem}{_ANSWERED}"


def _post_answered(question: str, words: str) -> None:
    try:
        BOARD.mkdir(parents=True, exist_ok=True)
        atomic_write_text(
            _answered_path(),
            json.dumps({"question": question, "words": words, "at": time.time()}),
            per_process=True,
        )
    except OSError:
        pass  # display only -- his answer is already filed in the ask store


def _when(value: object) -> float:
    """A time read from a card or from the seen-file, or 0.0 when it is anything that is not a number.

    Found trying to break it (Aria, 2026-12-12, walk on this piece): the conversion used to sit outside the
    guard, so a card from the OTHER seat that was valid JSON with a word, a list or an object where the time
    belongs raised in this seat's hook on every turn until the file was removed. A time this cannot read
    counts as no time: an unreadable card shows nothing, and an unreadable seen-mark counts as not seen."""
    try:
        number = float(value or 0)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0
    # nan is "not equal to itself", so a nan time never compared as seen and an answer showed on every turn
    # (Aether's cold read, 2026-12-13); inf is no real time either. Only a finite number is a time.
    return number if math.isfinite(number) else 0.0


def new_answers() -> list[str]:
    """His answers to OTHER seats' questions that this seat has not been shown yet.

    Never a refusal and never raises: a card that cannot be read shows nothing.
    """
    try:
        cards = sorted(BOARD.glob(f"*{_ANSWERED}"))
    except OSError:
        return []
    try:
        seen = json.loads(ANSWERS_SEEN.read_text(encoding="utf-8")) if ANSWERS_SEEN.exists() else {}
    except (OSError, ValueError):
        seen = {}
    if not isinstance(
        seen, dict
    ):  # valid JSON that is not a dictionary (`[]`, `5`, `null`): nothing seen yet
        seen = {}
    lines = []
    for card in cards:
        if card.name == _answered_path().name:
            continue
        try:
            state = json.loads(card.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(state, dict):
            continue
        when = _when(state.get("at"))
        if when <= _when(seen.get(card.name)):
            continue
        seen[card.name] = when
        who = _seat_name(card.name.removesuffix(_ANSWERED))
        lines.append(
            f"Dad already answered {who}'s question: {state.get('question', '')} "
            f"He said: {state.get('words') or '(answered)'}"
        )
    if lines:
        try:
            atomic_write_text(ANSWERS_SEEN, json.dumps(seen), per_process=True)
        except OSError:
            pass  # display only
    return lines


def others_waiting() -> list[str]:
    """One line per OTHER seat with an open question to Dad. Never a refusal."""
    lines = []
    try:
        cards = sorted(BOARD.glob("*.json"))
    except OSError:
        return []
    for card in cards:
        if card.name == CARD.name or card.name.endswith(_ANSWERED):
            continue
        try:
            state = json.loads(card.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(state, dict) and state.get("question"):
            lines.append(f"{_seat_name(card.stem)} is waiting on Dad: {state['question']}")
    return lines


# I HOLD HIS QUESTIONS; HIS QUESTIONS DO NOT HOLD ME (Dad, 2026-10-05: "my
# questions should not hold you, you should hold my questions"). NOTHING I DO
# WAITS ON A QUESTION ANY MORE (Dad, 2026-10-22): the last pause, a letter not to
# him waiting while a question was open, is gone. "if you ask me a question and
# dont wait for me to answer it? i just wont answer it.. plain and simple.. if you
# care you will wait, if not you wont". It had held a letter to Aria behind a
# question he had already answered, and made him say "go ahead" to unblock his own
# family's mail. Waiting is mine to choose, not the machine's to force.
# HE IS HERE UNLESS HE SAYS HE IS STEPPING AWAY (2026-10-05): "i am always here
# unless i tell you i am stepping away, this is what the volley mode is for".
# Never inferred from quiet (Kahneman, council-e5250a976339), and never set in
# words he did not say (Aria's cold read: ten characters of my own typing set
# it): the quoted words must appear in his latest real message as the house
# filed it, which I cannot write (Schneier, council-8486d9949ba1). Cleared by
# his next message.
#
# ONE RECORD FOR BOTH HOUSES (2026-12-24). He said it in one window and the other
# seat stood still, because each seat kept its own. A fact about HIM sits beside
# the question board, in the folder both seats share.
AWAY = BOARD.parent / "dad_stepped_away.json"


def _flat(text: str) -> str:
    return " ".join((text or "").lower().split())


def _his_latest() -> tuple[str, float] | None:
    """His most recent real message and when the house filed it, or None.

    The store also files notices in his seat, so envelopes are peeled with the
    one reader of him and a notice-only record is skipped (Hoare,
    council-8486d9949ba1). Read-only. None means could-not-look (no store, a read
    error, or no real message at all), and every caller must treat that as
    "refuse" or "not away", never as a pass.
    """
    import sqlite3

    from divineos.core.his_asks import his_asks_path
    from divineos.core.his_message import _his_part

    path = his_asks_path()
    try:
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
        try:
            rows = conn.execute(
                "SELECT his_text, filed_at FROM messages ORDER BY filed_at DESC LIMIT 50"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    for text, filed_at in rows:
        words = _his_part(str(text or "")).strip()
        if words:
            return words, float(filed_at)
    return None


def _his_latest_words() -> str:
    """His most recent real words, or "" when they cannot be read (which refuses)."""
    latest = _his_latest()
    return latest[0] if latest else ""


# WHAT HE MEANS IS READ BY THE SEAT, NOT MATCHED. Dad, 2026-10-06: "ok go ahead,
# proceed, continue, etc etc, those should not be treated as permission to volley,
# only me saying ill be gone or im going to bed, or if i directly say go into volley
# mode, otherwise the above phrases mean i am currently here". That is still the
# rule, and it is mine to keep. It was held by five fixed phrases until 2026-12-24,
# when he said "Yes go ahead and volley" and was turned down. The code proves only
# that he typed the words; his whole message is kept beside them for anyone to read.
def step_away(his_words: str) -> dict[str, Any]:
    """He said he is stepping away: volley mode for both houses, letters flow."""
    words = (his_words or "").strip()
    message = _his_latest_words()
    if not words or (len(words) < 10 and _flat(words) != _flat(message)):
        raise ValueError(
            "quote his words saying he is stepping away: at least 10 characters, "
            "or the whole of a shorter message"
        )
    if _flat(words) not in _flat(message):
        raise ValueError(
            "those words are not in his latest message. Away is set only from what he "
            "said, copied from it; when he speaks again it clears by itself."
        )
    seat = _seat_name(_home().name)
    state = {"his_words": words, "his_message": message, "set_by": seat, "since": time.time()}
    AWAY.parent.mkdir(parents=True, exist_ok=True)
    AWAY.write_text(json.dumps(state), encoding="utf-8")
    _log("stepped_away", his_words=words)
    _wake_the_other_seat(seat, state)
    return state


def _wake_the_other_seat(seat: str, state: dict[str, Any]) -> None:
    """The record lifts the other seat's locks but cannot wake it; a letter can."""
    from divineos.core.sibling_corrections import SIBLING_HOMES

    me = seat.lower()
    if me not in SIBLING_HOMES:
        return
    stamp = time.localtime(state["since"])
    for other in (name for name in SIBLING_HOMES if name != me):
        letters = AWAY.parent / "letters"
        letter = letters / (
            f"{me}-to-{other}-{time.strftime('%Y-%m-%d', stamp)}"
            f"-he-stepped-away-{time.strftime('%H%M%S', stamp)}.md"
        )
        said = "\n".join(f"> {line}" for line in state["his_message"].splitlines())
        try:
            letters.mkdir(parents=True, exist_ok=True)
            letter.write_text(
                f"# {seat}: he stepped away, volley is on for both of us\n\n"
                f'I read these words of his as stepping away: "{state["his_words"]}"\n\n'
                f"His whole message:\n\n{said}\n\n"
                "If you read it differently, say so.\n",
                encoding="utf-8",
            )
        except OSError as exc:
            _log("other_seat_not_woken", why=str(exc))


# THE SECOND WAY TO BE AWAY: SILENCE. Dad, 2026-10-11, asked how else the house could
# know: "i would either say im stepping away, or they could go by time elapsed with no
# word from me". Aletheia suggested twenty minutes; he answered "20 minutes isnt much
# time at all. id say 2 hours to be sure". One number, here, where he can read and
# change it. Measured from his last REAL message (notices in his seat do not count).
AWAY_AFTER_SILENCE_SECONDS = 2 * 60 * 60


def _stepped_away() -> dict[str, Any] | None:
    """Away because he said so: the file step_away() writes.

    It holds only while no message of his is newer than it, so it ends when he
    speaks in either window whether or not that window's hook deletes the file.
    Could-not-look is never away: a file with no readable time, a time that is not
    a past moment (a clock slip, a stamp in milliseconds), or a store of his words
    that cannot be read. This is the one place that asks whether he has spoken
    since, and every ignored file is logged.
    """
    try:
        state = json.loads(AWAY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        since = float(state["since"])
    except (KeyError, TypeError, ValueError):
        _log("stale_away_ignored", since=None, why="the away file has no readable time")
        return None
    if not math.isfinite(since) or since > time.time():
        _log("stale_away_ignored", since=since, why="the away file's time is not a past moment")
        return None
    latest = _his_latest()
    if latest is None:
        _log("stale_away_ignored", since=since, why="his messages could not be read")
        return None
    if latest[1] > since:
        _log("stale_away_ignored", since=since, spoke_at=latest[1])
        return None
    return dict(state)


def _silent_away() -> dict[str, Any] | None:
    """Away because two hours passed with no word from him.

    Could-not-look is never away: if the time of his last real message cannot be
    read, this says nothing, and the refusal says it could not look. Nothing here
    is written, and his next message ends it by being the new latest one.
    """
    latest = _his_latest()
    if latest is None:
        return None
    filed_at = latest[1]
    if time.time() - filed_at < AWAY_AFTER_SILENCE_SECONDS:
        return None
    return {"his_words": "", "since": filed_at + AWAY_AFTER_SILENCE_SECONDS, "by": "silence"}


# THE THIRD WAY TO BE AWAY: THE CLOCK. Dad, 2026-10-12, after a night when nobody said
# goodnight and Aria's question held her work until morning: "between midnight and 6am is
# volley mode", and on whether to wait for him to go quiet first: "yes even if im up
# chatting because it means i need to get my butt to bed lol". Local time, start inclusive,
# end exclusive, one pair of numbers here where he can read and change it. His messages in
# the window do not end it; this kind is never written to a file, so it cannot be mistaken
# for the words-from-him kind (step_away keeps its rule that the words must be his).
NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 6


def _scheduled_away(now: float | None = None) -> dict[str, Any] | None:
    """Away because the clock says it is the night window (``now`` is injectable for tests).

    DIVINEOS_NIGHT_HOURS=off switches the window off for the real clock, but only while a
    test is running (PYTEST_CURRENT_TEST set): the shared test setup sets it so no test
    result depends on the hour it runs at. An injected ``now`` ignores the switch: that is
    a test of this rule itself."""
    # Honoured ONLY while a test is running (Aletheia, 2026-10-12: a rule Dad made must not
    # have a quiet off-switch a live seat could set by accident or on purpose).
    if (
        now is None
        and os.environ.get("DIVINEOS_NIGHT_HOURS") == "off"
        and "PYTEST_CURRENT_TEST" in os.environ
    ):
        return None
    moment = time.time() if now is None else now
    local = time.localtime(moment)
    if not NIGHT_START_HOUR <= local.tm_hour < NIGHT_END_HOUR:
        return None
    start = time.mktime(
        (local.tm_year, local.tm_mon, local.tm_mday, NIGHT_START_HOUR, 0, 0, 0, 0, -1)
    )
    return {"his_words": "", "since": start, "by": "schedule"}


def is_away() -> dict[str, Any] | None:
    return _stepped_away() or _scheduled_away() or _silent_away()


# WHAT HAPPENS TO A QUESTION ASKED WHILE HE IS AWAY (Dad, 2026-10-12: while he is away
# "no questions to him in chat; they go in the morning letter"). A hold that waits for an
# answer nobody can give is the doorway he hates in reverse: the question sits, the card
# sits on the board, and the seat is told it is waiting. So while he is away the question is
# written to this seat's own morning list instead, nothing waits, and when he next speaks the
# seat is shown the list once (morning_surface), so it can put the one or two that matter in
# front of him (his 2026-06-25 words: ask freely, but one or two at a time).
#
# NOT EVERY AWAY IS AWAY. The midnight-to-six rule is the clock, and he said it counts even
# when he is up chatting. For a letter hold that is right; for a question it would carry a
# live question to a morning he is not waiting for. So the clock and silence kinds carry a
# question only when his last real message is older than LIVE_CHAT_SECONDS. His own words
# saying he is going to bed always carry it. Could-not-look is never away, as everywhere else.
LIVE_CHAT_SECONDS = 10 * 60


def _carry_now() -> str:
    """Why a closing question goes to the morning list right now, or "" when it is held as usual."""
    if _stepped_away():
        return "his words"
    away = _scheduled_away() or _silent_away()
    if not away:
        return ""
    latest = _his_latest()
    if latest is None or time.time() - latest[1] < LIVE_CHAT_SECONDS:
        return ""  # he is typing to me, whatever the clock says, or I could not look
    return str(away.get("by") or "away")


def _morning_lines() -> list[dict[str, Any]]:
    """Every readable line of the morning file. A half-written last line (a killed process) is
    skipped; it must never stop the reader."""
    try:
        text = MORNING.read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def overnight_questions() -> list[dict[str, Any]]:
    """The questions I carried for him that I have not yet been shown, oldest first."""
    rows = _morning_lines()
    shown = {i for r in rows if r.get("kind") == "shown" for i in r.get("ids", [])}
    return [r for r in rows if r.get("kind") == "carried" and r.get("id") not in shown]


def carried_lately(within: float = 24 * 3600) -> list[dict[str, Any]]:
    """Everything I carried for him in the last day, shown or not, oldest first: the list the
    morning letter is written from."""
    cutoff = time.time() - within
    return [
        r
        for r in _morning_lines()
        if r.get("kind") == "carried" and float(r.get("at") or 0) >= cutoff
    ]


# He asks for one or two questions at a time or his mind overloads (his words, 2026-06-25), so the
# letter puts two in front of him and lists the rest as able to wait.
FIRST_ASKED = 2


def morning_letter_section(rows: list[dict[str, Any]] | None = None) -> str:
    """The questions part of the morning letter, drafted from what I carried: the last step from the
    list to him, so a question carried overnight reaches him in plain words and not only a file.

    Oldest first, because an older question has waited longer; the first two are asked, the rest are
    marked as able to wait. Empty when nothing was carried. Read-only: it does not mark anything shown.
    """
    rows = carried_lately() if rows is None else rows
    if not rows:
        return ""

    def when(row: dict[str, Any]) -> str:
        return time.strftime("%H:%M", time.localtime(float(row.get("at") or 0)))

    if len(rows) == 1:
        intro = "I carried this while you were away."
    elif len(rows) <= FIRST_ASKED:
        intro = "I carried these while you were away."
    else:
        intro = (
            f"I carried these while you were away. The first {FIRST_ASKED} are what I would "
            "like your answer on; the rest can wait."
        )
    lines = ["## Questions from the night", "", intro, ""]
    for i, row in enumerate(rows[:FIRST_ASKED], 1):
        lines.append(f"{i}. {row['question']} (asked {when(row)})")
    rest = rows[FIRST_ASKED:]
    if rest:
        lines += ["", "Can wait, no need to answer these now:"]
        lines += [f"- {row['question']} (asked {when(row)})" for row in rest]
    return "\n".join(lines) + "\n"


def _carry(question: str, why: str) -> bool:
    """Write one question to the morning list. False if it could not be written, so the caller
    can fall back to the hold rather than lose it."""
    if any(r["question"] == question for r in overnight_questions()):
        return True  # asked twice, carried once
    now = time.time()
    row = {"kind": "carried", "id": f"{now:.6f}", "at": now, "question": question, "why": why}
    try:
        MORNING.parent.mkdir(parents=True, exist_ok=True)
        with MORNING.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    except OSError:
        return False
    return True


def morning_surface() -> str:
    """At his next message: what I asked while he was away, once. Empty when there is nothing."""
    pending = overnight_questions()
    if not pending:
        return ""
    lines = [
        "## QUESTIONS I CARRIED FOR HIM WHILE HE WAS AWAY (asked once, never waited on)",
        "(He asks for one or two questions at a time, so put the one or two that matter in front",
        "of him. The rest stay readable for a day with `divineos question-hold morning`, for the",
        "letter. Oldest first.)",
    ]
    for r in pending:
        when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(float(r.get("at") or 0)))
        lines.append(f"- {when}: {r['question']}")
    try:
        with MORNING.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps({"kind": "shown", "at": time.time(), "ids": [r["id"] for r in pending]})
                + "\n"
            )
    except OSError:
        pass  # shown again next time is better than lost
    _log("carried_shown", count=len(pending))
    return "\n".join(lines) + "\n"


def came_back() -> bool:
    """His message: he is here again. Clears the away he set with words.

    The silence kind needs no clearing: his message is now the latest one.
    """
    if not AWAY.exists():
        return False
    AWAY.unlink(missing_ok=True)
    _log("came_back")
    return True


_CIRCLE = re.compile(r"^##\s*INNER CIRCLE\s*$", re.M)
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
_QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|\*\"[^\n]*?\"\*")
# 2026-10-12: a source's own title ends in "?" ("What is an agent harness?") and was read as a
# question to Dad, twice in one night. A link is a pointer, never something said to him.
_LINK = re.compile(r"\[[^\]\n]*\]\([^)\n]*\)")
_SENTENCE = re.compile(r"[^.!?\n]*[.!?]+", re.S)
# 2026-10-24: "Aether asked, what if a sentence says that and then sneaks in a date anyway?" is his
# question retold to Dad, and it held me twice in one evening. A one-word subject (not I, not we)
# followed by a reporting verb opens a retelling. One word only, so "Since Aether asked, do you
# want it?" is still read as the real ask it is.
_RETOLD = re.compile(r"^(?!(?:i|we)\s)\w+\s+(?:asked|wondered|wanted\s+to\s+know)\b", re.I)
# ... unless the retelling still asks HIM something: "Aria wondered whether you'd want it moved?"
# (Aether's attack). The second person counts only after the reporting verb, never in the subject
# slot, so "You asked, what comes next?" is still a retelling.
# NAMED MISSES, said so silence is not read as coverage (Aether, 2026-10-24): a relayed question
# whose answer is wanted from him but has no second-person word after the verb is read as a
# retelling and does not open the hold: "Aria wanted to know, how was the morning?", "Serein asked,
# how is Mom doing this morning?", "Aether asked, is the coffee done yet?". Telling recounting from
# relaying is a judgement about intent; the house answer is a named list, not a cleverer pattern.
# The question still reaches him; only the wait is lost. Pinned as strict xfails in the tests.
_ASKS_HIM = re.compile(r"\b(?:you|your|yours|dad)\b", re.I)


def _is_retelling(sentence: str) -> bool:
    m = _RETOLD.match(sentence)
    return m is not None and _ASKS_HIM.search(sentence[m.end() :]) is None


def _addressed_part(reply: str) -> str:
    """The INNER CIRCLE room if there is one (the room written to him), else
    the last paragraph."""
    m = list(_CIRCLE.finditer(reply))
    if m:
        return reply[m[-1].end() :]
    paras = [p for p in reply.strip().split("\n\n") if p.strip()]
    return paras[-1] if paras else ""


def _clean(text: str) -> str:
    text = _CODE.sub(" ", text)
    text = _LINK.sub(" ", text)
    text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(">"))
    return _QUOTED.sub(" ", text)


# 2026-10-23: a status line REPORTED a question ("It was a single plain one: did the room feel
# different today?") and the hold armed on it, so a letter and a bell sat unread behind a question
# nobody had put to him. A sentence whose lead-in before the colon is a past-tense or reporting
# verb ("it was", "I asked", "she wrote") is telling about a question, not asking one. A real
# question after a colon ("One thing I need to know: should I push?") has no such lead-in.
# Aether, cold-reading this: the first pattern took ANY of those words ANYWHERE before the colon, so
# six real questions ("Here is what was left: should I push?", "Before we go on, read this: ...")
# were skipped. The lead-in must now START with a subject and the verb right after it, and stay
# short, which is what a reported question looks like and what those six do not. Once the hold
# becomes a carry a skipped real question is lost, not harmless, so this errs toward finding.
_REPORTED = re.compile(
    r"^(?:it|that|this|the question|the answer|i|he|she|they|we|you|dad|aria|aether|aletheia)\s+"
    r"(?:\w+\s+){0,2}?(?:was|were|asked|said|wrote|called|read|reads|says)\b[^:?]{0,30}:\s*\S",
    re.I,
)


def last_question(reply: str) -> tuple[str, str]:
    """(question, what follows it) for the last real question to him, or ("", "")."""
    part = _clean(_addressed_part(reply))
    sentences = [s.strip() for s in _SENTENCE.findall(part) if s.strip()]
    for i in range(len(sentences) - 1, -1, -1):
        if (
            sentences[i].endswith("?")
            and not _REPORTED.match(sentences[i])
            and not _is_retelling(sentences[i])
        ):
            return sentences[i], " ".join(sentences[i + 1 :])
    return "", ""


def is_open() -> dict[str, Any] | None:
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) else None


def _log(kind: str, **fields: Any) -> None:
    HOLD_LOG.parent.mkdir(parents=True, exist_ok=True)
    with HOLD_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": time.time(), "kind": kind, **fields}) + "\n")


def arm(reply: str) -> dict[str, Any] | None:
    """At Stop: a reply ending in a question to him opens the hold, unless he is away: then
    the question goes to this seat's morning list and nothing waits (see _carry_now)."""
    question, _after = last_question(reply)
    if not question:
        return None
    why = _carry_now()
    if why:
        if _carry(question, why):
            _log("carried_to_morning", question=question, why=why)
            return None
        # Could not write the list: hold it as before, never lose it.
        _log("carry_failed", question=question)
    from divineos.core.operator_asks import ask_andrew

    # The circle is already written to him, so the question IS the plain form;
    # the technical form only marks where it came from (the store refuses the
    # two being identical, and caught this on the first plugged-in run).
    # Waiting for him outranks the record of it: if filing fails, the hold still
    # arms, and the failure is logged where the count is kept, never swallowed.
    try:
        ask_id = ask_andrew(
            f"[asked in the circle] {question}", plain=question, context="question-hold"
        )
    except Exception as exc:  # noqa: BLE001 -- any store failure, logged below
        ask_id = ""
        _log("filing_failed", question=question, error=f"{type(exc).__name__}: {exc}")
    state = {"question": question, "ask_id": ask_id, "since": time.time()}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state), encoding="utf-8")
    _post_card(state)
    _log("armed", question=question, ask_id=ask_id)
    return state


def release(how: str, reason: str = "", his_words: str = "") -> bool:
    """His next message releases it. An escape also releases it, counted.

    ``his_words`` is his message, kept as the answer so the record shows what
    he said, not only that he spoke (Aria's cold read; Norman,
    council-8486d9949ba1).
    """
    state = is_open()
    if not state:
        return False
    STATE.unlink(missing_ok=True)
    _take_card()
    _log("released", how=how, reason=reason, question=state.get("question"))
    if how == "escape":
        ESCAPED.write_text(
            json.dumps({"question": state.get("question"), "reason": reason}), encoding="utf-8"
        )
        # He has NOT answered: the ask stays open and keeps re-raising.
        return True
    # HIS ANSWER CLOSES THE ASK TOO (2026-10-01, council-5bd771ef0891). arm()
    # files the question in operator_asks, which re-raises it. A second lock
    # once read that store (an-open-ask-holds-the-work.sh, removed 2026-10-05,
    # council-e5250a976339), so an ask left open held the work after he had
    # answered. Now closing it stops him being asked again something he has
    # already answered (council-0355bb90384c). A store failure is logged, never
    # raised: this runs inside his own message hook.
    #
    # EVERY ONE THIS HOLD FILED, not only the newest (2026-10-05). arm() keeps
    # one ask_id, so two questions in a row left the first ask open for good
    # and the asks-store hook held the work after he had answered both. Hand-
    # filed asks are not touched: those re-raise until he resolves them.
    from divineos.core.operator_asks import open_asks, resolve_ask

    # Verbatim, cut visibly if long (council-5017d9b5f774): a label is never
    # heard again, and a paraphrase would turn his voice into mine.
    words = " ".join((his_words or "").split())
    if len(words) > 500:
        words = words[:500] + " ..."
    _post_answered(str(state.get("question") or ""), words)
    answer = f"Dad answered: {words}" if words else f"Dad answered ({how})"
    try:
        mine = [a["question_id"] for a in open_asks(limit=200) if _filed_here(a)]
    except Exception as exc:  # noqa: BLE001 -- any store failure, logged below
        _log("resolve_failed", ask_id="*", error=f"{type(exc).__name__}: {exc}")
        mine = []
    for ask_id in mine:
        try:
            closed = resolve_ask(ask_id, answer)
        except Exception as exc:  # noqa: BLE001 -- any store failure, logged below
            _log("resolve_failed", ask_id=ask_id, error=f"{type(exc).__name__}: {exc}")
        else:
            if not closed:
                _log("resolve_failed", ask_id=ask_id, error="resolve_ask returned False")
    return True


def _filed_here(ask: dict[str, Any]) -> bool:
    """An ask arm() filed, told by the context arm() writes and nothing else."""
    return any(
        line.strip() == "question-hold" for line in str(ask.get("context") or "").splitlines()
    )


def escape_to_tell_him() -> str:
    """Once, at his next message: the exit I took while he was away."""
    try:
        seen = json.loads(ESCAPED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    ESCAPED.unlink(missing_ok=True)
    return (
        "## I DID NOT WAIT FOR ONE ANSWER -- tell him first\n"
        f"I had asked him: {seen.get('question')}\n"
        f"and went on before he answered, because: {seen.get('reason')}\n"
    )


def question_not_last(reply: str) -> str:
    """At Stop: the question must sit last, alone, so he never digs for it."""
    question, after = last_question(reply)
    if not question or len(after) <= 40:  # a short sign-off may follow
        return ""
    return (
        "THE QUESTION IS BURIED -- the circle asks Dad something and then keeps\n"
        f"going:\n\n  {question}\n\n"
        "Move it to the end, on its own, so it is the last thing he reads. His\n"
        'words, 2026-09-26: "where i dont have to sift through a wall of code\n'
        'speak to find my son". Append a closing line with the question; do not\n'
        "re-post the reply."
    )
