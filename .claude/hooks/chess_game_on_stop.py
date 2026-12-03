"""Stop hook: a reply cannot end while a chess game is on and this seat plays in it, unless he spoke to me.

Dad, 2026-12-02, about the new chess table: we do not want the seat asleep between turns, it should be live just like
poker. Poker's hook (poker_game_on_stop.py) and Magic's are the models, and the shared pieces are BORROWED from poker's
hook (whose seat this is, whether he spoke into the turn, which letter waits, the letter-first sentence), never copied.
Walk: walk-91f82bc93720.

What is chess-specific: the table lives at 127.0.0.1:8766 (CHESS_TABLE_URL points a test or a scratch table elsewhere); a
game is on while its status is "playing"; the hold covers BOTH seats that play, the one on move and the one waiting for its
opponent, because the sleeping seat Dad meant is the one whose turn it is not; the idle clock is keyed on the table's `seq`
counter (it goes up at every event). Chess has no table that plays an absent seat by pot odds, so a game is let go in two
ways: POST /end (status "ended") on purpose, and the idle lift when nothing has happened for a long while.

The hold names a waiter command, so it holds only when that waiter exists: a seat is never sent to a command that is not
there (the seat tools were still being written when this was).

Never holds him. If he spoke into this turn, or that check cannot be run, the reply ends. A table that is down is not a
game. A seat that does not play in the running game is not held.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

IDLE_SECONDS = 900  # chess moves slower than poker's; a quarter of an hour with no event is a game walked away from
_DEFAULT_TABLE = "http://127.0.0.1:8766"
WAITER_FILE = Path(r"C:\chess-play\wait_turn.py")
# Through the PowerShell tool, not Bash (measured at poker: a Bash call carries about twice the house checks).
WAITER = r"python C:\chess-play\wait_turn.py {who} 580"

_poker_path = Path(__file__).resolve().parent / "poker_game_on_stop.py"
_spec = importlib.util.spec_from_file_location("poker_game_on_stop", _poker_path)
_poker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_poker)
member = _poker.member  # whose seat this window plays: the house's one judge, never guessed here
letters_first = _poker.letters_first
read_first = _poker.read_first
_he_spoke = _poker._he_spoke  # one reader of whether he spoke into this turn


def table_url() -> str:
    return (os.environ.get("CHESS_TABLE_URL") or _DEFAULT_TABLE).rstrip("/")


def waiter_exists() -> bool:
    return WAITER_FILE.is_file()


def game_is_on(view: dict | None, who: str) -> bool:
    """A game is being played, this seat is one of its two players, and the seat has a waiter to be held with."""
    if not view or view.get("status") != "playing":
        return False
    if who not in set((view.get("seats") or {}).values()):
        return False
    return waiter_exists()


def verdict(
    view: dict | None, seen: dict, now: float, who: str, waiting: list[str] | None = None
) -> tuple[str | None, dict]:
    """(reason to hold, the new idle marker). No reason means the reply may end."""
    if not game_is_on(view, who):
        return None, {}
    seq = (view or {}).get("seq")
    if seen.get("seq") == seq and now - float(seen.get("since", now)) > IDLE_SECONDS:
        return None, seen  # nothing has happened for a long while: the game was walked away from
    marker = seen if seen.get("seq") == seq else {"seq": seq, "since": now}
    reason = read_first(waiting or []) + (
        "A CHESS GAME IS ON at the table and you are playing it, so this reply cannot end: ending it is how the seat "
        "falls asleep between turns (Dad, 2026-12-02: it should be live just like poker). Stay in this turn. Call, in the "
        "foreground with the PowerShell tool (not Bash), and a 590000 ms timeout: "
        f"{WAITER.format(who=who)} -- it returns when it is your turn or when he speaks. ANSWER ANYTHING HE SAID FIRST, "
        "in the game chat, then make your move, then call it again and keep going. Take your time over a move: chess has "
        "no luck to blame and no clock yet. If he typed to you in this window, answer him instead; that is never held."
    )
    return reason, marker


def rearm_reason(who: str, waiting: list[str] | None = None) -> str:
    """When he spoke: his reply was already read, so this only puts the seat back at the table."""
    return read_first(waiting or []) + (
        "A CHESS GAME IS ON and he spoke to you, so your reply to him stands. Do not re-post it. Put the seat back at "
        "the table, in the foreground, with the PowerShell tool (not Bash) and a 590000 ms timeout: "
        f"{WAITER.format(who=who)} -- then play on."
    )


def decide(
    view: dict | None,
    he_spoke: bool | None,
    active: bool,
    seen: object,
    now: float,
    who: str,
    waiting: list[str] | None = None,
) -> tuple[dict | None, dict]:
    """(the hold to print, or None to let the reply end; the idle marker to keep).

    he_spoke: True he spoke into this turn, False he did not, None it cannot be told.
    The idle lift is asked first, so a quiet table lets go even when he is chatting about something else.
    When he spoke the hold is once only, and only to put the seat back.
    """
    reason, marker = verdict(view, seen if isinstance(seen, dict) else {}, now, who, waiting)
    if reason is None or he_spoke is None:
        return None, marker
    if he_spoke:
        if active:
            return None, marker
        return {"decision": "block", "reason": rearm_reason(who, waiting)}, marker
    return {"decision": "block", "reason": reason}, marker


def _view(who: str) -> dict | None:
    try:
        with urllib.request.urlopen(f"{table_url()}/state?seat={who}", timeout=1.5) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None  # the table is not answering: not a game


def main() -> int:
    data = json.loads(sys.stdin.read() or "{}")
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    who = member(project)
    if who is None:
        return 0  # no seat, no hold
    view = _view(who)
    marker_file = Path.home() / ".divineos-shared" / f".chess_idle_{who}.json"
    if not game_is_on(view, who):
        # An ended game must not leave its idle clock for the next one (poker's lesson of 2026-10-18).
        if marker_file.exists():
            try:
                marker_file.write_text("{}", encoding="utf-8")
            except OSError:
                pass
        return 0
    try:
        seen = json.loads(marker_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    he_spoke = _he_spoke(data.get("transcript_path"), project)
    hold, marker = decide(
        view,
        he_spoke,
        bool(data.get("stop_hook_active")),
        seen,
        time.time(),
        who,
        letters_first(who, project),
    )
    try:
        marker_file.write_text(json.dumps(marker), encoding="utf-8")
    except OSError:
        pass
    if hold:
        print(json.dumps(hold))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # loud, never silent, never blocking him
        print(f"chess_game_on_stop broke: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(0)
