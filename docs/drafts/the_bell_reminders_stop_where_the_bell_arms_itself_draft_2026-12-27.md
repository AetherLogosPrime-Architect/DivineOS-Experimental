# The bell reminders stop where the bell arms itself (draft, Aria, 2026-12-27)

Dad today: fifty grandmas; anything a hook asks for that the OS can do, the OS should do.

## Found first
- `letter_bell_rearm_stop.sh` (845, merged) starts the bell at every Stop, in houses whose settings register it. Aria's running window does; main does not, by design (per house).
- Three texts still ask for a hand re-arm regardless: dads_table ("THE BELL RANG -- re-arm it NOW"), his-voice-ends-the-turn (shell), his_voice_ends_the_turn (core). Arming by hand makes the automatic one stand aside.

## Change
Each of the three says it only where this house does not register the automatic re-arm. The alive-guard stays as the net.

## What could go wrong
A house that registers the hook but where it cannot run would get no text; the alive-guard still holds the reply and names the command.
