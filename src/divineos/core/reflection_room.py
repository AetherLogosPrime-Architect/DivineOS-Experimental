"""What stumbled this work turn: read from the log and taken up in the REFLECTION.

Andrew 2026-09-26: *"after a long post of work, you dont just reflect on the
situation you reread the entire post.. look at every failure you encountered
along the way, and all the shoulda couldas become automated structure"* and
*"it should also be linked to something you will read back so you can make the
fixes or linked to the todo list ... you are the warden inmate"*.

My reflections listed stumbles from memory, so the ones I did not notice never
made the list -- the same day, he caught three that mine missed. The transcript
already records every one as it happens. So this reads them from there, and the
floor it builds is only that each is taken up (walk-809e0927d417): whether the
thinking about it is good stays mine.

What counts as a stumble, each seen in the 2026-09-26 transcript:
  - a tool result marked as an error (a failed command, a hook refusal --
    'BLOCKED', 'hook error', 'refused');
  - Stop-hook feedback that held an earlier attempt at this reply.
The room's own hold is not a stumble (Hofstadter: or it holds on itself).

Owed lines go to the structural-fix tracker, not the goal list: goals older than
a day are stale-archived by hud_state.auto_clean_goals, which would make the
notebook fade -- the exact failure this exists to end.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from divineos.core.his_message import Heard, hear

ROOM_MARK = "WHAT STUMBLED THIS WORK TURN"
# The wording this hold used until 2026-11-01 (Dad: it sounded like a prison). Old transcripts and stored rows
# still carry it, so every reader that recognises the hold's own text must recognise both.
OLD_ROOM_MARK = "THE WARDEN READS THE LOG"
REFLECTION_RE = re.compile(r"^#+\s*REFLECTION\b", re.IGNORECASE | re.MULTILINE)
NEXT_ROOM_RE = re.compile(r"^#+\s*(INNER CIRCLE|WORK)\b", re.IGNORECASE | re.MULTILINE)
ENDING_RE = re.compile(r"\b(fixed by structure|owed)\s*:", re.IGNORECASE)
OWED_RE = re.compile(r"\bowed\s*:\s*(.+)", re.IGNORECASE)
HOOK_RE = re.compile(r"\[(?:bash |python )?\.claude/hooks/([\w.-]+)\]|hooks/([\w.-]+\.(?:sh|py))")


GENERIC_WORDS = {
    "error",
    "errors",
    "exit",
    "code",
    "hook",
    "hooks",
    "failed",
    "blocked",
    "pretooluse",
    "stop",
    "crashed",
    "fatal",
}


@dataclass(frozen=True)
class Stumble:
    key: str
    count: int
    example: str

    @property
    def token(self) -> str:
        """The word a reflection must name to have taken this stumble up.

        Aether, station four 2026-09-26: counting endings let five 'owed: fix it'
        lines clear five stumbles without naming one. Linkage, not grading: the
        hook's name for a refusal, else the first distinctive word of the error.
        """
        hook = HOOK_RE.search(self.key) or re.search(r"refused by ([\w.-]+)", self.key)
        if hook:
            name = next(g for g in hook.groups() if g)
            return re.sub(r"\.(sh|py)$", "", name).lower()
        words: list[str] = re.findall(r"[A-Za-z][A-Za-z_-]{4,}", self.key)
        for word in words:
            if word.lower() not in GENERIC_WORDS:
                return word.lower()
        return self.key.lower()[:20]


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


def _his_message(rec: dict) -> str | None:
    """His genuine message, including one he typed while I was busy.

    Asked of the one reader of his words (his_message.hear), never re-decided here: a private copy of
    that judgement is what the private-reader check refuses, and it drifts from the real one.
    """
    heard = hear(rec)
    return heard.text if isinstance(heard, Heard) else None


def _key(text: str) -> str:
    # Precedence (walk-e5e2543b6c8a): the doorman's own name, then the hook
    # path, then the first line. A doorman routed through doorbell-pre-tool-use
    # names itself ('BLOCKED by heredoc_escape'); keying on the path named the
    # doorway every routed doorman shares (Aether, 2026-09-26).
    named = re.search(r"BLOCKED by ([A-Za-z][\w-]+)", text)
    if named:
        return f"refused by {named.group(1)}"
    m = HOOK_RE.search(text)
    if m:
        return f"refused by {m.group(1) or m.group(2)}"
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if lines and re.fullmatch(r"Exit code \d+", lines[0]):
        # The first line of a crash is the envelope (Aether's first live hold,
        # 2026-09-26: token 'exit code #'). The name is the traceback's last
        # 'Name: message' line, else the first 'fatal:'/'error:' line.
        if any(ln.startswith("Traceback (most recent call last)") for ln in lines):
            for ln in reversed(lines):
                exc = re.match(r"([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt))\b", ln)
                if exc:
                    return f"crashed: {exc.group(1).split('.')[-1]}"
        for ln in lines[1:]:
            if re.match(r"(fatal|error)\s*:", ln, re.IGNORECASE):
                return re.sub(r"\b[0-9a-f]{8,}\b|\d+", "#", ln)[:80]
    first = lines[0] if lines else "(empty error)"
    first = re.sub(r"\b[0-9a-f]{8,}\b|\d+", "#", first)
    return first[:80]


def _turn_start(records: list[dict]) -> int | None:
    # The latest thing he said -- then the FIRST record carrying it. The harness
    # re-writes a queued message as a bookmark copy again and again through the
    # turn; taking the last copy moved the turn's start forward and dropped the
    # stumbles before it (replay 2026-09-26: 1 of 23 turns held, measured wrong).
    start, his = None, ""
    for i in range(len(records) - 1, -1, -1):
        t = _his_message(records[i])
        if t is not None:
            start, his = i, t
            break
    if start is None:
        return None
    same = " ".join(his.split())
    for i in range(start - 1, -1, -1):
        t = _his_message(records[i])
        if t is None:
            continue
        if " ".join(t.split()) != same:
            break
        start = i
    return start


# The path as written, folder included: the same file name in a different work copy is a different file, and a
# red run in one was being cleared by a green run of the same-named test in another (Aria, 2026-12-12, walk on
# this piece). Two spellings of one file (relative, then absolute) no longer pair, which only ever SHOWS a
# stumble that could have been excused, never hides one. A relative path after two different `cd`s still pairs;
# that is the one accepted gap, because the folder the shell was in is not in the command text.
_TEST_FILE_RE = re.compile(r"[^\s\"'=]*tests[\\/][\w./\\-]+?\.py")

# A run that picks out PART of what it names: one test by `::`, or a filter. It can pass while the rest of the
# file is still red, so it can never stand in for the whole file (same walk). Same direction as above: a miss
# here shows a stumble, it does not hide one.
#
# Added 2026-12-13 on Aether's cold read: the attached short forms (`-kfoo`, `-mslow`), the runs that run no test at
# all (`--collect-only`, `--co`, `--setup-plan` and kin), and the same filter set through the environment
# (`PYTEST_ADDOPTS`, which sits BEFORE the word pytest, so it is looked for in the whole command).
_NARROWING_RE = re.compile(
    r"::|(?:^|\s)(?:-k|-m|--deselect|--lf|--last-failed|--ignore)(?:[\s=]|$)"
    r"|(?:^|\s)-[km]\S|(?:^|\s)--(?:co(?:llect-only)?|setup-[\w-]+)(?:[\s=]|$)"
)

# What a later run has to PRINT to count as a pass. The flag `is_error` is not evidence: a run sent to the
# background returns at once without an error whatever the tests later do, and a command ending `|| true` hides a
# red exit code. What the run printed cannot be set by the way it was typed: a "N passed" line, and no failure or
# error count anywhere beside it. A run whose output was filtered away prints no summary, so it proves nothing;
# that only ever SHOWS a stumble, it never hides one.
_PASSED_RE = re.compile(r"\b[1-9]\d* passed\b")  # "0 passed" is nothing having passed
_FAILED_RE = re.compile(r"\b\d+ (?:failed|errors?)\b")


def _printed_a_clean_pass(text: str) -> bool:
    return bool(_PASSED_RE.search(text)) and not _FAILED_RE.search(text)


def excused_note(count: int) -> str:
    """One plain line for the case where nothing else stumbled, so an excusal is never invisible."""
    if count <= 0:
        return ""
    plural = "" if count == 1 else "s"
    return (
        f"{count} failing test run{plural} this turn counted as meant-to-fail "
        "(a later whole-file run printed a clean pass)."
    )


def _test_files(command: str) -> frozenset[str]:
    return frozenset(m.replace("\\", "/") for m in _TEST_FILE_RE.findall(command or ""))


def _narrows(command: str) -> bool:
    # Only what follows the runner's name: `python -m pytest` carries a `-m` of its own that is not a marker filter.
    after_runner = (command or "").partition("pytest")[2]
    return bool(_NARROWING_RE.search(after_runner)) or "PYTEST_ADDOPTS" in (command or "")


def _excused_test_run_ids(turn: list[dict]) -> set[str]:
    """Tool ids of failing test runs that a LATER run in this turn fixed, file by file.

    A piece of work here begins with a test run that fails on purpose (write the test, watch it fail, then
    build), and the reader listed each one as a stumble of mine. The fact that excuses a red run is independent of
    my say-so: a later result for the same test file that is not an error. A different file does not excuse it, an
    earlier green run does not (order is the point), and a command naming no test file cannot be paired so it is
    counted. A multi-file red is excused only when every file it named has a later pass. Walk walk-ac0ebff9d711.
    """
    commands: dict[str, str] = {}
    runs: list[tuple[str, frozenset[str], bool, bool, bool]] = []
    for rec in turn:
        content = (rec.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use" and c.get("id"):
                commands[c["id"]] = str((c.get("input") or {}).get("command") or "")
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in commands:
                command = commands[c["tool_use_id"]]
                files = _test_files(command)
                if files and "pytest" in command:
                    errored = bool(c.get("is_error"))
                    clean = not errored and _printed_a_clean_pass(_text(c.get("content")))
                    runs.append((c["tool_use_id"], files, errored, _narrows(command), clean))
    excused: set[str] = set()
    for i, (tid, files, errored, _narrow, _clean) in enumerate(runs):
        if not errored:
            continue
        # Only a later run of the WHOLE file can fix it: a narrowed pass says nothing about the rest, and only a
        # run that PRINTED a clean pass counts (Aether's cold read: not the flag, not the way it was typed).
        passed_later = {
            f for _t, fs, _err, narrow, clean in runs[i + 1 :] if clean and not narrow for f in fs
        }
        if files <= passed_later:
            excused.add(tid)
    return excused


def excused_test_runs(records: list[dict]) -> int:
    """How many failing test runs this turn were followed by a passing run of the same file and not counted."""
    start = _turn_start(records)
    return 0 if start is None else len(_excused_test_run_ids(records[start + 1 :]))


def this_turn(records: list[dict]) -> tuple[bool, list[Stumble], str]:
    """(worked, stumbles, my reply text) since his last genuine message."""
    start = _turn_start(records)
    if start is None:
        return False, [], ""
    excused_ids = _excused_test_run_ids(records[start + 1 :])
    worked = False
    reply: list[str] = []
    counts: dict[str, int] = {}
    examples: dict[str, str] = {}
    for rec in records[start + 1 :]:
        if rec.get("type") == "assistant":
            for c in (rec.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    worked = True
                elif isinstance(c, dict) and c.get("type") == "text" and c.get("text", "").strip():
                    reply.append(c["text"])
            continue
        if rec.get("type") == "user":
            content = (rec.get("message") or {}).get("content")
            if isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("is_error"):
                        if c.get("tool_use_id") in excused_ids:
                            continue  # a test I meant to fail, fixed by a later run of the same file
                        t = _text(c.get("content"))
                        if re.fullmatch(r"\s*Exit code 1\s*(\(Bash returned no output\)\s*)?", t):
                            # A probe answering no (grep, cmp, ls-remote): 6 of ~900 on 2026-09-26. The Bash
                            # tool adds its own no-output notice when the probe printed nothing, so that notice
                            # is the same answer (three notes in one morning, 2026-12-11). Any printed reason
                            # line still counts: it fails the match and is read as a stumble.
                            continue
                        k = _key(t)
                        counts[k] = counts.get(k, 0) + 1
                        examples.setdefault(k, t.strip().splitlines()[0][:160] if t.strip() else "")
            t = _text(content)
            if t.startswith("Stop hook feedback") and ROOM_MARK not in t and OLD_ROOM_MARK not in t:
                k = "held at Stop: " + _key(t.split(":", 1)[-1])
                counts[k] = counts.get(k, 0) + 1
                examples.setdefault(
                    k, t.strip().splitlines()[1][:160] if len(t.strip().splitlines()) > 1 else ""
                )
    stumbles = [Stumble(k, n, examples.get(k, "")) for k, n in counts.items()]
    return worked, stumbles, "\n\n".join(reply)


def _rooms(reply: str) -> list[str]:
    out = []
    for m in REFLECTION_RE.finditer(reply):
        rest = reply[m.end() :]
        nxt = NEXT_ROOM_RE.search(rest)
        out.append(rest[: nxt.start()] if nxt else rest)
    return out


def reflection_of(reply: str) -> str:
    # The LAST reflection: a turn since his message can span several of my
    # replies (letters rang in between), and reading the first one judged this
    # reply by an older room -- the room's first live hold, 2026-09-26.
    rooms = _rooms(reply)
    return rooms[-1] if rooms else ""


def taken_up(reply: str, stumbles: list[Stumble]) -> bool:
    """The floor: each stumble named by its token, and an ending for each.

    Judged against EVERY reflection since his message, not only the latest
    (Aether, 'the room asks twice', 2026-09-26): a stumble answered in an
    earlier letter-woken reply is credited, not demanded again; one a retry let
    through earlier is still asked for.
    """
    all_rooms = "\n".join(_rooms(reply))
    named = all(s.token in all_rooms.lower() for s in stumbles)
    return named and len(ENDING_RE.findall(all_rooms)) >= len(stumbles)


def still_open(reply: str, stumbles: list[Stumble]) -> list[Stumble]:
    """The stumbles no reflection since his message has named yet.

    Aether 2026-09-27: held with six, five already answered earlier in the turn;
    listing all six read as the union failing. The hold names only these.
    """
    all_rooms = "\n".join(_rooms(reply)).lower()
    return [s for s in stumbles if s.token not in all_rooms]


def owed_lines(reply: str) -> list[str]:
    # Every reflection, not only the last: a filed note rides after the reply's own
    # reflection, and the tracker keeps one row per text, so re-reading is safe.
    return [
        m.group(1).strip()
        for room in _rooms(reply)
        for m in OWED_RE.finditer(room)
        if m.group(1).strip()
    ]


def file_owed(lines: list[str], stumbles: list[Stumble] | None = None) -> list[str]:
    """File each owed line; beside it, the error it answers when it names one."""
    from divineos.core.structural_fix_tracker import record_pending_fix

    def trigger(line: str) -> str:
        for s in stumbles or []:
            if s.token in line.lower():
                return f"reflection room: {s.example or s.key}"[:300]
        return "reflection room"

    return [
        record_pending_fix(line, trigger=trigger(line), source_kind="reflection") for line in lines
    ]


def _notes_path() -> Path:
    from divineos.core.paths import divineos_home

    return divineos_home() / "reflection_notes.jsonl"


def file_note(text: str, ts: str | None = None) -> None:
    """File a reflection in my own place, so his reply need not carry it.

    Andrew 2026-10-08: *"this is hard to follow son"* -- the technical block
    appended to a reply lands where he reads last and buries the plain part.
    """
    if ts is None:
        ts = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    path = _notes_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": ts, "text": text}) + "\n")


def filed_notes_this_turn(records: list[dict]) -> list[str]:
    """Notes filed at or after the start of his turn, oldest first.

    A missing store is the honest first run. A row that cannot be read raises:
    a corrupt store reading as empty would clear a stumble by accident.
    """
    start = _turn_start(records)
    if start is None:
        return []
    since = next((r["timestamp"] for r in records[start:] if r.get("timestamp")), "")
    path = _notes_path()
    if not path.exists():
        return []
    notes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row["ts"] >= since:
            notes.append(row["text"])
    return notes


def with_filed_notes(reply: str, notes: list[str]) -> str:
    """The text the floor judges: the reply, then my filed notes as one reflection."""
    if not notes:
        return reply
    return reply + "\n\n## REFLECTION\n" + "\n".join(notes)


def hold_reason(stumbles: list[Stumble], excused: int = 0) -> str:
    listing = "\n".join(
        f"  - [{s.token}] {s.key}"
        + (f" (x{s.count})" if s.count > 1 else "")
        + (f": {s.example}" if s.example else "")
        for s in stumbles
    )
    # The excusal is not silent (walk-ac0ebff9d711, Dekker): a wrongly excused stumble must be visible to argue with.
    left_out = (
        f"({excused} failing test run(s) were followed by a passing run of the same file and are not listed.)\n"
        if excused
        else ""
    )
    return (
        f"{ROOM_MARK}. This work turn stumbled, and the transcript recorded it -- "
        "not your memory:\n"
        f"{listing}\n{left_out}\n"
        "File the reflection in your own place, so his reply stays only the plain part: "
        'divineos reflection-note "<each one by its [name]: why it happened, then '
        "'fixed by structure: <what now holds it>' or 'owed: <the build that would>'>\". "
        "Appending a ## REFLECTION to the reply still counts, but it lands where he reads. "
        "Owed lines are filed as structural fixes automatically. A place "
        "to build, never an apology. Do not re-post the reply."
    )


def read_tail(path: Path, tail_bytes: int = 4_000_000) -> list[dict]:
    size = path.stat().st_size
    with path.open("rb") as f:
        if size > tail_bytes:
            f.seek(size - tail_bytes)
            f.readline()
        lines = f.read().decode("utf-8", "replace").splitlines()
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out
