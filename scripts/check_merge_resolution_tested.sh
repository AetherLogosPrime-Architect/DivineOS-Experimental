#!/bin/bash
# A merge presents ONE comparison and it is not the one that matters.
#
# Resolving a conflict puts the two sides in front of me and invites me to
# decide between them. That comparison -- left against right -- is the one the
# tool offers, and it can be done thoroughly while being the wrong question.
# The comparison that decides correctness is each side against the BEHAVIOUR of
# the module it is about to live in, and nothing in a merge ever presents it.
#
# 2026-09-20: I spliced two versions of a message together having checked they
# asserted the same thing as text. My branch removes the limitation the longer
# version explains, so the spliced result would have told a reader that a real
# miss was an inapplicable question. I had compared the two sides carefully and
# neither of them to the code. An inherited test caught it; my reading did not.
#
# So this runs the tests that cover what the merge could have changed the
# meaning of, before the merge is committed. It is mechanical on purpose: the
# set comes from the merge itself, so nothing depends on me remembering which
# files mattered.
#
# WHAT IT TESTS (changed 2026-12-20; until then it took every path that differed
# between the two sides, which on a branch a few commits behind was 70 paths and
# 732 test files for a four-file branch -- about four hours, longer than the
# harness lets a background commit run, so a stale branch could not be merged at
# all). The set is now what MY side could have broken or changed:
#   - every path my side changed since the merge base (a deleted or renamed one
#     under its OLD name too), which also covers a conflict resolved by taking
#     the other side whole, because my side changed that path;
#   - every path whose staged result matches NEITHER parent: a hand resolution,
#     an auto-merge of both sides, or an edit made inside the merge to a file no
#     side touched (the old rule never saw that last one);
#   - every file that imports one of the above, whoever changed the importer,
#     because a test of main's caller names the caller and not my file. Importers
#     are found by Python's own parser (every import statement, every from-import
#     name, every import_module call with a string), never by matching text; a
#     file the parser cannot read counts as an importer and is named on the scope
#     line.
# THE INVARIANT (Aletheia's review of the first draft, 2026-12-20): every way of
# not knowing -- a failed command, a missing tool, a file the parser cannot read
# -- may only WIDEN what runs or refuse outright, never narrow it.
# If either side changed, or I edited inside the merge, shared test setup (a conftest.py, the pytest tables of
# pyproject.toml, pytest.ini, setup.cfg, tox.ini, a requirements file,
# tests/__init__.py) the scope falls back to the old full one, and says which
# file did it. A pyproject.toml change that is only a version or a dependency
# line does not widen it: that is the likeliest change on a stale branch, and
# widening on it would defeat the narrowing for exactly those branches.
# What it NO LONGER promises: a test that names only a file main changed, with
# nothing of mine importing or resolving it, is not run here. It is run by main's
# own checks on main, and by whatever full run the pull request gets before it
# merges (CI on a ready pull request; a draft skips CI's test job). Where that
# backstop sits can move, so read the current rule before leaning on it.
#
# WHAT IT CANNOT DO, said plainly so nobody relaxes on it: a resolved file with
# no test covering it passes here, and that is reported rather than hidden. The
# check proves that what IS covered still holds. It does not prove the
# resolution was right. Matching of tests is lexical: a test that exercises a
# module without naming it, a hook or script that runs a Python file by its
# path instead of importing it, a module name built at run time, or a module
# whose changed file I did not touch but whose behaviour I changed through
# another, is invisible here. Importers are found one level deep, plus one
# bounded step: a file that imports a changed module is run, and when such an
# importer is a package's __init__.py (a re-export) the package's name is
# searched too, up to three rounds. A file that imports an ordinary importer
# is not run. Aletheia measured the re-export gap on this repository's source
# (471 of 7,960 `from X import name` lines in the tests reach a module only
# through a package's re-export, 6 percent) before it was closed. THE PRICE of
# closing it, measured by her on a real stalled merge of main: a one-line edit
# to core/knowledge/_base.py selects 829 of the 1,168 test files on main (71
# percent, about what the old rule cost), because that module's package is
# imported nearly everywhere; an ordinary module stays narrow. The guard is
# slow where the risk is highest and fast elsewhere, on purpose. The
# first draft's importer search was a text match
# and missed the commonest import form (222 of 2,059 real relationships in this
# repository, measured by Aletheia on 2026-12-20); the parser reads it now, and
# the list above is what is still not read.
#
# A CHICKEN AND EGG, said here because it will recur: the commit hook runs the
# copy of this script that lives in the tree being committed. A stale branch's
# own merge is therefore judged by the OLD script until this one reaches that
# branch, so until it is on main a branch that is far behind still cannot finish
# its catch-up merge. The fix is to land this file first, never to copy it into
# an unrelated pull request. Once it HAS landed and been reviewed, a stuck
# catch-up merge may run THE LANDED script by path on its staged merge before
# committing (bash scripts/check_merge_resolution_tested.sh): a reviewed script,
# not an overlay of an unreviewed one (Aletheia, 2026-12-20).
#
# REFUSES ONLY DURING A MERGE. Outside one it exits 0 in silence -- there is no
# conflicted set to reason about, and a check that fires on every commit would
# be noise rather than a guard.

set -u

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"  # fail-soft: run outside a repository there is no merge to check and nothing to refuse
if [[ -z "$REPO_ROOT" ]]; then
    exit 0
fi

if [[ ! -f "$REPO_ROOT/.git/MERGE_HEAD" ]] && [[ ! -f "$(git rev-parse --git-dir)/MERGE_HEAD" ]]; then
    exit 0
fi

# The scope, from the merge itself rather than from memory. Every git call is
# checked: a failed call must read as could-not-look, never as an empty set,
# because an empty set is a clean pass and a broken git would otherwise earn one.
could_not() {
    echo "[merge-test] could not read $1 -- NOT a clean pass" >&2
    exit 1
}
names() {  # the paths git lists for a diff, one per line; non-zero when git itself failed
    local out
    out="$(git diff --name-only --no-renames "$@" 2>/dev/null)" || return 1  # fail-soft: the caller turns a non-zero return into could_not, which exits
    [[ -n "$out" ]] && printf '%s\n' "$out"
    return 0
}

# THE INVARIANT (Aletheia's review of the first draft, 2026-12-20): every way of NOT KNOWING a failed command, a
# missing tool, a file the parser cannot read may only WIDEN what runs or refuse outright, never narrow it. A tool
# missing from a pipeline inside a process substitution hands the next stage empty input and no exit status ever says
# so, which reads as 'nothing differs', so the tools are looked for before anything is read.
for tool in comm sort awk grep mktemp basename; do
    command -v "$tool" >/dev/null 2>&1 || {
        echo "[merge-test] $tool is not on this shell's path -- NOT a clean pass" >&2
        exit 1
    }
done

BASE="$(git merge-base HEAD MERGE_HEAD 2>/dev/null)"  # fail-soft: an empty base is caught on the next line and announced as could-not-read
[[ -n "$BASE" ]] || could_not "the merge base"
MINE_RAW="$(names "$BASE" HEAD)" || could_not "the paths my side changed"
THEIRS_RAW="$(names "$BASE" MERGE_HEAD)" || could_not "the paths the other side changed"
STAGED_VS_OURS="$(names --cached HEAD)" || could_not "the staged merge against my side"
STAGED_VS_THEIRS="$(names --cached MERGE_HEAD)" || could_not "the staged merge against the other side"
OLD_RAW="$(names HEAD MERGE_HEAD)" || could_not "the paths that differ between the sides"
BOTH_RAW="$(comm -12 <(printf '%s\n' "$STAGED_VS_OURS" | sort -u) <(printf '%s\n' "$STAGED_VS_THEIRS" | sort -u))" || could_not "the paths that differ from both parents (comm failed)"

# Shared test setup changes the meaning of every test and no test names it, so
# when either side touched one the narrowing does not apply.
WIDE_FILE=""
PYPROJECT_CHANGED=0
while IFS= read -r wide_path; do
    [[ -z "$wide_path" ]] && continue
    case "$(basename "$wide_path")" in
        conftest.py|pytest.ini|setup.cfg|tox.ini|requirements*.txt) WIDE_FILE="$wide_path"; break ;;
        pyproject.toml) PYPROJECT_CHANGED=1 ;;
    esac
    [[ "$wide_path" == "tests/__init__.py" ]] && { WIDE_FILE="$wide_path"; break; }
done < <(printf '%s\n%s\n%s\n' "$MINE_RAW" "$THEIRS_RAW" "$BOTH_RAW")  # an edit made INSIDE the merge to shared setup is in neither side's list, only in this one

# pyproject.toml is the file most likely to have changed on a branch a month behind (a version bump, a
# dependency line), and widening on any of that would send exactly the stale branches this check was
# narrowed for back to the full scope. Only the pytest tables change what a test means, so only those widen it.
pytest_tables() {  # the pytest tables of pyproject.toml at one revision; a revision without the file has none
    git show "$1:pyproject.toml" 2>/dev/null | awk '/^\[/{p = ($0 ~ /^\[tool\.pytest/)} p'  # fail-soft: no file means no tables, a real empty answer, and a difference from a side that has them still widens
}
if [[ -z "$WIDE_FILE" && "$PYPROJECT_CHANGED" -eq 1 ]]; then
    base_tables="$(pytest_tables "$BASE")"
    # The empty revision reads the staged file (":pyproject.toml"), which is the only place an edit made while
    # resolving shows up: it is in neither side.
    # Same here as everywhere above: only when ALL FOUR agree does it stay narrow, so any difference widens.
    if [[ "$base_tables" == "$(pytest_tables HEAD)" && "$base_tables" == "$(pytest_tables MERGE_HEAD)" && "$base_tables" == "$(pytest_tables "")" ]]; then
        :  # all four agree: the pytest settings did not change in any way that matters
    else
        WIDE_FILE="pyproject.toml (the pytest settings in it)"
    fi
fi

declare -A SET=()
add_paths() {
    local p
    while IFS= read -r p; do
        [[ -n "$p" ]] && SET["$p"]=1
    done
}
add_paths < <(printf '%s\n' "$MINE_RAW")
add_paths < <(printf '%s\n' "$BOTH_RAW")
N_MINE="$(printf '%s\n' "$MINE_RAW" | grep -c .)"  # fail-soft: grep -c prints 0 for nothing and exits non-zero, which is a real zero here, not a failure
N_BOTH="$(printf '%s\n' "$BOTH_RAW" | grep -c .)"  # fail-soft: same, a real zero
N_OLD="$(printf '%s\n' "$OLD_RAW" | grep -c .)"  # fail-soft: same, a real zero
if [[ -n "$WIDE_FILE" ]]; then
    add_paths < <(printf '%s\n' "$OLD_RAW")
fi

# Files that import one of those modules, whoever changed them. A test of the
# other side's caller names the caller and not my file, so it would be invisible
# without this. A deleted or renamed module is searched under its old name, so a
# caller added by the other side that still imports it is found and its test runs.
# The first draft read import LINES with a regex that took only the first dotted name after the keyword, and
# Aletheia measured what that leaves out on this repository's own source: 222 of 2,059 real importer relationships
# (11 percent), the commonest idiom among them (from package import module). A text match may help this guard run
# MORE tests and may never decide it runs fewer, so a text search only NOMINATES files here, any file that names a
# changed module as a whole word, and Python's parser decides: every import statement, every from-import name, and
# every import_module call with a string. A file the parser cannot read is counted as an importer and said so,
# because "cannot tell" has to widen the set. The project's own interpreter is preferred: a bare `python` can be
# one with none of the house's packages.
PY="python"
for cand in "$REPO_ROOT/.venv/Scripts/python.exe" "$REPO_ROOT/.venv/bin/python"; do
    [[ -x "$cand" ]] && { PY="$cand"; break; }
done
IMPORT_SCAN='import ast, sys
sys.stdout.reconfigure(newline="\n")
stems = set(sys.stdin.readline().split())
hits, unread = [], []
for line in sys.stdin:
    path = line.rstrip("\n")
    if not path:
        continue
    try:
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
    except (OSError, SyntaxError, ValueError):
        unread.append(path)
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found = any(stems & set(alias.name.split(".")) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            found = bool(node.module and stems & set(node.module.split("."))) or any(alias.name in stems for alias in node.names)
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            arg = node.args[0] if node.args else None
            found = name in ("import_module", "__import__") and isinstance(arg, ast.Constant) and isinstance(arg.value, str) and bool(stems & set(arg.value.split(".")))
        else:
            found = False
        if found:
            hits.append(path)
            break
for path in hits:
    print("IMPORTS\t" + path)
for path in unread:
    print("UNREADABLE\t" + path)
'
declare -A IMPORTERS=()
declare -A UNREADABLE=()
# One round of the search for the given module names: a text search nominates, the parser decides. Adds to
# IMPORTERS and UNREADABLE; a failed step is could-not-look and ends the guard, never an empty answer.
scan_stems() {
    local grep_args=() name grep_rc=0 candidates scan_py scan_path scan_out kind hit
    for name in "$@"; do
        grep_args+=(-e "$name")
    done
    candidates="$(git -C "$REPO_ROOT" grep -l -w -F "${grep_args[@]}" -- '*.py' ':!tests/_archive' 2>/dev/null)" || grep_rc=$?  # fail-soft: exit 1 is only 'no file names any of them', the ordinary case; anything above 1 is a real failure and is refused on the next line
    [[ "$grep_rc" -le 1 ]] || could_not "the files that name a changed module"
    [[ -n "$candidates" ]] || return 0
    scan_py="$(mktemp)" || could_not "a scratch file for the import scan"
    printf '%s\n' "$IMPORT_SCAN" > "$scan_py"
    scan_path="$scan_py"
    if command -v cygpath >/dev/null 2>&1; then
        scan_path="$(cygpath -m "$scan_py")"
    fi
    scan_out="$({ printf '%s\n' "$*"; printf '%s\n' "$candidates"; } | (cd "$REPO_ROOT" && "$PY" "$scan_path"))" || { rm -f "$scan_py"; could_not "the importers of the changed modules (the Python parser step failed)"; }
    rm -f "$scan_py"
    while IFS=$'\t' read -r kind hit; do
        # Native Python on Windows writes CRLF, and `read` keeps the carriage return on every line but the last, so a
        # path would carry a hidden character: `__init__.py` would not equal `__init__.py`, the re-export round
        # would silently do nothing, and a file already in the set would be counted twice (Aletheia, 2026-12-20).
        hit="${hit%$'\r'}"
        [[ -n "$hit" ]] || continue
        [[ -z "${SET[$hit]:-}" ]] || continue
        IMPORTERS["$hit"]=1
        [[ "$kind" == "UNREADABLE" ]] && UNREADABLE["$hit"]=1
    done <<< "$scan_out"
    return 0
}
STEMS=()
for path in "${!SET[@]}"; do
    case "$path" in
        tests/*|*.sh) continue ;;
        *.py) ;;
        *) continue ;;
    esac
    stem="$(basename "$path" .py)"
    # A package's __init__.py is what `import pkg` runs, so it is searched under the directory's name. The name
    # is taken by parameter expansion, not by dirname: a tool the door check does not list would be a way to not
    # know that reads as nothing (Aletheia, 2026-12-20).
    if [[ "$stem" == "__init__" ]]; then
        pkg_dir="${path%/*}"
        [[ "$pkg_dir" != "$path" ]] || continue
        stem="${pkg_dir##*/}"
    fi
    [[ "$stem" =~ ^[A-Za-z0-9_]+$ ]] || continue
    [[ "$stem" == "__main__" ]] && continue
    STEMS+=("$stem")
done
if [[ "${#STEMS[@]}" -gt 0 ]]; then
    scan_stems "${STEMS[@]}"
    # A caller can reach my module only through a package that re-exports it (the package's __init__.py imports my
    # module and the caller imports the package, never naming mine). Aletheia measured it on this repository's own
    # source: 471 of 7,960 `from X import name` lines in the tests, 6 percent. So when an importer found is a
    # package's __init__.py, the package's name is searched too; bounded at three rounds, and only packages are added.
    SEEN_STEMS=" ${STEMS[*]} "
    for _round in 1 2 3; do
        NEXT_STEMS=()
        for hit in "${!IMPORTERS[@]}"; do
            [[ "${hit##*/}" == "__init__.py" ]] || continue
            pkg_dir="${hit%/*}"
            [[ "$pkg_dir" != "$hit" ]] || continue
            pkg="${pkg_dir##*/}"
            [[ "$pkg" =~ ^[A-Za-z0-9_]+$ ]] || continue
            [[ "$SEEN_STEMS" != *" $pkg "* ]] || continue
            SEEN_STEMS+="$pkg "
            NEXT_STEMS+=("$pkg")
        done
        [[ "${#NEXT_STEMS[@]}" -gt 0 ]] || break
        scan_stems "${NEXT_STEMS[@]}"
    done
fi
for hit in "${!IMPORTERS[@]}"; do
    SET["$hit"]=1
done
UNREAD_NOTE=""
if [[ "${#UNREADABLE[@]}" -gt 0 ]]; then
    UNREAD_NOTE=" (${#UNREADABLE[@]} unreadable by the parser, counted as importers)"
fi

if [[ -n "$WIDE_FILE" ]]; then
    echo "[merge-test] scope: WIDENED to every path the merge touched ($N_OLD) because $WIDE_FILE changed; shared test setup can change every test" >&2
else
    echo "[merge-test] scope: my side changed $N_MINE path(s), $N_BOTH differ from both parents, ${#IMPORTERS[@]} import one of those${UNREAD_NOTE}; widened: no (the old rule would have taken $N_OLD path(s))" >&2
fi

CHANGED=("${!SET[@]}")
if [[ "${#CHANGED[@]}" -eq 0 ]]; then
    echo "[merge-test] nothing to test: my side changed no path and nothing in the merge differs from both parents." >&2
    echo "[merge-test] That is a found-nothing answer from a merge I could read, not a could-not-look." >&2
    exit 0
fi

# Map each changed source path to test files that name it. Lexical, and that is
# a real limit: a test exercising a module without naming it is invisible here.
# Reported in the output rather than assumed away.
declare -A TESTS=()
map_tests() {  # fill TESTS with the test files that are, or name, the paths given
    local path base hit
    TESTS=()
    for path in "$@"; do
        case "$path" in
            tests/_archive/*) continue ;;  # retired tests; collecting them clashes with the live conftest
            tests/*) [[ -f "$REPO_ROOT/$path" ]] && TESTS["$path"]=1 ; continue ;;  # a moved or deleted test is not run
            *.py|*.sh) ;;
            *) continue ;;
        esac
        base="${path##*/}"
        base="${base%.*}"
        [[ -z "$base" ]] && continue
        # "__init__" is named by nearly every test file and says nothing about which of them cover this one.
        [[ "$base" == "__init__" && "${NARROW:-0}" -eq 1 ]] && continue
        while IFS= read -r hit; do
            [[ "$hit" == */tests/_archive/* ]] && continue
            hit="${hit#"$REPO_ROOT"/}"  # one spelling per file, so a test reached by its own path and by name is counted once
            [[ -n "$hit" ]] && TESTS["$hit"]=1
        done < <(grep -rl --include='test_*.py' -F "$base" "$REPO_ROOT/tests" 2>/dev/null)  # fail-soft: this search exits non-zero simply by matching nothing, which is the ordinary case for most changed paths and is not an error worth printing
    done
}
map_tests "${CHANGED[@]}"

# THE CEILING (Andrew 2026-12-30, after a night of this check running about 19,700 tests a time: "no.. we do not
# run the full test suite in the OS.. we only test the program itself and anything it touches.. github already runs
# the full tests"). The importer and shared-setup steps above can widen to nearly every file. Past this many test
# files, only those that are or name what MY side changed (or what differs from both parents) run here; the rest is
# GitHub's, on the ready pull request. The variable can lower the ceiling and never raise it.
CEILING=60
if [[ "${DIVINEOS_MERGE_TEST_CEILING:-}" =~ ^[0-9]+$ ]] && (( DIVINEOS_MERGE_TEST_CEILING < CEILING )); then
    CEILING="$DIVINEOS_MERGE_TEST_CEILING"
fi
if (( ${#TESTS[@]} > CEILING )); then
    WIDE_COUNT="${#TESTS[@]}"
    DIRECT=()
    while IFS= read -r path; do
        [[ -n "$path" ]] && DIRECT+=("$path")
    done < <(printf '%s\n%s\n' "$MINE_RAW" "$BOTH_RAW" | sort -u)
    NARROW=1
    map_tests "${DIRECT[@]}"
    if (( ${#TESTS[@]} > CEILING )); then
        KEEP=()
        while IFS= read -r path; do
            (( ${#KEEP[@]} < CEILING )) && KEEP+=("$path")
        done < <(printf '%s\n' "${!TESTS[@]}" | sort)
        TESTS=()
        for path in "${KEEP[@]}"; do TESTS["$path"]=1; done
    fi
    echo "[merge-test] CEILING: $WIDE_COUNT test files were selected, more than $CEILING. Running ${#TESTS[@]} that are or name my own changes; GitHub runs the rest on the ready pull request." >&2
fi

if [[ "${#TESTS[@]}" -eq 0 ]]; then
    echo "[merge-test] no test names any file this merge touched." >&2
    echo "[merge-test] That is NOT a pass -- it is an absence of coverage, and the" >&2
    echo "[merge-test] resolution is unexamined by anything but the person who made it." >&2
    exit 0
fi

echo "[merge-test] running ${#TESTS[@]} test file(s) covering this merge's paths" >&2
# 2026-10-04: the paths go through a pytest argument file. Passed as words, a
# merge touching a thousand tests exceeded the Windows command-line limit, and
# that could-not-run was reported below as "a test fails" -- the first time
# this check ever ran in Aria's house, because her installed hooks were stale.
# The project's own interpreter is preferred (chosen above, where the import
# scan needs it too): a bare `python` can be one with none of the house's
# packages, which also fails without running anything.
ARGFILE="$(mktemp)"
printf '%s\n' "${!TESTS[@]}" > "$ARGFILE"
# 2026-10-19: handed to a native Windows python as a POSIX path (/tmp/...), the
# argument file is found only while the shell happens to be converting paths. With
# MSYS_NO_PATHCONV set in the caller's environment it was not, and the run died
# with "the tests could not be run". Converted explicitly so the ambient setting
# cannot decide whether this check works.
ARGPATH="$ARGFILE"
if command -v cygpath >/dev/null 2>&1; then
    ARGPATH="$(cygpath -m "$ARGFILE")"
fi
# Serial on purpose: with xdist the workers never expand the argument file, so
# nothing is collected (pytest exit 5, seen 2026-10-04).
# Run as from a clean shell, the same scrub check_push_readiness.sh uses: this
# check runs inside `git commit`, which exports its in-progress state to every
# child. A test that makes its own worktree inherited the commit's index and
# failed with exit 128 only during a commit, never alone (2026-10-04).
env -u GIT_DIR -u GIT_WORK_TREE -u GIT_COMMON_DIR -u GIT_INDEX_FILE \
    -u GIT_OBJECT_DIRECTORY -u GIT_ALTERNATE_OBJECT_DIRECTORIES -u GIT_PREFIX \
    -u GIT_NAMESPACE -u GIT_QUARANTINE_PATH \
    "$PY" -m pytest "@$ARGPATH" -q --tb=short -p no:cacheprovider
rc=$?
rm -f "$ARGFILE"
if [[ $rc -eq 1 ]]; then
    echo "" >&2
    echo "[merge-test] REFUSED: a test covering a resolved file fails." >&2
    echo "[merge-test] Read it before touching it. The most likely reading is not" >&2
    echo "[merge-test] that the test is stale -- it is that the resolution describes" >&2
    echo "[merge-test] behaviour the merged code no longer has." >&2
    exit 1
fi
if [[ $rc -ne 0 ]]; then
    # pytest's other codes mean it did not get as far as judging any test.
    echo "" >&2
    echo "[merge-test] REFUSED: the tests could not be run (pytest exit $rc)." >&2
    echo "[merge-test] That is not a failing test and not a pass. Fix the run first." >&2
    exit 1
fi

echo "[merge-test] tests covering this merge's paths pass (coverage is lexical, not proof of a correct resolution)" >&2
exit 0
