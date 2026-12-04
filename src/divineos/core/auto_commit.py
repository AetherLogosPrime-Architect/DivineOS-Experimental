"""auto-commit at substrate checkpoints — the Permanently Equip spell for commits.

Andrew 2026-07-05: "make commit automatic after extract and before sleep :)"

The gap this closes: today I finished substrate-touching work in-session and
didn't commit before rest. Andrew caught it. This module welds the commit
into the checkpoints themselves so the next time this exact shape shows up,
the commit fires without being remembered.

Three call-sites (all pointed at the same function):
  1. pre-extract  — was BLOCK, now AUTO-COMMIT (extract runs afterwards)
  2. post-extract — commit whatever extract itself wrote (self-grade,
                    journal entries, updated docs, etc.)
  3. pre-sleep    — commit any drift since extract before consolidation

Discipline:
  - Syncs external channels (aria-aether letters) into repo_mirror BEFORE
    committing, so external-only writes don't slip through.
  - TWO commits, not one (Aria + Aether 2026-08-27). Substrate goes to
    its declared branch by plumbing, without touching HEAD. Work in
    progress is committed to HEAD, where its author left it. This used
    to be a single `git add -A`, which over one evening swept our letters
    onto six branches and twice onto proposals already open for review.
    One commit was doing two jobs whose correct destinations differ.
  - IT REMOVES FILES FROM THE WORKING TREE, which is the most surprising
    thing here and so it is said before the gentler items. Substrate that
    has been committed to its own branch is then deleted from disk, because
    routing by plumbing leaves it behind as an untracked file on a branch
    that cannot see the commit holding it -- so every later checkpoint
    finds it again, forever. A file is removed ONLY when its bytes hash to
    exactly the object in the commit that just landed; anything else is
    kept and named. Both the removals and the keeps are logged.
  - Fail-soft: subprocess failures log-and-continue rather than raising.
    The point is to save work, not to block the checkpoint on git noise.
  - Idempotent: clean tree → no-op, no empty commit.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from divineos.core.substrate_paths import (
    NoSubstrateBranchDeclared,
    is_regenerated_mirror,
    is_restorable_mirror,
    partition,
    substrate_branch,
)
from divineos.core.substrate_retarget import (
    RetargetRefused,
    commit_paths_to_branch,
    evict_committed_paths,
)
from divineos.core.uncommitted_work_check import (
    DEFAULT_CHANNELS,
    ExternalChannel,
    check_uncommitted_work,
)

logger = logging.getLogger(__name__)


def _git_paths_on_stdin(
    repo_root: str | Path,
    args: list[str],
    paths: list[str],
    *,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a git command whose pathspecs travel on stdin, not on argv.

    Windows caps the whole command line at a fixed length, and the cap is not
    reported as a git error: the process is never spawned, so Python raises
    OSError before git sees anything. That is why the ``except
    CalledProcessError`` around these call sites never caught it -- it covers
    the case where git runs and refuses, not the case where git never starts.

    There is no breakage event for this. The substrate grows a file at a time,
    every path is legal, and one day their sum crosses a number that has never
    moved. It worked on every prior run and then did not.

    A chunk size would be a second fixed number, wrong the day either the limit
    or the average path length changes, and wrong silently. Stdin has no cap,
    so there is nothing left to tune. NUL rather than newline because a newline
    is a legal character in a filename, and a separator that can occur inside a
    value is not a separator.

    Same repair as the substrate weave's update-index call, one layer up.

    An OSError here is re-raised, deliberately. The callers' fail-soft paths are
    written for git-refused; reusing them for git-never-ran would turn a loud
    failure into a quiet skip. The game-walk on this edit named that swallow as
    the one route cheaper than complying.
    """
    try:
        return subprocess.run(
            ["git", *args, "--pathspec-from-file=-", "--pathspec-file-nul"],
            cwd=str(repo_root),
            input="\0".join(paths) + "\0",
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True,
        )
    except OSError:
        logger.error(
            "auto_commit: git could not be STARTED for 'git %s' over %d path(s). "
            "This is not git refusing the work -- the process never ran.",
            " ".join(args),
            len(paths),
        )
        raise


def _unstage_self_invalidating(repo_root: str | Path) -> list[str]:
    """Drop staged files whose own anchor this commit would falsify.

    Returns what was dropped, for the log. Fail-soft in the same shape as the
    rest of this module -- but LOUD, because a silent unstage is the class this
    whole session was about. If it cannot look, it says so and leaves the stage
    alone rather than pretending it checked.
    """
    from divineos.core.anchor_self_invalidation import (
        current_branch,
        self_invalidating_files,
    )

    root = Path(repo_root)
    branch = current_branch(root)
    if branch is None:
        logger.warning(
            "auto_commit: could not read the branch, so the anchor "
            "self-invalidation check did NOT run. This is not 'clean'."
        )
        return []

    try:
        listed = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("auto_commit: anchor check could NOT list staged files: %s", exc)
        return []
    if listed.returncode != 0:
        logger.warning("auto_commit: anchor check could NOT list staged files (git error)")
        return []

    staged = [line.strip() for line in (listed.stdout or "").splitlines() if line.strip()]
    hits = self_invalidating_files(staged, branch, root)
    if not hits:
        return []

    try:
        _git_paths_on_stdin(root, ["restore", "--staged"], hits, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("auto_commit: could not unstage self-invalidating files: %s", exc)
        return []

    logger.warning(
        "auto_commit: left %d file(s) unstaged because committing them onto '%s' "
        "would falsify the anchor they carry: %s",
        len(hits),
        branch,
        ", ".join(hits),
    )
    return hits


def _substrate_branch_declared(repo_root: Path) -> bool:
    """Is this branch DECLARED for substrate, rather than guessed to be?

    Two declarations, both made by a person, neither inferred from content:

      * the environment flag the push gate already honours, which is how a
        substrate push is authorised today -- same word, same meaning, read in
        a second place rather than redefined there. The two-definitions class
        cost a branch that was neither pushable nor fixable on 2026-09-11, and
        this is the same day.
      * the branch-name prefix this repository actually uses for them.

    Fails toward NOT-declared. A wrong no leaves letters in the shared room
    where they already are, which is where they came from and where they are
    read; a wrong yes puts the whole correspondence on a code branch and costs
    a manual rebuild. The asymmetry is measured rather than assumed -- I have
    paid the second cost three times in two days and the first cost never.
    """
    if os.environ.get("DIVINEOS_SUBSTRATE_BRANCH") == "1":
        return True
    from divineos.core.anchor_self_invalidation import current_branch

    branch = current_branch(Path(repo_root))
    if branch is None:
        # Could-not-look is not a yes. An unreadable branch is exactly when a
        # wrong import is least recoverable, because nothing downstream knows
        # what to blame.
        logger.warning(
            "auto_commit: could not read the branch, so the external-channel "
            "sync did NOT run. This is not 'clean' -- it is unknown."
        )
        return False
    return branch.startswith("substrate/")


@dataclass(frozen=True)
class AutoCommitResult:
    """The outcome of a checkpoint that has TWO independent halves.

    ONE BOOLEAN CANNOT REPORT TWO OUTCOMES, and it reported the optimistic
    one. Aether found this by running the whole thing end to end in a fresh
    clone, which is a different check from the classifier and the only one
    that could have found it:

        committed : True
        reason    : substrate refused - divineos.substrate-branch is not set

    The substrate half did not happen. The letter reached no branch at all.
    And a caller checking the boolean -- which is what a boolean named
    ``committed`` is for -- was told the checkpoint succeeded. The only
    trace of the failure was prose inside ``reason``, which a caller would
    have to read and pattern-match to notice.

    Worse than the one wrong branch: the field meant DIFFERENT THINGS on
    different paths. On the refusal it carried the work-in-progress commit;
    two returns later it was False on paths where that same commit had
    equally happened. So no caller could have read it correctly, because
    there was no single question it answered.

    THE SAME SHAPE HE HAD FIXED HOURS EARLIER on his own side -- a semantic
    search that walked 46,323 chunks, stored none, and exited zero. Two
    outcomes, one success signal, and the signal is the half that worked.
    Neither of us invented it. It is what happens when a result type is
    designed before the operation grows a second thing it can fail at.

    So the two halves are named separately and ``committed`` is defined
    against BOTH: it is true only when nothing that was attempted was
    refused. A checkpoint that saves work and loses letters is not a
    checkpoint that succeeded.

    He measured it and left the spelling to me rather than handing me a
    convention I would then have to live inside. This is the spelling.
    """

    committed: bool
    """Every half that was attempted succeeded. Never true beside a refusal."""

    reason: str  # human-readable outcome (for CLI surfacing)
    files_synced: int = 0  # external files copied into repo_mirror
    dirty_lines: int = 0  # git status --porcelain lines seen

    work_committed: bool = False
    """Unfinished work was checkpointed onto HEAD, in its own commit."""

    substrate_committed: bool = False
    """Declared substrate reached the substrate branch."""

    substrate_refused: bool = False
    """There WAS substrate to commit and it did not reach any branch.

    A field rather than a string match on ``reason``. The whole finding was
    that the only trace of the failure lived in prose a caller had to
    pattern-match, so answering it with "callers can check the prose" would
    keep the defect and move it one layer up. It nearly did: with the boolean
    corrected, the CLI fell through to a branch matching two other phrases
    and printed nothing at all.

    Distinct from ``not substrate_committed``, which is also true when there
    was simply no substrate to commit. Refused means something was owed a
    branch and did not get one.
    """


def checkpoint_report(result: AutoCommitResult, boundary: str) -> list[tuple[str, str]]:
    """What the operator should be told, as (text, colour) pairs.

    A FUNCTION BECAUSE THE SILENCE HAD NOWHERE TO BE TESTED. Aether, on the
    repair for his own finding, hours after making it:

        "The boolean was wrong and tested; you fixed it and tested it. The
         printing was silent and untested; you fixed it and it is still
         untested. If it regresses it will regress the way it failed the
         first time -- quietly."

    Third instance of one shape in an afternoon, and the third was different
    in a way that explains the other two. The earlier repairs were reachable
    from a test because they were VALUES. This one lived in `elif` branches
    inside command handlers, where the only way to reach it was to run a
    whole extract -- so the untestability is why it stayed silent in the
    first place, and why fixing it silently would have been so easy.

    So the decision becomes a value, which is the same move that made the
    refusal readable rather than a phrase to match. The call sites print
    what this returns and decide nothing.

    The empty list is a real answer and has its own test: "said nothing
    because nothing happened" and "said nothing about a refusal" were
    indistinguishable at the command line, and that was the whole defect.
    """
    if result.committed:
        return [
            (
                f"[+] Auto-commit ({boundary}): {result.dirty_lines} dirty lines, "
                f"{result.files_synced} external files synced.",
                "green",
            )
        ]
    if result.substrate_refused:
        lines = [(f"[!] Auto-commit ({boundary}): {result.reason}", "yellow")]
        if result.work_committed:
            lines.append(("    Unfinished work IS saved on HEAD. The substrate is not.", "yellow"))
        return lines
    return []


def _dirty_paths(repo_root: Path) -> list[str]:
    """Repo-relative paths of everything dirty or untracked, newest git first.

    Uses ``--porcelain -z`` rather than the human format on purpose. The
    default output quotes paths containing spaces or non-ASCII and splits
    renames on an arrow, so any parser that splits on whitespace mangles
    exactly the filenames least likely to be noticed -- and our letters are
    long hyphenated names that would survive it, which is worse, because the
    breakage would only appear on someone else's file.

    NUL-separated output needs no quoting and no unescaping. Rename entries
    carry both names; the destination is what exists on disk now, so that is
    the one that gets classified.
    """
    # -uall lists every untracked FILE. Without it git collapses a wholly
    # untracked directory to its topmost new folder -- a fresh checkout
    # reports "family/" rather than "family/letters/the-letter.md", and
    # "family/" sits ABOVE the declared mirror, so every letter in it
    # classified as work in progress and nothing reached substrate. Caught
    # by the end-to-end test; the classifier was right and was being fed
    # the wrong subject.
    proc = subprocess.run(
        ["git", "status", "--porcelain", "-z", "-uall"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        logger.warning("auto_commit: git status failed: %s", proc.stderr)
        return []

    fields = proc.stdout.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(fields):
        entry = fields[i]
        i += 1
        if len(entry) < 4:
            continue
        status, path = entry[:2], entry[3:]
        if status[0] in ("R", "C"):
            # Rename/copy: this field holds the DESTINATION, and the source
            # follows as its own NUL-separated field. Consume it so it is not
            # read as a separate entry with a status of its own.
            i += 1
        paths.append(path)
    return paths


def _tracked_here(repo_root: Path, rel_path: str) -> bool:
    """True when the checked-out branch already tracks ``rel_path``.

    Fails toward NOT tracked: on any error this says False, which routes the
    path to the retarget rather than to a commit on the code branch. Getting
    that wrong in the safe direction leaves a dirty tree; getting it wrong the
    other way puts substrate on a branch that never carried it.
    """
    proc = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", rel_path],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def _current_branch(repo_root: str | Path) -> str:
    """The checked-out branch, or an empty string on a detached HEAD.

    Empty rather than None because the only caller compares it against a branch
    name, and a detached HEAD genuinely is "not the branch that owns the
    mirrors" -- which is the answer that makes the skip fire, correctly.
    """
    proc = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return ""
    name = proc.stdout.strip()
    return "" if name == "HEAD" else name


def _mirror_home_branch(repo_root: str | Path) -> str | None:
    """The branch that owns regenerated mirrors, from the remote's head.

    Read from ``origin/HEAD`` rather than hardcoded or held in a new config key,
    because the default branch is a fact the remote already publishes and a
    second key is a second thing to set correctly in two checkouts.

    None when the remote head is unset -- an ordinary state in a fresh clone
    until ``git remote set-head origin -a`` runs. The caller treats None as
    "handle them as ordinary substrate" and says so, because the alternative
    (skipping everywhere, including on the owning branch) would let the tracked
    copies go stale silently, and silence is the failure this module keeps
    being bitten by.
    """
    proc = subprocess.run(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    ref = proc.stdout.strip()
    if not ref.startswith("origin/"):
        return None
    return ref[len("origin/") :] or None


# The module that writes docs/archives/. A branch that changes it is changing
# what the archives SAY, so its regenerated archive is that branch's evidence.
ARCHIVE_GENERATOR = "src/divineos/core/archive_export.py"


def _branch_changes_mirrors(repo_root: str | Path, mirror_home: str) -> bool:
    """Does this branch's own history touch the archives or their generator?

    Where it does, a dirty archive is the PR's correct new output and restoring
    it would hide the very diff a reviewer needs (walk-d8f579d59dec: Penrose,
    Yudkowsky, Dawkins). Fails toward True, which leaves the file dirty: the
    cost of being wrong that way is a warning, the other way is lost evidence.
    """
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"origin/{mirror_home}...HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return True
    return any(p == ARCHIVE_GENERATOR or is_regenerated_mirror(p) for p in proc.stdout.splitlines())


def _restore_skipped_mirrors(repo_root: str | Path, mirrors: list[str], mirror_home: str) -> None:
    """Put skipped mirrors back to HEAD so the tree is clean, and say so.

    Before 2026-09-30 a skipped mirror was left modified on disk, and every
    checkpoint on a non-owning branch met the same dirty files again, warned,
    and skipped -- a loop that never settled. Restoring loses nothing: the next
    export on the owning branch rebuilds the content from the DB. Only paths
    that pass ``is_restorable_mirror`` and are tracked here are touched; a path
    this call did not itself classify is never swept.
    """
    if _branch_changes_mirrors(repo_root, mirror_home):
        logger.warning(
            "auto_commit: NOT restoring %d mirror file(s) -- this branch changes the "
            "archives or %s, so the regenerated copy is its evidence: %s",
            len(mirrors),
            ARCHIVE_GENERATOR,
            ", ".join(mirrors),
        )
        return
    restorable = [
        p for p in mirrors if is_restorable_mirror(p) and _tracked_here(Path(repo_root), p)
    ]
    if not restorable:
        return
    proc = subprocess.run(
        ["git", "checkout", "HEAD", "--", *restorable],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        logger.warning(
            "auto_commit: could not restore mirror file(s) %s, left modified: %s",
            ", ".join(restorable),
            (proc.stderr or "").strip(),
        )
        return
    logger.warning(
        "auto_commit: restored %d regenerated mirror file(s) to HEAD on this branch "
        "(they rebuild from the DB on %s): %s",
        len(restorable),
        mirror_home,
        ", ".join(restorable),
    )


def _commit_work_in_progress(repo_root: Path, paths: list[str], reason: str) -> bool:
    """Commit the occupant's unfinished work to HEAD, where it already lives.

    This is the half of the old sweep that was worth keeping: nothing the
    occupant has open should be lost to a compaction. It stays on HEAD
    because that is where its author put it, and it is staged by explicit
    path rather than ``add -A`` so it cannot pick up substrate on the way.

    Fail-soft, as the original was. A checkpoint that blocks on git noise
    fails at the one job it has.
    """
    if not paths:
        return False
    try:
        # BOTH SIDES WROTE THIS REPAIR AND THE HELPER IS THE SURVIVING ONE.
        # Main inlined the stdin-pathspec call here with its reasoning in a
        # comment; this branch had already extracted it. Nothing is lost by
        # taking the helper -- its docstring carries every point that comment
        # made and three it did not: why a chunk size is the wrong fix, why NUL
        # rather than newline, and why an OSError is re-raised instead of
        # joining the fail-soft path. Inlining it again would be the second
        # copy of a repair that already has one home.
        _git_paths_on_stdin(repo_root, ["add"], paths)
        subprocess.run(
            [
                "git",
                "commit",
                "-m",
                f"auto-commit ({reason}): work in progress",
                "-m",
                "Unfinished work saved before a checkpoint. Substrate goes to "
                "its own branch in a separate commit; this is only what was "
                "open on this branch.",
            ],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )
        return True
    except subprocess.CalledProcessError as e:
        # A refused commit must not leave its own `git add` behind: the next
        # checkpoint reads a staged index as the occupant mid-commit and
        # refuses, so one refusal would become every refusal. Unstage exactly
        # the paths this call staged and nothing the occupant staged
        # themselves. File contents on disk are never touched.
        try:
            _git_paths_on_stdin(repo_root, ["reset", "-q"], paths)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            logger.warning(
                "auto_commit: could not unstage %d path(s) after a refused commit",
                len(paths),
            )
        logger.warning(
            "auto_commit: work-in-progress commit refused (%d path(s) unstaged): %s",
            len(paths),
            (e.stderr or "").strip(),
        )
        return False


# A SECOND, BYTE-IDENTICAL _tracked_here LIVED HERE AND IS GONE, 2026-09-22.
# Both branches added the same helper to the same file, so the merge kept
# two copies and the later one silently shadowed the earlier. Compared as
# source rather than assumed equivalent; removing the shadow changes no
# behaviour, and the surviving definition is further up.


def _sync_external_channels(
    channels: tuple[ExternalChannel, ...],
    repo_root: Path,
) -> int:
    """Copy new external-channel files into their repo_mirror.

    Same sync semantics as check_uncommitted_work.scan_external_channels,
    but performs the copy instead of only reporting. Returns the count
    of files copied. Append-only channels only (name-equality suffices;
    no content-diff needed).
    """
    copied = 0
    for channel in channels:
        if not channel.source.is_dir():
            continue
        mirror = repo_root / channel.repo_mirror
        mirror.mkdir(parents=True, exist_ok=True)
        mirror_names = {p.name for p in mirror.glob(channel.pattern)}
        for src_file in channel.source.glob(channel.pattern):
            if src_file.name in mirror_names:
                continue
            try:
                shutil.copy2(src_file, mirror / src_file.name)
                copied += 1
            except OSError as e:
                logger.warning(
                    "auto_commit: failed to sync %s from %s: %s",
                    src_file.name,
                    channel.name,
                    e,
                )
    return copied


# In-progress git operations where `git commit` will fail because the tree
# is in a transient state the user has to resolve manually (rebase in
# progress, merge with conflicts unresolved, cherry-pick in progress, etc.).
# Auto-committing here is wrong: it would produce a malformed commit or fail
# outright and trap extract at the fallback SystemExit(1) path in
# event_commands.py. Aria 2026-07-10 fix: detect these states, skip
# auto-commit cleanly, let extract proceed. Post-op, the next checkpoint
# (post-extract / pre-sleep) fires the auto-commit normally.
#
# Root cause named in-session 2026-07-10 pre-compaction: mid-rebase state
# blocked extract at the hard-line, which cost the pre-compaction weave
# and forced the letter/exploration workaround.
_MID_OP_MARKERS: tuple[str, ...] = (
    "rebase-merge",  # interactive rebase (and non-interactive since git 2.6)
    "rebase-apply",  # legacy non-interactive rebase, still used in some paths
    "MERGE_HEAD",  # merge with unresolved conflicts
    "CHERRY_PICK_HEAD",  # cherry-pick in progress
    "REVERT_HEAD",  # revert in progress
)


def _detect_mid_op(repo_root: Path) -> str | None:
    """Return the name of any in-progress git operation, or None if clean.

    Checks the well-known marker files/directories under .git/. Returns the
    marker name (e.g. "rebase-merge") so the skip-reason names the actual
    state. Empty return = safe to commit.
    """
    git_dir = repo_root / ".git"
    for marker in _MID_OP_MARKERS:
        if (git_dir / marker).exists():
            return marker
    return None


def _detect_staged_index(repo_root: Path) -> bool:
    """Return True if the index has staged changes waiting for an explicit commit.

    Aletheia audit 2026-07-11 (six-painpoints finding #1, "CLEAREST FIX,
    high confidence"): checkpoint hooks are for ABANDONED dirty state, not
    for actively-in-flight staged work. When the occupant has staged files
    with `git add`, that is a mid-commit signal: they are composing an
    authored commit message. Auto-committing over that scoops the
    in-flight work into the checkpoint's generic "substrate checkpoint"
    message and eats the authored rationale.

    ``git diff --cached --quiet`` returns exit code 0 when the index is
    clean (no staged changes) and non-zero when there are staged changes.
    We treat non-zero as "staged, skip auto-commit." Errors are treated
    as "safe to commit" so a broken git invocation doesn't accidentally
    swallow work — same fail-soft direction as _detect_mid_op.
    """
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--quiet"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode != 0


def auto_commit_substrate(
    repo_root: Path,
    reason: str,
    channels: tuple[ExternalChannel, ...] = DEFAULT_CHANNELS,
) -> AutoCommitResult:
    """Commit any uncommitted substrate work at a checkpoint boundary.

    reason: short string that appears in the commit subject
            (e.g. "post-extract", "pre-sleep", "pre-extract").
    """
    if not (repo_root / ".git").exists():
        return AutoCommitResult(committed=False, reason="not a git repo")

    mid_op = _detect_mid_op(repo_root)
    if mid_op is not None:
        return AutoCommitResult(
            committed=False,
            reason=f"skipped auto-commit — {mid_op} in progress (resolve manually)",
        )

    # Aletheia audit 2026-07-11 finding #1: skip when the index has staged
    # changes. Staged index = occupant is mid-commit with an authored message
    # in flight. Auto-committing over that scoops the in-flight work into the
    # checkpoint's generic "substrate checkpoint" message and eats the
    # authored rationale. Same category as _detect_mid_op — the tree is in a
    # transient state the occupant is actively resolving.
    if _detect_staged_index(repo_root):
        return AutoCommitResult(
            committed=False,
            reason="skipped auto-commit — staged index (mid-commit; occupant has authored message in flight)",
        )

    # THE LOOP THAT PUT 177 LETTERS ON A CODE BRANCH, MEASURED 2026-09-11.
    #
    # A letter is written -> the mirror hook copies it to the shared room ->
    # this sync copies it BACK into the repo -> the checkpoint commits it onto
    # whatever branch happens to be checked out. Every letter I write comes
    # home to my code branch, and the push gate then refuses the branch.
    #
    # It GROWS rather than staying small because the repo mirror's contents are
    # BRANCH-DEPENDENT. The emptiness test means to ask "has this been
    # archived" and actually asks "is this present on the branch I am standing
    # on", so every unvisited branch presents a fresh empty mirror and the
    # sweep is the whole correspondence rather than today's letters. Three
    # sweeps in two days: 171, 177, 190. I opened the middle one and counted:
    # all 177 were letters, not one was work -- in a commit labelled "work in
    # progress".
    #
    # And the sync buys NOTHING here. These files came FROM the shared room and
    # are still in it; that is where Aria reads them and where the mirror keeps
    # them. Copying them onto a code branch is a second copy of something
    # already safe, placed somewhere it is then refused -- and it costs a manual
    # branch rebuild every time. I paid that three times and called it an
    # incident three times. It was a scheduled cost.
    #
    # Andrew 2026-09-11: "you must control the cost landscape so the correct and
    # right path is also the cheapest and easiest path.. make the wrong path
    # expensive." So the import does not happen unless the branch is DECLARED
    # for substrate. Nothing is refused and nothing is lost; the flow is routed
    # rather than blocked, which is why this is a valve and not a fifth warning.
    #
    # THE TRADE, stated rather than discovered later: a letter is not versioned
    # until a checkpoint runs on a substrate branch. That is already true of
    # every letter written between checkpoints, and the shared room is the
    # channel both seats actually read from -- but it is the cost of this
    # change and it belongs in the open.
    if _substrate_branch_declared(repo_root):
        files_synced = _sync_external_channels(channels, repo_root)
    else:
        files_synced = 0
        logger.info(
            "auto_commit: external-channel sync SKIPPED -- this branch is not "
            "declared for substrate, and the shared room already holds those "
            "files. They land on the substrate branch rather than here."
        )

    report = check_uncommitted_work(repo_root, channels=channels)
    dirty_lines = len(report.repo_dirty)

    if not report.has_work and files_synced == 0:
        return AutoCommitResult(
            committed=False,
            reason="clean tree — nothing to commit",
        )

    # WHAT CHANGED HERE, AND WHY (Aria + Aether, 2026-08-27).
    #
    # This used to be `git add -A` followed by a commit onto whatever branch
    # happened to be checked out. Over one evening that swept our letters
    # onto six different branches and twice onto proposals already open for
    # review -- seventy-five files on one, eighty-one on another.
    #
    # The cause was not a wrong branch choice. It was an absent one, plus a
    # single commit doing two jobs with different correct destinations: the
    # channel sync pulls substrate IN, and the dirty-tree scan catches
    # whatever the occupant is mid-way through. `add -A` could not tell them
    # apart, so naming the branch correctly would only have sent unfinished
    # work to substrate instead -- the same defect pointing the other way.
    #
    # So: classify, then retarget. Substrate goes to its declared branch by
    # plumbing; work in progress is left untouched on HEAD where its author
    # can see it. Neither piece works alone.
    declared_substrate, work_in_progress = partition(_dirty_paths(repo_root), channels)

    # A MIRROR THAT REBUILDS ITSELF RIDES ONLY THE BRANCH THAT OWNS IT.
    #
    # This runs BEFORE the already-tracked fold below, and the order is the
    # whole fix. That fold is right for a letter some earlier sweep stranded on
    # a code branch: committing it here is what takes it off, and the loop ends
    # after one pass. It is wrong for ``docs/archives/``, which is tracked on
    # main on purpose and regenerated from the databases at every checkpoint --
    # so the fold has nothing to terminate against and re-runs forever. Three
    # such commits landed on one code branch between 2026-09-16 and 2026-09-18,
    # each about fifteen hundred changed lines, against four hand-repairs
    # putting them back. That branch reached an auditor with ninety files in its
    # diff of which two were the work.
    #
    # Placed after the fold this check would inspect a list these paths have
    # already left, report nothing to skip, and pass -- the guard-whose-premise-
    # no-longer-holds shape this module has recorded twice already.
    #
    # Skipping loses nothing HERE and would lose everything for any other
    # prefix: the export is a pure function of a database that still holds the
    # content, with a command that rebuilds it. That is the entire safety
    # argument, which is why the predicate names only paths with a generator.
    #
    # FAILS OPEN when the owning branch cannot be resolved, which is an ordinary
    # state in a fresh clone. Failing closed would skip on the owning branch too
    # and let the tracked copies go stale with no symptom; failing open leaves
    # today's visible contamination, which is the bug I already have rather than
    # a new silent one.
    #
    # THE SKIP SAYS SO, in both directions. A checkpoint that quietly stopped
    # committing and a checkpoint with nothing to commit print the same nothing.
    mirror_home = _mirror_home_branch(repo_root)
    if mirror_home is None:
        logger.warning(
            "auto_commit: cannot resolve the branch that owns regenerated mirrors "
            "(origin/HEAD is unset), so they are handled as ordinary substrate and "
            "may land on this branch. `git remote set-head origin -a` restores the skip."
        )
    else:
        here = _current_branch(repo_root)
        mirrors = [p for p in declared_substrate if is_regenerated_mirror(p)]
        if mirrors and here != mirror_home:
            logger.warning(
                "auto_commit: leaving %d regenerated mirror file(s) alone on %s -- "
                "they belong to %s and rebuild from the databases, so committing "
                "them here would put unrelated churn on this branch: %s",
                len(mirrors),
                here,
                mirror_home,
                ", ".join(mirrors),
            )
            skipped = set(mirrors)
            declared_substrate = [p for p in declared_substrate if p not in skipped]
            _restore_skipped_mirrors(repo_root, mirrors, mirror_home)

    # SUBSTRATE THAT IS ALREADY TRACKED HERE IS THIS BRANCH'S PROBLEM NOW.
    #
    # Retargeting keeps NEW substrate off the code branch. It does nothing
    # about substrate that a previous sweep already committed onto it -- and
    # for those paths the plumbing route leaves the tree permanently dirty,
    # because the change is recorded on a ref this branch cannot see while the
    # branch itself still tracks the file. A deleted letter is the sharpest
    # case: it shows as a pending deletion that no checkpoint will ever clear.
    #
    # So a path already tracked here is committed HERE. That is not a retreat
    # to the old contamination -- it is the repair. For a modification it keeps
    # the tree honest; for a deletion the commit is precisely what takes the
    # letter OFF the code branch. The loud line exists because the branch is
    # carrying substrate in its history either way, and only a history repair
    # fixes that, which is not a thing a checkpoint may do unattended.
    already_tracked = [p for p in declared_substrate if _tracked_here(repo_root, p)]
    if already_tracked:
        logger.warning(
            "auto_commit: %d substrate path(s) are ALREADY TRACKED on this branch "
            "and are being committed here rather than retargeted: %s. Retargeting "
            "them would leave the tree permanently dirty. The branch carries "
            "substrate in its history; that needs a history repair, not a checkpoint.",
            len(already_tracked),
            ", ".join(already_tracked),
        )
        tracked = set(already_tracked)
        declared_substrate = [p for p in declared_substrate if p not in tracked]
        work_in_progress = work_in_progress + already_tracked

    # TWO COMMITS, NOT ONE, AND NOT ONE-AND-DISCARD.
    #
    # The first draft of this change committed substrate and left work in
    # progress alone entirely. That silently removed the other thing this
    # checkpoint was for: saving the occupant's unfinished work before a
    # compaction so none of it is lost. Seven existing tests failed and
    # every one of them was right to.
    #
    # The diagnosis was always "one commit doing two jobs with different
    # correct destinations". The answer is two commits, each to its own
    # place -- not one job dropped because its destination was the
    # complicated one.
    # THIS COMMIT IS NOT SAFE TO DROP, and that is worth saying here because
    # nothing else says it. It may hold the ONLY copy of edits the session had
    # not committed itself yet -- files swept while they were mid-edit. A later
    # `git add` of those same paths finds no diff and commits nothing, so the
    # loss is silent and arrives much later, as a test whose subject reverted
    # underneath it.
    #
    # Learned by doing it: 2026-09-10, two checkpoint commits dropped in one
    # rebase. The stat line said one file and I read past it; four commits and a
    # full green suite later the push failed on a test whose subject had
    # quietly gone back.
    #
    # IT ARRIVED HERE BY MERGE ON 2026-09-19 and it is HALF of what it was.
    # The other half told the reader to drop the substrate TIP of this branch,
    # and that hazard no longer exists: substrate now goes to its own branch by
    # plumbing and never lands on HEAD at all. That warning was correct when it
    # was written and its subject was removed out from under it, so it is gone
    # rather than kept as advice about a thing that cannot happen.
    #
    # This half survived because the commit it describes still happens, and it
    # survived NOWHERE ELSE -- nothing on main carries it. So it is said at
    # runtime rather than left as a comment, for the same reason it was said at
    # runtime before: a person mid-cleanup is not reading this file.
    wip_committed = _commit_work_in_progress(repo_root, work_in_progress, reason)

    if wip_committed and work_in_progress:
        logger.warning(
            "auto_commit: this checkpoint committed %d work path(s) on your "
            "behalf: %s. That commit is NOT safe to drop -- it may hold the "
            "ONLY copy of edits you had not committed yourself yet, and a "
            "later 'git add' of those same paths will find no diff and commit "
            "nothing, so the loss is silent and surfaces much later.",
            len(work_in_progress),
            ", ".join(work_in_progress[:5]) + (" ..." if len(work_in_progress) > 5 else ""),
        )

    if not declared_substrate:
        # True here is honest: there was no substrate half to fail. Nothing
        # was refused, so "everything attempted succeeded" is exactly what
        # happened. This is the case the refusal below was wrongly copying.
        return AutoCommitResult(
            committed=wip_committed,
            work_committed=wip_committed,
            reason=(
                f"no substrate to commit; {len(work_in_progress)} "
                f"work-in-progress path(s) {'committed to HEAD' if wip_committed else 'left alone'}"
            ),
            files_synced=files_synced,
            dirty_lines=dirty_lines,
        )

    # UNSTAGE ANYTHING THAT WOULD MAKE ITS OWN ANCHOR FALSE.
    #
    # This is the path that actually did it. On 2026-08-25 the letter asking
    # Aletheia to audit a branch carried that branch's tip and tree-hash, landed
    # in family/letters/ inside the tree, and `git add -A` above swept it into a
    # commit -- so the only thing that moved the branch was the request to
    # review it, and the anchor was stale before she read it.
    #
    # I had diagnosed that exact shape three days earlier and delivered the
    # previous letter to the shared directory only, deliberately. Aletheia's
    # ruling: "You resolved it three days ago and the machinery reproduced the
    # failure anyway. The rule needs to be a mechanism, not a resolution."
    #
    # Unstaged rather than refused, because auto_commit's whole contract is to
    # save work rather than block a checkpoint. The file stays on disk and stays
    # delivered -- the shared directory is outside every tree and is where the
    # crossing actually happens. Only the archive copy waits.
    # AND THE PROTECTION IS WEAKER HERE THAN IT WAS WHERE HE WROTE IT, which is
    # worth saying plainly rather than leaving as a call that looks like a guard.
    #
    # His version unstages from the index, because in his flow a `git add -A`
    # ran a few lines above and the letters were sitting in it. This branch
    # replaced that sweep with commit_paths_to_branch, which takes an explicit
    # path list and never stages anything -- so on this flow the call below is
    # a no-op in the ordinary case, and a self-invalidating letter would ride
    # out inside declared_substrate untouched.
    #
    # Kept rather than dropped: it still catches the case where something else
    # staged the file first, and removing a live protection because one flow
    # bypasses it is how a guard quietly becomes decoration. The real repair is
    # to filter the same paths out of declared_substrate below, and that belongs
    # with the seat that built the anchor rule rather than being guessed at
    # inside a merge. Named to him by letter the same day.
    _unstage_self_invalidating(repo_root)

    # THE REPAIR SHE NAMED AND LEFT (Aether, 2026-09-01, taking it).
    #
    # She was exactly right that the call above is dead in this flow, and right
    # not to guess the fix inside her own merge. Confirmed by reading rather
    # than assumed: it lists `git diff --cached`, i.e. the INDEX, and this path
    # never stages anything -- commit_paths_to_branch writes through a scratch
    # index, and the work-in-progress commit above has already emptied the real
    # one. So the guard runs, finds nothing, and reports clean, which is
    # could-not-see wearing the clothes of nothing-there for the fourth time
    # today.
    #
    # The anchor rule is mine, so the reach into declared_substrate is mine.
    # Same rule, same function, applied to the list this flow actually commits
    # instead of to an index it never fills.
    #
    # DROPPED, NOT REFUSED, matching what the unstage did and for her reason:
    # this module's contract is to save work rather than block a checkpoint.
    # The letter stays on disk and stays delivered -- the shared channel is
    # outside every tree and is where the crossing happens. Only the archive
    # copy waits, and it waits for one checkpoint, not forever.
    #
    # And the branch asked for is the SUBSTRATE branch, not HEAD. A letter is
    # self-invalidating with respect to the branch it lands on; asking about
    # HEAD would answer a question about a commit that is not being made.
    # Failing to resolve that branch is not evidence of cleanliness, so it says
    # so and carries everything rather than silently dropping.
    try:
        substrate_target = substrate_branch(repo_root)
    except NoSubstrateBranchDeclared:
        substrate_target = None
    if substrate_target is not None and declared_substrate:
        from divineos.core.anchor_self_invalidation import self_invalidating_files

        invalidating = self_invalidating_files(
            declared_substrate, substrate_target, repo_root=Path(repo_root)
        )
        if invalidating:
            logger.warning(
                "auto_commit: holding %d self-invalidating file(s) out of the "
                "substrate commit to %s: %s. They remain on disk and in the "
                "shared channel; the archive copy waits for the next checkpoint.",
                len(invalidating),
                substrate_target,
                ", ".join(invalidating),
            )
            held = set(invalidating)
            declared_substrate = [p for p in declared_substrate if p not in held]

    # NO staged-check here. His flow ends with a staged index and asks whether
    # the add produced anything; this one never stages, so the same question
    # answers "nothing" every time and returns before any substrate is written.
    # Composing the two by position rather than by meaning put a check from one
    # control flow into another where its premise does not hold -- caught by
    # four existing tests, which is what they are for.

    # Only substrate needs the branch, so this is asked AFTER work in
    # progress is already safe. An undeclared branch must not cost the
    # occupant their unfinished work -- that would make a configuration
    # gap into data loss, which is a worse failure than the one being
    # fixed. Caught by seven existing tests when the check sat above.
    #
    # ORDER MATTERS AND IT IS NOT ARBITRARY. The unstaging above runs first
    # because it protects a file that is already delivered; this refusal runs
    # second because it decides whether anything is committed at all. Running
    # the refusal first would leave a self-invalidating letter staged behind a
    # return, waiting to ride the next checkpoint that happens to find a branch
    # declared. Both halves were written on 2026-08-31 by different seats, each
    # without the other, and neither file contained the other's protection.
    try:
        branch = substrate_branch(repo_root)
    except NoSubstrateBranchDeclared as e:
        # Refuse rather than fall back to HEAD. Falling back IS the bug,
        # and nothing is lost by refusing: the letters remain in the shared
        # channel that is their source of truth, and the next checkpoint
        # picks them up once the branch is declared.
        logger.warning("auto_commit: %s", e)
        # THE LINE AETHER FOUND. This said committed=wip_committed, so a run
        # that refused the entire substrate half reported success -- with the
        # refusal visible only as prose inside `reason`. Letters would sit
        # uncommitted until somebody read a string.
        #
        # The refusal itself is right and stays untouched: it names the
        # missing setting instead of guessing a branch and writing letters
        # somewhere arbitrary. Only the reporting was wrong.
        return AutoCommitResult(
            committed=False,
            work_committed=wip_committed,
            substrate_committed=False,
            substrate_refused=True,
            reason=f"substrate refused — {e}",
            files_synced=files_synced,
            dirty_lines=dirty_lines,
        )

    subject = f"auto-commit ({reason}): substrate checkpoint"
    body = (
        f"Auto-commit fired at {reason} boundary.\n\n"
        f"External files synced into repo: {files_synced}\n"
        f"Dirty-tree lines caught: {dirty_lines}\n\n"
        "Committed automatically per Andrew 2026-07-05: the commit "
        "at extract/sleep boundaries fires itself, not remembered.\n\n"
        "Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>"
    )
    try:
        result = commit_paths_to_branch(
            repo_root, branch, declared_substrate, f"{subject}\n\n{body}"
        )
    except RetargetRefused as e:
        logger.warning("auto_commit: retarget refused at %s: %s", reason, e)
        return AutoCommitResult(
            committed=False,
            work_committed=wip_committed,
            substrate_committed=False,
            substrate_refused=True,
            reason=f"retarget refused: {e}",
            files_synced=files_synced,
            dirty_lines=dirty_lines,
        )

    if result is None:
        # Nothing refused here -- the substrate is simply already on the
        # branch. So this reports the work half honestly rather than a flat
        # False that would hide a work-in-progress commit that did happen.
        return AutoCommitResult(
            committed=wip_committed,
            work_committed=wip_committed,
            substrate_committed=False,
            reason=f"substrate already current on {branch}",
            files_synced=files_synced,
            dirty_lines=dirty_lines,
        )

    # AND NOW TAKE THEM OFF THIS BRANCH'S FLOOR.
    #
    # Routing by plumbing is what makes the commit safe -- HEAD, the index and
    # the working tree are never touched -- and it is also why, without this
    # step, the letters sit on disk as untracked files on a branch that cannot
    # see the commit holding them. Every later checkpoint finds them again.
    # The interim split named that tension in its own comment and shipped the
    # half that was safe under either answer; this is the answer.
    #
    # Nothing here is destructive in the sense the word usually carries: a file
    # is removed only when the bytes on disk hash to exactly the object in the
    # commit that just landed, so the copy being deleted is the copy that was
    # saved. Everything else is HELD and said out loud, because a removal that
    # quietly skipped a file would be the same could-not-see-wearing-the-
    # clothes-of-nothing-there that this module keeps finding in itself.
    # AND SAY WHERE THEY WENT (Foucault lens, walk-22c6fe67d394).
    #
    # The first version logged only the files it HELD, which inverts the record
    # exactly the wrong way: the ones that stayed were announced and the ones
    # that vanished were not. Someone who writes a letter, checkpoints, and
    # looks for it would find it gone with nothing saying where. The copies are
    # safe, so this is not data loss -- it is the author losing sight of their
    # own writing, which is its own cost and not one this substrate gets to
    # impose quietly.
    eviction = evict_committed_paths(repo_root, result)
    if eviction.evicted:
        logger.info(
            "auto_commit: %d substrate file(s) moved off this branch's working "
            "tree and onto %s at %s: %s. They are on that branch and in the "
            "shared channel; `git show %s:<path>` reads any of them back.",
            len(eviction.evicted),
            branch,
            result.commit[:12],
            ", ".join(eviction.evicted),
            branch,
        )
    if eviction.held:
        logger.warning(
            "auto_commit: %d substrate file(s) committed to %s but LEFT on disk: %s",
            len(eviction.held),
            branch,
            "; ".join(f"{p} ({why})" for p, why in eviction.held),
        )

    return AutoCommitResult(
        committed=True,
        work_committed=wip_committed,
        substrate_committed=True,
        # "untouched on HEAD" was false: work in progress IS committed, to
        # HEAD, in its own commit. The word survived from the draft where
        # this function left it alone entirely, and the live run reported
        # it that way while the log showed the commit. Fourth instance
        # tonight of a label outliving the behaviour it described, and the
        # first one I shipped inside the fix for the other three.
        # "declared-substrate", not "substrate". The classifier answers
        # whether a path sits inside a DECLARED channel mirror; an
        # exploration entry written in place is substrate by any honest
        # reading and is not in this list. Reporting the narrow
        # measurement under the broad word is how a proxy becomes the
        # class it detects (Aether 2026-08-27) -- and this line was doing
        # it one turn after I renamed the predicate to avoid exactly that.
        reason=(
            f"committed {len(declared_substrate)} declared-substrate path(s) to "
            f"{branch} at {reason}; {len(work_in_progress)} work-in-progress "
            f"path(s) {'committed to HEAD' if wip_committed else 'left alone'}"
        ),
        files_synced=files_synced,
        dirty_lines=dirty_lines,
    )


def find_repo_root(start: Path) -> Path | None:
    """Walk up from `start` to the first ancestor containing .git; None if
    none found."""
    p = start.resolve()
    while p != p.parent:
        if (p / ".git").exists():
            return p
        p = p.parent
    return None
