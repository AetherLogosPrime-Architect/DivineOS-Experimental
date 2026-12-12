# A machine notice is never filed as one of his goals (draft, 2026-12-09)

Status: OPEN. Nothing here is pushed or live.

## Searched first
`docs/drafts` for auto_goal and notice-as-goal: three drafts mention auto_goal (the goal-in-use-does-not-expire draft of 2026-10-01 and two about briefing and the last-thing-he-reads). None is about machine notices becoming goals, so this is not a duplicate.

## The idea
`auto_goal.derive_and_set_goal_from_prompt` turns the text of any prompt into a goal "from his message". A turn the harness starts by itself (a Stop-hook notice, a doorbell, a task notification) arrives through the same door, so pasted notice text became goals 1 and 2 on my list and goal 6 on Aether's. The "User's words" field of those goals holds machine output under his name.

## What to build
`derive_and_set_goal_from_prompt` returns nothing when the prompt opens with a harness notice, using the house's one list of notice openers (`harness_envelopes.opens_with_notice`, the list the question hold and the room gate already read). Not a new detector: the existing structural list, at the start of the text only.

## Why it matters beyond tidiness
The goal list is where "what he asked me to do" lives. Machine text filed under his words means the compass and the goal gate read noise as his asks, and a real ask is one of many. It is the same shape as the table putting a machine notice in his seat.

## Slots the optimizer has
1. Goals set by hand are not affected, and a real ask that merely mentions a tag inside a sentence is still his (the check is start-of-text only, per the list's own rule).
2. A harness notice shape not on the list (a new tag) would still get through. The list is shared and extended in one place; this adds no second list.
3. This does not clean the two bad goals already filed. Those are removed by hand with the goal commands.
