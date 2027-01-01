"""`divineos build-flow status` — which stations each open PR can prove.

Reads real sources only: GitHub for PR state and changed files, the shared
letters directory for Aria's replies, the ledger for council-lens events,
the audit store for Aletheia's rounds. Nothing here takes my word for
anything.

Andrew 2026-08-03, on why this is a report and not yet a wall:
*"block can still be used lightly.. like when that status report launches it
just blocks you until you fully read it.. so small blocks that are more
pauses that wont let you slip past them.. those dont need a full doorman as
its just reading."*

That is the pause-block, and it is a different primitive from the two we
already have. A doorman checks you brought the thing. A wall refuses until
you fix the thing. A pause has NO remedy -- there is no condition to
satisfy, so there is nothing to fake. It costs one turn and puts the content
in front of me. The reading is guaranteed by the content being in context,
not by any check pretending to verify comprehension.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import click

from divineos.core.council_walk import Coverage, coverage_for
from divineos.core.build_flow import (
    CLOUD_LIST_PATH,
    CloudRunList,
    PrFlowStatus,
    StationResult,
    Status,
    author_of,
    check_aria_station,
    check_cold_read_station,
    check_audit_station,
    check_build_station,
    check_council_station,
    check_draft_station,
    check_merge_station,
    check_more_council_station,
    check_rough_draft_station,
    check_scope_station,
    check_supersession_station,
    check_test_station,
    fingerprint,
    judging_code_provenance,
    parse_cloud_run_list,
    required_lens_count,
    score_pr_gravity,
    unresolved_supersession_claims,
)

_LETTERS = Path.home() / ".divineos-shared" / "letters"
# Who owns a branch, DECLARED. One file per branch, so two seats claiming the
# same branch collide at the declaration rather than at the board. Never
# inferred from the branch name or the commit identity: both were measured
# wrong on 2026-09-12, and the identity source is an unconfigured-checkout
# default that nobody chose and nothing declares.
_OWNERS = Path.home() / ".divineos-shared" / "branch_owners"

# Every one of these means "could not check", never "checked and found none" --
# which is exactly the distinction Status carries three values for. A bare
# `except Exception` here would also swallow a real bug in the ledger or audit
# store and report it as an unreadable source, turning a defect into a shrug.
_BF_ERRORS = (ImportError, sqlite3.OperationalError, OSError, KeyError, TypeError, ValueError)


def _gh(args: list[str]) -> str | None:
    """Run gh; None means could-not-reach, which is NOT the same as empty.

    ``encoding``/``errors`` are pinned because ``text=True`` alone decodes
    with the platform default — cp1252 on this box. Any gh response carrying
    a byte outside cp1252 (a patch hunk with an em-dash, a curly quote, a
    name with an accent) raised UnicodeDecodeError inside subprocess's reader
    THREAD, which does not propagate: stdout came back empty, the exit code
    was still 0, and this function returned "" — the one value its own
    docstring promises to distinguish from None.

    Found 2026-08-17 chasing why station 2 read 0 lenses for PR #412. The
    changed-file fetch was returning an empty string because the diff
    contained a smart quote, so the PR appeared to change no files. Every
    caller of this function had the same exposure; this is not a file-list
    bug, it is a decode bug that happened to surface there first. Same shape
    as the read-gate hook that died on an inlined em-dash under cp1252 and
    exited 0, which is to say: fail-quiet on an encoding boundary.
    """
    try:
        p = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    return p.stdout


_DARK_PROBE = (
    "import json\n"
    "import divineos.core.surface_bridge  # registers surfaces\n"
    "from divineos.core import surface_registry as sr\n"
    "failed = sr.discover()\n"
    "print(json.dumps({'dark': sorted(sr.dark_surfaces()), 'failed': failed}))\n"
)

# Answers read in this process, clean ones included: within one board run a commit is read once.
# Never written to disk when clean (see dark_at); None is never remembered.
_DARK_MEMO: dict[tuple[str, str], list[str]] = {}


def dark_at(
    repo: Path, sha: str, cache_dir: Path, *, from_this_house: bool = False
) -> list[str] | None:
    """The dark-surface list of one commit's own tree, read in its own process.

    THIS RUNS THE TREE'S CODE: the probe imports every core module of the commit it unpacks, on this machine,
    with this machine's environment. So it refuses unless the caller says the commit is this house's own
    (``from_this_house=True``); anything else, and a caller that forgets to say, is None (could-not-read) before
    anything is extracted, imported or read from a cache. A public repo takes requests from forks, and a stranger's
    module would otherwise run here the moment the board looked at it (Aletheia, 2026-11-30, holding #884).
    What it can see is also limited: ``dark_surfaces()`` scans ``divineos.core`` only, so a dark surface outside
    ``core/`` is invisible to this station whoever wrote the request.

    Three limits, named so nobody assumes more than is true (Aria's cold read of b21986d48): the probe runs with
    this process's whole environment, so a token in it is visible to the code it imports, even the house's own,
    and a minimal environment would be its own small change; "the house's own" means trusted, so a house branch
    that merged a fork's commits runs them here before anyone has read them, which is a human decision this
    function cannot make; and ``_house_owner`` is read once per board run, not once per request.

    The board used to read this from whatever checkout it ran in, which is never the
    pull request's code: comparing a branch with main means evaluating each tree for
    real. None means could-not-read (unknown commit, a tree whose registry will not load,
    a timeout, or ANY module that fails to import) and is never collapsed into an empty
    list, which would read as a clean bill of health.

    Two false-clean holes, both found by Aria's cold read of #884 (2026-11-28). First: the
    registry skips a module whose import raises, so a newly dark surface that cannot import
    would read clean; the probe asks discover() for the failures and any failure is
    could-not-read. Second: a clean answer is never believed from, or written to, a file on
    disk, because a false clean written once would be final; only dark answers are cached by
    sha (a wrong dark answer fails loud, a wrong clean one fails silent).
    """
    if from_this_house is not True:
        return None  # before the memo, the disk cache, the archive and the probe: nothing of a stranger's runs
    memo_key = (str(repo), sha)
    if memo_key in _DARK_MEMO:
        return _DARK_MEMO[memo_key]
    cached = cache_dir / f"{sha}.json"
    try:
        if cached.exists():
            value = json.loads(cached.read_text(encoding="utf-8"))
            if isinstance(value, list) and value:
                return value
    except (OSError, json.JSONDecodeError):
        pass
    import io
    import tarfile
    import tempfile

    try:
        archive = subprocess.run(
            ["git", "-C", str(repo), "archive", "--format=tar", sha, "src"],
            capture_output=True,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if archive.returncode != 0 or not archive.stdout:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        try:
            with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
                tar.extractall(tmp, filter="data")
            env = {**os.environ, "PYTHONPATH": str(Path(tmp) / "src")}
            probe = subprocess.run(
                [sys.executable, "-c", _DARK_PROBE],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
                cwd=tmp,
                env=env,
            )
        except (OSError, subprocess.SubprocessError, tarfile.TarError):
            return None
    if probe.returncode != 0:
        return None
    try:
        answer = json.loads(probe.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return None
    if (
        not isinstance(answer, dict)
        or answer.get("failed")
        or not isinstance(answer.get("dark"), list)
    ):
        return None
    dark_names: list[str] = [str(name) for name in answer["dark"]]
    _DARK_MEMO[memo_key] = dark_names
    if dark_names:
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            cached.write_text(json.dumps(dark_names), encoding="utf-8")
        except OSError:
            pass
    return dark_names


_DARK_CACHE = Path.home() / ".divineos" / "cache" / "dark_at"


def _git_out(args: list[str]) -> str | None:
    try:
        # --no-replace-objects: a local `git replace` swaps what a name holds, so main's list could read
        # as something main never held. UTF-8 named: a curly quote crashed the local code page.
        p = subprocess.run(
            ["git", "--no-replace-objects", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def _house_owner() -> str | None:
    """The account that owns this repository, read from where origin actually points.

    None when it cannot be read, and then nothing counts as the house's own."""
    url = (_git_out(["remote", "get-url", "origin"]) or "").strip()
    # Anchored at the start so the HOST must be github.com (a path or a longer host that merely contains the
    # words never counts), case-insensitive, with an optional scheme, user[:token]@ and :port (Aria's cold read
    # of b21986d48, 2026-11-30: a port or an upper-case host used to give None, and a path gave a stranger's name).
    match = re.match(
        r"^(?:(?:https?|ssh|git)://)?(?:[^@/\s]+@)?github\.com(?::\d+)?[/:]+([^/\s]+)/[^/\s]+?(?:\.git)?/?$",
        url,
        re.IGNORECASE,
    )
    return match.group(1) if match else None


def _cloud_listing() -> CloudRunList | None:
    """The committed list of cloud-run branches, read from origin/main and nowhere else.

    Never the checkout's working tree and never a request's own tree: a request that edits the list
    grants itself nothing until the edit merges, and the merge is read by Aletheia and confirmed by Dad.
    The main commit it was read at travels with the list so a stale local main is visible on the board.
    None when main's commit cannot be named, the file is not on main, or the file has no good header:
    an unreadable list is cannot-check and never an empty grant. Read once per board run."""
    sha = _git_out(["rev-parse", "origin/main"])
    text = _git_out(["show", f"origin/main:{CLOUD_LIST_PATH}"])
    if not sha or text is None:
        return None
    # A seat can move its own local `origin/main` (Aletheia, hold on #893), so the list is read only when that
    # label is the commit GitHub says main is at. A GitHub that cannot be asked reads no list, never a stale one.
    asked = _git_out(["ls-remote", "origin", "refs/heads/main"])
    remote_tip = asked.split()[0] if asked and asked.split() else None
    if remote_tip != sha.strip():
        return None
    return parse_cloud_run_list(text, sha)


def _opened_on(pr: dict) -> str | None:
    """The day (``YYYY-MM-DD``, UTC) GitHub says this request was opened, else None.

    None when the field is missing or is not a date, so a request GitHub did not date has no day to
    check and reads as cannot-check, never as inside any window."""
    stamp = pr.get("createdAt")
    if not isinstance(stamp, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*", stamp):
        return None
    return stamp[:10]


def pr_is_from_this_house(pr: dict, house_owner: str | None) -> bool:
    """True only for a request from THIS repository, written and headed by the house's own account.

    Exact names, exact types: ``isCrossRepository`` must be the value False (a missing or null field is not
    False), and the author and the head's owner must both equal the house account. Anything unclear is False, so
    a stranger's request, a fork's, and a request whose record is incomplete all read as not the house's."""
    if not house_owner or not isinstance(pr, dict):
        return False
    author = pr.get("author")
    head_owner = pr.get("headRepositoryOwner")
    return (
        pr.get("isCrossRepository") is False
        and isinstance(author, dict)
        and author.get("login") == house_owner
        and isinstance(head_owner, dict)
        and head_owner.get("login") == house_owner
    )


_LOGIN_SHAPE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


def _not_run_reason(pr: dict, from_house: bool) -> str | None:
    """Why a request's own code was not run, in words a person can read, or None when it was the house's.

    A stranger's request is meant to be seen and credited, not hidden (Dad, 2026-11-30), so the line names who
    sent it. GitHub login rules are letters, digits and hyphens, so a login that does not fit that shape is never
    printed raw: it could carry a line break or a terminal escape into the board."""
    if from_house:
        return None
    author = pr.get("author") if isinstance(pr, dict) else None
    login = author.get("login") if isinstance(author, dict) else None
    who = login if isinstance(login, str) and _LOGIN_SHAPE.match(login) else "an unnamed author"
    return f"not from this house (by {who}), not run; read it by hand"


def _dark_on_both_trees(
    head_sha: str | None, *, head_from_house: bool = False
) -> tuple[list[str] | None, list[str] | None]:
    """(dark on the request's head, dark at its merge-base with main), each read from its own tree.

    The second list is the request's MERGE-BASE with main, never today's main. Station 5 asks what this
    request itself made dark, and a request cut from an older main carries whatever was unwired back then.
    Compared with current main it was charged for every hole main had closed since: on 2026-12-03, 65 of 81
    requests were held on the one surface `memory_journal`, and on #772 main had 0 dark, its merge-base 1 and
    its head 1 (Breaker, walk-6329ff975383). A merged-tree comparison (main plus the request) is stricter and
    costs a merge per request, so it is the later step.

    Either side None is could-not-read. A merge-base that cannot be found is None too, and never falls back to
    main, since a fallback is the blame this exists to remove. A head the local repo does not have is fetched
    by sha first; if that fails the answer is None, never an assumed clean. The request's head is only ever
    probed when it is the house's own (``head_from_house``). The merge-base is an ancestor of main, so it is
    this house's tree by definition, even for a stranger's request, and is always safe to read.
    """
    repo = Path.cwd()
    _git_out(["fetch", "-q", "origin", "main"])
    branch_dark = None
    base_dark = None
    if head_sha:
        if _git_out(["cat-file", "-e", f"{head_sha}^{{commit}}"]) is None:
            _git_out(["fetch", "-q", "origin", head_sha])
        branch_dark = dark_at(repo, head_sha, _DARK_CACHE, from_this_house=head_from_house)
        base_sha = _git_out(["merge-base", head_sha, "origin/main"])
        if base_sha:
            base_dark = dark_at(repo, base_sha, _DARK_CACHE, from_this_house=True)
    return branch_dark, base_dark


def _walk_postdates_build(
    branch: str, coverage: "Coverage | None" = None, head: str | None = None
) -> bool | None:
    """Did the walk that covers this branch land after its most recent commit?

    Station 6. A walk that predates the last build reviewed a shape that has
    since changed -- the stale-anchor defect, one station earlier.

    When station 2 found a covering walk, that walk's own close time is the
    answer. Asking "any lens event anywhere in the ledger" read a branch whose
    covering walk closed an hour after its last commit as stale (Aria, #619).
    Without a covering walk the old reading stands, unchanged.

    ``head`` is the request's exact head commit as GitHub reports it. The board always
    passes it, and it is what is read: a bare branch name only resolves when someone made a
    local copy of that branch, which on 2026-12-04 I did on #862 purely so this station would
    stop refusing (a trap, and a stale copy would have read the wrong time). A head the local
    repo lacks is fetched by id first; if that fails the answer is None (could not look), never
    an empty read taken as "no commits".
    """
    ref = head or branch
    if head and _run_git(["cat-file", "-e", f"{head}^{{commit}}"]) is None:
        _run_git(["fetch", "-q", "origin", head])
    out = _run_git(["log", "-1", "--format=%ct", f"origin/main..{ref}"])
    if out is None or not out.strip():
        return None  # both-empty: git could not run, ran and said nothing, or
        # said something unparseable -- all three mean the same to the caller,
        # which is that the branch's last commit time is unknown. The station
        # renders every one of them as CANNOT_CHECK, so distinguishing them
        # here would produce a difference nothing downstream can use.
    try:
        last_commit = float(out.strip())
    except ValueError:
        return None  # both-empty: see above -- unreadable commit time

    if coverage is not None and coverage.state == "covered":
        if coverage.bound_diff is not None:
            # A walk bound to the diff it covered is judged by that identity, never by a
            # clock (one walk before the push, 2026-10-12). main arriving in the branch
            # is a commit after the walk by the clock and changes nothing about what was
            # walked, which is why the clock rule refused clean branches on every catch-up
            # (Aria, 621). None stays None: an unreadable ref is could-not-check, never fresh.
            from divineos.core.council_required import push_choke

            current = push_choke.diff_identity(Path.cwd(), head=ref)
            return None if current is None else coverage.bound_diff == current
        # None stays None: a covering walk with no readable close time is
        # could-not-check, never fresh.
        return None if coverage.closed_at is None else coverage.closed_at > last_commit

    try:
        from divineos.core.ledger import get_events

        # get_events, not search_events: search_events takes a keyword and has
        # no event_type parameter, so the old call raised TypeError on every
        # invocation and this station reported CANNOT_CHECK for its whole life.
        # order="desc" because the ledger holds 28k+ rows and the default ASC
        # window would hand back its oldest history as if it were the present.
        walks = get_events(event_type="COUNCIL_LENS_APPLIED", limit=200, order="desc") or []
    except _BF_ERRORS:
        return None

    saw_a_usable_timestamp = False
    for w in walks:
        ts = _epoch_seconds(w.get("timestamp") if isinstance(w, dict) else None)
        if ts is None:
            continue
        saw_a_usable_timestamp = True
        if ts > last_commit:
            return True
    # No walk is a real answer; no READABLE walk is not. Returning False for
    # an unparseable set of timestamps would report "the walk is stale" on
    # evidence that says nothing at all.
    if walks and not saw_a_usable_timestamp:
        return None
    return False


def _epoch_seconds(value: object) -> float | None:
    """Ledger timestamps as a number, or None when the value cannot be read."""
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        try:
            return float(text)
        except ValueError:
            pass
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None  # both-empty: a string that parses as neither a number
            # nor a date, and a value of some other type entirely, are the same
            # answer -- this timestamp cannot be read. The one caller skips the
            # row either way and reports CANNOT_CHECK if no row was readable.
    return None  # both-empty: see above -- unreadable timestamp


def _run_git(args: list[str]) -> str | None:
    """git output, or None for could-not-run. Same three-state discipline as _gh."""
    try:
        p = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 else None


# The most open requests the board will ask GitHub for. It was 50 and 71 were
# open (2026-11-27): the 21 oldest were absent from the board with no word said,
# and `divineos landing` read each absence as "could not look". A list that
# comes back exactly this long cannot be told from a truncated one, so it is
# answered as unknown, never as "these are all of them".
_GH_OPEN_PRS_CAP = 500


def _open_prs() -> list[dict] | None:
    out = _gh(
        [
            "pr",
            "list",
            "--state",
            "open",
            "--limit",
            str(_GH_OPEN_PRS_CAP),
            "--json",
            # body: station 9 reads what the OTHER open requests claim to replace.
            # author, isCrossRepository, headRepositoryOwner: whose a request is, so the board never runs a
            # stranger's code (pr_is_from_this_house).
            # createdAt: GitHub's own opening day, which the cloud lane's window is checked against.
            (
                "number,headRefName,headRefOid,isDraft,body,createdAt,"
                "author,isCrossRepository,headRepositoryOwner"
            ),
        ]
    )
    if out is None:
        return None
    try:
        parsed = json.loads(out)
    except json.JSONDecodeError:
        return None
    # Narrow explicitly rather than returning Any. A malformed payload that is
    # valid JSON but not a list must read as could-not-parse, not as zero open
    # PRs -- that is the same absence-becomes-value collapse Hoare's lens is
    # seated for, and this module already carries one instance of it.
    if not isinstance(parsed, list) or len(parsed) >= _GH_OPEN_PRS_CAP:
        return None
    return parsed


def _open_pr_total() -> int | None:
    """GitHub's own count of open requests, asked a DIFFERENT way than the list.

    The list comes from ``pr list``; this comes from the search endpoint. A count
    taken from the same response as the list would agree with itself however
    truncated the list was, so it is a separate question on purpose. None when it
    cannot be read.
    """
    out = _gh(
        [
            "api",
            "search/issues?q=repo:{owner}/{repo}+is:pr+is:open&per_page=1",
            "--jq",
            ".total_count",
        ]
    )
    if out is None:
        return None  # both-empty: no answer and an unreadable answer both leave the total unknown, and the one caller prints "could not ask GitHub" for either
    try:
        return int(out.strip())
    except ValueError:
        return None  # both-empty: see above; the caller needs only whether the total is known, never which way it failed


def read_count_line(read: int, github_total: int | None) -> str:
    """One line saying how many the board read beside how many GitHub says are open."""
    if github_total is None:
        return (
            f"  Board read {read} open request(s); could not ask GitHub how many are open, "
            "so a missing one would not show."
        )
    if read < github_total:
        return (
            f"  Board read {read}; GitHub says {github_total} are open -- NOT ALL: "
            f"{github_total - read} request(s) are not on this board."
        )
    return f"  Board read {read}; GitHub says {github_total} are open."


"""``gh pr view --json files`` returns at most this many entries, with no
warning and no pagination. A result of exactly this length cannot be
distinguished from a truncated one."""
_GH_PR_FILES_CAP = 100


def _paginated_filenames(raw: str) -> tuple[str, ...]:
    """Filenames from ``gh api --paginate`` output.

    ``--paginate`` concatenates one JSON array per page with nothing between
    them — ``[{...}][{...}]`` — which is not a JSON document, so a plain
    ``json.loads`` raises on any PR past the first page. Decoding
    incrementally reads each array in turn and stops cleanly at the end.
    """
    dec = json.JSONDecoder()
    names: list[str] = []
    i, n = 0, len(raw)
    while i < n:
        while i < n and raw[i].isspace():
            i += 1
        if i >= n:
            break
        page, i = dec.raw_decode(raw, i)
        for entry in page if isinstance(page, list) else []:
            if isinstance(entry, dict):
                names.append(str(entry.get("filename") or ""))
    return tuple(names)


def _declared_file_count(pr: int) -> int | None:
    """gh's own count of files in the PR, or None when it cannot be read.

    The independent number the paginated walk is checked against. Kept as a
    SEPARATE request on purpose: a count taken from the same response being
    validated would agree with itself no matter how truncated it was.
    """
    out = _gh(["pr", "view", str(pr), "--json", "changedFiles"])
    if out is None:
        return None
    try:
        n = json.loads(out).get("changedFiles")
    except (json.JSONDecodeError, AttributeError):
        return None
    return n if isinstance(n, int) else None


def _changed_paths(pr: int) -> tuple[str, ...] | None:
    """Every path this PR changes, or None when the set cannot be trusted.

    ``gh pr view --json files`` SILENTLY CAPS AT 100 FILES. It does not
    paginate, does not warn, and returns a well-formed list that looks
    complete. Found 2026-08-17 on PR #412, which changes 443 files: the
    truncated list stopped inside ``docs/audit_rounds/`` and never reached
    ``src/``, so the module the PR is actually about was absent from its own
    changed-file set. Station 2 keyed its lens lookup off that set and
    reported ``0/2 lenses walked`` while two matching walks sat in the ledger
    with the correct fingerprint.

    That is the same false ACCUSATION this function's caller was repaired for
    on 2026-08-07, one layer up: the data was present and the query could not
    reach it. A station that can only fail teaches me to discount it, and a
    discounted gate is a dead gate. The earlier fix corrected the key; this
    one corrects the corpus the key is looked up in.

    ``gh api --paginate`` walks the Link headers and returns the whole set.
    The 100-length check afterwards is the belt: if pagination is ever
    unavailable or silently capped again, an exactly-100 result is
    indistinguishable from a truncation, so it is reported as
    CANNOT_CHECK rather than as a confident set. A PR with exactly 100 files
    loses nothing real -- it is downgraded from a possibly-wrong answer to an
    honestly-unknown one, which is the direction this house errs in.
    """
    repo = _gh(["repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])
    if repo:
        # No ``-q``: gh's jq filter yields NOTHING under ``--paginate`` off a
        # tty, and does it with exit code 0 — an empty success, which would
        # read here as "this PR changes no files". Parsing the JSON ourselves
        # keeps the failure mode an exception instead of a plausible zero.
        out = _gh(["api", f"repos/{repo.strip()}/pulls/{pr}/files", "--paginate"])
        if out is not None:
            paths = tuple(f for f in _paginated_filenames(out) if f)
            if paths:
                # COMPLETENESS CHECK, added during the 2026-08-17 GitHub
                # incident (~20% API error rate, per their status page).
                # Pagination walks several requests; any one failing mid-walk
                # yields a SHORT list rather than an error. A short list is not
                # a smaller answer, it is a wrong one -- and gravity is scored
                # off this set, so a partial fetch LOWERS the lens requirement
                # on the very PR whose data could not be read. The failure runs
                # in the under-demanding direction and is invisible.
                #
                # gh reports the true total separately, so compare against it.
                # Disagreement means the walk did not finish: cannot-check,
                # not a smaller PR.
                declared = _declared_file_count(pr)
                if declared is not None and len(paths) != declared:
                    return None
                return paths

    # Fall back to the capped view, but refuse to present a truncated set as
    # a complete one.
    out = _gh(["pr", "view", str(pr), "--json", "files"])
    if out is None:
        return None
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return None
    paths = tuple(f.get("path", "") for f in (data.get("files") or []))
    if len(paths) >= _GH_PR_FILES_CAP:
        return None  # may be truncated; unknown is not zero
    return paths


_JUDGE_FILES = ("src/divineos/core/build_flow.py", "src/divineos/core/council_walk.py")


def _judge_direction() -> str:
    """Which way the difference runs, because only one way is dangerous.

    The first version of the stamp said "differs from the shared one", which
    is symmetric and therefore reads as harmless. It is not symmetric. A board
    BEHIND the shared one is an older judge, and an older judge returns
    PERMISSIVE verdicts -- it is the version that reported six pieces of work
    ready when the true answer was zero. A board ahead is carrying repairs
    that simply have not landed yet, which is a different situation entirely
    and not a reason to distrust the reading.

    Filed as correction #658. The stamp I shipped an hour earlier warned about
    staleness while being itself absent from every stale branch, because I put
    the guard inside the artifact it guards. This closes the half that can be
    closed in code; the other half is the branch reaching main, which is the
    only thing that puts the guard where the stale boards are.
    """
    import subprocess

    try:
        behind = subprocess.run(
            ["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        ).returncode
    except (OSError, subprocess.SubprocessError):
        return "Which way it differs COULD NOT BE READ, so treat this verdict as unverified."
    if behind == 0:
        return (
            "It is BEHIND the shared one -- an older judge, which returns "
            "PERMISSIVE verdicts. Treat any READY here as unproven."
        )
    if behind == 1:
        return "It is AHEAD of the shared one, carrying repairs that have not landed yet."
    return "Which way it differs COULD NOT BE READ, so treat this verdict as unverified."


def _judge_version_line() -> str:
    """Say WHICH VERSION OF ITSELF produced this verdict.

    THE BOARD JUDGES BRANCHES USING WHATEVER COPY OF ITSELF IS CHECKED OUT,
    and until 2026-09-12 it never said so. Found by accident: I rebuilt a
    branch off main, and from there the board reported SIX pieces of work
    ready. Stepping back onto the branch carrying the day's repairs, the same
    twelve at the same moment reported ZERO. Two opposite verdicts, minutes
    apart, neither announcing which judge had spoken.

    That is worse than any single wrong answer, because both readings looked
    equally authoritative and I nearly reported the flattering one. A verdict
    whose value depends on where the reader is standing has to say where it
    was standing, or it is a number without units.

    Three states, as everywhere else today: a named version, a version that
    differs from the shared one (so the reading is not comparable to anyone
    else's), and could-not-tell -- which must never be silence.
    """
    import subprocess

    try:
        done = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if done.returncode != 0:
            return "  [judge] COULD NOT TELL which version of this board spoke -- git refused."
        here = done.stdout.strip()
        drift = subprocess.run(
            ["git", "diff", "--quiet", "origin/main", "--", *_JUDGE_FILES],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return (
            f"  [judge] COULD NOT TELL which version of this board spoke -- {type(exc).__name__}."
        )

    if drift.returncode == 0:
        return f"  [judge] this verdict comes from the shared version of the board ({here})."
    if drift.returncode == 1:
        return (
            f"  [judge] this verdict comes from the board as it stands on THIS branch ({here}), "
            f"which differs from the shared one. {_judge_direction()}"
        )
    return (
        f"  [judge] board version {here}; COULD NOT TELL whether it differs from the shared one, "
        "so this verdict may not be comparable with one read elsewhere."
    )


def _walk_coverage(paths: tuple[str, ...] | None) -> "Coverage":
    """Is there a CLOSED walk scoped to these files, with every lens settled?

    This is what station 2 now decides on. The count that used to decide is
    kept beside it as detail, because a number that was never the right
    question is still worth seeing while the two disagree.

    Failure to import is COULD-NOT-CHECK rather than uncovered: a board that
    reports a missing module as a missing walk is the false-accusation shape
    this same station shipped in August, and a station that can only fail
    teaches me to discount it.
    """
    try:
        return coverage_for(paths)
    except Exception as exc:  # noqa: BLE001 -- any failure here is could-not-look
        return Coverage("cannot-check", reason=f"the walk store raised: {exc}")


def _lenses_applied(paths: tuple[str, ...] | None) -> int | None:
    """Council lenses recorded against the FILES this PR changes.

    Returns 0, not None, when the ledger is readable and holds nothing --
    the difference matters and is the whole reason Status has three values.

    2026-08-07, found by dogfooding this command rather than reading it.
    The previous version searched the walk events for the BRANCH NAME. A
    council walk records an edit fingerprint -- `edit:<path>` -- and never
    a branch. Measured: 279 COUNCIL_LENS_APPLIED events in the ledger,
    zero containing any branch name. So station 2 reported `0/N lenses
    walked` for every PR, always, and could never have reported anything
    else.

    That is a false ACCUSATION rather than a false pass, and it is the
    worse direction for this house: a station that can only fail teaches
    me to discount it, and a discounted gate is a dead gate. The data was
    present and the query could not reach it -- a third state the module's
    own three-value docstring does not cover, because the ledger was
    readable AND non-empty AND still yielded nothing.

    Correct key is the changed-file set, which `collect()` already fetches
    for gravity scoring. `paths=None` means gh could not tell us what
    changed, which is genuinely CANNOT_CHECK and must not read as zero.
    """
    if paths is None:
        return None
    try:
        from divineos.core.ledger import get_events
    except _BF_ERRORS:
        return None
    try:
        rows = get_events(event_type="COUNCIL_LENS_APPLIED", limit=500, order="desc")
    except _BF_ERRORS:
        return None
    wanted = {p.replace("\\", "/") for p in paths if p}
    if not wanted:
        return 0

    # Count DISTINCT LENSES, not walk events -- the requirement is phrased
    # "needs 6 lenses" and counting events answers a different question.
    #
    # Measured before choosing: counting events gave #409 sixty-eight, of
    # which thirty-one came from a single file (.claude/settings.json)
    # that nearly every PR touches. A PR inherited a passing score for
    # brushing a high-traffic file. Distinct-lens counting collapses those
    # thirty-one to one, because they are one expert applied repeatedly to
    # a shared file, not six perspectives on this work.
    seen: set[str] = set()
    for row in rows:
        payload = row.get("payload") or {}
        fingerprint = str(payload.get("edit_fingerprint") or "")
        if not fingerprint.startswith("edit:"):
            continue
        target = fingerprint[len("edit:") :].replace("\\", "/")
        # Walks may record an absolute path; a changed-file path is
        # repo-relative. Match on suffix so both spellings land.
        if any(target.endswith(p) or p.endswith(target) for p in wanted):
            seen.add(str(payload.get("expert_name") or "").strip().lower())
    seen.discard("")
    return len(seen)


_ROUND_SCAN_LIMIT = 100_000
"""Ceiling for the station-eight round scan.

Deliberately far above any plausible round count rather than unbounded. If a
store ever exceeds it the truncation is at least reported by the scope line,
which names how many rounds were compared against -- a visible narrowing
instead of the silent one this replaces."""


def _other_seat_lenses(paths: tuple[str, ...] | None) -> dict[str, int]:
    """Distinct lenses the OTHER seat walked against these files.

    Seen, never counted -- Aria's 2026-08-29 design. A walk of hers this board
    cannot see is reported to me as "not walked", which is
    could-not-look-reading-as-not-done inside the lane that decides whether I
    thought a change through. Measured when the split was found: 290 walk
    events on this seat, 103 on hers, all 103 invisible here.

    An absent or unreadable seat yields an empty mapping, and that is the one
    place this deliberately differs from station eight. There, an unreadable
    seat forces CANNOT_CHECK, because a round I cannot see might be an audit
    that happened. Here, a walk of hers cannot change my verdict either way --
    hers never satisfy -- so an unreadable sibling costs a line of information
    rather than producing a wrong answer.
    """
    if not paths:
        return {}
    try:
        from divineos.core.sibling_audit_rounds import this_seat
        from divineos.core.sibling_council_walks import lenses_for_paths, read_other_seats_walks
    except _BF_ERRORS:
        return {}
    wanted = {p.replace("\\", "/") for p in paths if p}
    out: dict[str, int] = {}
    try:
        for seat in read_other_seats_walks(this_seat()):
            if not seat.readable:
                continue
            found = lenses_for_paths(seat, wanted)
            if found:
                out[seat.name] = len(found)
    except _BF_ERRORS:
        return {}
    return out


def _audit_store_label() -> str | None:
    """The database the rounds were actually read from, or None.

    Resolved from the SAME connection the rounds come through, never guessed
    from configuration. A label naming a store this did not query would be the
    wrong-subject error the label exists to prevent.
    """
    try:
        from divineos.core.knowledge import _get_connection

        rows = list(_get_connection().execute("PRAGMA database_list"))
    except _BF_ERRORS:
        return None
    for row in rows:
        if len(row) >= 3 and str(row[1]) == "main" and row[2]:
            return str(row[2])
    return None


def _signed_for(branch: str, pr_number: int) -> bool | None:
    """Does a round naming this request carry an external-AI CONFIRM?

    None means could not tell, and it is returned rather than False on every
    failure path: a store that will not open has not told me nobody signed.

    WHY THIS IS CHEAP ENOUGH FOR THE PER-TURN BOARD, which is the whole reason
    it belongs here rather than behind the deep flag. The anchor check costs
    about five seconds per request because it fetches and recomputes a diff.
    This is a store read over rounds already listed. The expensive question is
    whether a confirm still COVERS the content; the cheap one is whether a
    confirm EXISTS, and the cheap one was never being asked.

    Measured 2026-09-11: six open requests passed station eight on rounds that
    held no external confirm at all -- five of them held no findings whatsoever.
    The deep check caught it and the board I read every turn did not, which is
    exactly backwards.
    """
    try:
        from divineos.cli.audit_commands import _EXTERNAL_AI_ACTORS
        from divineos.core.watchmen.store import list_findings, list_rounds
    except _BF_ERRORS:
        return None

    tail = branch.rsplit("/", 1)[-1] if branch else ""
    pr_token = f"#{pr_number}" if pr_number else ""

    def _names_it(rnd: object) -> bool:
        # THE SAME PREDICATE THE STATION USES, deliberately. Three separate
        # times in the sibling function an answer came from a different corpus
        # than the question it fed, and each cure was to stop writing a
        # reasonable-looking equivalent.
        text = str(rnd)
        if pr_token and pr_token in text:
            return True
        return bool(branch and (branch in text or (tail and tail in text)))

    try:
        matches = [r for r in list_rounds(limit=_ROUND_SCAN_LIMIT) if _names_it(r)]
    except _BF_ERRORS:
        return None
    if not matches:
        # The station takes the no-round-at-all branch and never consults this.
        return None

    for rnd in matches:
        try:
            findings = list_findings(round_id=getattr(rnd, "round_id", ""), limit=200)
        except _BF_ERRORS:
            return None
        for f in findings:
            actor = (getattr(f, "actor", "") or "").lower()
            title = getattr(f, "title", "") or ""
            if actor in _EXTERNAL_AI_ACTORS and "CONFIRMS" in title:
                return True
    return False


def _audit_refs() -> tuple[tuple[str, ...] | None, str | None]:
    """Rounds visible to THIS seat, and the store they came from.

    Returns the label alongside the refs so station eight can say where it
    looked. Two stores exist in this house and neither seat sees the other's;
    an unqualified "no round found" is a true statement about one of them
    published with the scope of both.
    """
    out = _gh(["pr", "list", "--state", "open", "--limit", "1"])
    if out is None:
        return None, None  # no network -> cannot check, do not claim absent
    try:
        from divineos.core.watchmen.store import list_rounds  # type: ignore[attr-defined]
    except _BF_ERRORS:
        return None, None
    try:
        # THE ROW CAP. `list_rounds` defaults to limit=20 and this called it
        # with no argument, so station eight compared every PR against the
        # twenty most recent rounds out of three hundred and twenty-one.
        # Measured by Aria 2026-08-28 and re-measured here: default call 20,
        # explicit limit 321, table 321. A round older than the twenty newest
        # produced a confident MISS at the last gate before merge.
        #
        # THIRD INSTANCE OF THIS CLASS IN THIS FILE, and the other two are
        # written up in docstrings above: the changed-files list silently
        # capping at a hundred, and before that the lens key being wrong. Her
        # reading, which is right -- the first fix corrected the key, the
        # second corrected the corpus the key is looked up in, and this
        # narrowed that corpus twice more, once by store and once by row.
        #
        # No sentinel and no None: an explicit ceiling far above any real
        # round count, so a future store that outgrows it degrades to the
        # same visible truncation rather than a silent one, and the scope
        # line below reports the number actually compared against.
        rounds = tuple(str(r) for r in list_rounds(limit=_ROUND_SCAN_LIMIT))
    except _BF_ERRORS:
        return None, None

    # THE UNION, per Andrew 2026-08-28: share everything, stay separate. Both
    # seats' rounds are READ; neither store is written by the other.
    #
    # A PARTIAL UNION MUST NOT PASS FOR A WHOLE ONE. If a seat is present and
    # unreadable, this returns None -- CANNOT_CHECK -- rather than a confident
    # verdict over the half it managed to read. That half-answer is precisely
    # the defect being repaired here, and a union that degrades quietly to one
    # store would be the same bug wearing a friendlier name.
    #
    # A seat that is simply not on this machine is different and is NOT a
    # failure: it is a complete answer about an absent seat. Treating those
    # alike would make an ordinary single-seat checkout refuse forever, and a
    # check that always refuses gets switched off.
    parts = [f"{len(rounds)} own"]
    try:
        from divineos.core.sibling_audit_rounds import read_other_seats, this_seat

        for seat in read_other_seats(this_seat()):
            if seat.error is not None:
                return None, f"{seat.name} present but unreadable: {seat.error}"
            if seat.absent:
                parts.append(f"{seat.name} not present here")
                continue
            assert seat.rounds is not None
            rounds = rounds + seat.rounds
            parts.append(f"{len(seat.rounds)} from {seat.name}")
    except _BF_ERRORS as exc:
        return None, f"sibling round reader unavailable: {type(exc).__name__}"

    label = _audit_store_label()
    where = f"{'; '.join(parts)}; own store {label}" if label else "; ".join(parts)
    return rounds, where


def _anchor_for(branch: str, deep: bool, pr_number: int = 0) -> tuple[str, str]:
    """Whether the round covering ``branch`` still covers it by CONTENT.

    Returns the state string station eight understands plus the REASON, or
    ("not-run", "") when the caller declined to pay for it.

    The reason was computed and dropped on the floor. Station eight could then
    only render "could not be determined", which reads as a broken instrument
    and invites a shrug — while the real answer one frame below was "no
    external-AI CONFIRM in round X", an ask somebody can act on now. Eight
    open requests wore the broken-instrument costume on the strength of that
    discard. A refusal that cannot say what it could not do teaches nothing,
    and this station is the last one before a merge.

    THE COST IS WHY THIS IS OPTIONAL, and it was measured rather than
    guessed: one check runs about five seconds, because it fetches and
    recomputes the diff against the base. Across the open requests that is
    over half a minute on every turn, which is the toll-booth failure that
    already has its own repair in flight. A board nobody waits for is a board
    nobody reads.

    So the per-turn view passes deep=False and SAYS the check did not run;
    the explicit command pays. The one thing not on offer is a green station
    that silently means less than the reader thinks -- that is the defect
    this whole change removes, and reproducing it to save five seconds would
    undo the point.
    """
    if not deep or not branch:
        return "not-run", ""
    try:
        from divineos.cli.audit_commands import anchor_state_for_round
        from divineos.core.watchmen.store import list_rounds
    except _BF_ERRORS as exc:
        return "cannot-check", f"audit store not importable: {type(exc).__name__}"
    try:
        # MATCH THE SAME WAY THE STATION DOES, or this answers about a
        # different corpus than the verdict it feeds -- which is the exact
        # fault being repaired, reproduced one function down.
        #
        # Caught by running it rather than by reading it: the first version
        # matched on branch only, while the station matches PR-number OR
        # branch. Two requests whose rounds name the number and not the
        # branch came back "content check not run" WITH the deep flag on, so
        # the board reported a check it had been asked for and had silently
        # skipped.
        tail = branch.rsplit("/", 1)[-1]
        pr_token = f"#{pr_number}" if pr_number else ""

        def _names_it(rnd: object) -> bool:
            # str(rnd), NOT rnd.focus. The station matches against the round's
            # whole rendered text and matching its focus field alone is a
            # NARROWER corpus -- which is how the second version of this
            # still reported "not run" for two requests whose rounds the
            # station had already matched. Third time in one function that
            # the answer came from a different corpus than the question;
            # the cure each time was to use the identical predicate rather
            # than a reasonable-looking equivalent.
            text = str(rnd)
            if pr_token and pr_token in text:
                return True
            return bool(branch and (branch in text or (tail and tail in text)))

        matches = [r for r in list_rounds(limit=_ROUND_SCAN_LIMIT) if _names_it(r)]
    except _BF_ERRORS as exc:
        return "cannot-check", f"round scan failed: {type(exc).__name__}"
    if not matches:
        # THE OTHER SEAT'S STORE. The station matches against the UNION of
        # both seats' rounds; this function can only read mine, and
        # `anchor_state_for_round` reads my findings. So a request whose
        # round lives in Aria's store matches at the station and is
        # unreachable here.
        #
        # That is CANNOT-CHECK, not not-run: I looked and could not answer.
        # Reporting it as skipped would say I declined to check something I
        # actually failed to reach, which is the could-not-look-as-all-clear
        # shape wearing a politer word. This return is only ever surfaced
        # when the station DID match by name -- a request with no round at
        # all takes the MISSING branch and never consults this.
        return (
            "cannot-check",
            "the naming round lives in the other seat's store, which this check cannot read",
        )

    # ASK EVERY ROUND, NEWEST FIRST, AND LET A HOLDING ONE WIN. A branch
    # re-audited after moving has two rounds naming it: an old one that has
    # gone stale and a fresh one that holds. The question this station asks
    # is whether a current valid review EXISTS, so one holding round answers
    # it regardless of what sits behind it.
    #
    # My first version took only the newest naming round, which flipped a
    # correct "no longer holds" into "could not determine" the moment a newer
    # round without a confirm appeared. Taking the newest is not the same as
    # taking the one that answers.
    verdicts: list[tuple[str, str]] = []
    for rnd in matches:
        state, detail = anchor_state_for_round(getattr(rnd, "round_id", ""), branch)
        if state == "holds":
            return "holds", detail
        verdicts.append((state, detail))
    for wanted in ("stale", "unanchored"):
        for state, detail in verdicts:
            if state == wanted:
                return wanted, detail
    if verdicts:
        return "cannot-check", verdicts[0][1]
    return "cannot-check", "no round answered"


def collect(
    deep: bool = False,
) -> tuple[list[PrFlowStatus] | None, str, tuple[tuple[int, str, str | None], ...]]:
    """Station results per open request, plus the roster they were judged against.

    The roster comes back because the board has one thing to say that is not a
    station verdict: which requests claim a replacement nobody can resolve.
    Returning it beats fetching twice — two fetches can disagree, and a board
    that reports a footnote about a different set of requests than the rows
    above it is exactly the split-corpus defect station 8 already carries.
    """
    prs = _open_prs()
    if prs is None:
        return None, "GitHub unreachable — status unknown, NOT clean", ()
    audit, audit_store = _audit_refs()
    house = _house_owner()  # once per board run, not once per request
    cloud_list = _cloud_listing()  # likewise: one read of main's list per run, not one per request
    # (number, branch, body) for every open request, so station 9 can ask what
    # the OTHERS say about this one. A missing body key reads as None, which the
    # station branches on as unreadable rather than defaulting it to empty --
    # the same absence-becomes-value collapse guarded a few lines below.
    roster = tuple((int(p.get("number", 0)), p.get("headRefName", ""), p.get("body")) for p in prs)
    out: list[PrFlowStatus] = []
    for pr in prs:
        n = int(pr.get("number", 0))
        branch = pr.get("headRefName", "")
        opened_on = _opened_on(pr)  # GitHub's day, never a file's own
        paths = _changed_paths(n)
        if paths is None:
            # Knuth, from the walk: an unreachable API is not an empty diff.
            # `paths or ()` scored gravity 0, required 0 lenses, and marked the
            # council station SATISFIED -- an outage upgrading every PR to
            # needs-no-review. Absence gets its own branch, not a default.
            st = PrFlowStatus(number=n, branch=branch, gravity=-1, required_lenses=-1)
            # Asked once and unpacked. Keyword-bound on purpose: the two sides
            # of this merge each widened station 8's signature -- one with the
            # signed-off flag, one with the anchor's detail string -- and the
            # surviving parameter order interleaves them, so a starred tuple
            # would have landed anchor_detail in has_external_confirm and read
            # as a bool.
            anchor, anchor_detail = _anchor_for(branch, deep, n)
            st.stations = [
                StationResult("2-council", Status.CANNOT_CHECK, "changed files unreadable"),
                check_cold_read_station(
                    branch, _LETTERS, _OWNERS, opened_on, cloud_list, pr.get("headRefOid")
                ),
                check_scope_station(None, branch),
                check_aria_station(
                    branch,
                    _LETTERS,
                    author_of(
                        pr.get("body"),
                        branch,
                        _OWNERS,
                        opened_on,
                        cloud_list,
                        pr.get("headRefOid"),
                    ),
                ),
                check_draft_station(pr.get("isDraft")),
                check_audit_station(
                    n,
                    branch,
                    audit,
                    audit_store,
                    anchor=anchor,
                    anchor_detail=anchor_detail,
                    has_external_confirm=_signed_for(branch, n),
                ),
                check_supersession_station(n, branch, roster),
            ]
            out.append(st)
            continue
        gravity, _fired = score_pr_gravity(paths)
        # Paths, not a count: the requirement scales on files a lens can grip,
        # and the count discards exactly the information that decides it. The
        # unreachable-diff branch above already refuses to let absence read as
        # an empty diff; this is the same discipline one step in -- do not hand
        # a decision a summary when the thing itself is in hand.
        need = required_lens_count(gravity, paths)
        st = PrFlowStatus(number=n, branch=branch, gravity=gravity, required_lenses=need)
        walked = _lenses_applied(paths)
        coverage = _walk_coverage(paths)
        anchor, anchor_detail = _anchor_for(branch, deep, n)
        # The four that always ran, plus the five that never did. Andrew
        # 2026-09-07: "wire station 1, 3, 5, 6 and 9 into the board."
        earlier = [
            check_rough_draft_station(branch, paths),
            # paths, not branch: council walks are keyed by edit
            # fingerprint. See _lenses_applied for the measurement.
            check_council_station(
                branch,
                need,
                walked,
                _other_seat_lenses(paths),
                coverage=coverage,
            ),
            check_cold_read_station(
                branch, _LETTERS, _OWNERS, opened_on, cloud_list, pr.get("headRefOid")
            ),
            check_scope_station(paths, branch),
            check_build_station(paths),
            check_aria_station(
                branch,
                _LETTERS,
                author_of(
                    pr.get("body"),
                    branch,
                    _OWNERS,
                    opened_on,
                    cloud_list,
                    pr.get("headRefOid"),
                ),
            ),
            check_test_station(
                paths,
                *_dark_on_both_trees(
                    pr.get("headRefOid"),
                    head_from_house=pr_is_from_this_house(pr, house),
                ),
                not_run=_not_run_reason(pr, pr_is_from_this_house(pr, house)),
            ),
            check_more_council_station(
                branch,
                coverage.lenses if coverage.state == "covered" else walked,
                need,
                _walk_postdates_build(branch, coverage, head=pr.get("headRefOid")),
            ),
            check_draft_station(pr.get("isDraft")),
            check_audit_station(
                n,
                branch,
                audit,
                audit_store,
                anchor=anchor,
                anchor_detail=anchor_detail,
                has_external_confirm=_signed_for(branch, n),
            ),
            check_supersession_station(n, branch, roster),
        ]
        # Station 9 reads the other eight, so it is built from them rather than
        # beside them -- the difference between a board that lists stations and
        # one that adds them up.
        st.stations = [
            *earlier,
            check_merge_station(pr.get("isDraft"), pr.get("mergeable"), earlier),
        ]
        out.append(st)
    return out, "", roster


_MARK = {Status.SATISFIED: "ok  ", Status.MISSING: "MISS", Status.CANNOT_CHECK: "????"}


def _work_item_lines() -> list[str]:
    """The five stations the pull-request view has never been able to see.

    They hang off work items rather than pull requests, because by the time
    a pull request exists the building is over. Written 2026-09-07 for the
    same reason the module it reads was written: an instrument with no
    caller is the thing Andrew is angriest about, and this board is the
    caller that keeps it from being one.
    """
    from divineos.core.station_marks import (
        CANNOT_CHECK,
        MISSING,
        STATIONS,
        check_all,
        open_items,
    )

    items = open_items()
    if items is None:
        return [
            "  1-draft, 3-build, 5-test, 6-more-council, 9-merge: could not look —",
            "  the work-item store was unreadable. That is not the same as none open.",
        ]
    if not items:
        return [
            "  1-draft, 3-build, 5-test, 6-more-council, 9-merge: no work item is open,",
            "  so there is nothing yet for these five to be about.",
        ]

    lines = ["  Work items — the five stations no pull request can show:"]
    for item in items:
        results = check_all(item)
        done = sum(1 for r in results if r.state not in (MISSING, CANNOT_CHECK))
        blind = sum(1 for r in results if r.state == CANNOT_CHECK)
        blind_note = f", {blind} unreadable" if blind else ""
        lines.append(f"    {item}: {done} of {len(STATIONS)} proven{blind_note}")
        for result in results:
            if result.state != MISSING and result.state != CANNOT_CHECK:
                continue
            lead = "MISS" if result.state == MISSING else "????"
            lines.append(f"      [{lead}] {result.why}")
    return lines


def _is_draft(s: PrFlowStatus) -> bool:
    return any(r.station == "7-draft" and r.status is Status.SATISFIED for r in s.stations)


def render(
    statuses: list[PrFlowStatus],
    roster: tuple[tuple[int, str, str | None], ...] = (),
) -> str:
    """Report in-flight state in in-flight grammar.

    Andrew 2026-08-05: *"13 PRs arent sitting there.. 13 DRAFTS are lol that
    is why its perfectly fine.. theres no red marks they can be edited and
    repushed after the proper build flow"*

    This line used to read "0/15 PRs have every CHECKED station proven",
    which is failure grammar for the healthy case. I read it and wrote
    "stalled" and "parked" about fifteen drafts doing exactly what drafts do.
    A draft with stations pending is the flow WORKING -- pending is what
    draft means. The case that warrants alarm is a PR marked
    ready-for-review whose stations are not proven, and check_draft_station
    already separates the two; only this summary threw the distinction away.
    """
    lines = ["", "=== BUILD-FLOW STATUS — open PRs ===", ""]
    ready = 0
    in_flight = 0
    attention: list[int] = []
    for s in sorted(statuses, key=lambda x: x.number):
        if s.mergeable:
            flag = "READY — every checked station proven"
            ready += 1
        elif _is_draft(s):
            flag = f"in flight — {len(s.blocking)} station(s) still ahead of it"
            in_flight += 1
        else:
            flag = f"ATTENTION — marked ready for review, {len(s.blocking)} station(s) unproven"
            attention.append(s.number)
        lines.append(f"  #{s.number}  {s.branch}")
        lines.append(f"      gravity {s.gravity}, needs {s.required_lenses} lenses — {flag}")
        for r in sorted(s.stations, key=lambda r: r.station):
            lines.append(f"      [{_MARK[r.status]}] {r.station:<12} {r.detail}")
        lines.append("")
    lines.append(
        f"  {ready} ready, {in_flight} in flight, {len(attention)} needing attention"
        f" (of {len(statuses)})."
    )
    lines.append(read_count_line(len(statuses), _open_pr_total()))
    if attention:
        lines.append(f"  Needing attention: {', '.join(f'#{n}' for n in attention)}")
    else:
        lines.append("  Nothing is off-track. Drafts with stations ahead of them are drafts.")
    # BOTH SEATS' STATIONS, named together after the merge of 2026-09-21.
    #
    # This branch had replaced 4-aria with 4-cold-read, on the reasoning that
    # the station had stopped being about Aria and become about whichever seat
    # did not write the branch. Main meanwhile kept 4-aria and taught it to ask
    # who the author is, and added 3-scope and 9-superseded beside it.
    #
    # Neither line was wrong; they were answering different questions, and both
    # stations exist in the merged module with their own callers and tests. So
    # the board runs all of them and this line names all of them. Dropping
    # either side's list would have left a station running and unnamed, which
    # is the same fault the deleted comment was written to record.
    lines.append(_judge_version_line())
    lines.append(
        "  Checked: 2-council, 3-scope, 4-aria, 4-cold-read, 7-draft, 8-audit, 9-superseded."
    )
    lines.append("  NOT checked: 1-draft, 3-build, 5-test, 6-more-council, 9-merge.")
    vague = unresolved_supersession_claims(roster)
    if vague:
        named = ", ".join(f"#{n}" for n in vague)
        lines.append(f"  [????] replacement claims  {named} say they replace something, in prose")
        lines.append("         this cannot resolve. Open a 'Supersedes: #<n>' line on them, or")
        lines.append("         read them — station 9 will not guess which branch they mean.")
    lines.extend(_work_item_lines())
    lines.append("")
    lines.append("  Stations advance on artifacts. Station 4 needs a reply FROM Aria,")
    lines.append("  not a letter from me — an artifact I can produce alone proves only")
    lines.append("  that I spoke. '????' is not a pass; it means the check could not run.")
    lines.append("")
    lines.extend(_outside_the_flow_lines({f"origin/{s.branch}" for s in statuses}))

    # WHOSE RULES SAID SO. Every verdict above is this checkout's copy of the
    # station code talking, and until now the page read as if it were the
    # repository's. Aria and I have each reported a board reading to the other
    # from different trees more than once; both readings were honest and they
    # were about different rulebooks.
    prov_status, prov_detail = judging_code_provenance()
    lines.append(f"  [{_MARK[prov_status]}] whose rules  {prov_detail}")
    lines.append("")
    return "\n".join(lines)


# Substrate branches are archives and are SUPPOSED to sit there; counting them
# as unfinished work makes the estate look worse than it is and trains the
# reader to ignore the number.
#
# CLASSIFIED BY CONTENT, NOT BY NAME. The first version keyed on the branch
# name and immediately mis-sorted a branch called `aria/substrate` into
# "carrying unlanded work" with 453 files, because the word sat in the wrong
# position. A name is a claim about a branch; its files are the branch. Names
# lie by accident, which is the whole subject of this day's work.
_CODE_PREFIXES = ("src/", "tests/", "scripts/", ".claude/")


def classify_branch(unlanded: list[str]) -> tuple[str, int]:
    """What a branch is, from the files of its that main does not have.

    Returns the verdict and the count of unlanded CODE files: ``landed``
    (nothing of it is missing from main), ``substrate`` (things are missing
    but none of them is code — an archive), or ``carrying`` (real unlanded
    code, a decision somebody owes).

    EXTRACTED SO IT CAN BE CHECKED WITHOUT A REMOTE (council-b02b23372ca0).
    The rule lived inside the git-shelling loop, so the only way to exercise
    it was to run the whole board against a live remote — untestable by
    construction, and exactly where a wrong rule hides. It already misfired
    once, sorting an archive into unfinished work because it keyed on the
    branch NAME, and I caught that by eye. Catching a thing by eye is not a
    mechanism; the next drift would be a slightly different count nobody
    queries.

    Names lie by accident. Files do not.
    """
    if not unlanded:
        return "landed", 0
    code = [p for p in unlanded if p.startswith(_CODE_PREFIXES)]
    if not code:
        return "substrate", 0
    return "carrying", len(code)


def _outside_the_flow_lines(in_flow: set[str]) -> list[str]:
    """Branches on the remote with no open request — the work nobody can see.

    WHY THIS EXISTS (council-27a00feec90a). The board above reports open
    requests and says nothing about everything else, so the instrument the
    house uses to see its own work has been blind to roughly four fifths of
    it. That is why Andrew says seventy branches and the board says twelve.
    Deming: a queue nobody can see cannot be drained, and no amount of
    inspection substitutes for the system being able to observe itself.

    Feathers: for branches nobody remembers writing, the first artifact is
    not a plan, it is a record of what each one currently holds. The
    dangerous failure is not the branch that breaks loudly; it is the one
    that quietly stops existing while nobody was watching that shelf.

    EVERY LINE CARRIES A VERDICT, NOT A NAME (Dekker). The predictable drift
    is this becoming a wall of names, each addition reasonable, growing past
    the point of being read until its presence is indistinguishable from its
    absence -- the pile itself moved one level up. A name is scrolled past. A
    verdict is something a reader can disagree with.

    Computed from refs already fetched, so it costs no network. A listing
    slow enough to skip is a listing that stops being run.
    """
    import subprocess

    def _git(*args: str) -> str:
        try:
            out = subprocess.run(
                ["git", *args], capture_output=True, text=True, timeout=30, check=False
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise RuntimeError(str(exc)) from exc
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip() or f"git {' '.join(args)} failed")
        return out.stdout

    header = ["=== OUTSIDE THE FLOW — branches with no open request ===", ""]
    try:
        refs = [
            r.strip()
            for r in _git(
                "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin"
            ).splitlines()
            if r.strip() not in ("origin", "origin/HEAD", "origin/main")
        ]
    except RuntimeError as exc:
        # SAY IT COULD NOT LOOK. Reporting an empty estate because git failed
        # is the could-not-see / this-is-fine collapse the whole surface exists
        # to prevent.
        return header + [
            f"  COULD NOT LOOK: {exc}",
            "  This is NOT 'no branches outside the flow'. The check did not run.",
            "",
        ]

    outside = [r for r in refs if r not in in_flow]
    if not outside:
        return header + ["  Nothing outside the flow. Every branch has an open request.", ""]

    landed: list[str] = []
    substrate: list[str] = []
    carrying: list[tuple[int, str]] = []
    unreadable: list[str] = []

    for ref in sorted(outside):
        try:
            changed = [
                p
                for p in _git("diff", "--name-only", f"origin/main...{ref}").splitlines()
                if p.strip()
            ]
            unlanded = [
                p
                for p in changed
                if _git("diff", "--name-only", "origin/main", ref, "--", p).strip()
            ]
        except RuntimeError:
            # An orphan branch has no merge base and cannot be compared. Named
            # rather than silently dropped -- a branch that vanishes from the
            # listing is the failure this listing is for.
            unreadable.append(ref)
            continue
        verdict, code_count = classify_branch(unlanded)
        if verdict == "landed":
            landed.append(ref)
        elif verdict == "substrate":
            substrate.append(f"{ref}  ({len(unlanded)} file(s), none of it code)")
        else:
            carrying.append((code_count, ref))

    lines = list(header)
    if carrying:
        lines.append(f"  CARRYING UNLANDED WORK ({len(carrying)}) — real decisions, not clutter:")
        for count, ref in sorted(carrying, reverse=True):
            lines.append(f"    {count:>3} code file(s) unlanded   {ref}")
        lines.append("")
    if landed:
        lines.append(f"  ALREADY IN MAIN ({len(landed)}) — nothing of theirs is missing:")
        for ref in landed:
            lines.append(f"      {ref}")
        lines.append("")
    if substrate:
        lines.append(f"  SUBSTRATE ({len(substrate)}) — archives, meant to sit here:")
        for ref in substrate:
            lines.append(f"      {ref}")
        lines.append("")
    if unreadable:
        lines.append(f"  COULD NOT COMPARE ({len(unreadable)}) — no merge base, judge by hand:")
        for ref in unreadable:
            lines.append(f"      {ref}")
        lines.append("")
    lines.append("  A branch here is outside the flow entirely — no request, no stations,")
    lines.append("  nobody reviewing it. 'Already in main' is the only line that means")
    lines.append("  retireable, and even then check what it carries besides code.")
    lines.append("")
    return lines


def register(cli: click.Group) -> None:
    @cli.group("build-flow")
    def build_flow_cmd() -> None:
        """Build-flow station status for open PRs (docs/build_flow.md)."""

    @build_flow_cmd.command("status")
    @click.option("--print-fingerprint", is_flag=True, help="Emit only the delta digest.")
    @click.option(
        "--deep",
        is_flag=True,
        help=(
            "Also check whether each audit round still COVERS its branch by "
            "content, not just names it. Costs about five seconds per open "
            "request; the per-turn board skips it and says so."
        ),
    )
    def status_cmd(print_fingerprint: bool, deep: bool) -> None:
        statuses, err, roster = collect(deep=deep)
        if statuses is None:
            click.echo(f"[build-flow] {err}")
            raise SystemExit(2)
        if print_fingerprint:
            click.echo(fingerprint(statuses))
            return
        click.echo(render(statuses, roster))
