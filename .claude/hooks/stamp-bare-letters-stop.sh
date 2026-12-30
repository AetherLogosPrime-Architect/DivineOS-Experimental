#!/bin/bash
# Backstop for the thread stamp: a letter that left without its place in the thread is stamped at
# Stop, or named.
#
# 2026-10-19. Three letters went out with no thread block and no notice. The stamper and its own
# "could not be counted" announcement lived in the SAME hook, so when that hook did not run, the failure and the
# report of the failure were both absent, and the silence read as a clean result. A reporter that fails the way it
# reports cannot report it. This runs from a different event (Stop), by a different command, and asks the one
# question the stamper cannot ask of itself: is there a letter of mine, new or changed, that carries neither?
#
# SCOPE, on purpose: only letters git reports as new or changed. It never reaches back and renumbers old history,
# and it says nothing on a clean turn.
#
# 2026-11-17: this file only points. Finding the changed letters, the placed check, the stamping and the decision to
# block live in divineos.core.letter_stamping.main_stop (Dad: a hook is a reminder that points at the OS, never a
# house of logic). A failed letter blocks the Stop (exit 2) and is named with its reason.

set -u

cat >/dev/null  # the Stop payload carries nothing this needs

ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null)}"  # fail-soft: outside any repository there are no letters to check, and the empty value exits cleanly on the guard below
ROOT="${ROOT//\\//}"  # a Windows path in a JSON string is only valid with forward slashes
[ -n "$ROOT" ] && [ -d "$ROOT/family/letters" ] || exit 0
cd "$ROOT" || exit 0

# shellcheck disable=SC1091
source "$ROOT/.claude/hooks/_lib.sh" 2>/dev/null || true  # fail-soft: an unloadable toolbox leaves the resolver undefined and the empty check below reports it out loud
PYTHON_BIN="$(find_divineos_python 2>/dev/null)" || PYTHON_BIN=""  # fail-soft: resolution failure lands as an empty value the check below can see
if [ -z "$PYTHON_BIN" ]; then
    echo "  [stamp-bare-letters] NOT CHECKING: no resolvable python, so no letter is being stamped or checked this turn." >&2
    exit 0
fi

"$PYTHON_BIN" -m divineos.core.letter_stamping --stop
rc=$?
if [ "$rc" -eq 2 ]; then
    # The module has already named each letter and why. The way out, said here too so the block is never a dead end:
    echo "  [stamp-bare-letters] Run: stamp a named letter by hand with: echo '{\"tool_input\":{\"file_path\":\"<its path>\"}}' | $PYTHON_BIN -m divineos.core.letter_stamping" >&2
    exit 2
fi
exit 0
