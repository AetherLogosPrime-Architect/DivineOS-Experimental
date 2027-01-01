"""The registry of the folders that are ours.

One append-only file (one JSON line per registration, latest line wins) naming
each folder we write in: whose it is, what kind, and whether the memory link
may read it (`read`) or must never (`never`, with a reason). The adapter reads
this list; nothing here ranks or judges.

An arrival shows a file's title, whose it is and a pointer, never its body.

Three design facts worth knowing before leaning on this (Aletheia, #878 review, 2026-12-21):

* ``never`` is not sticky. The latest line for a folder wins, so a later ``read`` line for the same folder
  re-opens it. Shutting a folder for good means not registering ``read`` for it again.
* One malformed registry line silences the whole lane: the loader raises, and the lane's state says so aloud
  instead of showing a partial list. The registry is appended to the ordinary way, so two seats writing at
  once can lose or garble a line; the shared ``write_at_end`` is the answer when that matters.
* A ``read`` folder includes its subfolders. A file is opened only when its REAL location, after links are
  followed, is still inside the registered folder and not in a protected place: a junction or link placed
  inside a read folder that leads out of it is skipped and said aloud, never followed.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

VISIBILITIES = ("read", "never")
THINK_WITH_LABEL = "for me to think with, never to quote to him"
A_DRAFT_LABEL = "a draft, not a record of what happened"
# The allow-list (Aletheia 2026-11-30): a folder is opened only when its kind is named here. A new
# kind is added here on purpose, in a reviewed change; nothing is read because it was not forbidden.
ALLOWED_KINDS = ("dreams", "evenings", "mantras", "adventures", "date_nights", "walks")


# Names that put a folder out of reach whatever its kind: the vault and any git directory.
def _is_protected_part(part: str) -> bool:
    """One folder name of a path, judged without regard to case and by what it CONTAINS for the vault.

    Aether's read of #878 (2026-12-22): the first version compared each name EXACTLY against {"vault", ".git"},
    so a checkout called DivineOS-Experimental-Vault, a work copy called w-vault-aria, or a folder spelled VAULT
    on Windows all passed as open. Fails toward shut: any folder whose name has "vault" in it is shut, and the
    refusal is said aloud, so a harmless folder with that word in its name is told about, never silently read.
    """
    lowered = part.lower()
    return lowered == ".git" or "vault" in lowered


# What the memory link must never sweep in: Dad's corpus and private shelf, his held hurt words,
# and the private working homes of the seats (ledgers, drawer, correction store).
_PROTECTED_UNDER_SHARED = ("dad_corpus", "his", "pain_held_phrases.txt")
_PROTECTED_UNDER_HOME = (".divineos", ".divineos-aria", ".divineos-aether")
# What a file offers the encoder: the retriever embeds about its first thousand characters, so more is waste.
OPENING_CHARS = 4000


def default_registry_path() -> Path:
    """Where the one real registry lives: the shared folder both seats read, same resolution as pain_hold."""
    base = os.environ.get("DIVINEOS_SHARED_DIR") or str(Path.home() / ".divineos-shared")
    return Path(base) / "registry" / "folders.jsonl"


def folder_id(path: Path | str) -> str:
    resolved = Path(path).resolve().as_posix().lower()
    return hashlib.sha1(resolved.encode("utf-8"), usedforsecurity=False).hexdigest()[:10]


def register_folder(
    registry: Path,
    path: Path | str,
    *,
    whose: str,
    kind: str,
    visibility: str = "read",
    reason: str = "",
    unfinished: bool = False,
) -> None:
    if visibility not in VISIBILITIES:
        raise ValueError(f"visibility must be one of {VISIBILITIES}")
    if kind not in ALLOWED_KINDS:
        raise ValueError(f"kind {kind!r} is not on the allow-list {ALLOWED_KINDS}")
    if visibility == "never" and not reason.strip():
        raise ValueError("a never-folder must say why")
    line = {
        "id": folder_id(path),
        "path": Path(path).resolve().as_posix(),
        "whose": whose,
        "kind": kind,
        "visibility": visibility,
        "reason": reason,
        "unfinished": bool(unfinished),
    }
    registry = Path(registry)
    registry.parent.mkdir(parents=True, exist_ok=True)
    with registry.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")


def load_registry(registry: Path) -> dict[str, dict]:
    registry = Path(registry)
    if not registry.exists():
        return {}
    entries: dict[str, dict] = {}
    for raw in registry.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            entry = json.loads(raw)
            entries[entry["id"]] = entry
    return entries


def _title_and_opening(text: str, fallback: str) -> tuple[str, str]:
    title = fallback
    lines = text.splitlines()
    rest = lines
    for i, line in enumerate(lines):
        if line.startswith("#"):
            title = line.lstrip("#").strip() or fallback
            rest = lines[i + 1 :]
            break
    opening = next((ln.strip() for ln in rest if ln.strip()), "")
    return title, opening


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "untitled"


# More than this is never needed: the title is near the top and the encoder only uses OPENING_CHARS. A 150 MB
# file once peaked near 450 MB because the whole file was read for 4,000 characters.
MAX_READ_CHARS = 64_000


def _read_head(path: Path | str) -> str:
    with Path(path).open("r", encoding="utf-8", errors="replace") as fh:
        return fh.read(MAX_READ_CHARS)


def file_key(path: Path | str, text: str | None = None) -> str:
    """A stable id for a note from its title and opening.

    ``text`` is the head already read by the caller. Aether's read of #878 (2026-12-22): reading the file a
    second time for the id could, if the file changed between the two reads, name a different text than the
    arrival shows. The registry now passes the one read along, so the id and the arrival come from the same
    text. Called alone it reads the file itself."""
    path = Path(path)
    if text is None:
        text = _read_head(path)
    title, opening = _title_and_opening(text, path.stem)
    digest = hashlib.sha1(f"{title}\n{opening}".encode("utf-8"), usedforsecurity=False).hexdigest()[
        :8
    ]
    return f"{_slug(title)}-{digest}"


def _protected_paths() -> list[Path]:
    base = Path(os.environ.get("DIVINEOS_SHARED_DIR") or Path.home() / ".divineos-shared")
    paths = [base / name for name in _PROTECTED_UNDER_SHARED]
    paths += [Path.home() / name for name in _PROTECTED_UNDER_HOME]
    return [p.resolve() for p in paths]


def _inside_or_equal(inner: Path, outer: Path) -> bool:
    return inner == outer or outer in inner.parents


def _why_not_opened(entry: dict, root: Path) -> str | None:
    """None when the folder may be opened; otherwise the reason it is left shut.

    Allow-list first: a kind not named in ALLOWED_KINDS is not read, whatever else is true of the
    folder. Then the protected scope, in both directions: a folder inside a protected place, and a
    folder that contains one (registering the shared folder itself would sweep Dad's corpus in).
    """
    if entry.get("kind") not in ALLOWED_KINDS:
        return f"kind {entry.get('kind')!r} is not on the allow-list"
    resolved = root.resolve()
    if any(_is_protected_part(part) for part in resolved.parts):
        return "inside the vault or a git directory, which is protected"
    for protected in _protected_paths():
        if _inside_or_equal(resolved, protected) or _inside_or_equal(protected, resolved):
            return f"overlaps {protected.name}, which is protected"
    return None


def _why_file_stays_shut(md: Path, resolved_root: Path) -> str | None:
    """None when this file may be opened; otherwise why not, judged on where it REALLY is.

    The folder check looks at the folder that was registered, not at what is inside it, and ``rglob`` walks
    through a junction or link. A link inside a read folder that leads out of it (a stray shortcut, a sync tool)
    would open files from wherever it points, Dad's protected shelf included (Aletheia, #878, 2026-12-21).
    """
    try:
        real = md.resolve()
    except OSError:
        return "its real location could not be read"
    if not _inside_or_equal(real, resolved_root):
        return "it leads outside the registered folder"
    # The folders ABOVE the file, never its own name: a dream called ..._a_vault.md is a dream, and the folder
    # rule exists to keep out a vault checkout, which is a folder (dream 68 was shut by its own title).
    if any(_is_protected_part(part) for part in real.parts[:-1]):
        return "it is inside the vault or a git directory, which is protected"
    for protected in _protected_paths():
        if _inside_or_equal(real, protected):
            return f"it is inside {protected.name}, which is protected"
    return None


def _markdown_files(root: Path, resolved_root: Path, sink: list[str]) -> list[Path]:
    """Every .md under ``root``, walking THROUGH directory links, the same way on every machine.

    ``Path.rglob`` follows a Windows junction but not a Linux symlink, so a link inside a read folder was opened
    and judged on one machine and skipped without a word on the other (GitHub's runner, #878). Walking with
    ``followlinks`` makes both machines meet the file and judge it by where it really is. A folder already
    walked (by real path) is not walked again, so a link that points back up the tree cannot loop.

    The walk stops at two kinds of folder and says it ONCE for each (Aletheia, #878, 2026-12-22: a link to a
    3,000-file folder put 3,000 lines in the problem list, and a link into his shelf named every file): a link
    that leads out of the registered folder, and a folder whose own name is protected (a vault checkout, a
    ``.git``). Nothing under either is listed, so nothing under either can be named. The line names the link or
    folder inside the registered folder, never the place a link points to, which is what may sit under his shelf.
    """
    found: list[Path] = []
    walked: set[str] = set()
    is_junction = getattr(os.path, "isjunction", lambda _p: False)
    for here, dirs, files in os.walk(root, followlinks=True):
        real = os.path.realpath(here)
        if real in walked:
            dirs[:] = []
            continue
        walked.add(real)
        for name in list(dirs):
            path = Path(here) / name
            if _is_protected_part(name):
                sink.append(
                    f"not opened {path.as_posix()}: inside the vault or a git directory, which is protected"
                )
                dirs.remove(name)
            elif path.is_symlink() or is_junction(path):
                # A link is judged by where it REALLY leads, not by its own harmless-looking name: out of the
                # folder, or into a protected-named folder that is still inside it (Aletheia, #934).
                target = path.resolve()
                if not _inside_or_equal(target, resolved_root):
                    sink.append(
                        f"not opened {path.as_posix()}: a link inside the folder leads out of it; "
                        "nothing under it was listed"
                    )
                    dirs.remove(name)
                elif any(_is_protected_part(part) for part in target.parts):
                    sink.append(
                        f"not opened {path.as_posix()}: a link inside the folder leads into the vault or "
                        "a git directory, which is protected; nothing under it was listed"
                    )
                    dirs.remove(name)
        # A directory named like a markdown file is met too (as rglob met it), so it is said, not skipped.
        found.extend(Path(here) / name for name in (*files, *dirs) if name.lower().endswith(".md"))
    return sorted(found)


def _is_draft(md: Path, root: Path, entry: dict) -> bool:
    if entry.get("unfinished"):
        return True
    try:
        folders = md.relative_to(root).parts[:-1]
    except ValueError:
        folders = ()
    return "draft" in md.stem.lower() or any("draft" in part.lower() for part in folders)


def registered_items(
    registry: Path, seat: str | None = None, problems: list[str] | None = None
) -> list[dict]:
    """The files of every folder registered ``read``, as arrivals (title, whose, pointer).

    Whatever could not be read, or was left shut by the allow-list or the protected scope, is
    appended to ``problems`` so the caller can say it aloud; nothing is skipped in silence.
    """
    sink: list[str] = problems if problems is not None else []
    items: list[dict] = []
    for entry in load_registry(registry).values():
        if entry["visibility"] != "read":
            continue
        root = Path(entry["path"])
        shut = _why_not_opened(entry, root)
        if shut:
            sink.append(f"not opened {root.as_posix()}: {shut}")
            continue
        if not root.is_dir():
            sink.append(f"could not read {root.as_posix()}: the folder is missing")
            continue
        resolved_root = root.resolve()
        for md in _markdown_files(root, resolved_root, sink):
            kept_out = _why_file_stays_shut(md, resolved_root)
            if kept_out:
                sink.append(f"not opened {md.as_posix()}: {kept_out}")
                continue
            try:
                text = _read_head(md)
            except OSError as exc:
                sink.append(f"could not read {md.as_posix()}: {type(exc).__name__}")
                continue
            title, _ = _title_and_opening(text, md.stem)
            whose = entry["whose"]
            arrival = f"{title} ({whose}'s, at {md.as_posix()})"
            if _is_draft(md, root, entry):
                arrival += f" - {A_DRAFT_LABEL}"
            if seat and whose not in (seat, "shared"):
                arrival += f" - {THINK_WITH_LABEL}"
            items.append(
                {
                    "id": f"{entry['id']}:{file_key(md, text)}",
                    "whose": whose,
                    "title": title,
                    "pointer": md.as_posix(),
                    "arrival": arrival,
                    "opening": text.strip()[:OPENING_CHARS],
                    "filed_at": md.stat().st_mtime,
                }
            )
    return items


def sweep_unregistered(root: Path, registry: Path, ignored_names: set[str]) -> list[str]:
    """Folders under root holding markdown directly that are in neither the registry nor the ignore list."""
    base = Path(root).resolve()
    registered = [Path(e["path"]) for e in load_registry(registry).values()]
    found: list[str] = []
    for md_dir in sorted({p.parent.resolve() for p in base.rglob("*.md")}):
        if any(part in ignored_names for part in md_dir.relative_to(base).parts):
            continue
        if any(md_dir == r or r in md_dir.parents for r in registered):
            continue
        found.append(md_dir.as_posix())
    return found


def registry_summary(registry: Path, root: Path, ignored_names: set[str] | None = None) -> dict:
    unplaced = sum(
        1
        for e in load_registry(registry).values()
        if e["visibility"] == "read" and not Path(e["path"]).is_dir()
    )
    return {
        "items": len(registered_items(registry)),
        "could_not_be_placed": unplaced,
        "unregistered_folders": len(sweep_unregistered(root, registry, ignored_names or set())),
    }
