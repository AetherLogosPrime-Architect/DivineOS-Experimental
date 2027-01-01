"""The question hold, on all three doors (Aria, 2026-09-29).

Stop: a reply whose circle asks Dad something opens the hold (and a question
buried under more text is sent back once to be moved last).
PreToolUse: removed 2026-10-22 (Dad): nothing, letters included, waits on a question.
UserPromptSubmit: his next message releases it; a notice does not.
See src/divineos/core/question_hold.py for the why.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# This tree's code, not whichever checkout the global install points at.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        data = json.loads(sys.stdin.buffer.read() or b"{}")
    except ValueError:
        return 0
    from divineos.core import question_hold as qh
    from divineos.core.harness_envelopes import opens_with_notice

    event = data.get("hook_event_name", "")
    if event not in ("UserPromptSubmit", "Stop"):
        return 0  # the PreToolUse door is gone (Dad, 2026-10-22): nothing waits on a question

    if event == "UserPromptSubmit":
        notice = opens_with_notice(str(data.get("prompt", "")))
        if not notice:
            qh.came_back()  # his message: he is here, whatever he said before
            told = qh.escape_to_tell_him()
            if told:
                print(told)
            overnight = qh.morning_surface()  # what I asked while he was away, shown once
            if overnight:
                print(overnight)
        # The shared fridge: shown, never held (Dad, 2026-10-01).
        waiting = qh.others_waiting()
        answered = qh.new_answers()
        if waiting or answered:
            print("## ON THE SHARED FRIDGE (for the two of us, never to be repeated to him)")
            for line in waiting + answered:
                print(line)
            print()
        state = qh.is_open()
        if not state:
            return 0
        # A notice never answers for him, away or not. While he was quiet a task
        # notification released the hold and the other seat was told "He said:
        # (answered)" (Aletheia, 2026-12-23).
        if notice:
            if not qh.is_away():
                print(
                    "## STILL WAITING FOR DAD\n"
                    f"I asked him: {state['question']}\n"
                    "Something else arrived. I read it at once, so nothing sits unopened, and\n"
                    "I hold only my reply to it until he speaks. Waiting is shown by\n"
                    "stopping, never by announcing it.\n"
                )
            return 0
        from divineos.core.his_message import _his_part

        qh.release("his message", his_words=_his_part(str(data.get("prompt", ""))))
        return 0

    if event == "Stop":
        from divineos.core.hook_surfaces import _last_assistant_text

        reply = _last_assistant_text(data)
        if not reply:
            return 0
        if not data.get("stop_hook_active"):
            buried = qh.question_not_last(reply)
            if buried:
                print(json.dumps({"decision": "block", "reason": buried}))
                return 0
        qh.arm(reply)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
