# A chime is not his answer

Found by Aletheia, 2026-12-23: while Dad was quiet past the away line, a task
notification released the open question, and the other seat was shown "Dad
already answered ... He said: (answered)".

Change: in `.claude/hooks/question_hold.py` a notice never releases a hold,
whether he is away or not. Away only changes whether the waiting text prints.

Limit: a question asked before he went quiet now stays open until he speaks.
