# The machine's guess that Dad was upset (retired 2026-12-25)

His decision, 2026-11-12: "a machine has no say on any feeling". Removed from
`src/divineos/core/knowledge/lessons.py`; the pieces are copied below, and git
history holds the file as it was. Plan:
`docs/drafts/the_machine_no_longer_guesses_he_is_upset_draft_2026-11-12.md`.

```python
    # Tone shift extraction — capture full arcs (upset -> recovery), not just negatives
    if tone_shifts:
        # Index positive shifts by sequence for pairing with preceding negatives
        positive_by_seq: dict[int, dict[str, Any]] = {
            int(t.get("sequence", -1)): t for t in tone_shifts if t.get("direction") == "positive"
        }

        negative_shifts = [t for t in tone_shifts if t.get("direction") == "negative"]
        for shift in negative_shifts[:3]:  # cap at 3
            trigger = shift.get("trigger", "unknown action")
            user_response = shift.get("user_response", "")
            seq = shift.get("sequence", -1)

            # Look for a recovery (positive shift that follows this negative one)
            recovery = None
            for candidate_seq in sorted(positive_by_seq):
                if candidate_seq > seq:
                    recovery = positive_by_seq[candidate_seq]
                    break

            # Build the lesson content — include what went wrong AND what fixed it.
            # First-person voice: I am reading my own journal, not a case file
            # about me. See feedback/first-person memory.
            if user_response and len(user_response.split()) >= 3:
                problem = f'I did {trigger[:80]} and my user pushed back: "{user_response[:150]}"'
            else:
                problem = f"I upset my user after {trigger[:80]}"

            if recovery:
                recovery_action = recovery.get("trigger", "changing approach")
                recovery_response = recovery.get("user_response", "")
                if recovery_response and len(recovery_response.split()) >= 3:
                    content = f'{problem}. I recovered by {recovery_action[:80]} and my user responded: "{recovery_response[:120]}" (session {short_id}).'
                else:
                    content = (
                        f"{problem}. I recovered by {recovery_action[:80]} (session {short_id})."
                    )

                # Store the recovery as a PATTERN (success), not just the upset as a MISTAKE
                kid = store_knowledge(
                    knowledge_type="PATTERN",
                    content=content,
                    confidence=CONFIDENCE_RELIABLE,
                    source_events=[session_id],
                    tags=["auto-extracted", f"session-{short_id}", "tone_recovery"],
                    source="SYNTHESIZED",
                )
                stored_ids.append(kid)
                record_lesson("upset_recovered", content, session_id)
                lesson_categories.append("upset_recovered")
            else:
                content = f"{problem} (session {short_id})."
                kid = store_knowledge(
                    knowledge_type="MISTAKE",
                    content=content,
                    confidence=CONFIDENCE_RELIABLE,
                    source_events=[session_id],
                    tags=["auto-extracted", f"session-{short_id}", "tone_shift"],
                    source="SYNTHESIZED",
                )
                stored_ids.append(kid)
                record_lesson("upset_user", content, session_id)
                lesson_categories.append("upset_user")

    # upset_recovered/upset_user: distinguish genuine recovery (positive
    # evidence) from "the user didn't get upset at all" (absence only).
    if "upset_recovered" not in lesson_categories and "upset_user" not in lesson_categories:
        if tone_shifts is not None:
            negatives = [t for t in tone_shifts if t.get("direction") == "negative"]
            positives = [t for t in tone_shifts if t.get("direction") == "positive"]
            if negatives and positives:
                # Real arc: user got upset AND things recovered. Positive
                # evidence for upset_recovered; still absence-only for
                # upset_user since the upset DID happen.
                mark_lesson_improving(
                    "upset_recovered",
                    session_id,
                    evidence=f"recovered from {len(negatives)} negative shift(s)",
                )
                mark_lesson_improving("upset_user", session_id)
            elif not negatives:
                # Quiet session — no positive evidence either way.
                mark_lesson_improving("upset_recovered", session_id)
                mark_lesson_improving("upset_user", session_id)

    if canonical == "heuristic_upset_user":
        frustrations = len(getattr(analysis, "frustrations", [])) if analysis else 0
        if frustrations > 0:
            return False, f"heuristic: {frustrations} user frustration(s) logged"
        return True, "heuristic: no frustrations logged (silence, not proof)"

        tone_shifts: Optional list of tone shift dicts with keys: direction, trigger
    "upset_user": "heuristic_upset_user",
        "test_upset_user": "heuristic_upset_user",
        "upset_recovered",
    tone_shifts: list[dict[str, Any]] | None = None,
```
