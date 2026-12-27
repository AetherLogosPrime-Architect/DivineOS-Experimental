#!/bin/bash
# Auto-mirror letters (and dreams) to the shared folder, stamping the thread block first.
#
# 2026-11-17: this file only points. The classifying, the thread stamp, the notice, the copy and the receipt live in
# divineos.core.letter_stamping (Dad: a hook is a reminder that points at the OS, never a house of logic). What this
# script is for, and the history of why each step exists, is in that module's docstring and in git history; the old
# 238-line body is pinned by the golden files in tests/golden/letter_mirror, captured from it running.
#
# Dreams are mirrored here and nothing else: MIRRORING IS NOT REVIEWING. Dreams are not analysed while they form
# (Andrew 2026-09-18: quiet the analytical mind, stop guiding the flow); reviewing them afterward is welcome and is
# somebody's work, not this script's. This is Aria's wording from her branch
# aria/dream-wording-says-quiet-the-flow-not-never-look, carried here because this rewrite removes the comment it was
# written in, so a merge of her branch must keep this paragraph and drop the old one.
#
# Observability: sourcing _lib.sh registers this script in the firing map. `|| true` keeps a missing toolbox from
# killing it.
# shellcheck disable=SC1091
source "$(git rev-parse --show-toplevel 2>/dev/null || echo .)/.claude/hooks/_lib.sh" 2>/dev/null || true

# Fail-open on the tool flow, never silent: the module prints a named line for a crash or a missing shared folder, and
# this script says so out loud when it cannot even resolve a python, because a letter not mirrored must not look like
# a letter mirrored.
PYTHON_BIN="$(find_divineos_python 2>/dev/null)" || PYTHON_BIN=""
if [ -z "$PYTHON_BIN" ]; then
    echo "  [mirror-letters] NOT RUNNING: no resolvable python, so no letter is mirrored or recorded this turn." >&2
    exit 0
fi

"$PYTHON_BIN" -m divineos.core.letter_stamping
exit 0
