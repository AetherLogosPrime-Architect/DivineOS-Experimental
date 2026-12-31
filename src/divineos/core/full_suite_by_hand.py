"""The full test suite is the push's job, never a hand run.

Andrew 2026-06-24: "theres no need for you to run a full test suite on
everything for every change, the push to hub does that already twice..". Again
2026-09-09, and 2026-10-03: "i have asked you repeatedly not to run the full
fucking suite on every goddamn change". Three rulings, and the habit came back
each time, so this refuses it at the Bash call instead of relying on recall.

A hand-run pytest is refused when it would collect the whole tests folder: no
target at all, or ``tests`` / ``tests/`` as a target, unless ``-k`` narrows it
or ``--collect-only`` means nothing runs. Named files and test ids pass. The
push runs the suite inside git's own process and never passes through here.

Not covered, and said so: a script or ``python -c`` that calls pytest itself.

Draft: docs/drafts/the_full_suite_is_the_pushs_job_draft_2026-10-03.md.
Walk: walk-2c6c581293b3.
"""

from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path

from divineos.core.command_parsing import (
    _SUBSTITUTION_MARKS,
    split_shell_segments,
    strip_prefixes_raw,
)

# Nothing runs under these.
_COLLECT_ONLY = {"--collect-only", "--co"}
# These narrow only by their expression (Aletheia added -m, 2026-10-03). Aria,
# 2026-10-04: an empty one, or one that opens with "not", leaves the whole
# folder selected, so the flag alone proves nothing.
_EXPRESSION = {"-k", "-m"}
# Options whose next token is their value, so it is not a test target.
_TAKES_VALUE = {
    "-n",
    "-p",
    "-k",
    "-m",
    "-c",
    "-o",
    "--tb",
    "--maxfail",
    "--rootdir",
    "--durations",
    "--deselect",
    "--ignore",
}


def _pytest_args(segment: str) -> list[str] | None:
    """The arguments after pytest, wherever pytest sits in the segment.

    Aletheia, 2026-10-04, the fifth round: `timeout 600 pytest`, `nohup`,
    `nice`, `sudo`, `xargs` and every other word that runs the command after
    it walked past a check that expected pytest first. Listing runners is the
    list that keeps leaking, so pytest is found anywhere and everything in
    front of it is treated as a runner. The one exception is a program that
    can NEVER execute anything, where pytest is only data.

    Aletheia, the sixth round: sed's e, awk's system(), git bisect run and
    aliases, man -P and find -exec all ran pytest past a list that held them
    as readers. So membership is decided by can it ever execute, not by is it
    usually used to read, and pytest named anywhere in a non-reader segment,
    even inside a quoted script, counts as a run with no targets.
    """
    try:
        tokens = shlex.split(strip_prefixes_raw(segment).strip(), posix=True)
    except ValueError:
        return None
    if not tokens or _program(tokens[0]) in _READERS:
        return None
    if _program(tokens[0]) == "git" and not _git_can_run(tokens):
        return None
    if _is_record_segment(segment, tokens):
        return None
    real = _pytest_invocation_args(tokens)
    if real is not None:
        return real
    if any(_PYTEST_WORD.search(tok) for tok in tokens):
        return []
    return None


def _pytest_invocation_args(tokens: list[str]) -> list[str] | None:
    """The arguments after a real pytest program or ``-m pytest``, else None."""
    for i, tok in enumerate(tokens):
        if _program(tok) in ("pytest", "py.test"):
            return tokens[i + 1 :]
        if tok == "-m" and i + 1 < len(tokens) and tokens[i + 1] == "pytest":
            return tokens[i + 2 :]
    return None


# `divineos` subcommands that RECORD their text and never run it, so the word
# inside their quoted arguments is data. Exempt by name, which is the weakness:
# tests/test_full_suite_record_commands.py reads the code of every command here
# and fails if it, or what it calls in divineos.core, can execute its text.
# reflection-note is not here: it has no Click function in this repository, so
# there is no code to read and nothing to pin.
_RECORD_COMMANDS = frozenset(
    {
        ("learn",),
        ("decide",),
        ("claim",),
        ("feel",),
        ("journal", "save"),
        ("compass-ops", "observe"),
        ("prereg", "file"),
        ("prereg", "assess"),
        ("goal", "add"),
    }
)
_PYTHON_PROGRAM = re.compile(r"python[\d.]*|py")
# Where a line breaks into commands when the real splitter gives up on it.
_CRUDE_CUT = re.compile(r"&&|\|\||[;&|\n]")
# A quoted $( ), backtick or ${ } still runs inside double quotes, and <( ) and
# >( ) run in a subshell, so any of these in the segment ends the exemption.
_EXECUTING_MARKS = (*_SUBSTITUTION_MARKS, "<(", ">(")


def _is_record_segment(segment: str, tokens: list[str]) -> bool:
    """True only for a bare ``divineos <record command> ...`` that is one whole
    segment with nothing in it the shell would execute."""
    # The program's name, not its spelling: ./.direnv/.../Scripts/divineos.exe and
    # DIVINEOS.EXE are the same program as bare divineos.
    if not tokens:
        return False
    # The first word as typed: shlex eats the backslashes of an unquoted Windows
    # path (C:\x\divineos.exe -> C:xdivineos.exe), so its name is read raw.
    raw_first = (strip_prefixes_raw(segment).strip().split(None, 1) or [""])[0]
    first = raw_first if "\\" in raw_first and raw_first[:1] not in "\"'" else tokens[0]
    program = _program(first)
    if program == "divineos":
        rest = tokens[1:]
    elif _PYTHON_PROGRAM.fullmatch(program) and tokens[1:3] == ["-m", "divineos"]:
        # python -m divineos is the same program as bare divineos.
        rest = tokens[3:]
    else:
        return False
    if not any(tuple(rest[: len(key)]) == key for key in _RECORD_COMMANDS):
        return False
    if any(mark in segment for mark in _EXECUTING_MARKS):
        return False
    # A splitter that cannot cut this safely, or cuts it in more than one, means
    # a second command may be in here; fail closed.
    cut = split_shell_segments(segment)
    return cut is not None and len(cut) == 1


def _git_can_run(tokens: list[str]) -> bool:
    """git reads, except in the forms that run another program: config on the
    command line (aliases, `-c alias.t='!pytest'`), `bisect run`, `rebase
    --exec`/`-x`, and `submodule foreach`. Off the reader list it refused every
    commit message that names pytest, which I write daily."""
    return any(t in ("-c", "bisect", "--exec", "-x", "foreach") for t in tokens[1:])


def _program(token: str) -> str:
    return token.replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")


# Programs that can NEVER execute anything, so a pytest after one of these is a
# word being searched for or shown, not a run. The test for joining this list
# is not "usually reads" but "has no form that runs another program": sed, awk,
# git, find, man, less and more all do, and were taken off it (Aletheia,
# 2026-10-04). echo and printf are safe only because a pipe into an
# interpreter is caught separately in decide().
_READERS = {
    "grep",
    "egrep",
    "fgrep",
    "rg",
    "cat",
    "ls",
    "echo",
    "printf",
    "head",
    "tail",
    "wc",
    "which",
    "type",
    "diff",
    "file",
}
_PYTEST_WORD = re.compile(r"\bpy\.?test\b", re.IGNORECASE)
# Text piped into one of these is run, so any pytest in the line counts.
_PIPE_INTO_INTERPRETER = re.compile(
    r"\|\s*(?:\S*[/\\])?(?:sh|bash|zsh|dash|ksh|fish|python[\d.]*|py|xargs|eval|"
    r"source|pwsh|powershell|cmd)(?:\.exe)?\b",
    re.IGNORECASE,
)


def _points_at_everything(target: str, roots: tuple[Path, ...], cwd: Path | None) -> bool:
    """Where this target resolves, not how it is spelled (Aletheia, 2026-10-03).

    A target the check cannot place counts as everything, because a path that
    cannot be resolved is the one a route around this would use: a shell
    substitution, a glob the shell expands only after this has read it (Aria,
    2026-10-04), or any target after a cd to somewhere that could not be
    followed.
    """
    path = target.split("::", 1)[0]
    if cwd is None or any(c in path for c in "$`*?["):
        return True
    resolved = (cwd / path).resolve()
    return any(resolved in (r, r / "tests") for r in roots)


def _narrows(expression: str) -> bool:
    expression = expression.strip()
    return bool(expression) and expression.split()[0] != "not"


def whole_suite(args: list[str], base: Path | None = None) -> bool:
    """True when these pytest arguments collect the whole tests folder."""
    resolved = (base or Path.cwd()).resolve()
    return _whole_suite_from(args, resolved, resolved)


def _counts_as_the_house(here: Path, base: Path) -> bool:
    """True if a place the shell stands in is the house: inside it, or a checkout of it.

    A pytest run after a cd to an UNRELATED folder (another project's tests) is not the
    house's whole suite. It was refused as one five times on 2026-11-28, each costing a
    rewrite of a harmless line, because every place the shell stood counted as the repository.
    A subfolder of the house (cd src) and a clone or worktree of it (has src/divineos) still do.
    """
    if here == base or not here.exists():
        # A folder the door cannot see cannot be placed, and a place it cannot place counts as
        # everything: it is the one a route around this door would use.
        return True
    if here.is_relative_to(base) or base.is_relative_to(here):
        # Inside the house, or a folder that holds it: a bare run there sweeps the house.
        return True
    return _checkout_holding(here) is not None


def _checkout_holding(here: Path) -> Path | None:
    """The house checkout this folder sits in, looking no higher than its own repository edge."""
    for folder in (here, *here.parents):
        if (folder / "src" / "divineos").is_dir():
            return folder
        if (folder / ".git").exists():
            return None
    return None


def _whole_suite_from(args: list[str], base: Path, here: Path | None) -> bool:
    """``base`` is the repository; ``here`` is where the shell stands after any
    cd, None when a cd could not be followed. The whole suite is the house, a
    checkout of it, or its tests folder; an unrelated folder is not."""
    roots: tuple[Path, ...] = (base,)
    if here is not None and _counts_as_the_house(here, base):
        checkout = _checkout_holding(here)
        roots = (base, here) if checkout is None else (base, here, checkout)
    targets: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        head, eq, value = a.partition("=")
        if head in _COLLECT_ONLY:
            return False
        if head in _EXPRESSION:
            if not eq:
                value = args[i + 1] if i + 1 < len(args) else ""
                i += 1
            if _narrows(value):
                return False
            i += 1
            continue
        if a.startswith("-"):
            if a in _TAKES_VALUE:
                i += 1
            i += 1
            continue
        targets.append(a)
        i += 1
    if not targets:
        # A bare run collects whatever the shell stands in: the house suite only if that place
        # is the house (or cannot be placed). An unrelated folder's bare run is not ours to refuse.
        return here is None or here in roots
    # An honest narrowed run names test files or test folders. A "target"
    # that names no test at all is the argument of something else in front of
    # pytest (man -P pytest ls), so it narrows nothing (Aletheia, 2026-10-04).
    if not any("test" in t.lower() for t in targets):
        return True
    return any(_points_at_everything(t, roots, here) for t in targets)


# Programs that run a string they are handed as another command line.
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd"}


def _runs_a_string(segment: str) -> bool:
    """True for `bash -c "..."`, `sh -lc ...`, `cmd /c ...`, `python -c ...`.

    Aletheia, 2026-10-04: the command inside is a string this check never
    parses, so a pytest in it cannot be placed.
    """
    try:
        tokens = shlex.split(strip_prefixes_raw(segment).strip(), posix=True)
    except ValueError:
        return True
    if not tokens:
        return False
    prog = tokens[0].replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")
    flags = tokens[1:3]
    if prog in _SHELLS:
        return any(
            re.fullmatch(r"-[a-z]*c[a-z]*", f) or f.lower() in ("/c", "-command") for f in flags
        )
    if prog.startswith("python") or prog in ("py",):
        return "-c" in flags
    return False


def _cd_target(segment: str) -> str | None:
    """The directory a ``cd``/``pushd`` segment moves to, or None if it is not one."""
    try:
        tokens = shlex.split(strip_prefixes_raw(segment).strip(), posix=True)
    except ValueError:
        return None
    if not tokens or tokens[0] not in ("cd", "pushd"):
        return None
    return tokens[1] if len(tokens) > 1 else "~"


# Words after which a later cd may or may not happen.
_SHELL_KEYWORD = re.compile(r"\b(?:if|then|else|elif|for|while|until|case|do)\b")


def _surely_moves(command: str, start: int, end: int, run_at: int) -> bool:
    """True only when the cd at ``command[start:end]`` has surely happened by the run at ``run_at``.

    Aletheia, 2026-12-24: ``true || cd elsewhere`` never moves, and the door believed it had. A cd
    is sure when nothing before it can skip it, nothing after it sends it to a subshell or runs the
    rest on its failure, and a cd reached through ``&&`` is followed by an unbroken ``&&`` chain.
    """
    before = command[:start].rstrip()
    after = command[end:].lstrip()
    if _SHELL_KEYWORD.search(before):
        return False
    if before.endswith("|"):  # "|" and "||"
        return False
    if after.startswith("|") or (after.startswith("&") and not after.startswith("&&")):
        return False
    if before.endswith("&&"):
        return not re.search(r"[;\n]|\|\|", command[end:run_at])
    return True


def changed_tests(repo: Path) -> list[str]:
    """Test files for what changed against main, via the targeted-test map."""
    from divineos.hooks.targeted_tests import find_target_tests

    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "diff", "--name-only", "origin/main...HEAD"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.split()
        out += subprocess.run(
            ["git", "-C", str(repo), "diff", "--name-only"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.split()
        # New files are not in either diff until they are committed.
        out += subprocess.run(
            ["git", "-C", str(repo), "ls-files", "--others", "--exclude-standard"],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return []
    found: list[str] = []
    for name in dict.fromkeys(out):
        if name.startswith("tests/") and name.endswith(".py"):
            found.append(name)
            continue
        target = find_target_tests(str(repo / name))
        if target is not None:
            rel = target.resolve().relative_to(repo.resolve()).as_posix()
            found.append(rel)
    return list(dict.fromkeys(found))


def _segment_runs_pytest(segment: str) -> bool:
    try:
        tokens = shlex.split(strip_prefixes_raw(segment).strip(), posix=True)
    except ValueError:
        return False
    return _pytest_invocation_args(tokens) is not None


_RECORD_WAY = (
    "put the words in a divineos record command, whose text the door knows is data "
    "(divineos learn, decide, claim, feel, journal save, compass-ops observe, "
    "prereg file, prereg assess, goal add)"
)
# A here-document marker: `<<EOF`, `<<-EOF`, `<< 'EOF'`.
_HEREDOC = re.compile(r"<<-?\s*[\"']?[A-Za-z_]\w*")
_NAMES_TEST_FILES = re.compile(r"test\w*\.py|\btests?/")

# What was found and what is actually true about getting out, per way the word
# reached the door. The old text gave one way out for all of them, and for a
# wrapped run with the files named (`bash -c "pytest tests/test_a.py"`) that
# way out was false: naming the files is what that command already did.
_WAY_OUT = {
    "wrapper": (
        "The word is inside a quoted script, a group or a string handed to another "
        "shell, where the door cannot place any target. If this was a test run, run "
        "it unwrapped, straight in the shell with the files named "
        "(pytest tests/test_x.py -q), not inside bash -c, python -c or a group. "
        "{named}If the words are only text, "
    ),
    "pipe": (
        "Text that says pytest is piped into a shell, python or xargs, which turns "
        "the text into a program. Do not pipe it; write the script to a file with "
        "the Write tool. If the words are only text, "
    ),
    "heredoc": (
        "A here-document body is read line by line as if each line were a command, "
        "so a line that says pytest looks like a run. Write the text to a file with "
        "the Write tool and pass the file (git commit -F <file>, gh pr create "
        "--body-file <file>). Or, "
    ),
    "word": (
        "The program in front of the word can run its arguments, or the door cannot "
        "tell (for example gh pr create --body, or any other command that carries "
        "text). Put the body in a file with the Write tool and pass the file "
        "(gh pr create --body-file <file>, git commit -F <file>). Or, "
    ),
}


def _word_refusal(kind: str = "word", names_files: bool = False) -> str:
    """The refusal when the word was found but no pytest program was: it says
    which rule fired and the way out that is true for how the word arrived, and
    gives no test-running advice to a command that may not have been running tests.

    ``kind`` is how it arrived: "wrapper", "pipe", "heredoc" or "word"."""
    named = "The files you named are not the problem; the wrapper is. " if names_files else ""
    way = _WAY_OUT[kind].format(named=named)
    return (
        "THE FULL SUITE IS THE PUSH'S JOB. This command was refused by one rule: "
        "the word pytest appears in a part of it the door cannot prove is only text "
        "(a quoted script, a group, a pipe into a shell, or a program that can run "
        "its arguments), so it is treated as a run with no test files named. It may "
        "not have been running tests at all.\n\n"
        'Dad, 2026-09-09: "is there a reason you continue to run the full suite and '
        "gauntlet after every small change? do you realize that it takes upwards of "
        '15-20 mins?" He has asked four times. The push runs the whole suite itself.\n\n'
        "The way out for this command: " + way + _RECORD_WAY + "."
    )


def decide(command: str, repo: Path | None = None) -> str | None:
    """The refusal text when this command hand-runs the whole suite, else None."""
    # The raw split, not acting_segments: that one drops cd as inert, which is
    # right for the gates it serves and is exactly the segment this one needs.
    segments = split_shell_segments(command)
    if segments is None:
        # The splitter gives up on some lines (arithmetic expansion, $(( ))).
        # Judging the uncut line by its first word let `echo $((1+2)); <run>` pass
        # because echo is a reader. Cut it crudely instead: a piece the cut breaks
        # mid-quote fails to parse and is not a hit, so this can only make the
        # door see more runs, never exempt one.
        segments = [p.strip() for p in _CRUDE_CUT.split(command) if p.strip()]
    base = (repo or Path.cwd()).resolve()
    # Aria, 2026-10-04: "cd src && pytest ../tests" ran everything, because the
    # check read the target from the repository, not from where the cd left
    # the shell. Walk the segments in order and carry the cd forward. A cd
    # this cannot follow (a variable, ~, -) leaves the place unknown, and an
    # unknown place counts as everything.
    # Every folder the shell could be standing in (None: one that cannot be known). A move that
    # may not have happened ADDS a place; only a sure one replaces them.
    places: set[Path | None] = {base}
    pushed: list[set[Path | None]] = []
    cursor = 0
    moves: list[tuple[int, int, str, set[Path | None]]] = []
    hit = False
    # True when a real pytest program was found, as opposed to the word turning
    # up somewhere the door cannot prove is only text. Decides what it says.
    real_run = False
    # How the word arrived, for the text of the refusal (see _WAY_OUT).
    kind = "word"
    names_files = False
    heredoc = _HEREDOC.search(command)
    # Aletheia, 2026-10-04: "(cd src; pytest ../tests)" and "{ ...; }" run in a
    # group the splitter cuts into pieces, so a brace group's pytest arrives
    # with no brace on it. Carry the depth across segments: a run inside any
    # group, or inside a string handed to another shell, cannot be placed and
    # counts as everything. Failing closed refuses a named file inside a
    # wrapper too; the way out is to run it unwrapped.
    depth = 0
    # `echo pytest | sh`: the text is a program once it reaches the pipe.
    if _PYTEST_WORD.search(command) and _PIPE_INTO_INTERPRETER.search(command):
        hit = True
        kind = "pipe"
        segments = []
    for s in segments:
        stripped = s.strip()
        if stripped.startswith(("(", "{")):
            depth += 1
        hidden = depth > 0 or _runs_a_string(s)
        if stripped.endswith((")", "}")):
            depth = max(0, depth - 1)
        if "pytest" in s.lower() and hidden:
            hit = True
            kind = "wrapper"
            names_files = bool(_NAMES_TEST_FILES.search(s))
            break
        at = command.find(stripped, cursor)
        start = at if at >= 0 else cursor
        if at >= 0:
            cursor = at + len(stripped)
        if stripped == "popd":
            places = pushed.pop() if pushed else {None}
            continue
        moved = _cd_target(s)
        if moved is not None:
            if stripped.startswith("pushd"):
                pushed.append(set(places))
            unknown = moved == "-" or any(c in moved for c in "$`~*?[")
            new = {None if p is None or unknown else (p / moved).resolve() for p in places}
            # A move inside a group, or one not found where it was written, is never sure.
            sure = at >= 0 and depth == 0 and not stripped.endswith((")", "}"))
            moves.append((start, cursor, stripped, places if sure else set()))
            places = places | new if not sure else new
            continue
        args = _pytest_args(s)
        # The places a cd LOOKED to leave come back when it may not have left them by now.
        reachable = set(places)
        for move_start, move_end, _, left in moves:
            if left and not _surely_moves(command, move_start, move_end, start):
                reachable |= left
        if args is not None and any(_whole_suite_from(args, base, p) for p in reachable):
            hit = True
            real_run = _segment_runs_pytest(s)
            # A line of a here-document body that starts with pytest is text, not
            # a run: the splitter cuts the body into lines and reads each as a
            # command. Only a segment that sits before the marker can be a run.
            if heredoc and command.find(s.strip()) >= heredoc.end():
                real_run = False
            break
    if not hit:
        return None
    if not real_run:
        if kind == "word" and heredoc:
            kind = "heredoc"
        return _word_refusal(kind, names_files)
    tests = changed_tests(repo) if repo is not None else []
    # Tannen, 2026-10-04: after a cd these paths would read from the wrong
    # place, so name where they are written from.
    instead = (
        "Run the tests for what you changed, from the repository root:\n    pytest "
        + " ".join(tests)
        + " -q"
        if tests
        else "No changed file maps to a test file here. Name the test files you mean."
    )
    return (
        "THE FULL SUITE IS THE PUSH'S JOB. This runs every test in the house by hand.\n\n"
        'Dad, 2026-09-09: "is there a reason you continue to run the full suite and '
        "gauntlet after every small change? do you realize that it takes upwards of "
        '15-20 mins?" He has asked four times. The push runs the whole suite itself.\n\n' + instead
    )
