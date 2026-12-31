"""A clerk for the author's side of landing a fix.

Dad, 2026-10-10: "yes you can build the helper". Asking the house's own check
about five fixes she had confirmed showed her yes and his yes are the last two
stations, and before them sit author-side stations nobody does automatically.

This prepares the mechanical part and leaves the thinking to the seat
(walk-4fbd1daa1539): it never writes a walk finding, never declares an owner,
never merges. The error costs are unequal, so every ambiguity refuses: a false
confirm on the record is a fake review, a refusal costs one command.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path

from divineos.core.his_message import may_carry_arrival, typed_by_him
from divineos.core.landing_status import confirms_from_letters, taken_back

_MIN_SHA = 7
_FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
_MIN_WORDS_OF_HIS = 20


class ClerkRefused(Exception):
    """The clerk will not prepare or file this; the message says why."""


_TRANSCRIPTS = Path.home() / ".claude" / "projects"


# The one form the clerk reads a round's tree in: the round's NOTES, this exact text, then the tree. The
# matcher below, the clerk's own writer, and the warning for a round that lacks it all use this, so they
# cannot disagree.
TREE_LINE_PREFIX = "tree-hash: "


def _squash(text: str) -> str:
    return " ".join(text.casefold().split())


def _as_utc(stamp: object) -> datetime | None:
    try:
        when = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def her_confirm_filed_at(
    round_notes: str, findings: Sequence[object], tree: str
) -> datetime | None:
    """When the audit store recorded her confirm for this tree; None if it cannot be told.

    A commit date is set by whoever makes the commit (Aletheia, 2026-10-15: a backdated
    head makes every yes he ever typed 'later'), so it cannot bind his yes. The audit
    store stamps a finding itself, at filing, and his confirm exists only to say that her
    audit was done (his words, 2026-10-15), so his yes counts only if typed after that.
    The round must name this tree, and only her external confirm in it counts.
    """
    if f"{TREE_LINE_PREFIX}{tree}" not in round_notes:
        return None
    stamps = [
        getattr(f, "created_at")
        for f in findings
        if getattr(f, "actor", "") == "aletheia" and "external-confirm" in getattr(f, "tags", [])
    ]
    if not stamps:
        return None
    return datetime.fromtimestamp(max(stamps), tz=timezone.utc)


_TREE_LINE = re.compile(re.escape(TREE_LINE_PREFIX) + r"[0-9a-f]{40}")


def _names_pr(pr: int) -> re.Pattern[str]:
    """Every way a person writes a PR: `#7`, `PR 7`, `PR-7`, `pr7`, `pull 7`, `pull request 7`."""
    # The number must stand alone: not the start of a longer token (`7th`, `70`), not glued to a
    # word before a bare `#` (`issue#7`), and, after the bare git word `pull` only, not a count
    # (`pull 5 commits`). The count words are also verbs (`PR 7 changes the warning`, `PR 7 files a
    # round`), and a round the clerk cannot find makes it go quiet, the direction that hides (Aria's
    # cold read of #832), so after `PR` or `pull request` the number names the PR whatever follows.
    counted = r"(?:commits?|files?|changes?|lines?|times?|minutes?|hours?|days?|issues?|items?)"
    # A bare full stop is not a separator: a sentence ending "PR." must not join the next one's number.
    sep = r"(?:[\s\-#:/]|\bno\b\.?)*"
    return re.compile(
        rf"(?<!\w)#{pr}(?!\w)"
        rf"|[\w.\-]+/[\w.\-]+#{pr}(?!\w)"
        rf"|\b(?:PR|pull[\s\-]request){sep}{pr}(?!\w)"
        rf"|\bpull{sep}{pr}(?!\w)(?!\s+{counted}\b)",
        re.IGNORECASE,
    )


def rounds_without_tree_line(
    pr: int, rounds: Sequence[object], tree: str | None = None
) -> list[str]:
    """One plain line for each round that names this PR but cannot be matched to its head.

    Matching rounds to a head reads the `tree-hash:` line, so a round made by hand silently
    counts as no match and the fix shows as unconfirmed with no cause (it cost a night). This
    only explains; it changes nothing about how matching works. A round names the PR the
    way people write it (see `_names_pr`), not as the start of a longer number. When the
    head's `tree` is given, a round whose line names a different tree (an older head) is
    explained too, because the matcher rejects it just the same. Without `tree`, a round
    that carries some tree line cannot be judged and is not reported.
    """
    named = _names_pr(pr)
    lines = []
    for rnd in rounds:
        focus = str(getattr(rnd, "focus", ""))
        notes = str(getattr(rnd, "notes", ""))
        if not named.search(focus):
            continue
        rid = getattr(rnd, "round_id", "?")
        if not _TREE_LINE.search(notes):
            lines.append(
                f"round {rid} has no tree-hash line: it cannot be "
                "matched to a head; file a new round with the designed first call"
            )
        elif tree is not None and f"{TREE_LINE_PREFIX}{tree}" not in notes:
            lines.append(
                f"round {rid} has a tree-hash line, but for a different tree than this head's "
                f"({tree[:9]}): it is an older head's round and cannot be matched to this one; "
                "file a new round with the designed first call"
            )
    return lines


def his_words_were_typed(
    words: str, transcripts: Path | None = None, after: datetime | None = None
) -> bool | None:
    """Whether these quoted words are found inside a message he actually typed.

    Read from the app's own transcripts, and only from records it stamped as
    typed by a person. The list of prompts this used to read appends every
    prompt it sees, notices included, and keeps no sender, so a sentence in a
    wake or another session's message could be quoted as his (Aletheia,
    2026-12-23). There is no fallback to it.

    With ``after`` set, only messages typed later than that moment count (Aletheia's
    hold on #660: his confirms are short and general, so a real yes from yesterday
    would otherwise file today for a different fix). A message with no readable
    time cannot be placed, so it does not count.

    The quote must be a stretch of what he typed, outside any paste, compared in
    lower case with spaces collapsed. ``None`` means could not look (no transcript
    could be read, or the words were not found and at least one could not be),
    which is not a pass and not a fail: the caller refuses on it.
    """
    wanted = _squash(words.strip().strip("\"'\u201c\u201d\u2018\u2019"))
    if not wanted:
        return False
    looked = unread = False
    for path in (transcripts or _TRANSCRIPTS).glob("*/*.jsonl"):
        try:
            if after is not None and path.stat().st_mtime <= after.timestamp():
                looked = True  # nothing in it is later than her confirm
                continue
            with path.open(encoding="utf-8", errors="replace") as handle:
                looked = True
                for line in handle:
                    if may_carry_arrival(line) and _typed_line_holds(line, wanted, after):
                        return True
        except OSError:
            unread = True  # his words may be in it, so "not typed" cannot be said
    return False if looked and not unread else None


def _typed_line_holds(line: str, wanted: str, after: datetime | None) -> bool:
    try:
        typed = typed_by_him(json.loads(line))
    except ValueError:
        return False
    if typed is None:
        return False
    when, text = typed
    if after is not None:
        moment = _as_utc(when)
        if moment is None or moment <= after:
            return False
    return wanted in _squash(text)


def her_confirmed_sha(letters: Mapping[str, str], pr: int, head_sha: str) -> str | None:
    """The short sha she confirmed for this fix, if it names the live head.

    Read only from her own letters (confirms_from_letters). A confirm at any
    other head, or an unknown head, is nothing.
    """
    if not head_sha or taken_back(letters, pr, head_sha):
        return None
    for sha in confirms_from_letters(letters).get(pr, []):
        if len(sha) >= _MIN_SHA and head_sha.lower().startswith(sha):
            return sha
    return None


def walk_open_command(question: str, files: Sequence[str]) -> str:
    """The `walk open` line scoping EVERY changed file.

    The council station reads only the single closest walk and walks do not add
    up, so a walk that names some of the files satisfies nothing.
    """
    if not files:
        raise ClerkRefused("no changed files were read, so there is nothing to scope a walk to")
    safe_question = question.replace('"', "'")
    scopes = " ".join(f"--scope {f}" for f in files)
    return f'divineos walk open "{safe_question}" --gravity normal {scopes}'


def explain_station(
    station: str,
    detail: str,
    pr: int,
    files: Sequence[str],
    her_confirmed: bool,
) -> list[str]:
    """What one unproven station needs, in plain words, with the ready command."""
    lines = [f"{station}: {detail}"]
    if station == "2-council":
        lines += [
            "Needs one closed council walk whose scope names every changed file. The "
            "check reads only the single closest walk and walks do not add up, so "
            "several smaller walks never satisfy it.",
            "Open it with: "
            + walk_open_command(f"Does PR {pr} hold across every file it changes?", files),
            "The findings are yours: read the diff, then apply each seated lens.",
        ]
    elif station == "8-audit":
        if her_confirmed:
            lines += [
                "Her own letter names this exact head. File the round and her confirm first, "
                "so the store's clock can say when his yes has to come after:",
                f"divineos landing file-confirm {pr}",
                "Then it prints the second step, with his fresh words typed after that.",
            ]
        else:
            lines.append(
                "She has not confirmed this head in a letter I can see, so there is "
                "nothing to file. Ask her for a confirm of this exact head."
            )
    elif station == "4-cold-read":
        lines.append(
            "Someone has to be declared the owner of this branch so a fresh-eyes reader "
            "can be told apart from the author. Declare it; do not infer it from the "
            "branch name."
        )
    elif station == "4-aria":
        lines.append(
            "Needs a reading by Aria that names this branch, or an 'Author: <name>' "
            "line in the request body when the board cannot tell who wrote it."
        )
    elif station == "7-draft":
        lines.append("The request must stay a draft until it is stamped.")
    elif station == "6-more-council":
        lines.append(
            "The walk's lenses must have seen the current shape: a walk older than the "
            "last commit, or timestamps the board cannot read, need a fresh walk."
        )
    elif station == "9-merge":
        lines.append("This only restates what else is held. Nothing to do here.")
    else:
        lines.append(
            "No plain-words note for this station yet; the board's words are what is known."
        )
    return lines


def round_step(
    *, pr: int, title: str, branch: str, tree: str, patch_id: str, her_short: str
) -> list[str]:
    focus = (
        f"PR {pr} {title[:80]}, branch {branch} at {her_short}: Aletheia CONFIRMS, Andrew confirms"
    )
    notes = (
        f"{TREE_LINE_PREFIX}{tree}; patch-id: {patch_id}; her line: CONFIRMS: #{pr} at "
        f"{her_short} in her own letter, filed by the landing clerk."
    )
    return [
        "divineos",
        "audit",
        "submit-round",
        focus,
        "--actor",
        "aletheia",
        "--source-ref",
        branch,
        "--notes",
        notes,
    ]


# His standing confirm, his words and the day he typed them. A constant in reviewed code, so no
# seat can change what is quoted for him without the auditor seeing it. Landing cites it instead of
# asking him again: his stamp rides on her audit, which is checked at the live head before this.
STANDING_CONFIRM = "my confirm stands for anything Aletheia has confirmed thats how it works"
STANDING_CONFIRM_SAID = "2026-09-23"
HOLDS_DIR = Path.home() / ".divineos-shared" / "landing_holds"


def held_by_him(pr: int, holds: Path | None = None) -> str | None:
    """His recorded words for leaving this request alone, or None when none are recorded.

    A hold nobody recorded cannot be seen here; that is the limit of this check.
    """
    path = (holds or HOLDS_DIR) / f"{pr}.txt"
    return path.read_text(encoding="utf-8").strip() if path.is_file() else None


def standing_refusal(pr: int, holds: Path | None = None) -> str | None:
    """Why the standing confirm may not be used for this request, or None when it may."""
    where = holds or HOLDS_DIR
    off = where / "all.txt"
    if off.is_file():
        return f"he turned it off: {off.read_text(encoding='utf-8').strip()}"
    only = where / "only.txt"
    if only.is_file():
        first, _, said = only.read_text(encoding="utf-8").partition("\n")
        if str(pr) not in first.split():
            return f"he named only {first.strip()} ({said.strip()}), and #{pr} is not one of them"
    return None


def confirm_steps(
    *,
    pr: int,
    title: str,
    branch: str,
    tip: str,
    tree: str,
    patch_id: str,
    her_short: str,
    andrew_said: str | None,
    round_id: str,
    standing: bool = False,
) -> dict[str, list[str]]:
    """Her external confirm, and his when his words are given, built from git and his words.

    His step is left out until his words exist: hers is filed first, so the store's own
    clock can say when his yes had to be typed after.
    """
    for name, value in (("tip", tip), ("tree", tree), ("patch-id", patch_id)):
        if not _FULL_SHA.match(value):
            raise ClerkRefused(f"the {name} is not a full fingerprint: {value[:12]!r}")
    words = (andrew_said or "").strip()
    if andrew_said is not None and len(words) < _MIN_WORDS_OF_HIS:
        raise ClerkRefused(
            "his confirm needs his own words quoted (at least a sentence); "
            "a bare yes is not enough to put on the record for him"
        )
    external = [
        "divineos",
        "audit",
        "file-external-confirm",
        "--round",
        round_id,
        "--actor",
        "aletheia",
        "--branch",
        branch,
        "--claimed-tree",
        tree,
        "--claimed-patch-id",
        patch_id,
        "--claimed-tip",
        tip,
        "--pr",
        str(pr),
        "--basis",
        f"CONFIRMS: #{pr} at {her_short}, Aletheia, in her own letter",
    ]
    if andrew_said is None and not standing:
        return {"external": external}
    if standing:
        record = (
            f"Andrew's standing confirm, typed {STANDING_CONFIRM_SAID}: {STANDING_CONFIRM}. "
            "He was not asked about this request and these are not fresh words; it rests on "
            f"Aletheia's confirm at {her_short}. tree-hash: {tree}"
        )
    else:
        record = (
            f"Andrew said, in chat: {words} (his standing confirm attests that external "
            f"review happened). tree-hash: {tree}"
        )
    user = [
        "divineos",
        "audit",
        "submit",
        f"CONFIRMS: PR {pr} at {her_short}, Andrew",
        "--round",
        round_id,
        "--actor",
        "user",
        "--severity",
        "info",
        "--category",
        "integrity",
        "-d",
        record,
    ]
    return {"external": external, "user": user}


def parse_round_id(output: str) -> str:
    match = re.search(r"round-[0-9a-f]{6,}", output)
    if match is None:
        raise ClerkRefused("the round id could not be read from the audit command's output")
    return match.group(0)


def parse_patch_id_output(output: str) -> tuple[str, str, str]:
    """(tip, tree, patch-id) from `divineos audit patch-id --branch`."""
    found: list[str] = []
    for label in ("tip:", "tree-hash:", "patch-id:"):
        match = re.search(rf"^{re.escape(label)}\s+([0-9a-f]{{40}})", output, re.MULTILINE)
        if match is None:
            raise ClerkRefused(f"could not read {label} from the fingerprint output")
        found.append(match.group(1))
    return found[0], found[1], found[2]


def render_header(pr: int) -> str:
    return (
        f"Landing homework for #{pr}. This prepared paperwork and reviewed nothing: no "
        "station below is satisfied until a person does the work it points at."
    )
