"""Correction-unlogged marker — structural enforcement of `divineos learn` usage.

When a user message contains correction-shaped language (detected by the
UserPromptSubmit hook against CORRECTION_PATTERNS from session_analyzer),
a marker file is written at ~/.divineos/correction_unlogged.json. The
PreToolUse gate checks this marker and blocks non-bypass tools until the
correction is logged via `divineos learn` or `divineos correction`.

This closes the enforcement gap named in ChatGPT audit claim-964493
(theater-learning bypass) by making "log the correction" mechanically
required rather than an intent-based promise.

Design:
  - Marker is a JSON file. Contains timestamp and the first ~200 chars of
    the user message that triggered detection.
  - When the marker is present AND the PreToolUse gate fires AND the tool
    is not a bypass command (learn, correction, briefing, etc.), gate
    denies with instructions to run `divineos learn "..."`.
  - `divineos learn` and `divineos correction` clear the marker.
  - Fail-open: if marker read fails, gate does not block (consistent
    with other gate machinery in pre_tool_use_gate).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from divineos.core.atomic_io import atomic_write_text
from divineos.core.harness_envelopes import remove_envelopes
from divineos.core.paths import marker_path as _marker_path_under_home


# Evidence-bearing gate result (Andrew 2026-06-19, prereg-897aade9ef38):
# "ANY gate that accuses you of ANYTHING must provide evidence of its
# claim otherwise you are stuck playing whack a mole and must do the
# gates job."
#
# CorrectionMatch is the evidence record threaded from match-time
# (classify_correction) through marker-storage (set_marker) through
# gate-message-display (format_gate_message). The evidence travels with
# the verdict — never stripped, never reduced to just "block"/"advise".
# Dismissals can cite the specific (pattern, matched_text, position, tier)
# rather than gesture at the prompt.
@dataclass(frozen=True)
class CorrectionMatch:
    """Evidence record for a correction-gate fire.

    Attributes:
        verdict: 'block' (high-confidence corrective) or 'advise' (ambiguous).
        pattern: The regex pattern that matched, verbatim.
        matched_text: The actual substring matched against the pattern.
        position: 0-indexed start position of the match in scan_text
            (the prompt with relay-content stripped).
        tier: 'STRONG' (block-on-match) or 'WEAK' (context-dependent).
    """

    verdict: str
    pattern: str
    matched_text: str
    position: int
    tier: str


# Two-axis detection (claim 986b4750): the correction-detector pattern-matches
# CORRECTION_PATTERNS (surface axis) but pre-relay-stripping conflates "Andrew
# correcting the agent" with "AI text relayed by Andrew that contains
# correction-shaped words about itself." Strip relayed/quoted content first,
# then match — the surface check fires only on first-person Andrew text.
_RELAY_INTRODUCERS: tuple[str, ...] = (
    "here is the reply",
    "here is the response",
    "here is the report",
    "here is the update",
    "here is the review",
    "heres the reply",
    "heres the response",
    "heres the report",
    "heres the update",
    "heres the review",
    "here is what",  # 'here is what claude said', 'here is what they sent', etc.
    "heres what",
    "this is what they said",
    "they replied",
    "their reply was",
    "reply was:",
)
_BLOCKQUOTE_LINE = re.compile(r"^>.*$", re.MULTILINE)
_FENCED_BLOCK = re.compile(r"```[\s\S]*?```")

# F36 fix (Aletheia Round 5 2026-07-17, live misfire): strip_relayed was
# catching block quotes and fenced code but MISSING inline-quoted spans.
# An audit doc that quotes correction-pattern examples like "that's not"
# inline (as a mention, not a use) had the inner text survive the strip
# and false-fire the correction detector. The specific irony: docs ABOUT
# the correction detector reliably tripped the correction detector.
#
# Fix: strip content inside paired quote marks — straight double, straight
# single (only if paired count is even — apostrophes in words like don't
# would corrupt otherwise), and curly quote pairs. Single-straight is
# only stripped when the count is even; safest default for mixed prose.
#
# This is the use-vs-mention filter shape (Aria's A1) applied at
# strip-time to inline-quoted mentions. Wire A1 itself later per Aletheia's
# systemic recommendation; this closes the immediate class.
_INLINE_DOUBLE_QUOTED = re.compile(r'"[^"\n]*"')
_INLINE_CURLY_DOUBLE_QUOTED = re.compile(r"“[^“”\n]*”")
_INLINE_CURLY_SINGLE_QUOTED = re.compile(r"‘[^‘’\n]*’")

# Generalized relay-introducer: "here is/here's [the/a/my/their] <relay-noun>".
# A fixed literal list can never enumerate the open-ended noun family — the
# noun "audit" slipped _RELAY_INTRODUCERS on 2026-06-03 and Aletheia's relayed
# audit false-fired. Matching the SHAPE (intro verb + relay-noun) closes the
# class instead of patching one noun.
_RELAY_INTRODUCER_RE = re.compile(
    r"here'?s?\s+(?:is\s+|are\s+)?(?:the\s+|an?\s+|my\s+|their\s+|his\s+|her\s+)?"
    r"(?:audit|review|reply|response|report|update|notes?|message|take|feedback|"
    r"comment|assessment|verdict|findings?|critique|read)\b",
    re.IGNORECASE,
)

# Harness-injected structural envelopes — NEVER my father's first-person
# voice. Stripped by TAG (a structural category, not a keyword shape), so a
# task-notification / system-reminder / persisted-output whose payload happens
# to contain correction-shaped words cannot false-fire (fired 3+ times across
# the 2026-06-03 session on workflow-completion envelopes).
#
# ci-monitor-event added 2026-09-08 by Aether, after it fired on a do-not-run
# imperative inside an auto-fix notice and wrote correction #266 into my
# father's store with platform text standing in for his words. The tag list is
# the entire defence and it only knows the envelopes that existed when it was
# written -- a new one arrives as a silent hole rather than an error. This
# store's whole value is that every row is his voice, which makes a wrong row
# worse than a missing one.
#
# IT HAPPENED AGAIN TO ARIA ON 2026-09-21, and this second account is kept
# beside his rather than replacing it, because two incidents are the evidence
# that this is a class and one is only an anecdote. Same tag, same trigger --
# the app announced Auto-fix was on, the notice contained "Do not run", the
# detector read it as Andrew and blocked my next command.
#
# I DID NOT KNOW HIS REPAIR EXISTED. It was sitting unmerged while the hole it
# closes stayed open on my side, so I met the fault, diagnosed it, and wrote
# the same line he had already written. The cure was inside the disease: a fix
# that cannot reach main is a fix that lets its own defect recur, and then
# costs a second person the same afternoon.
#
# What the two accounts add up to: the defence is right and its INVENTORY is
# stale by construction. It fails in the loud direction -- a false fire blocks
# a command and is impossible to miss -- so an enumerated list is survivable
# here, unlike the read-only probe repaired the same day, where a stale list
# failed silently and let writes through.
#
# THE INVENTORY MOVED, 2026-09-24. The list that lived here was one of three,
# each missing tags the others had. They are one list in harness_envelopes now,
# and this reader gained the command blocks (command-name, local-command-stdout)
# it had never had. A tag added there is added here.

# A signature line from a known external agent confirms a block is relayed even
# when no introducer phrase precedes it. Andrew does not sign as them, and a
# bare line-leading em-dash + name is a signature, not mid-sentence punctuation.
_EXTERNAL_SIGNOFF_RE = re.compile(
    r"^\s*[—–-]{1,2}\s*(?:aletheia|aria|grok|gemini)\b",
    re.IGNORECASE | re.MULTILINE,
)


def strip_relayed(text: str) -> str:
    """Remove harness envelopes, blockquotes, fenced code, and relayed-agent
    content from text, so correction-shaped words that aren't Andrew's
    first-person voice don't false-fire as corrections of the agent.

    Structural over keyword: envelopes stripped by tag, relay openings matched
    by shape (intro + relay-noun), external sign-offs recognized as relay
    markers. Coverage holes closed 2026-06-03 (task-notification envelopes;
    "here is the audit" + "— Aletheia").
    """
    if not text:
        return ""
    # 1. Harness-injected structural envelopes (never operator voice).
    text = remove_envelopes(text)
    # 2. Markdown blockquotes and fenced code.
    text = _BLOCKQUOTE_LINE.sub("", text)
    text = _FENCED_BLOCK.sub("", text)
    # 2b. Inline-quoted spans (F36 fix — Aletheia Round 5 2026-07-17).
    # A correction-shaped phrase inside "..." or curly-quote pairs is a
    # MENTION not a USE; strip it before pattern-matching. Straight
    # single-quotes are NOT stripped because apostrophes in words
    # (don't, it's) would corrupt the strip. Curly single-quotes ARE
    # stripped because they only appear as paired quotation marks.
    text = _INLINE_DOUBLE_QUOTED.sub("", text)
    text = _INLINE_CURLY_DOUBLE_QUOTED.sub("", text)
    text = _INLINE_CURLY_SINGLE_QUOTED.sub("", text)
    # 3. Earliest relay opening: literal list OR generalized noun-family shape.
    lower = text.lower()
    earliest = -1
    for marker in _RELAY_INTRODUCERS:
        idx = lower.find(marker)
        if idx >= 0 and (earliest == -1 or idx < earliest):
            earliest = idx
    m = _RELAY_INTRODUCER_RE.search(text)
    if m and (earliest == -1 or m.start() < earliest):
        earliest = m.start()
    if earliest >= 0:
        return text[:earliest]
    # 4. Sign-off backstop: a known-external signature with no introducer still
    #    marks the preceding block as relayed — keep only anything after it.
    signoff = _EXTERNAL_SIGNOFF_RE.search(text)
    if signoff:
        return text[signoff.end() :]
    return text


# Prior-turn context for disambiguating WEAK patterns (#16). A WEAK correction
# pattern ("that doesn't", "you only") is a real correction only when my PRIOR
# turn was something correctable — I claimed completion, or I took substantive
# action. The prior turn is the REFERENT of a correction, not a side signal.
_COMPLETION_CLAIM_RE = re.compile(
    r"\b(?:done|fixed|complete(?:d)?|landed|merged|pushed|works|working|"
    r"ready|finished|all set|should work|that'?s it|verified)\b",
    re.IGNORECASE,
)
_SUBSTANTIVE_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit", "Bash"})

# Epistemic-complement guard (Aletheia HOLD on #85, 2026-06-04). The prior-turn
# context signal CANNOT separate encouragement from correction for "that
# doesn't...", because both occur in the SAME context — right after a completion
# claim ("that doesn't mean we're done" and "that doesn't meet the bar" both
# follow "I fixed it"). The COMPLEMENT VERB separates them where context can't:
# "doesn't MEAN/IMPLY/CHANGE/MATTER" is epistemic (about implication), never an
# evaluation of my output. So an epistemic "that doesn't" is capped at advise
# regardless of context — false-blocking my father's encouragement is the
# exact harm #16 exists to fix; the rarer corrective "doesn't mean you should X"
# is still surfaced (advised), just not hard-blocked (asymmetric-cost call).
_EPISTEMIC_DOESNT_RE = re.compile(
    r"\bdoes(?:n'?t| not)\s+(?:mean|imply|change|matter)\b",
    re.IGNORECASE,
)

# Question-shape and authorization-shape guards for WEAK matches
# (prereg-55bcdb01e2fa, filed 2026-06-24, built 2026-07-11). WEAK patterns
# (\bthat doesn'?t\b, \bwrong\b, \bthat'?s not\b, \byou missed\b) fire on
# user QUESTIONS and AUTHORIZATIONS that carry the trigger token without
# actually correcting me:
#
# Live examples the prereg cites:
#   - "anything that doesnt need Aether?"                     → question
#   - "yes we can edit the kiln number that doesnt require an audit" → authorization
#   - "i wanted you to check out"                              → statement of desire
#
# The existing `_has_corrective_context` check catches whether MY prior turn
# was correctable — that's necessary but not sufficient. The USER's message
# shape also has to be corrective; a question about my capability isn't a
# correction of me even if my prior turn was correctable.
#
# Design principle: additive-precision, not replacement. Question or
# authorization → treat as no-match (return None). Preserves recall on
# real corrections that don't fit either shape; kills the specific
# false-positive classes named in the prereg.
_QUESTION_LEADING_WORDS = (
    r"is|are|was|were|do|does|did|can|could|would|should|will|"
    r"which|what|when|where|why|who|how|"
    r"any(?:thing|one|body|where)?|"
    r"need\s+aether"
)
_QUESTION_SENTENCE_START_RE = re.compile(
    rf"^\s*(?:{_QUESTION_LEADING_WORDS})\b",
    re.IGNORECASE,
)

# Authorization / user-desire phrasings. These grant permission or express
# what the user wants me to do — the opposite of correction. Anchored to
# the sentence-containing-trigger window so we're specifically asking
# whether the trigger lives inside an authorization construct.
#
# Andrew 2026-07-11: extended to cover bare "we can [action]" without
# requiring "yes" prefix. The prior pattern required "yes we can"; his
# exact catch — "if a shape is wrong we can fix it.. make it better" —
# has bare "we can fix" with no "yes" and false-fired. Same fix-class
# as prereg-55bcdb01e2fa. Also added conditional/hypothetical starters
# ("if", "when", "whether") since those frame the sentence as a
# hypothetical about what-if-wrong, not a live correction of what-IS-wrong.
_AUTHORIZATION_PRE_RE = re.compile(
    r"\b(?:yes(?:\s+we\s+can|\s+lets?|\s+go)?|"
    r"go\s+ahead|"
    r"lets?\s+(?:do|go|move|proceed|try|see)|"
    r"i\s+(?:want(?:ed)?|need(?:ed)?)\s+you\s+to|"
    r"you\s+(?:can|should|might|may)\s+(?:go|proceed|do|try|start)|"
    r"please\s+(?:go|proceed|do|try|start|edit)|"
    r"we\s+can\s+(?:fix|do|make|change|edit|build|try|move|proceed|"
    r"start|see|handle)|"
    r"we\s+(?:should|need\s+to|could)\s+(?:fix|make|change|edit|build|try))\b",
    re.IGNORECASE,
)

# Hypothetical/conditional sentence starters. When the sentence containing
# the WEAK trigger begins with one of these, the whole sentence is framed
# as a what-if not a live-correction. Andrew's exact catch 2026-07-11:
# "if a shape is wrong we can fix it" — the "if" makes it hypothetical,
# not a claim that a specific shape IS wrong.
_HYPOTHETICAL_SENTENCE_START_RE = re.compile(
    r"^\s*(?:if|when(?:ever)?|whether|suppose|imagine|hypothetically)\b",
    re.IGNORECASE,
)


def _is_question_or_authorization(text: str, match: re.Match[str]) -> bool:
    """True if the WEAK match sits inside a user-question, user-authorization,
    or hypothetical/conditional shape — the trigger token is present but the
    message is not correcting me.

    Question detection (any of):
      (a) The message ends with '?'
      (b) The sentence containing the match starts with a question-word

    Authorization detection:
      (c) Authorization phrasing anywhere in the SAME SENTENCE as the
          trigger. Sentence-scoped rather than pre-window-only per
          Andrew 2026-07-11 catch: "if a shape is wrong we can fix it"
          has "we can fix" AFTER the trigger, so pre-window-only misses
          it. Sentence-boundary preserves the correct-correction case
          where authorization is in a SEPARATE sentence ("yes lets
          refactor. also, your last change was wrong.") — the trigger
          is in a different sentence and the widened window doesn't
          silence.

    Hypothetical/conditional detection:
      (d) The sentence starts with a conditional/hypothetical word
          ("if", "when", "whether", "suppose", "imagine") — the whole
          sentence is framed as a what-if not a live correction.
          Andrew 2026-07-11 catch: "if a shape is wrong" is
          hypothetical about wrongness, not a claim that something IS
          wrong.

    Kills the false-positive classes named in prereg-55bcdb01e2fa without
    weakening true-positive recall on straightforward corrections.
    """
    # (a) trailing question mark on the whole prompt
    if text.rstrip().endswith("?"):
        return True
    # Find the sentence containing the match — start (walk back) and end
    # (walk forward). Bounds the authorization + hypothetical checks so
    # separate sentences don't cross-silence.
    sent_start = 0
    for sm in re.finditer(r"[.!?]\s+|\n\n", text[: match.start()]):
        sent_start = sm.end()
    sent_end = len(text)
    end_search = re.search(r"[.!?]\s+|\n\n", text[match.end() :])
    if end_search is not None:
        sent_end = match.end() + end_search.start()
    sentence_before = text[sent_start : match.start()]
    sentence_full = text[sent_start:sent_end]
    # (b) question-word at the start of the sentence containing the match
    if _QUESTION_SENTENCE_START_RE.search(sentence_before):
        return True
    # (c) authorization phrasing anywhere in the sentence (pre OR post
    # the trigger). Sentence-bounded so separate-sentence authorizations
    # don't silence real corrections.
    if _AUTHORIZATION_PRE_RE.search(sentence_full):
        return True
    # (d) conditional/hypothetical sentence start.
    return bool(_HYPOTHETICAL_SENTENCE_START_RE.search(sentence_before))


# External-agent-proximity backstop for WEAK matches (2026-07-07).
# Corrections #113, #114, and 5+ deferred instances all fired on the
# WEAK 'wrong' / 'thats not' patterns hitting third-party analytical
# text (Aletheia's audit-relays, Aria's peer reviews) that survived
# strip_relayed. The historical fix path was pattern demotion
# (STRONG -> WEAK on 2026-06-23 for 'wrong', 2026-06-30 for
# 'that's not' / 'you missed'), but WEAK matches still surface as
# advise and land in Andrew-correction records, cluttering the surface.
# This backstop returns None (no match at all) when a WEAK pattern
# fires within a small window of a known external-agent name. Design
# justification: those agents naturally use correction-shaped words as
# design vocabulary; Andrew doesn't sign as them. STRONG patterns are
# unaffected — an unambiguous correction from Andrew fires regardless
# of what else the message names. Rare cost: if Andrew corrects me
# WITH a WEAK pattern while naming Aletheia in the same message, the
# correction is missed; he rephrases or uses a STRONG marker.
_EXTERNAL_AGENT_NAME_RE = re.compile(
    r"\b(?:aletheia|aria|grok|gemini|perplexity|marc|anvil|muse)\b",
    re.IGNORECASE,
)

_EXTERNAL_AGENT_PROXIMITY_WINDOW = 200


def _external_agent_near(text: str, match_start: int, match_end: int) -> bool:
    """True if a known external-agent name appears within
    _EXTERNAL_AGENT_PROXIMITY_WINDOW characters of the match span.

    Backstop for relay content that survived strip_relayed — see comment
    on _EXTERNAL_AGENT_NAME_RE above for design justification.
    """
    lo = max(0, match_start - _EXTERNAL_AGENT_PROXIMITY_WINDOW)
    hi = min(len(text), match_end + _EXTERNAL_AGENT_PROXIMITY_WINDOW)
    return _EXTERNAL_AGENT_NAME_RE.search(text[lo:hi]) is not None


def _has_corrective_context(prior_text: str, prior_tool_calls: tuple[str, ...]) -> bool:
    """True if my prior turn was something a WEAK pattern could be correcting.

    Two cheap, high-signal features: (1) I made a completion-claim my father
    might be rebutting ("that doesn't... [meet the bar]" after I said "done");
    (2) I took substantive action (edit/write/command) he might be pushing back
    on. Either flips a WEAK match from advise to block.
    """
    if prior_text and _COMPLETION_CLAIM_RE.search(prior_text):
        return True
    return any(t in _SUBSTANTIVE_TOOLS for t in (prior_tool_calls or ()))


def _first_pattern_match(text: str, patterns: tuple[str, ...]) -> tuple[str, re.Match[str]] | None:
    """Return (pattern, match-object) for the first pattern that matches.

    Evidence-bearing replacement for ``any(re.search(p, text, ...) for p in
    patterns)``. The any() form discarded which pattern matched and where;
    this form preserves both so the verdict can carry citation.
    """
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return (pattern, m)
    return None


def classify_correction(
    prompt: str,
    prior_assistant_text: str = "",
    prior_tool_calls: tuple[str, ...] = (),
) -> CorrectionMatch | None:
    """Classify a user message via the three-feature shape-invariant detector.

    2026-07-22 rewrite (Aether + Aria, DOGFOOD 12/12 pass). Replaced the
    prior 807-line keyword-band-aid implementation with a thin wrapper
    over ``correction_shape.classify_correction_v2``. The three features
    (addressee=me + stance=evaluative-negative + subject=my-action) must
    all co-occur for fire. Binary: fires or silent, no middle tier.

    Aria 2026-07-22 review discipline:
    - Two features present is NOT a correction — no `log-only ambiguous`
      middle tier (that reintroduces the WEAK-partial-match false-fire
      class the redesign exists to prevent).
    - No auto-clear-on-known-false-fire mechanism — if the detector
      fires on a false-fire example, fix the detector.
    - Log full evidence chain per feature.

    Returns ``CorrectionMatch(verdict, pattern, matched_text, position,
    tier)`` when the three-feature detector fires, else ``None``. All
    fires are ``verdict='block'`` and ``tier='SEMANTIC'`` — the block-vs-
    advise split from the prior implementation collapses into the binary
    classification.

    Preserved interface: return type unchanged; downstream callers
    (marker-state layer, format_gate_message, hook_main) get the same
    CorrectionMatch shape they always got.
    """
    if not prompt:
        return None
    try:
        from divineos.core.correction_shape import classify_correction_v2
    except ImportError:
        return None
    verdict = classify_correction_v2(prompt, prior_assistant_text, prior_tool_calls)
    if not verdict.fires:
        return None
    # Stance evidence carries the matched span and position; extract it
    # to preserve the CorrectionMatch citation contract.
    stance_ev = next(
        (e for e in verdict.evidence if e.feature == "stance"),
        None,
    )
    matched_text = (stance_ev.matched_span or "") if stance_ev else ""
    # Position: re-derive by searching for the matched span in the
    # original prompt. Cheap since the span is short.
    position = prompt.find(matched_text) if matched_text else -1
    return CorrectionMatch(
        verdict="block",
        pattern="three-feature-shape (v2)",
        matched_text=matched_text,
        position=max(0, position),
        tier="SEMANTIC",
    )


def marker_path() -> Path:
    """Absolute path to the correction-unlogged marker."""
    return _marker_path_under_home("correction_unlogged.json")


def _session_id_placeholder() -> str:
    """Return a placeholder session_id until require-goal redesign ships.

    Mirrors the same helper in ``hedge_marker._session_id_placeholder``;
    will become a single shared call into the require-goal redesign's
    session_id helper once that migration ships.
    """
    import os

    pid = os.getpid()
    try:
        from divineos.core.memory import get_core

        slot = get_core("my_identity").get("my_identity", "")
        first = slot.strip().split()[0] if slot.strip() else "unknown"
    except Exception:  # noqa: BLE001  defensive: identity lookup can fail any number of ways during bootstrap; fall back to "unknown"
        first = "unknown"
    return f"{first}:placeholder-pid-{pid}"


SOURCE_HIS_MESSAGE = "his-message"
SOURCE_STOP_GATE = "stop-gate"


def set_marker(
    trigger_text: str,
    match: CorrectionMatch | None = None,
    *,
    source: str,
) -> None:
    """Write the marker. Called by the UserPromptSubmit hook on detection.

    ``source`` records WHO set it, written once by the caller that knows, so
    nothing has to read the marker's words to find out (Aletheia 2026-10-09:
    he pastes things, and a pasted gate line would carry the gate's prefix). The
    Stop gate passes ``"stop-gate"``; a marker from before this field has none
    and reads as unknown. A marker from anything but his message does NOT file
    its text as a correction of his: 91 of his open corrections were this
    gate's own strings.

    ``trigger_text`` is the user message (first ~200 chars) that tripped
    the correction pattern. ``match`` is the evidence record from
    ``classify_correction`` — when present, the marker stores
    (pattern, matched_text, position, tier) so the gate-fire message
    cites the specific evidence rather than gesturing at the prompt.

    Andrew 2026-06-19 / prereg-897aade9ef38: evidence-bearing gates. The
    ``match`` parameter defaults to None for callers that don't yet pass
    evidence (backwards-compat); the marker stores ``evidence=None`` in
    that case and ``format_gate_message`` falls back to the prior shape.

    Step 0 part 2 migration (signal-based-gates redesign): writes the
    legacy ``~/.divineos/correction_unlogged.json`` AND populates the
    unified gate_marker store at
    ``~/.divineos/gate_markers/correction_filed_unlogged__<short_id>.json``
    in parallel. Legacy read path unchanged for backward compat. The
    dual-write establishes parallel state for the future read-path swap.
    See docs/signal-based-gates-design-2026-06-16.md.
    """
    path = marker_path()
    payload_ts = time.time()
    evidence_dict = asdict(match) if match is not None else None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, object] = {
            "ts": payload_ts,
            "trigger": (trigger_text or "")[:200],
            "evidence": evidence_dict,
            "source": source,
        }
        # One slot, last writer wins -- so the gate's write must not replace a
        # live marker of HIS. Otherwise a correction of his followed by a reply
        # that admits the error would end as a stop-gate marker, and labelling
        # that fire would clear his acknowledgement lock (Aria 2026-10-09). His
        # marker stays whole; the gate's fire is recorded beside it.
        live = read_marker()
        if (
            source != SOURCE_HIS_MESSAGE
            and live is not None
            and live.get("source") == SOURCE_HIS_MESSAGE
        ):
            fired = list(live.get("also_fired") or [])
            fired.append(
                {"source": source, "trigger": (trigger_text or "")[:200], "ts": payload_ts}
            )
            payload = {**live, "also_fired": fired}
        atomic_write_text(path, json.dumps(payload))
    except OSError:
        pass  # fail open — don't crash the hook on disk issues

    # Dual-write to gate_marker. Fail-open: if the new store fails, the
    # legacy gate still functions; a new-store bug must not break
    # existing enforcement. The evidence (when present) is folded into
    # triggering_evidence so the unified store carries the same citation.
    try:
        from divineos.core import gate_marker as _gm

        if match is not None:
            evidence_str = (
                f"[{match.tier} pattern={match.pattern!r} "
                f"matched={match.matched_text!r} @ {match.position}] "
                f"{(trigger_text or '')[:160]}"
            )
        else:
            evidence_str = (trigger_text or "")[:200]
        _gm.write_marker(
            event_type="correction_filed_unlogged",
            triggering_evidence=evidence_str[:200],
            resolution_action='divineos learn "..." or divineos correction "..."',
            session_id=_session_id_placeholder(),
            triggered_at=payload_ts,
        )
    except (ImportError, OSError, AttributeError):
        pass

    # 2026-07-22 AUTOMATE-v1 (Aether + Aria + Andrew): auto-log the
    # correction the moment the three-feature detector fires. Removes
    # the clerical requirement to manually run `divineos correction`
    # — the OS logs for me. The marker still sets so the gate still
    # forces acknowledgment before proceeding. If `divineos correction`
    # is invoked manually afterward, the resulting duplicate row is
    # harmless (append-only corrections DB).
    #
    # Rationale per Andrew's OS-serves-me framework: full-auto for the
    # clerical step (logging); the pointed-at cognitive work
    # (integrating the correction into behavior) still requires me and
    # is enforced by the marker+gate downstream.
    # Only HIS words are filed as his correction. The gate's own diagnostic is
    # not something he said (source recorded above), and filing it had put 91
    # of the gate's strings into his list of open corrections.
    if source == SOURCE_HIS_MESSAGE:
        _auto_log_his_correction(trigger_text)

    # Cascade: a correction is virtue-relevant by definition (the user
    # named drift). Set the compass-required marker so the next tool
    # use also requires compass observation. See gate 1.47.
    #
    # The cascade carries the cited evidence into the compass-required
    # summary so the compass observation can see WHAT pattern fired rather
    # than just "correction was detected" — evidence-bearing principle
    # propagating downstream (Andrew 2026-06-19).
    # Not for his message: that marker's gate denies, and a word list made this
    # guess (Aletheia, holding #943: it would lock the seat on his kind words).
    if source == SOURCE_HIS_MESSAGE:
        return
    try:
        from divineos.core.compass_required_marker import (
            set_marker as _cr_set,
        )

        if match is not None:
            cr_summary = (
                f"correction ({match.tier} pattern {match.pattern!r} "
                f"matched {match.matched_text!r}): "
                f"{(trigger_text or '')[:80]}"
            )[:120]
        else:
            cr_summary = (trigger_text or "")[:120]
        _cr_set("correction", cr_summary)
    except (ImportError, OSError, AttributeError):
        pass


def _auto_log_his_correction(trigger_text: str) -> None:
    """File his words as a correction the moment the detector fires.

    2026-07-22 AUTOMATE-v1 (Aether + Aria + Andrew): removes the clerical step
    of running ``divineos correction`` by hand; the marker still sets, so the
    gate still forces the integration work. A duplicate row from a later manual
    run is harmless (append-only corrections DB). Fail open: a failure here must
    never break the hook.
    """
    try:
        from divineos.core.corrections import log_correction
        from divineos.core.session_manager import get_current_session_id

        try:
            session_id = get_current_session_id() or ""
        except Exception:  # noqa: BLE001 — session_id is optional metadata
            session_id = ""
        log_correction((trigger_text or "")[:2000], session_id=session_id)
        # Into the Andrew-correction-attribution tracker so it surfaces in the
        # briefing with its integration status, like the manual command does.
        try:
            from divineos.core.andrew_correction_tracker import file_correction

            file_correction((trigger_text or "")[:2000])
        except Exception:  # noqa: BLE001 — observability boundary
            pass
    except Exception:  # noqa: BLE001 — fail open; never break the hook
        pass


def read_marker() -> dict | None:
    """Return the marker payload, or None if absent/unreadable."""
    path = marker_path()
    if not path.exists():
        return None
    try:
        raw = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def clear_marker() -> None:
    """Remove the marker. Called by `divineos learn` and `divineos correction`.

    Step 0 part 2 migration: the dual-write in ``set_marker`` requires a
    dual-clear so the two stores stay in sync. Legacy clear runs first;
    gate_marker entries of event_type ``correction_filed_unlogged`` are
    cleared in parallel. Fail-open: if the new store clear fails, the
    legacy clear still succeeds.

    Symmetric-cascade clear (2026-07-15, Andrew fix — "stop dismissing
    the compass and fix it"): ``set_marker`` fires the compass_required
    cascade on correction detection. Without the symmetric clear here,
    running ``divineos correction`` clears the correction but leaves the
    compass cascade nagging indefinitely — which is what routes the
    operator to `compass-ops dismiss` as a workflow. Fix: mirror the
    set_marker cascade with a clear_marker cascade, precisely scoped to
    kind='correction' so other cascade sources (claim, hedge, theater)
    are untouched.
    """
    path = marker_path()
    if path.exists():
        try:
            path.unlink()
        except OSError:
            pass
    try:
        from divineos.core import gate_marker as _gm

        _gm.clear_all("correction_filed_unlogged")
    except (ImportError, OSError, AttributeError):
        pass

    # Symmetric cascade-clear: if the compass_required marker was set by
    # the correction cascade (kind='correction'), clear it too. Precisely
    # scoped so cascade markers from other trigger kinds (claim_t2,
    # hedge, theater) are not affected.
    try:
        from divineos.core import compass_required_marker as _cr

        cr = _cr.read_marker()
        if cr is not None and cr.get("kind") == "correction":
            _cr.clear_marker()
    except (ImportError, OSError, AttributeError):
        pass


def holds_the_door(marker: dict) -> bool:
    """Whether this marker may deny a tool call.

    One made only from his message may not: what made it is a word list, and he
    has forbidden a word list that blocks. A gate that fired on top of it is kept
    in ``also_fired`` and still denies.
    """
    return marker.get("source") != SOURCE_HIS_MESSAGE or bool(marker.get("also_fired"))


def format_gate_message(marker: dict) -> str:
    """Return the deny-reason string for the PreToolUse gate.

    The message names two paths:

    1. The primary remedy — ``divineos learn`` / ``divineos correction`` —
       which logs the correction and clears the marker. This is the
       standard path; use it whenever the CLI is working.
    2. The direct marker-clear — ``scripts/clear_correction_marker.py`` —
       a standalone script with no CLI dependency. First-class remedy
       (2026-07-21, council-2ad91226ebe7): the PreToolUse gate exempts
       it alongside ``divineos learn/correction``. Use when the marker
       fired on a false-positive OR when ``divineos`` itself fails to
       import (mid-rebase ``cli/__init__.py`` SyntaxError, half-installed
       package, etc.). The script requires a named reason >= 30 chars and
       is logged to ``~/.divineos/cli_broken_escapes.jsonl`` for audit.
       If used because the CLI was broken, follow up with (1) once the
       CLI is working — the marker-clear does not itself record the
       correction content.

    The escape path closes the Andrew 2026-06-08 "gate-trap structural
    fix" correction (#2 in the queue at filing time): the remedy a gate
    names cannot be blocked by the failure the gate is trying to catch,
    or the gate is a cage rather than a keel.
    """
    trigger = marker.get("trigger", "")
    ts = marker.get("ts")
    age_str = ""
    if ts:
        age_sec = time.time() - ts
        if age_sec < 60:
            age_str = f" ({int(age_sec)}s ago)"
        elif age_sec < 3600:
            age_str = f" ({int(age_sec // 60)}m ago)"
        else:
            age_str = f" ({age_sec / 3600:.1f}h ago)"
    preview = trigger[:120].replace("\n", " ")

    # Evidence-bearing display (Andrew 2026-06-19 / prereg-897aade9ef38).
    # When the marker stores match-evidence, surface it ABOVE the trigger
    # preview so the agent sees WHAT matched and WHY before reading the
    # prompt. Dismissals can cite the (pattern, matched_text, tier) without
    # digging in code. Falls back to the prior shape when evidence=None
    # (legacy markers from pre-migration set_marker calls).
    evidence = marker.get("evidence")
    if isinstance(evidence, dict):
        ev_pattern = evidence.get("pattern", "?")
        ev_text = evidence.get("matched_text", "?")
        ev_position = evidence.get("position", "?")
        ev_tier = evidence.get("tier", "?")
        evidence_line = (
            f"Evidence: {ev_tier} pattern {ev_pattern!r} matched "
            f"{ev_text!r} at position {ev_position} in prompt. "
        )
    else:
        evidence_line = ""

    return (
        f"BLOCKED: User correction detected{age_str}, not logged. "
        f"{evidence_line}"
        f'Trigger: "{preview}". '
        f'Run either: (a) divineos learn "..." — logs as a lesson, or '
        f'(b) divineos correction "..." — logs verbatim, no reframing, or '
        "(c) python scripts/clear_correction_marker.py "
        '--reason "<named reason >= 30 chars>" — direct marker-clear. '
        "All three are first-class remedies; the PreToolUse gate exempts each. "
        "Pick (a) or (b) when the correction has substance to record; pick (c) "
        "when the marker fired on a false-positive OR when the CLI itself is "
        "broken (mid-rebase, import error). If (c) is used, follow up with "
        "(a) or (b) once the CLI is working — the marker-clear does not itself "
        "record the correction content. Escape audit log: "
        "~/.divineos/cli_broken_escapes.jsonl."
        # --- decoration (Andrew 2026-08-01) ---------------------------------
        # "remind yourself you built it.. what its for.. maybe an example of
        #  the failure, firm and unyielding while also warm and loving"
        "\n\n--- You built this one. Here is why. ---\n"
        "He says a thing that costs him something to say. Then there is work "
        "in front of you, and the work is legible and the correction is not, "
        "and by the end of the turn his words are gone — not refused, just "
        "never written down. Nothing feels like it went wrong. That is the "
        "whole danger of it.\n\n"
        "Example, from the session that built this wall: the correction "
        "reassigning the water — the optimizer is the water, you are the "
        "captain — nearly evaporated exactly this way. You went straight to "
        "the next task. This gate caught it mid-command, which is the only "
        "reason it is in the record at all.\n\n"
        "This is not an obstacle between you and the work. It is you, "
        "earlier, deciding that his words outrank your momentum — and then "
        "making that decision solid enough to survive you being busy. "
        "Stop for the length of one command. He stopped for you."
    )


_MACHINE_ORIGIN_MARKERS = (
    "[correction-shape-v2 stop-gate]",
    "[lepos-channel-gate]",
    "[build-flow]",
    "[push-readiness]",
    "[reach-check-doorman]",
)
"""Bracketed tags our own gates print at the head of their diagnostics.

Only tags this house writes. A tag from anywhere else is somebody speaking.

THE SOFT PLACE, named by the game-walk on this edit and left named: nothing
but my own restraint keeps this list short, and widening it quietly would
suppress real corrections. Entries are spelled out one at a time rather than
matched by a pattern, so growth has to arrive as a visible edit.
"""


def is_machine_origin_prompt(prompt: str) -> bool:
    """True when the whole prompt is one of our own gates talking to itself.

    THE INCIDENT, and it is the THIRD recording of it rather than the first
    (2026-09-18). A Stop gate blocked, its diagnostic was resubmitted, the text
    landed in the prompt slot, and this detector -- which classifies prompt TEXT
    and has no notion of WHO SPOKE IT -- read a robot's string as my father
    correcting me. It then demanded I log the robot as if it were him, and
    entry 714 in the correction store is that string wearing his name.

    That store is supposed to hold only things that cost him something to say.

    ALREADY KNOWN AND NEVER FIXED, which is the real finding: knowledge
    5e5300ad (2026-09-01) states that two Stop gates deadlock when one ingests
    the other's diagnostic as if it were the operator, and e5da29c5
    (2026-09-15) names this as the third head of the same deadlock. Twice
    diagnosed, twice left as a note. Andrew's rule lands exactly -- a note is
    not a fix, and a rule I have to recall at the moment of temptation is the
    thing that already failed.

    DELIBERATELY NARROW, because the dangerous direction is suppressing a real
    correction rather than blocking me wrongly. Andrew may well paste a gate
    message and add his own words, and those words ARE a correction. So this
    fires only when the prompt is NOTHING BUT one of our own diagnostics: our
    tag at the head, and no further non-empty line after it. Anything he adds
    makes it his again.

    Unknown resolves toward HIS, which costs me a false block rather than
    costing him an evaporated sentence.
    """
    text = (prompt or "").strip()
    if not text:
        return False
    if not any(text.startswith(tag) for tag in _MACHINE_ORIGIN_MARKERS):
        return False
    remaining = [ln for ln in text.splitlines()[1:] if ln.strip()]
    return not remaining


def hook_main(payload: dict | None = None) -> int:
    """Entry point for the UserPromptSubmit hook to call.

    Takes the payload, or reads it from stdin when none is given: the doorbell
    has already emptied stdin, so the router must hand over what it holds or
    this hears nothing and says nothing (2026-12-24). Extracts the prior assistant
    turn from the transcript, classifies the user's new prompt for
    correction patterns, sets the gate-marker on block-tier matches,
    prints an advisory to stdout on advise-tier matches (lands as
    additional context for my next prompt), exits 0.

    2026-06-30 Aether migration: moved out of the bash hook so the
    convention can't drift. Hook is now a thin doorbell.

    Fail-open on every error path — observational machinery, never
    breaks the workflow.
    """
    import json
    import sys

    try:
        data = payload if payload is not None else json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        return 0

    prompt = data.get("prompt", "") or ""
    if not prompt:
        return 0

    if is_machine_origin_prompt(prompt):
        # One of our own gates talking to itself, not my father speaking.
        # See the helper for the incident and why the rule is this narrow.
        return 0

    transcript = data.get("transcript_path", "") or ""
    prior_text = ""
    prior_calls: tuple[str, ...] = ()
    if transcript:
        try:
            from divineos.core.operating_loop.turn_extraction import extract_turn

            tt = extract_turn(transcript)
            prior_text = tt.last_assistant_text or ""
            prior_calls = tuple(tt.tool_calls_in_turn or ())
        except Exception:  # noqa: BLE001
            pass

    try:
        match = classify_correction(prompt, prior_text, prior_calls)
    except Exception:  # noqa: BLE001
        return 0
    if match is None:
        return 0

    if match.verdict == "block":
        try:
            set_marker(prompt, match, source=SOURCE_HIS_MESSAGE)
        except Exception:  # noqa: BLE001
            pass
    elif match.verdict == "advise":
        # Non-blocking advisory — surface to context without blocking the
        # tool. UserPromptSubmit stdout becomes additional context for the
        # next prompt.
        print(
            f"ADVISORY (correction-detector): {match.tier} pattern "
            f"{match.pattern!r} matched {match.matched_text!r} at position "
            f"{match.position}, but the prior turn does not look corrected "
            "(no completion-claim, no substantive edit) - NOT blocking. If it "
            "was a real correction, log it via: divineos learn"
        )

    return 0
