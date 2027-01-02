#!/usr/bin/env bash
# After a compaction, put the note I wrote before it straight into my context.
# Wired to SessionStart directly: the prompt-time roster never sees source=compact.
# Never blocks.

INPUT="$(cat 2>/dev/null || echo '{}')"
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
# shellcheck disable=SC1091
source "$REPO_ROOT/.claude/hooks/_lib.sh" 2>/dev/null || exit 0
PY="$(find_divineos_python 2>/dev/null)" || exit 0  # fail-soft: no interpreter, no note; the session still starts
[ -n "$PY" ] || exit 0
HOOK_INPUT="$INPUT" "$PY" -c '
import json, os, sys
if json.loads(os.environ.get("HOOK_INPUT") or "{}").get("source") != "compact":
    sys.exit(0)
sys.stdout.reconfigure(encoding="utf-8")
from divineos.core.carried_note import hand_back
print(hand_back())
'
exit 0
