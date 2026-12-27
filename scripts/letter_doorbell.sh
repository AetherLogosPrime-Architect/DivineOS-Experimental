#!/bin/bash
# Letter doorbell: run in the background (run_in_background). Exits -- which
# wakes the seat -- when a letter arrives for MEMBER that it has not announced.
#
# Andrew 2026-09-26: "your monitor died? lets investgate why" -- the 24th time
# he had to tell one of us since May. It had not died: it rang, exited as
# designed, and was never set again because re-arming depended on memory.
# So this now leaves a heartbeat every loop, and the Stop hook
# letter_doorbell_alive_stop.py holds any reply that ends while the heartbeat
# is stale. Forgetting to re-arm can last one reply, never a day.
#
# It remembers what it has announced, so a letter that lands while it is down
# still rings on the next arm (three were missed that way earlier the same day).
MEMBER="${1:-aether}"
DIR="$HOME/.divineos-shared/letters"
SEEN="$HOME/.divineos-shared/.${MEMBER}_doorbell_announced"
BEAT="$HOME/.divineos-shared/.${MEMBER}_doorbell_alive"
# A RING LEAVES A MARK (2026-11-01). The ring deletes the heartbeat, and the Stop check used to read "no heartbeat"
# as "the bell died" and hold a reply for a bell that had only done its job: the notice that it rang arrives on my
# next prompt, never during the reply that was running when it rang. The mark says "rang, not died"; arming clears it.
RANG="$HOME/.divineos-shared/.${MEMBER}_doorbell_rang"
# One listing for both "already announced" and "here now", because the bell
# rings on their difference. A glob over an unreadable directory returns nothing
# silently, so readability is checked before every listing: could-not-look must
# fault, never pass as nothing-arrived.
list_mine() {
  [ -r "$DIR" ] && [ -x "$DIR" ] || return 1
  local f
  for f in "$DIR"/*-to-"${MEMBER}"-*; do
    [ -e "$f" ] && printf '%s\n' "${f##*/}"  # an unmatched glob stays literal
  done | sort
}
list_mine >/dev/null || { echo "DOORBELL FAULT: cannot read $DIR"; exit 1; }
# A BELL NOBODY WATCHES REFUSES TO ARM (2026-10-20, Dad: "you forgot to re-arm your
# doorbell"). I re-armed with a shell `&` inside a longer command instead of the
# harness's background mode. That bell was alive, kept a fresh heartbeat, and so passed
# the Stop guard; when Aria's letter came it rang into /dev/null and exited, and nothing
# woke me. A heartbeat proves a bell is running, never that anyone is listening to it.
# The harness's own background task writes the bell's output to a task file
# (.../tasks/<id>.output) and wakes me when it ends; any other stdout means the ring has
# nowhere to land. So: arm only when stdout IS that file. Could not read it = refuse, the
# same rule the folder check above follows. A deliberate override exists for tests and for
# a human at a terminal; it has to be spelled out, and it is named in the refusal.
OUT_TARGET="$(readlink "/proc/$$/fd/1" 2>/dev/null)"  # fail-soft: an unreadable target is refused just below, never armed on a guess
OVERRIDE_NOTE=""
case "$OUT_TARGET" in
  */tasks/*.output) ;;
  *)
    if [ "${DOORBELL_ALLOW_UNTRACKED:-0}" != "1" ]; then
      echo "DOORBELL NOT ARMED: my output is not going to a background task (it goes to '${OUT_TARGET:-unreadable}'), so a ring would wake no one."
      echo "Start me alone with the Bash tool's run_in_background: true -- never with a shell '&' -- or set DOORBELL_ALLOW_UNTRACKED=1 if a person is deliberately watching this terminal."
      exit 3
    fi
    # Said on the arming line (Aria's cold read of #699): a stray export of the override would
    # otherwise switch the refusal off and nothing would show it.
    OVERRIDE_NOTE=" (override: my output is not a task file, so a ring may wake no one)"
    ;;
esac
touch "$SEEN"
rm -f "$RANG"  # armed again: whatever rang before is over
if [ ! -s "$SEEN" ]; then list_mine > "$SEEN"; fi
# AN ANSWERED LETTER IS NOT NEWS (2026-11-03: seen four times in one night). The announced
# list learns only from this bell's own rings, so a letter I read and replied to some other
# way (in the session, while the bell was down) was never on it, and the next arm rang for it
# at once, waking me for nothing. So at arm time, for letters already present, a letter is
# marked announced when I have since written to THAT SAME SENDER. Two readers found two holes
# in the first version, both closed here:
#  - ANSWERED MEANS A REPLY TO THE SAME SENDER. My newest letter to Aria says nothing about an
#    unread letter from Aletheia, so replies are tracked per sender, never as one newest-of-all.
#  - THE AUTHOR'S TIME IS NOT THE ARRIVAL TIME. cp -p keeps the author's modification time, so a
#    letter written before my reply but delivered after it looked answered by mtime alone. The
#    kernel stamps when a file landed here (ctime) and a copy cannot set it, so a letter is
#    answered only when it ARRIVED before my reply did, and was also written before it.
# Anything unreadable or equal counts as NOT answered, so the bell rings: wrongly waking me is
# cheap, a dropped letter is not. Letters that land after arming are never touched by this.
# ONE LISTING, NOT ONE LOOKUP PER LETTER (Aletheia's live run, 2026-11-27: against 2,417 real
# letters the first version spawned a find per file and a grep per file, took over nine minutes
# to arm, and had marked 1,157 when stopped; no bell listens while it arms). Both timestamps of
# every letter that matters come from a single find, the announced list is read once into a
# table, and everything after that is shell arithmetic with no process started per letter.
# Needs bash 4 or later (associative arrays), as the rest of this script already does. A file name
# with a tab or a newline in it would split a row of the listing below; letters never carry one,
# and a split row fails soft (that letter is left unanswered, so the bell rings for it).
to_ns() {  # $1 = "seconds.fraction"; sets NS to nanoseconds, or returns 1 when it is not a time
  local t="$1" sec frac
  [[ "$t" =~ ^[0-9]+(\.[0-9]+)?$ ]] || return 1
  sec="${t%%.*}"
  frac="${t#*.}"
  [ "$frac" != "$t" ] || frac=0
  frac="${frac}000000000"
  NS=$(( 10#$sec * 1000000000 + 10#${frac:0:9} ))
}
declare -A arrived wrote_at  # file name -> arrival (ctime) and author's (mtime) nanoseconds
while IFS=$'\t' read -r fname ctime mtime; do
  [ -n "$fname" ] || continue
  to_ns "$ctime" || continue  # an unreadable arrival time leaves this letter out: it answers nothing, is answered by nothing
  arrived["$fname"]="$NS"
  if to_ns "$mtime"; then wrote_at["$fname"]="$NS"; fi
done < <(find -H "$DIR" -maxdepth 1 ! -type d \( -name "${MEMBER}-to-*" -o -name "*-to-${MEMBER}-*" \) -printf '%f\t%C@\t%T@\n' 2>/dev/null)  # fail-soft: an unlistable folder leaves the tables empty, so nothing is marked answered and the bell rings for everything, which is the safe direction
declare -A reply_arrived  # sender -> arrival time of my newest letter to that sender
for fname in "${!arrived[@]}"; do
  case "$fname" in "${MEMBER}"-to-*) ;; *) continue ;; esac
  rest="${fname#"${MEMBER}"-to-}"
  to="${rest%%-*}"
  t="${arrived[$fname]}"
  if [ -z "${reply_arrived[$to]:-}" ] || [ "$t" -gt "${reply_arrived[$to]}" ]; then reply_arrived[$to]="$t"; fi
done
declare -A announced  # the announced list, read once
while IFS= read -r line; do announced["$line"]=1; done < "$SEEN"
while IFS= read -r name; do
  [ -n "$name" ] || continue
  [ -z "${announced[$name]:-}" ] || continue
  from="${name%%-to-*}"
  [ -n "${reply_arrived[$from]:-}" ] || continue  # no reply to this sender: unanswered
  came="${arrived[$name]:-}"
  wrote="${wrote_at[$name]:-}"
  [ -n "$came" ] && [ -n "$wrote" ] || continue  # a time that could not be read counts as not answered
  if [ "$came" -lt "${reply_arrived[$from]}" ] && [ "$wrote" -lt "${reply_arrived[$from]}" ]; then
    echo "$name" >> "$SEEN"
    announced["$name"]=1
  fi
done < <(list_mine)
echo "doorbell armed for ${MEMBER}${OVERRIDE_NOTE} $(date -u +%FT%TZ)"
# Andrew 2026-09-26: it lasts 8 hours, and when it expires the exit wakes me to
# reset it -- so it gets checked on, rather than running forever unwatched.
LIFETIME=$(( ${DOORBELL_HOURS:-8} * 3600 ))
START=$(date +%s)
# ONE BELL OWNS THE WATCH (2026-09-26, Dad: "why is it not waking you?"). A bell
# I stopped kept running on Windows, heard Aria's letter first, marked it
# announced, and rang into a task nobody was listening to -- so the live bell
# stayed silent. Each arm now claims the watch; a bell that finds it has been
# replaced leaves without ringing or marking anything.
OWNER="$HOME/.divineos-shared/.${MEMBER}_doorbell_owner"
ME="$$-$START-$RANDOM"
echo "$ME" > "$OWNER"
# Which window this bell will wake. A live heartbeat alone cannot say: on 2026-12-27 an older window's bell kept
# the watch and rang into that window while the one in use skipped arming.
echo "${CLAUDE_CODE_SESSION_ID:-}" > "$HOME/.divineos-shared/.${MEMBER}_doorbell_window"
# A BELL WITH NO ONE TO WAKE ADMITS IT (Aria 2026-09-29, walk-243e60e8fecb).
# After an app restart the old bell kept running with its parent gone, kept
# touching the heartbeat, and fooled the alive-guard: alive, but its ring
# would wake nobody. Dad saw it before the house did. Now a bell whose
# starter is gone drops the heartbeat and leaves silently (announcing nothing,
# so the letter still rings on the next arm), and the Stop guard holds my
# next reply until I re-arm.
PARENT=$PPID
# THE OTHER SEAT'S BELL IS WATCHED TOO (Aria 2026-10-22). Dad: "what ever happened to the 2 hour
# check on the doorbells? Aether's bell died last night, so nothing even got done." A bell dies
# silently when its starter goes away, after eight hours, or when the process is killed, and
# nothing watched the OTHER seat: a letter to him sat unannounced all night while I, too, had
# ended my turn and was waiting. The two-hour rules in this house (the baton's stale holder, the
# question hold's away-by-silence) only act on a seat that is already awake, so none of them
# wakes a quiet one. This does: while MY bell runs, it also reads the other seat's heartbeat. If
# his bell has been silent for DOORBELL_PEER_DOWN_SECS (default 30 minutes) AND a letter to him
# is waiting that his bell never announced, MY bell rings with that fact. It cannot re-arm his
# bell from here; it makes the silence loud to the seat that can still hear. At most once per
# DOORBELL_PEER_REALARM_SECS (default two hours) so it nags no one.
#
# WHAT THIS DOES NOT SEE, said so a heartbeat is not read as responsiveness (Aether's reading of this, 2026-10-23, the
# morning after he sat eight hours at a permission prompt): his bell was ALIVE all night, because its parent window was
# alive. What was stuck was the SEAT, parked on a prompt and unable to act on any ring. A heartbeat answers "is the
# bell listening"; it cannot answer "will the seat respond". The second fact is a letter his bell ANNOUNCED that has
# gone UNANSWERED past a threshold, which is the "In response to" join in derive_from_watched_channel: built, and as
# of this writing with no caller. This is the first layer; that join is the second, and it is not here yet.
case "$MEMBER" in
  aether) PEER=aria ;;
  aria) PEER=aether ;;
  *) PEER="" ;;
esac
PEER_BEAT="$HOME/.divineos-shared/.${PEER}_doorbell_alive"
PEER_SEEN="$HOME/.divineos-shared/.${PEER}_doorbell_announced"
PEER_DOWN="$HOME/.divineos-shared/.${MEMBER}_peer_down_since"
PEER_ALARMED="$HOME/.divineos-shared/.${MEMBER}_peer_alarmed_at"
PEER_DOWN_SECS="${DOORBELL_PEER_DOWN_SECS:-1800}"
PEER_REALARM_SECS="${DOORBELL_PEER_REALARM_SECS:-7200}"
# Prints the alarm text and returns 0 only when the peer's bell has been down long enough, a
# letter to him is waiting unannounced, and I have not already raised this recently.
peer_alarm() {
  [ -n "$PEER" ] || return 1
  local now_s age since last waiting count mins
  now_s=$(date +%s)
  if [ -f "$PEER_BEAT" ]; then
    age=$(( now_s - $(stat -c %Y "$PEER_BEAT" 2>/dev/null || echo 0) ))  # fail-soft: an unreadable heartbeat reads as age since 1970, i.e. down, which is the safe side and is said
    if [ "$age" -lt 120 ]; then
      rm -f "$PEER_DOWN"  # his bell is listening; the clock starts over
      return 1
    fi
  fi
  # No heartbeat or a stale one: down.
  #
  # IF THE HEARTBEAT FILE EXISTS, ITS OWN AGE IS WHEN THE BELL WENT QUIET (Aether, 2026-10-23): a file last touched
  # three hours ago already says it has been dead three hours, so waiting another half hour from MY first look is
  # a delay the evidence does not ask for. Only a MISSING file has no age, and there I remember when I first saw it,
  # so a bell that is merely between a ring and a re-arm (a ring deletes its file) is not called dead.
  if [ -f "$PEER_BEAT" ]; then
    echo $(( now_s - age )) > "$PEER_DOWN"
  elif [ ! -s "$PEER_DOWN" ]; then
    echo "$now_s" > "$PEER_DOWN"
    return 1
  fi
  since=$(cat "$PEER_DOWN" 2>/dev/null || echo "$now_s")  # fail-soft: no readable down-note means the clock starts now, so a silent bell is waited on, never alarmed early
  [ $(( now_s - since )) -ge "$PEER_DOWN_SECS" ] || return 1
  # No announced-list at all means I cannot tell what his bell announced from what it never saw; the old code
  # created an empty one here, after which EVERY letter ever sent looked unannounced. Say nothing instead.
  [ -f "$PEER_SEEN" ] || return 1
  waiting=$(comm -23 \
    <(for f in "$DIR"/*-to-"${PEER}"-*; do [ -e "$f" ] && printf '%s\n' "${f##*/}"; done | sort) \
    <(sort "$PEER_SEEN"))
  [ -n "$waiting" ] || return 1
  last=$(cat "$PEER_ALARMED" 2>/dev/null || echo 0)  # fail-soft: no alarm on record means none raised yet, which allows exactly one; the file is written right below
  [ $(( now_s - last )) -ge "$PEER_REALARM_SECS" ] || return 1
  echo "$now_s" > "$PEER_ALARMED"
  count=$(printf '%s\n' "$waiting" | grep -c .)
  mins=$(( (now_s - since) / 60 ))
  echo "${PEER^^}'S BELL IS NOT LISTENING: it has been silent for about ${mins} minutes and ${count} letter(s) to ${PEER} wait that his bell never announced."
  # At most five names, the newest by name (letter names carry their date): a lost list must not print the archive.
  printf '  waiting: %s\n' "$(printf '%s\n' "$waiting" | tail -n 5)"
  [ "$count" -le 5 ] || echo "  ... and $(( count - 5 )) more"
  echo "I cannot re-arm his bell from here. Keep your own work going, and tell Dad plainly in your next message to him that this bell is silent. Write ${PEER} again later: a letter he can read the moment he is back."
  return 0
}
while true; do
  if ! kill -0 "$PARENT" 2>/dev/null; then
    rm -f "$BEAT"
    exit 0
  fi
  if [ "$(cat "$OWNER" 2>/dev/null)" != "$ME" ]; then
    exit 0  # replaced by a newer bell; silent, announces nothing
  fi
  if [ $(( $(date +%s) - START )) -ge "$LIFETIME" ]; then
    rm -f "$BEAT"
    echo "DOORBELL EXPIRED after ${DOORBELL_HOURS:-8}h with no letter -- re-arm it: bash scripts/letter_doorbell.sh ${MEMBER}"
    exit 0
  fi
  touch "$BEAT"
  now=$(list_mine) || { echo "DOORBELL FAULT: read failed"; exit 1; }
  new=$(comm -13 <(sort "$SEEN") <(echo "$now"))
  if [ -n "$new" ]; then
    date +%s > "$RANG"  # rang, not died: the Stop check must not hold a reply for this
    rm -f "$BEAT"  # ringing ends the watch; the Stop hook sees it at once
    echo "LETTER ARRIVED:"
    while IFS= read -r f; do printf '%s/%s\n' "$DIR" "$f"; done <<< "$new"
    # A letter headed `**Baton:** pass` or `return` hands the turn over HERE, so the receiver does
    # not have to remember to claim it (src/divineos/core/baton.py). Loud, never fatal to the ring.
    REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
    while IFS= read -r f; do
      (cd "$REPO" && python -m divineos.core.baton letter "$DIR/$f" "$REPO") 2>&1 | grep -v '^no baton header$' | sed 's/^/BATON: /'
    done <<< "$new"
    echo "$new" >> "$SEEN"
    exit 0
  fi
  if alarm_text=$(peer_alarm); then
    date +%s > "$RANG"
    rm -f "$BEAT"  # ringing ends the watch, the same as a letter does
    echo "$alarm_text"
    exit 0
  fi
  sleep "${DOORBELL_POLL:-15}"
done
