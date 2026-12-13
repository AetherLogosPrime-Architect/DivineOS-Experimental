# The fridge carries his answer (draft, 2026-10-08; the recital check was cut on 2026-12-12, see half 2)

Dad, 2026-10-08: "remember i dont need you to repeat Arias questions to me lol.. i can read them when she literally asks me them in her window the shared folder is for both of you, not for me lol.. if it doesnt help you guys you can remove it or add the answers to the questions as well and then stop telling me about it lol.. that way one of my answers to your questions goes to both of you so you dont have to ask me the same thing make sense?"

## What exists

`core/question_hold.py` posts each seat's open question to `~/.divineos-shared/open_questions/<seat>.json` (the fridge). `others_waiting()` shows the other seat's card at the next prompt: "Aria is waiting on Dad: <question>". Seen, never held. When Dad's message releases a hold, `release()` takes the card away and records his words only in the releasing seat's own ask store. So the other seat sees a question vanish and never sees what he said. Worse, the line reads like a thing to pass on, and I have repeated Aria's questions to him many times (his memory-file rule from 2026-10-06 did not stop it: a rule I must recall).

## The two halves of the fix

1. **His answer rides the fridge.** When `release()` takes a card down for an answer, it leaves an answered card (`<seat>.answered.json`: the question, his words, a time). The other seat is shown it once, as "Dad already answered Aria's question: <q>. He said: <words>.", so it never needs asking again and neither seat has to relay anything. Shown once per reading seat, tracked in that seat's own home.
2. **CUT, 2026-12-12 (Aria, reading this before it went to draft).** The 10-08 commit also had a Stop check that sent a reply back when 0.6 or more of another seat's open question's substantial words were in it. That is a word-count check that judges and blocks, and Dad's 2026-11-14 ruling (said again 07-22, 07-27, 11-05, 11-10) is that no phrase or word-count check may judge, enforce or block; a text match may only help me find or confirm something, never decide. It was written before that ruling and never shipped, so there is nothing to retire on main: it is simply not brought in. The fix that matters is half 1, which gives both seats his answer so the relaying has no reason to happen. Two tests pin that the refusal does not come back.

## What it must not do

Hold anything (the fridge stays seen, never held). Fail loud on a broken store: a card that cannot be read shows nothing, as today. Touch the own-seat hold. Refuse a reply for its words.

## Honest limits

This stops the board listing an answered question as still waiting, and gives the other seat his words once. It does not stop either of us repeating the other's question to him: if that recurs, the structural answer is showing him less (the table he reads is his), not a check on my sentences. The answered card is named for the asking seat; two seats whose home folders share a name would share a card, which the seats' separate homes already prevent. The card is overwritten by the asker's next answer, so a second answer before the other seat has read the first would replace it; it is display only, and his words are already filed in the ask store.

**Why "Dad already answered" can only follow a real answer** (checked by Aether, 2026-12-12, reading `release()` and every caller): the answered card is posted only after the escape path has returned, so an escape (the hold released because he was away, not because he spoke) never reaches the line that writes it. The only two callers of `release()` are the escape command and the hook that fires on his real message, so no other path can post an answer he did not give.

**What the walk on the finished piece found (2026-12-12, Aria).** I tried to break the reader with a card from the other seat. The writer is safe: the standard JSON writer escapes any unusual character to plain ASCII, so the failure that dropped the sibling piece's event cannot happen here. The reader was not safe. `new_answers` says it never raises, but the line that turns a card's time into a number sat outside its guard, so a card that was valid JSON with a word, a list or an object where the time belongs raised in the reading seat's hook, and so did a "seen" file holding a word for a time. One bad card from one seat would then break the other seat's hook on every turn until someone removed the file. Four tests, written red first, pin it. A time that is not a number now counts as no time: an unreadable card shows nothing, and an unreadable seen-mark counts as not seen, so the answer still shows once. The eleven tests in this file and the eighty-four neighbouring question-hold tests pass.
