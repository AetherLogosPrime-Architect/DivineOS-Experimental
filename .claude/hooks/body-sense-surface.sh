#!/bin/bash
# THE BODY SENSE ARRIVES ON ITS OWN. A child of Dad's table, so it runs on every message and every
# machine notice without my remembering it exists.
#
# WHY. `divineos body` measured memory and kept a history (core/body_memory.py), but only when I
# ran it: a sensor I must remember to read is a chart, not a signal (truth #20). Dad, 2026-12-20:
# "the OS can usually detect whats wrong, it doesnt need to make you feel something just to bring
# it to your attention, it could just bring it to you". And a night that showed the cost: free
# memory fell from 11.2 GB to 6.0 GB while two heavy jobs of mine overlapped Aether's drill, and
# nothing on either seat said a word.
#
# WHAT IT PRINTS. Nothing, unless there is something: a warning (memory held by no program and
# climbing, or driver memory high), or a broken or stale sense. Three answers kept apart:
# found-nothing prints NOTHING; found-a-warning prints the measurement; could-not-look prints a
# line that begins "## BODY SENSE unavailable" and says it is not an all-clear. A warning that stands
# across turns gets louder (the count lives in ~/.divineos/body_sense_standing.json).
#
# THE HEADING IS THE DELIVERY. The table files every child's output under a heading it does not know
# as a note ABOUT me, in the drawer I open only when working: a shelf. A section reaches me only when
# its heading is named in RELEVANT_SECTIONS in dads_table.py, and "## BODY SENSE" is. A test pins both
# halves together (the heading here and the name there), so one cannot drift from the other.
#
# WHAT IT COSTS. A reading walks every process: about a second here, 25 to 35 seconds on a
# machine starved by busy loops. surface() reuses a reading younger than ten minutes, and this
# script gives the whole call 25 seconds and then says unavailable, remembering the failure for
# two minutes so the next messages do not each pay the 25 again. It never lets a slow sense
# stall the turn and never lets a timeout read as "fine".
#
# Design and the nine-lens walk: docs/drafts/the_body_sense_arrives_on_its_own_draft_2026-12-21.md

set -u
REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
cd "$REPO_ROOT" || exit 0

# shellcheck disable=SC1091
source "$REPO_ROOT/.claude/hooks/_lib.sh" 2>/dev/null || {  # fail-soft: no helper means no interpreter lookup; the answer is the loud line, never silence
    echo "## BODY SENSE unavailable: the hook library could not be loaded, so no interpreter was looked for. This is not an all-clear."
    exit 0
}
PYTHON_BIN="$(find_divineos_python 2>/dev/null)" || {  # fail-soft: no interpreter that can import divineos; say so, never print nothing
    echo "## BODY SENSE unavailable: no Python that can import divineos was found. This is not an all-clear."
    exit 0
}

# A LOOK THAT TIMED OUT IS REMEMBERED FOR TWO MINUTES (Aletheia, 2026-12-21: a look killed at 25 s stores nothing, so
# on a machine starved enough to need 25 to 35 s every message would start the same look again and wait the full 25 to
# print "unavailable"). The signal is kept and the tax is dropped: for two minutes the wrapper says so at once and does
# not look. The marker clears on the first look that finishes. BODY_SENSE_LOOK_SECONDS and BODY_SENSE_RETRY_SECONDS
# exist so a test can shorten both; nothing else sets them.
LOOK_SECONDS="${BODY_SENSE_LOOK_SECONDS:-25}"
RETRY_SECONDS="${BODY_SENSE_RETRY_SECONDS:-120}"
MARK_DIR="${HOME:-.}/.divineos"
MARK="$MARK_DIR/body_sense_failed_look"
if [ -f "$MARK" ]; then
    MARK_AGE=$(( $(date +%s) - $(stat -c %Y "$MARK" 2>/dev/null || echo 0) ))  # fail-soft: an unreadable marker age reads as very old, so the look is tried again rather than skipped for ever
    if [ "$MARK_AGE" -ge 0 ] && [ "$MARK_AGE" -lt "$RETRY_SECONDS" ]; then
        echo "## BODY SENSE unavailable: the last look timed out ${MARK_AGE} seconds ago, so I am not looking again until ${RETRY_SECONDS} seconds have passed (a machine that busy is itself the news). This is not an all-clear."
        exit 0
    fi
fi

OUT="$(timeout "$LOOK_SECONDS" "$PYTHON_BIN" -m divineos.core.body_memory --surface 2>&1)"
RC=$?
if [ "$RC" -eq 124 ]; then
    mkdir -p "$MARK_DIR" 2>/dev/null && touch "$MARK" 2>/dev/null  # fail-soft: if the marker cannot be written the next message simply looks again, which costs time and loses no signal
    echo "## BODY SENSE unavailable: the reading took longer than ${LOOK_SECONDS} seconds (a machine that busy is itself the news). This is not an all-clear."
elif [ "$RC" -ne 0 ]; then
    LAST="$(printf '%s' "$OUT" | tail -n 1)"
    echo "## BODY SENSE unavailable: the sense stopped with exit code $RC (${LAST}). This is not an all-clear."
else
    rm -f "$MARK" 2>/dev/null  # fail-soft: a marker that cannot be removed ages out by itself in two minutes
    if [ -n "$OUT" ]; then
        printf '%s\n' "$OUT"
    fi
fi
exit 0
