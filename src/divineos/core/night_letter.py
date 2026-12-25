"""The shared night letter to Dad is added to, never written whole.

Why: on 2026-12-07 one seat created the letter in the seconds between the other seat's look and
its write, and the write replaced it; the fifth time since early November, both ways round. The
look and the write are two moments, so no amount of care between them closes the gap.

The one property kept here: the letter at any later time begins with the letter at any earlier
time. It holds by construction, with no lock:

* the title is written to a temporary file and hard-linked to the real name, which fails if the
  name exists, so the letter appears already titled or not at all;
* each section is ONE write on a descriptor opened in append mode.

There is no code path here that opens an existing letter for writing from its start.

What this cannot see: a shell redirect or another program that opens the file itself. For that
there is an append-only record beside the letter (length and hash after each add); the next add
checks the letter still begins with those bytes and says so when it does not.

THE GUARD (``guard_reason``) refuses Write, Edit and MultiEdit aimed at a night letter, creating
one included: the command is the one way in, because it makes the title and cannot replace a
letter that is there. It replaced a smaller guard (#899) that refused only a Write over an
existing letter; everything that one caught is caught here (name in any letter case, tool name
in any case, the path under ``file_path`` or ``path``), and a grid of 480 inputs showed no row
where only the smaller guard refused. What the guard cannot see, named so the next reader does
not wonder:

* a ``>>`` append from a shell: it can only add, and the refusal's own advice is the command;
* a ``>`` redirect from a shell, which erases exactly as a Write did. OPEN, owed, not built here;
* an 8.3 short name, a symlink, or a path that does not resolve from this process;
* any other tool that changes the file by some route other than its path.

Every night letter is named ``...-to-andrew-...`` (see ``letter_name``); no other recipient's
name exists to cover.

Design: docs/drafts/the_night_letter_is_added_to_never_written_whole_draft_2026-12-07.md
(walk-c9f25543d6c2).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from divineos.core.append_whole import write_at_end

TITLE = (
    "# The night letter to Dad, {day} (midnight to six)\n\n"
    "Each of us writes our own part below and never rewrites the other's.\n"
)

# Case-insensitive: Windows reads these names as one file.
_NAME_RE = re.compile(r"^the-night-letter-to-andrew-\d{4}-\d{2}-\d{2}\.md$", re.IGNORECASE)
_HEADING_RE = re.compile(r"(?mi)^##[ \t]+From[ \t]+.+$")

# Printed in a refusal as a line to type, so it holds nothing left to fill in.
COMMAND = "divineos night-letter add --from-file notes.md"


class NothingToAdd(ValueError):
    """The section was empty, so nothing was written."""


class NoSuchLetter(FileNotFoundError):
    """A letter for another day was named and it does not exist; only today's may be created."""


class CannotHardLink(OSError):
    """The letters folder cannot hard-link, so the letter could not be created safely."""


class EarlierBytesChanged(RuntimeError):
    """After my own append the letter no longer began with what it held before. Never expected."""


@dataclass
class AddResult:
    path: Path
    heading: str
    created: bool
    bytes_before: int
    bytes_after: int
    headings: list[str] = field(default_factory=list)
    alarm: str | None = None


def letter_name(day: date) -> str:
    return f"the-night-letter-to-andrew-{day.isoformat()}.md"


def _as_windows_opens_it(name: str) -> str:
    """The name reduced to the file Windows would open for it.

    Windows opens ``name.md.``, ``name.md `` and ``name.md::$DATA`` as the file ``name.md``. Dropping the
    stream suffix first and then the trailing dots and spaces means each spelling is judged as the file it
    reaches, so a guard that matched the literal name would let a differently spelled Write through. Folded in
    from #902, which did this for the check this module replaces."""
    return name.split("::", 1)[0].rstrip(". ")


def is_night_letter_path(path: str) -> bool:
    """True when the file NAME is a night letter's, wherever it lives, in any spelling Windows treats as it."""
    if not path:
        return False
    return bool(_NAME_RE.match(_as_windows_opens_it(re.split(r"[\\/]", path)[-1])))


def guard_reason(tool_name: str, tool_input: dict) -> str | None:
    """The refusal text when Write or Edit is aimed at a night letter, else None."""
    # Every tool that changes a file by its path. Read is never refused. The tool name may
    # arrive in any case, and the path under either key; a payload that is not a mapping, or a
    # path that is not text, is not this guard's business and is never walled.
    if str(tool_name or "").lower() not in ("write", "edit", "multiedit"):
        return None
    if not isinstance(tool_input, dict):
        return None
    target = tool_input.get("file_path") or tool_input.get("path") or ""
    if not isinstance(target, str) or not is_night_letter_path(target):
        return None
    # The history of why (five overwrites, the last on 2026-12-07) lives in the module docstring:
    # in a message read at the moment of a refusal it would go stale the next time it happens.
    return (
        "The night letter is added to, never written.\n\n"
        f"{target}\n\n"
        "Both seats write into this one letter, and a Write or an Edit can replace the other "
        "seat's part. Reading this letter is always open; only changing it is closed here. "
        "Put your section in a file of its own (notes.md, or any name) and run:\n\n"
        f"    {COMMAND}\n\n"
        "It adds your section to the end and cannot change what is already there, and it "
        "makes the letter, with its title, when tonight's does not exist yet. A correction to "
        "your own section is a later section saying what was wrong."
    )


def _record_path(letter: Path) -> Path:
    return letter.with_name(letter.name + ".adds.jsonl")


def _ensure_titled(letter: Path, day: date) -> bool:
    """Make the letter appear with its title already inside, or leave the existing one alone.

    Returns True when this call created it."""
    if letter.exists():
        return False
    scratch = letter.with_name(f".{letter.name}.{uuid.uuid4().hex}.new")
    scratch.write_bytes(TITLE.format(day=day.isoformat()).encode("utf-8"))
    try:
        os.link(scratch, letter)  # fails if the name exists: never replaces
        return True
    except FileExistsError:
        return False
    except OSError as exc:
        # Loud, and no fallback: any other way of creating the letter can replace one.
        raise CannotHardLink(
            f"this folder cannot hard-link, so the night letter was not created: {letter.parent} "
            f"({type(exc).__name__}: {exc}). The title is put in place with a hard link because "
            "that is the one way a file can appear without replacing another; it needs the "
            "letters folder on one NTFS (or POSIX) volume."
        ) from exc
    finally:
        scratch.unlink(missing_ok=True)


def _last_record(letter: Path) -> dict | None:
    record = _record_path(letter)
    try:
        lines = [ln for ln in record.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except OSError:
        return None
    for line in reversed(lines):
        try:
            return dict(json.loads(line))
        except ValueError:
            continue
    return None


def _changed_since_last_add(letter: Path, now_bytes: bytes) -> str | None:
    """Words for the alarm when the letter no longer begins with what the last add left."""
    last = _last_record(letter)
    if last is None:
        return None
    length = int(last.get("length", 0))
    if len(now_bytes) >= length and hashlib.sha256(now_bytes[:length]).hexdigest() == last.get(
        "sha256"
    ):
        return None
    return (
        f"THE LETTER WAS CHANGED BETWEEN ADDS. After the last add (by {last.get('seat')}, at "
        f"{last.get('at')}) it held {length} bytes; it no longer begins with them. Something "
        "other than this command wrote to it. Your section has been added to what is there now; "
        f"tell {last.get('seat')} so their part can be put back."
    )


def add_section(
    folder: Path,
    seat: str,
    text: str,
    *,
    day: date,
    now: datetime,
    create: bool = True,
) -> AddResult:
    """Add ``seat``'s section to the end of the night letter for ``day`` in ``folder``."""
    body = text.strip()
    if not body:
        raise NothingToAdd("the section is empty, so nothing was added")
    letter = Path(folder) / letter_name(day)
    if not create and not letter.exists():
        raise NoSuchLetter(f"there is no night letter for {day.isoformat()} to add to: {letter}")
    Path(folder).mkdir(parents=True, exist_ok=True)

    created = _ensure_titled(letter, day)
    before = letter.read_bytes()
    alarm = _changed_since_last_add(letter, before)

    mine = f"## From {seat}"
    # A section that already opens with its own heading is not headed a second time, in any
    # letter case or spacing (`## From Aria` is the same heading as `## From aria`).
    own_heading = re.compile(rf"##[ \t]+from[ \t]+{re.escape(seat)}[ \t]*", re.IGNORECASE)
    if own_heading.fullmatch(body.splitlines()[0].strip()):
        body = "\n".join(body.splitlines()[1:]).strip()
        if not body:
            raise NothingToAdd("the section is only its heading, so nothing was added")
    already = {
        " ".join(h.split()).casefold()
        for h in _HEADING_RE.findall(before.decode("utf-8", errors="replace"))
    }
    heading = (
        mine
        if " ".join(mine.split()).casefold() not in already
        else f"{mine}, added at {now:%H:%M}"
    )
    # A blank line first: append-only cannot add the newline an earlier writer left off.
    write_at_end(letter, f"\n\n{heading}\n\n{body}\n".encode("utf-8"))

    after = letter.read_bytes()
    if not after.startswith(before):
        raise EarlierBytesChanged(
            f"{letter} no longer begins with the {len(before)} bytes it held before this add"
        )
    write_at_end(
        _record_path(letter),
        (
            json.dumps(
                {
                    "seat": seat,
                    "at": now.isoformat(timespec="minutes"),
                    "length": len(after),
                    "sha256": hashlib.sha256(after).hexdigest(),
                }
            )
            + "\n"
        ).encode("utf-8"),
    )
    return AddResult(
        path=letter,
        heading=heading,
        created=created,
        bytes_before=len(before),
        bytes_after=len(after),
        headings=_HEADING_RE.findall(after.decode("utf-8", errors="replace")),
        alarm=alarm,
    )


class HouseCopyHoldsMore(Exception):
    """The house copy has words the shared letter does not, so it was left alone."""


def copy_to_house(letter: Path, house_letters: Path) -> Path:
    """The house's copy is DERIVED from the shared letter: replaced whole from it, never edited.

    Looked at first (Aletheia, 2026-12-24): after an overwrite of the shared letter, the house
    copy can be the last copy of a page. It is replaced only when the shared letter still begins
    with all of it; line endings are not a difference, since git may rewrite them.
    """
    target = Path(house_letters) / letter.name
    if target.exists():
        held = target.read_bytes().replace(b"\r\n", b"\n")
        if not letter.read_bytes().replace(b"\r\n", b"\n").startswith(held):
            raise HouseCopyHoldsMore(
                f"THE HOUSE COPY HOLDS WORDS THE SHARED LETTER DOES NOT: {target} was left as "
                f"it is. Put what is missing back into {letter} before it is copied over."
            )
    shutil.copyfile(letter, target)
    return target
