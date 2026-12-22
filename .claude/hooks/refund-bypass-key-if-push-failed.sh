#!/bin/bash
# refund-bypass-key-if-push-failed.sh -- PostToolUse(Bash): a key is not spent by a push that never lands.
#
# MINE, and here is why. check-branch-on-push spends the one bypass key at CHECK time, before the push has
# run. A push stopped by anything else (a remote that was never added, a second check inside git's own
# pre-push hook, the network) cost the key twice in one afternoon, 2026-11-15, and Dad said: "a failed
# bypass should never waste your key". This hook runs after every Bash command, asks the REMOTE whether
# what was pushed landed (core/bypass_key.refund_if_not_landed), and gives the key back only on a clear
# "no" for every named ref. It never reads the exit code (correction #227). It never blocks anything: an error
# in the hook itself is silent and leaves the key spent. ONE exception mints on purpose (Dad, 2026-11-15, "so you
# can try something else"): when the remote cannot be asked, the key is returned ONCE per unrepaired lock
# ('refunded-on-doubt'), and the hook says so out loud. A push still running in the background is never refunded.
# walk-5195f6e0680e; draft docs/drafts/a_key_is_not_spent_by_a_push_that_never_lands_draft_2026-11-15.md.

set +e

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0  # fail-soft: outside a git tree there is no push to refund, and a hook that runs after every command must say nothing
[ -z "$REPO_ROOT" ] && exit 0
cd "$REPO_ROOT" || exit 0

INPUT=$(cat)

# shellcheck disable=SC1091
source "$REPO_ROOT/.claude/hooks/_lib.sh" 2>/dev/null || exit 0
PYTHON_BIN="$(find_divineos_python)" || exit 0

printf '%s' "$INPUT" | "$PYTHON_BIN" -c "
import json, sys


def say(text):
    # The ONLY channel that reaches the agent from an after-command hook is a JSON additionalContext; plain
    # stdout is discarded and stderr was thrown away by the redirect below, so every message this hook had was
    # silent until 2026-12-13 (found testing it for real after Aether's hostile read). The pipeline hook
    # measured the same thing on 2026-08-08.
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': text}}))


try:
    data = json.loads(sys.stdin.read() or '{}')
    cmd = (data.get('tool_input') or {}).get('command', '') or ''
    from divineos.core.push_detection import is_git_push_command, push_cwd
    if not cmd or not is_git_push_command(cmd):
        sys.exit(0)
    from divineos.core import bypass_key as bk
    if bk.was_backgrounded(data.get('tool_input'), data.get('tool_response')):
        # A backgrounded command returns at once, before the push has finished, so asking the remote now would
        # read 'not there' for a push that is about to land and hand the key back (Aether's hostile read,
        # 2026-12-13). The key stays spent; nothing is asked of the remote.
        say(
            '[bypass-key] that push is still running in the background, so I did not ask the remote yet and '
            'the key stays spent. When it finishes, git ls-remote tells you whether it landed; if it never '
            'did, tell Dad and the key can be reissued.'
        )
        sys.exit(0)
    result = bk.refund_if_not_landed(bk.REFUND_GATE, cmd, cwd=push_cwd(cmd))
    if result == 'refunded':
        say(
            '[bypass-key] that push did not land, so your bypass key is back: it was never used. '
            '(The remote was asked, not the exit code.)'
        )
    elif result == 'chained':
        say(
            '[bypass-key] that command held something after the push besides output handling, so the key '
            'stays spent: a second push could have undone the first, and the remote is asked only afterwards.'
        )
    elif result == 'refunded-on-doubt':
        say(
            '[bypass-key] I could not tell whether that push landed (check git ls-remote), so your key is '
            'back, once, so you can try something else. A second doubt waits for a merged fix.'
        )
except Exception:
    sys.exit(0)
" 2>/dev/null  # fail-soft: a refund that errors leaves the key spent (the safe side) and must never disturb the command it follows

exit 0
