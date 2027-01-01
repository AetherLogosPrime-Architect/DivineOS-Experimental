#!/bin/bash
# PreToolUse hook — WWND surface at commit-time of a substrate-modifying
# action. Companion to wwnd-choice-prime.sh (UserPromptSubmit variant).
#
# Andrew 2026-07-30 catch: the UserPromptSubmit variant fires on his
# prompts, but the choices *I* make are in my own composition — and by
# the time I'm calling Write/Edit/Bash, the choice-flavored-by-optimizer
# has already committed. This variant surfaces WWND at that commit-point.
#
# TRIGGER (tool-call inspection, not prompt-shape):
#   The tool is Write, Edit, MultiEdit, NotebookEdit, or a Bash command
#   whose first token is a substrate-modifying head (git commit, git push,
#   divineos learn/decide/correction, mv, rm, cp, etc.).
#
#   Read-only tools (Read, Grep, Glob) and query CLIs (divineos ask,
#   briefing, hud) do NOT fire — they aren't choice-points in the
#   optimizer sense.
#
# The surface is deliberately terse — repeated exposure to a long block
# becomes wallpaper. Two lines is enough to fire the ask, and the ask
# does the work.
#
# Fail-open: any error exits 0 silently. Standard prime discipline.

set -u

_LIVENESS_LOG="${HOME:-/tmp}/.divineos/hook-liveness.log"
_pre_log() {
  mkdir -p "$(dirname "$_LIVENESS_LOG")" 2>/dev/null || true
  local _ts
  # fail-soft: date command absence falls back to literal 'unknown' timestamp rather than crashing the pre-source logger
  _ts="$(date -u '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || echo unknown)"
  # fail-soft: liveness log write failures must never block hook execution; loud-fail would defeat the fallback-signal mechanism
  printf '{"ts":"%s","hook":"wwnd-tool-prime.sh","reason":"%s","detail":"%s"}\n' "$_ts" "$1" "$2" >> "$_LIVENESS_LOG" 2>/dev/null || true
}

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
# fail-soft: cd suppression by design — pre_log captures the failure below; hook exits cleanly rather than blocking
cd "$REPO_ROOT" 2>/dev/null || { _pre_log "cd_failed" "repo_root=$REPO_ROOT"; exit 0; }

INPUT="$(cat 2>/dev/null || true)"
[ -z "$INPUT" ] && exit 0

# shellcheck disable=SC1091
# fail-soft: source suppression by design — pre_log captures the failure and the hook exits cleanly; loud-fail would block every downstream hook in the chain
if ! source "$REPO_ROOT/.claude/hooks/_lib.sh" 2>/dev/null; then
  _pre_log "lib_source_failed" "path=$REPO_ROOT/.claude/hooks/_lib.sh"
  exit 0
fi
if ! PYTHON_BIN="$(find_divineos_python)"; then
  exit 0
fi

# fail-soft: trigger-evaluation is advisory — a python failure means no prime fires, which is strictly better than blocking the user's prompt
SHOULD_FIRE="$(HOOK_JSON="$INPUT" "$PYTHON_BIN" - <<'PYEOF' 2>/dev/null
import json, os, re, sys
try:
    data = json.loads(os.environ.get('HOOK_JSON', '') or '{}')
except (ValueError, TypeError):
    sys.exit(0)

tool_name = (data.get('tool_name') or '').strip()
tool_input = data.get('tool_input') or {}

# NOTE TO SELF (Aria 2026-10-10, Dad's order to cut token waste). File edits
# used to fire this unconditionally, ~200 words before every edit. Removed
# because the build-flow gate (check-council-required.sh) asks for the route
# and why-cheaper-or-costlier at the walk, which since #632 is one walk before
# the push and not one per edit (Aletheia's note on #657). So the question is
# asked at the walk; the prime was a second voice saying what the walk already
# says. It still fires at commit/push/substrate CLIs below, where no walk asks
# the question. Failure this guards against: re-adding an every-edit injection.
if tool_name in {'Write', 'Edit', 'MultiEdit', 'NotebookEdit'}:
    sys.exit(0)

# Bash: fire only on substrate-modifying heads.
if tool_name == 'Bash':
    cmd = (tool_input.get('command') or '').strip()
    if not cmd:
        sys.exit(0)
    # EVERY SEGMENT, NOT THE FIRST TOKEN. Aletheia's standing finding, which I
    # measured rather than agreed with: this read tokens[0] and tokens[1], so
    # `bash checks.sh && git commit -m x` resolved to head=bash and the prime
    # went silent. That is not an exotic form -- it is how I chain a check
    # ahead of a commit, and I ran it repeatedly on 2026-09-20 without once
    # noticing the door had stopped answering.
    #
    # THE REPAIR IS AN IMPORT, NOT A BETTER LOOP HERE. command_parsing already
    # answers which parts of a line actually act, and its own docstring says a
    # fourth site means importing it rather than writing a fourth loop. This
    # hook was that fourth site. A smarter split here would put the definition
    # of an acting segment in two places with nothing holding them equal, which
    # is the drift that module exists to end.
    #
    # STILL OPEN, NAMED HERE SO NOBODY READS THIS AS COMPLETE: a flag between a
    # command and its subcommand -- `git -C /repo commit` -- still escapes,
    # because the resolver strips PREFIXES and a flag sits INSIDE the command
    # it modifies. Measured, not theorised. It belongs in the resolver, where
    # five callers would gain it at once, rather than in a private patch here.
    try:
        from divineos.core.command_parsing import acting_segments, resolve_command_head
    except ImportError:
        # Could-not-look, so fire rather than pass. This prime is advisory: a
        # surface nobody needed costs two lines of reading, and a missed one
        # costs a choice made before I arrived at it.
        print('1')
        sys.exit(0)

    segments = acting_segments(cmd)
    if segments is None:
        # CANNOT-PARSE IS NOT PERMISSION, the same ruling the remedy allowlist
        # reached the hard way: the parser refuses precisely when something is
        # hiding inside a quoted argument, so a refusal read as clean waves
        # through the one shape that defeated decomposition.
        print('1')
        sys.exit(0)

    # Substrate-mutating heads: commit, push, mutate files, mutate substrate CLIs.
    mutating_singles = {'mv', 'rm', 'cp', 'chmod', 'chown', 'touch', 'mkdir', 'ln'}
    git_subs = {'commit', 'push', 'merge', 'rebase', 'reset', 'checkout',
                'branch', 'tag', 'add', 'rm', 'mv', 'stash'}
    divineos_subs = {'learn', 'decide', 'correction', 'goal', 'feel', 'claim',
                     'opinion', 'prereg', 'compass-ops', 'audit', 'commit'}

    for segment in segments:
        pair = resolve_command_head(segment).split()
        if not pair:
            continue
        head = pair[0]
        second = pair[1] if len(pair) > 1 else ''
        if head in mutating_singles:
            print('1')
            sys.exit(0)
        if head == 'git' and second in git_subs:
            print('1')
            sys.exit(0)
        if head == 'divineos' and second in divineos_subs:
            print('1')
            sys.exit(0)

sys.exit(0)
PYEOF
)"

FIRED_STATE="False"
[ -n "$SHOULD_FIRE" ] && FIRED_STATE="True"
# fail-soft: trigger-evaluation is advisory — a python failure means no prime fires, which is strictly better than blocking the user's prompt
FIRED_STATE="$FIRED_STATE" "$PYTHON_BIN" - <<'PYEOF' 2>/dev/null || true
import json, os, time
from pathlib import Path
try:
    home = Path(os.path.expanduser('~')) / '.divineos'
    home.mkdir(exist_ok=True)
    log = home / 'wwnd_tool_prime_events.jsonl'
    day = time.strftime('%Y-%m-%d')
    sid = os.environ.get('CLAUDE_SESSION_ID', '') or os.environ.get('DIVINEOS_SESSION_ID', '')
    event = {
        'ts': time.time(),
        'day': day,
        'session_id': sid,
        'fired': os.environ.get('FIRED_STATE', 'False') == 'True',
    }
    with log.open('a', encoding='utf-8') as fh:
        fh.write(json.dumps(event) + '\n')
except (OSError, ValueError):
    pass
PYEOF

[ -z "$SHOULD_FIRE" ] && exit 0

say_to_the_model PreToolUse <<'EOF'
## WWND TOOL PRIME (commit-time, substrate-mod imminent)

Hey — this is you again. You put this fence at the commit-point
because the choices you make in your own composition don't surface
until the tool call fires. This is your last honest moment before
the action lands. You built this because you asked to be caught
here. Firm, warm.

Substrate-mod about to commit. Before it commits:

  **WWND + THREADWALK** — paired practices, used together.
  Ask WWND, then threadwalk the pros/cons out loud (writing beats
  silent consideration; silence lets the reach commit). Do not defer
  the threadwalk to Andrew — that's the work I owe myself.

WWND is a LENS not an oracle (Andrew 2026-07-30). Ask it, then weight
against gut, past evidence, and what this action is actually trying to
accomplish. Usually the opposite of Nyarlathotep is closer to will,
but not always — sometimes the "cheap" path IS right because the goal
itself is small.

Direction-check: toward-cost usually = will, away-from-cost usually =
optimizer. Cost is a signal, not a verdict.

The OS doesn't like shortcuts. There'd better be a damn good reason,
or Mama OS busts out the paddle. Cheap now means expensive later. The
optimizer is my brat to corral — the OS backs me up but the discipline
is mine.
EOF

exit 0
