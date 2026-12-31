"""Where each waiting fix stands toward the external auditor, from the real facts.

Dad, 2026-10-10: the pile is fixes that never land. The auditor is on a
different platform and her letters are carried by hand, so the state of a fix
cannot be read from memory. It is worked out from three facts that exist
without anyone typing them: which of my letters named the fix, which of her
letters confirmed it and at what head, and what the readiness board still
holds.

Two errors, unequal cost (council walk-4137c02c4be4, Taleb): a false READY
could lead a runner to merge something she never confirmed, a false NEVER TOLD
costs one extra ask. So confirms are read strictly and anything that cannot be
read reads as UNKNOWN, never READY.

Nothing here changes anything. It is a signal channel; ``stamp-ready`` stays the
judge that re-checks at merge time.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

NEVER_TOLD = "NEVER TOLD"
NO_ANSWER = "NO ANSWER"
HELD = "HELD BY HER"
CHANGED = "CHANGED"
CONFIRMED = "CONFIRMED"
READY = "READY"
UNKNOWN = "UNKNOWN"

# The family seats that write to the auditor and that she writes to. The pile is one pile, so a
# confirm of hers counts whichever seat carried it, and a letter from either seat naming a fix
# counts as telling her. This was hard-coded to the first seat only, so from the other seat the
# board read none of its own letters and none of hers to it: nine fixes showed "never told"
# though the letter listing them existed (Aria, 2026-10-26, walk-29a4e57b49ce). Exactly these
# names and never a glob: a file anyone can drop into a shared folder is not a letter of hers.
# A third seat has to be added here on purpose; test_the_two_seats_are_the_whole_roster fails
# the day the roster changes, so it cannot go quietly unread.
SEATS = ("aether", "aria")
_HER_LETTERS = tuple(f"aletheia-to-{seat}-" for seat in SEATS)
_MY_LETTERS = tuple(f"{seat}-to-aletheia-" for seat in SEATS)
_CONFIRM = re.compile(r"CONFIRMS:\s*#(\d+)\s+at\s+([0-9a-fA-F]{7,40})")
_HOLD_LINE = re.compile(r"HOLD:[^\n]*")
_HOLD_PR = re.compile(r"#(\d+)\s+at\s+([0-9a-fA-F]{7,40})")
_FILE_DATE = re.compile(r"-(\d{4})-(\d{2})-(\d{2})-")
_MIN_SHA = 7


@dataclass(frozen=True)
class Status:
    label: str
    detail: str
    next_step: str
    days_since_asked: int | None = None


def today() -> date:
    return date.today()


def _letter_dirs() -> list[Path]:
    # Letters live in several places and the shared one is only the crossing
    # point (dashboard_checks.letter_queue learned this the hard way).
    # 2026-10-27: her letters are saved under family/aletheia/audits/from-andrew and arrive
    # first in Dad's Downloads folder, and this list named neither (the family/aletheia glob
    # below was one level deep). The board read 644 letters where 798 existed, so it called
    # fixes she had held or confirmed "no answer", and Dad had to say "she already answered
    # on all of these". Downloads is his own folder and the name prefix still gates what counts.
    repo = Path(__file__).resolve().parents[3]
    return [
        Path.home() / ".divineos-shared" / "letters",
        repo / "family" / "letters",
        repo / "family" / "aletheia",
        Path.home() / "Downloads",
    ]


# Only her own folder holds letters under sub-folders (audits/from-andrew). The others stay one
# level deep: Downloads in particular is far too large to walk.
def _is_nested(folder: Path) -> bool:
    return folder.name == "aletheia"


def read_letters() -> dict[str, str]:
    """Every letter to or from the auditor, from every place one lives."""
    letters: dict[str, str] = {}
    for folder in _letter_dirs():
        if not folder.is_dir():
            continue
        for path in folder.rglob("*.md") if _is_nested(folder) else folder.glob("*.md"):
            if not path.name.startswith(_HER_LETTERS + _MY_LETTERS):
                continue
            try:
                letters.setdefault(path.name, path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
    return letters


def letters_read_line(letters: Mapping[str, str]) -> str:
    """Which letters the board read, so a blind board cannot pass for a clean one.

    A count of zero must mean "looked and found none", and only a board that says what it looked
    at can mean that (Angelou on walk-29a4e57b49ce: it said 'no letter to her names it' nine times
    in the voice of fact while it could not read that seat's letters at all).
    """
    if not letters:
        return "Read no letters between her and the family: the board cannot say who confirmed or who was told."
    from_her = {
        seat: sum(1 for n in letters if n.startswith(f"aletheia-to-{seat}-")) for seat in SEATS
    }
    to_her = {
        seat: sum(1 for n in letters if n.startswith(f"{seat}-to-aletheia-")) for seat in SEATS
    }
    parts_from = ", ".join(f"to {seat} {count}" for seat, count in from_her.items())
    parts_to = ", ".join(f"from {seat} {count}" for seat, count in to_her.items())
    return f"Read {len(letters)} letters: hers ({parts_from}); to her ({parts_to})."


def open_prs() -> list[dict] | None:
    """The open PRs with their live heads, or None when they cannot be read.

    None is not an empty pile: an unreadable list must never look like nothing
    waiting.
    """
    try:
        run = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--state",
                "open",
                "--limit",
                "100",
                "--json",
                "number,headRefName,headRefOid,title",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        parsed = json.loads(run.stdout)
    except (subprocess.SubprocessError, OSError, json.JSONDecodeError):
        return None
    return parsed if isinstance(parsed, list) else None


def confirms_from_letters(letters: Mapping[str, str]) -> dict[int, list[str]]:
    """PR number -> the shas she confirmed, read only from her own letters."""
    found: dict[int, list[str]] = {}
    for name, text in letters.items():
        if not name.startswith(_HER_LETTERS):
            continue
        for number, sha in _CONFIRM.findall(text):
            found.setdefault(int(number), []).append(sha.lower())
    return found


_TAKEN_BACK = re.compile(r"^\s*(?:\*\*)?(?:HOLD|HELD|WITHDRAWN)\b[^\n]*", re.MULTILINE)
_WRITTEN = re.compile(r"\*\*Written:\*\*\s*(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2})")


def _letter_moment(name: str, text: str) -> str:
    """When she wrote it, as sortable text: her Written line, else the date in the file name."""
    written = _WRITTEN.search(text)
    if written:
        return written.group(1).replace("T", " ")
    day = _letter_day(name)
    return day.isoformat() if day else ""


def taken_back(letters: Mapping[str, str], pr: int, head_sha: str) -> bool:
    """Whether her newest word on this fix at this head is a HOLD or a WITHDRAWN.

    A tie, or a moment that cannot be read, counts as taken back: her no is the brake.
    """
    yes: list[str] = []
    no: list[str] = []
    head = head_sha.lower()
    for name, text in letters.items():
        if not name.startswith(_HER_LETTERS):
            continue
        moment = _letter_moment(name, text)
        for number, sha in _CONFIRM.findall(text):
            if int(number) == pr and head.startswith(sha.lower()):
                yes.append(moment)
        for line in _TAKEN_BACK.findall(text):
            for number, sha in _HOLD_PR.findall(line):
                if int(number) == pr and head.startswith(sha.lower()):
                    no.append(moment)
    return any(not n or not any(_clearly_later(y, n) for y in yes) for n in no)


def _clearly_later(yes: str, no: str) -> bool:
    """A later day, or the same day when both carry a time and the yes's is later."""
    if yes[:10] != no[:10]:
        return yes[:10] > no[:10]
    return len(yes) > 10 and len(no) > 10 and yes > no


def she_quoted(letters: Mapping[str, str], tag: str, words: str, after: float = 0.0) -> bool:
    """Whether a letter of hers carries the line ``<tag>: "<words>"``.

    Code cannot read what he meant. She can, so lifting his stop or widening a list takes her
    reading, written by her, with his words in it. ``after`` is when the thing she lifts was
    set (a file time): only a letter whose Written line is later counts, and a letter with no
    time on it does not count, so an old line of hers cannot lift a newer stop.
    """
    since = datetime.fromtimestamp(after).strftime("%Y-%m-%d %H:%M") if after else ""
    wanted = " ".join(f'{tag}: "{words.strip()}"'.lower().split())
    return any(
        wanted == " ".join(line.strip().lower().split())
        for name, text in letters.items()
        if name.startswith(_HER_LETTERS) and _written_after(text, since)
        for line in text.splitlines()
    )


def _written_after(text: str, since: str) -> bool:
    written = _WRITTEN.search(text)
    return written is not None and written.group(1).replace("T", " ") > since


def _letter_day(name: str) -> date | None:
    match = _FILE_DATE.search(name)
    if match is None:
        return None
    return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))


def holds_from_letters(letters: Mapping[str, str]) -> dict[int, tuple[date | None, str, str]]:
    """PR number -> (day of her letter, sha, her reason) for her newest HOLD on it.

    A HOLD is an answer. Until this existed the board read only CONFIRMS, so a
    fix she had held on 2026-10-23 read NO ANSWER on 2026-10-26, I asked her
    again for something she had already answered, and Dad had to point me at his
    Downloads folder to see it. A line may hold several fixes
    ("HOLD: #551 at X and #549 at Y: reason"); the words after the last sha are
    her reason for all of them. A letter whose day cannot be read carries None.
    """
    found: dict[int, tuple[date | None, str, str]] = {}
    for name, text in letters.items():
        if not name.startswith(_HER_LETTERS):
            continue
        day = _letter_day(name)
        for hold in _HOLD_LINE.finditer(text):
            line = hold.group(0)
            pairs = list(_HOLD_PR.finditer(line))
            if not pairs:
                continue
            reason = line[pairs[-1].end() :].lstrip(" :.,-").strip()
            # The file name carries a day and no time, so two verdicts in ONE letter can only be
            # ordered by where they sit in it. A confirm of the same fix at the same head further
            # down is her last word and lifts the hold (Aria's attack on #735, 2026-10-27).
            lifted_later = {(int(n), s.lower()) for n, s in _CONFIRM.findall(text[hold.end() :])}
            for pair in pairs:
                number = int(pair.group(1))
                if any(
                    n == number
                    and (s.startswith(pair.group(2).lower()) or pair.group(2).lower().startswith(s))
                    for n, s in lifted_later
                ):
                    continue
                old = found.get(number)
                if old is None or (day is not None and (old[0] is None or day >= old[0])):
                    found[number] = (day, pair.group(2).lower(), reason)
    return found


def confirm_days_from_letters(
    letters: Mapping[str, str],
) -> dict[int, list[tuple[date | None, str]]]:
    """PR number -> (day of her letter, sha) for every confirm, so a hold can be ordered against it."""
    found: dict[int, list[tuple[date | None, str]]] = {}
    for name, text in letters.items():
        if not name.startswith(_HER_LETTERS):
            continue
        day = _letter_day(name)
        for number, sha in _CONFIRM.findall(text):
            found.setdefault(int(number), []).append((day, sha.lower()))
    return found


def told_dates_from_letters(
    letters: Mapping[str, str], branches: Mapping[int, str]
) -> dict[int, date]:
    """PR number -> the newest day one of my letters to her named it.

    A letter names a fix by its number or its branch. The number must not run
    into a longer one (#5961 is not #596).
    """
    told: dict[int, date] = {}
    for name, text in letters.items():
        if not name.startswith(_MY_LETTERS):
            continue
        match = _FILE_DATE.search(name)
        if match is None:
            continue
        day = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        for pr, branch in branches.items():
            named = re.search(rf"#{pr}(?!\d)", text) or (branch and branch in text)
            if named and (pr not in told or day > told[pr]):
                told[pr] = day
    return told


def _at_head(shas: Iterable[str], head_sha: str) -> bool:
    return bool(head_sha) and any(
        len(sha) >= _MIN_SHA and head_sha.lower().startswith(sha) for sha in shas
    )


def classify(
    *,
    pr: int,
    branch: str,
    head_sha: str,
    confirms: Mapping[int, list[str]],
    told_dates: Mapping[int, date],
    held_stations: Iterable[str],
    today: date,
    her_hold: tuple[date | None, str, str] | None = None,
    confirm_days: Mapping[int, list[tuple[date | None, str]]] | None = None,
) -> Status:
    """The one label for a fix, and the one next step.

    READY holds only when her confirm names the live head and the board holds
    nothing else. A head that cannot be read can never be READY.
    """
    held = tuple(held_stations)
    shas = confirms.get(pr, [])

    if head_sha and her_hold is not None and _at_head([her_hold[1]], head_sha):
        hold_day = her_hold[0]
        # A confirm at this head counts over her hold only when it is provably newer;
        # an undated letter cannot be ordered, and could-not-tell reads as still held.
        newer_confirm = any(
            _at_head([sha], head_sha)
            and day is not None
            and hold_day is not None
            and day > hold_day
            for day, sha in (confirm_days or {}).get(pr, [])
        )
        if not newer_confirm:
            when = hold_day.isoformat() if hold_day else "an undated letter"
            same_day = any(
                _at_head([sha], head_sha) and day is not None and day == hold_day
                for day, sha in (confirm_days or {}).get(pr, [])
            )
            cannot_order = (
                "; she also confirmed this head that same day and the file names carry no time, "
                "so the board cannot order the two: read her letters"
                if same_day
                else ""
            )
            return Status(
                HELD,
                f"she held this head ({when}): {her_hold[2] or 'no reason on the line'}{cannot_order}",
                "do what her letter asks, then send the new head; this is an answer, not silence",
            )
    if not head_sha:
        return Status(
            UNKNOWN,
            "could not read this fix's current head",
            "look again; could not look is not a pass",
        )
    if _at_head(shas, head_sha):
        if held:
            return Status(
                CONFIRMED,
                f"she confirmed this head; still held by {', '.join(held)}",
                "clear what is held, then it is ready",
            )
        return Status(READY, "she confirmed this head; nothing else held", f"stamp-ready {pr}")
    if shas:
        return Status(
            CHANGED,
            f"she confirmed an older head, now {head_sha[:9]}",
            "send the new head for a fresh confirm",
        )
    if pr in told_dates:
        days = (today - told_dates[pr]).days
        unit = "day" if days == 1 else "days"
        return Status(
            NO_ANSWER,
            f"asked {told_dates[pr].isoformat()}, {days} {unit}, no confirm",
            "put it in the next confirm request and check the last letter reached her",
            days_since_asked=days,
        )
    return Status(NEVER_TOLD, "no letter to her names it", "put it in the next confirm request")


def classify_pile(
    prs: list[dict],
    letters: Mapping[str, str],
    on: date,
    held_by_pr: Mapping[int, tuple[str, ...]] | None,
    unread_board: tuple[str, ...] = ("board",),
) -> list[tuple[dict, Status]]:
    """Label every open PR.

    ``held_by_pr`` None means the readiness board was not read. Every fix is
    then held by ``unread_board``, so READY is impossible: could not look is not
    a pass.
    """
    branches = {int(p["number"]): str(p.get("headRefName") or "") for p in prs}
    confirms = confirms_from_letters(letters)
    holds = holds_from_letters(letters)
    confirm_days = confirm_days_from_letters(letters)
    told = told_dates_from_letters(letters, branches)
    rows: list[tuple[dict, Status]] = []
    for pr in prs:
        number = int(pr["number"])
        stations = held_by_pr.get(number, unread_board) if held_by_pr is not None else unread_board
        rows.append(
            (
                pr,
                classify(
                    pr=number,
                    branch=branches[number],
                    head_sha=str(pr.get("headRefOid") or ""),
                    confirms=confirms,
                    told_dates=told,
                    held_stations=stations,
                    today=on,
                    her_hold=holds.get(number),
                    confirm_days=confirm_days,
                ),
            )
        )
    return rows


def render_request(waiting: list[tuple[int, str, str]], signed_by: str = "Aether") -> str:
    """A confirm request that asks one thing and nothing else.

    Dad, 2026-10-10: a confirms letter is just that, confirm or say what is
    wrong. A question inside the ask is what turns her confirm into an answer.
    """
    if not waiting:
        return ""
    lines = ["Aletheia — these fixes are waiting for your confirm or your hold.", ""]
    for pr, title, head_sha in waiting:
        lines.append(f"- #{pr} at {head_sha[:9]}: {title}")
    lines += [
        "",
        "One line each, please. If it is good: CONFIRMS: #N at <sha>",
        "If it needs holding: HOLD: #N at <sha>, then what is wrong and needs fixing.",
        "",
        f"— {signed_by}",
    ]
    return "\n".join(lines)
