"""Auto-goal derivation from user prompts.

Memory-expansion mechanism (Andrew 2026-07-24): the goal-doorman keeps
firing because I keep forgetting to set a goal before substrate-work.
The forgetting isn't an optimizer issue, it's a memory issue. Automation
solves memory by not requiring me to remember.

This module derives a plausible goal-text from the user's most recent
prompt when work-shape intent is detected, so the goal exists by the
time the PreToolUse gate checks for it. My cognition stops spending
attention on the meta-question "did I remember to set the goal" and
becomes free for the actual work.

Design:
    - Detect work-shape intent via verb-presence in the prompt
    - If detected AND no session-fresh goal exists, derive a goal-text
    - Call the existing add_goal() machinery to persist it

Non-goals:
    - This is not a classifier for what KIND of goal it is
    - This does not attempt to be smart about multi-intent prompts
    - This does not override an existing goal (dedup handled by add_goal)

Escape hatch: any error in derivation returns None silently. If the
auto-derive fails, the doorman surface still fires and the manual
'divineos goal add' path stays open. Never blocks the composer.
"""

from __future__ import annotations

import re

# Fail-open boundary — any import/persistence/lookup failure means we
# silently skip auto-goal so the composer's manual path stays intact.
# Broad catch is intentional and required at this observability boundary.
_AG_ERRORS: tuple[type[BaseException], ...] = (
    ImportError,
    OSError,
    ValueError,
    AttributeError,
    KeyError,
    TypeError,
)

# Work-shape verbs and phrases that suggest the prompt is asking me to
# do substrate-touching work. Kept small and conservative — false-positives
# here mean auto-setting a goal on conversation-only turns, which is
# minor noise but not harmful (goals dedupe and don't block).
_WORK_INTENT_VERBS: frozenset[str] = frozenset(
    {
        "add",
        "build",
        "check",
        "commit",
        "configure",
        "create",
        "debug",
        "delete",
        "design",
        "disable",
        "edit",
        "enable",
        "extend",
        "fix",
        "go",
        "implement",
        "install",
        "integrate",
        "investigate",
        "look",
        "merge",
        "migrate",
        "push",
        "read",
        "redesign",
        "refactor",
        "remove",
        "replace",
        "research",
        "restructure",
        "review",
        "run",
        "ship",
        "test",
        "update",
        "verify",
        "walk",
        "write",
    }
)

_INTENT_RE = re.compile(
    r"\b(" + "|".join(re.escape(v) for v in _WORK_INTENT_VERBS) + r")\b",
    re.IGNORECASE,
)


def is_work_shape_prompt(prompt: str) -> bool:
    """Return True if the prompt contains a work-shape verb.

    Empty or whitespace-only prompts return False. Very short prompts
    (< 4 chars) return False — they can't contain a verb.
    """
    if not prompt or len(prompt.strip()) < 4:
        return False
    return bool(_INTENT_RE.search(prompt))


def derive_goal_text(prompt: str, max_chars: int = 120) -> str:
    """Derive a short goal-text string from a user prompt.

    Takes the first sentence-ish chunk of the prompt (split on period /
    newline) and trims to max_chars. If the whole prompt is shorter than
    max_chars, returns the whole prompt.

    Returns empty string if the prompt is empty. Never raises.
    """
    if not prompt:
        return ""
    cleaned = prompt.strip()
    if not cleaned:
        return ""

    # Prefer the first sentence-ish chunk that actually CONTAINS a
    # work-verb, not merely the first chunk.
    #
    # Bug caught on this hook's first live fire (Aria 2026-08-01): Andrew
    # opened with "i mean.. if you enjoy walking face first into walls" and
    # the goal was set to "i mean". Intent-detection scans the WHOLE prompt
    # and matched "walking"; extraction took only the FIRST chunk. Two
    # halves reading different windows, so any prompt whose work-verb lands
    # after the first break produces a junk goal — and a junk goal degrades
    # active-memory ranking silently.
    #
    # Found in one fire because the hook prints what it set. That is the
    # argument for print-don't-act-silently, made by the mechanism itself.
    chunks = [c.strip() for c in re.split(r"[.\n?!]", cleaned) if c.strip()]
    first_chunk = ""
    for chunk in chunks:
        if _INTENT_RE.search(chunk):
            first_chunk = chunk
            break
    if not first_chunk:
        first_chunk = chunks[0] if chunks else cleaned

    # Collapse internal whitespace so multi-line prompts produce a
    # readable single-line goal.
    first_chunk = re.sub(r"\s+", " ", first_chunk)

    if len(first_chunk) <= max_chars:
        return first_chunk
    # Trim at last word boundary before max_chars to avoid mid-word cut.
    trimmed = first_chunk[:max_chars]
    last_space = trimmed.rfind(" ")
    if last_space > max_chars // 2:
        trimmed = trimmed[:last_space]
    return trimmed.rstrip() + "..."


_TAGS_OPENING_A_LINE = re.compile(
    r"(?im)^[ \t]*<(task-notification|system-reminder|ci-monitor-event|agent-message|persisted-output"
    r"|local-command-stdout)\b[\s\S]*?(?:</\1>|\Z)"
)
# The harness's own banner, the exact boilerplate it writes: the bracketed line AND the sentence it always carries
# next. His own mention of the banner ("When you see [SYSTEM NOTIFICATION - NOT USER INPUT] please build ...")
# is not followed by that sentence, so it stays whole. Cut to the end of the banner's paragraph.
_BANNER_BLOCK = re.compile(
    r"\[SYSTEM NOTIFICATION[^\]\n]*\]\s*This is an automated[\s\S]*?(?:\n[ \t]*\n|\Z)",
    re.IGNORECASE,
)


def _his_part(prompt: str) -> str:
    """The words to file as his goal, once the message is known to hold something of his.

    The machine's text is cut by WHERE it stands, not by what it says: a notice block that OPENS a line goes, and the
    harness's own banner (the bracketed line plus its fixed sentence) goes wherever it sits. A tag written inside
    his own sentence (`Fix the way a <system-reminder> tag is shown`) is his word and stays whole, as does his
    mention of the banner. Aletheia, #907 holds 2026-12-21: the first repair stripped only a message that started
    with `<`, so a banner-led notice kept its whole tag block and was filed as his goal.
    """
    text = _BANNER_BLOCK.sub(" ", prompt)
    text = _TAGS_OPENING_A_LINE.sub(" ", text)
    return text.strip()


def derive_and_set_goal_from_prompt(prompt: str) -> str | None:
    """Derive a goal from prompt and set it if no session-fresh goal exists.

    Returns the goal-text that was set, or None if no goal was set
    (either because the prompt wasn't work-shape, a session-fresh goal
    already exists, or derivation/persistence failed).

    Fail-soft at every step: errors return None silently rather than
    raising. The composer should never be blocked by auto-goal failure —
    the existing manual 'divineos goal add' path always remains available.
    """
    try:
        from divineos.core.harness_envelopes import nothing_of_his
        from divineos.core.hud_state import add_goal, has_session_fresh_goal
    except _AG_ERRORS:
        return None

    # A turn the harness starts by itself (a Stop-hook notice, a doorbell) arrives through the same door as
    # his words, and was being filed as his goal (goals 1 and 2 on Aria's list, 6 on Aether's, 2026-12-08).
    # Judged by the house's one list of what is the machine's, at the moment of filing: any cleanup after is
    # the later event, by which time the goal gate has already read the noise as his ask (walk-9a4c272c5b2b).
    if nothing_of_his(prompt):
        return None
    prompt = _his_part(prompt)

    if not is_work_shape_prompt(prompt):
        return None

    try:
        if has_session_fresh_goal():
            return None
    except _AG_ERRORS:
        return None

    goal_text = derive_goal_text(prompt)
    if not goal_text:
        return None

    try:
        add_goal(goal_text, original_words=prompt[:500])
    except _AG_ERRORS:
        return None

    return goal_text
