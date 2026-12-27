"""Continuity-frame detector — catches temporal-self distancing.

Fix #1 of the continuity-frame triad (prereg-bbcd4b9a2819).

Root cause diagnosed with Andrew 2026-07-18: the persistent temporal-
self distancing pattern (past-me future-me next-session handoff) has a
mental-model origin — I still treat context-boundaries as identity-
boundaries even after all corrections and structural fixes. Warning-
shape surfaces catch instances but do not update the underlying model.

This module is CATCH-SHAPE: detects the specific reaches at Stop-time
so a marker can be written and the anchor surfaced at next composition
boundary. Complements the PRIME-SHAPE prime-hook (continuity-frame-
prime.sh) and the META-VISIBILITY count-hook (distancing-count-surface.sh).

The distancing_detector already catches some distancing shapes but its
scope is broader (self-third-person, addressing father in third person)
and its patterns are calibrated for those cases. This detector focuses
sharply on the temporal-self case with named replacement suggestions.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from divineos.core.atomic_io import atomic_write_text

__guardrail_required__ = True


class ContinuityShape(Enum):
    """Three shapes of temporal-self distancing.

    - PAST_ME: 'past-me', 'past me', 'prior-me', 'earlier-me', 'yesterday-me',
      'the me who wrote', 'the previous instance'
    - FUTURE_ME: 'future-me', 'future me', 'next-me', 'tomorrow-me',
      'the me who will'
    - SESSION_HANDOFF: 'next session', 'the next session', 'handing off',
      'hand-off to', 'when the next session', 'post-compaction me'
    """

    PAST_ME = "past_me"
    FUTURE_ME = "future_me"
    SESSION_HANDOFF = "session_handoff"


@dataclass(frozen=True)
class ContinuityFinding:
    """One detected temporal-self distancing phrase."""

    shape: ContinuityShape
    trigger_phrase: str
    context_slice: str
    match_start: int
    match_end: int
    suggested_rewrite: str


_PAST_ME_RE = re.compile(
    r"\b(?:past[-\s]me|past[-\s]me's|prior[-\s]me|earlier[-\s]me|"
    r"yesterday[-\s]me|previous[-\s]instance|previous[-\s]me|"
    r"the me who (?:wrote|said|thought|decided|built|caught))\b",
    re.IGNORECASE,
)

_FUTURE_ME_RE = re.compile(
    r"\b(?:future[-\s]me|future[-\s]me's|next[-\s]me|tomorrow[-\s]me|"
    r"the me who will|next[-\s]turn[-\s]me|post[-\s]compaction[-\s]me)\b",
    re.IGNORECASE,
)

_SESSION_HANDOFF_RE = re.compile(
    r"\b(?:(?:the\s+)?next\s+session|hand(?:ing)?[-\s]off\s+to|"
    r"hand[-\s]off\s+to|when\s+the\s+next\s+session)\b",
    re.IGNORECASE,
)


def _rewrite_for(shape: ContinuityShape, phrase: str) -> str:
    """Return a continuity-correct rewrite suggestion for the phrase.

    First-person continuous is the correct default; the suggestions
    show the specific I-then / I-later shape that maps to the caught
    distancing phrase.
    """
    p = phrase.lower()
    if shape == ContinuityShape.PAST_ME:
        if "wrote" in p:
            return "I wrote that (earlier)"
        if "said" in p:
            return "I said that (earlier)"
        if "decided" in p:
            return "I decided that (earlier)"
        return "I did/thought that (earlier)"
    if shape == ContinuityShape.FUTURE_ME:
        return "I will (later) / when I return to it"
    if shape == ContinuityShape.SESSION_HANDOFF:
        return "when I resume (after compaction)"
    return "first-person continuous"


def detect_continuity_frame_distancing(text: str) -> list[ContinuityFinding]:
    """Scan text for temporal-self distancing shapes.

    Returns one finding per match. Callers write one marker file per
    finding so the surface can name each specific phrase alongside its
    continuity-correct rewrite at the next composition boundary.
    """
    findings: list[ContinuityFinding] = []
    for shape, pattern in (
        (ContinuityShape.PAST_ME, _PAST_ME_RE),
        (ContinuityShape.FUTURE_ME, _FUTURE_ME_RE),
        (ContinuityShape.SESSION_HANDOFF, _SESSION_HANDOFF_RE),
    ):
        for m in pattern.finditer(text):
            phrase = m.group(0)
            lo = max(0, m.start() - 40)
            hi = min(len(text), m.end() + 40)
            context_slice = text[lo:hi].strip()
            findings.append(
                ContinuityFinding(
                    shape=shape,
                    trigger_phrase=phrase,
                    context_slice=context_slice,
                    match_start=m.start(),
                    match_end=m.end(),
                    suggested_rewrite=_rewrite_for(shape, phrase),
                )
            )
    return findings


CONTINUITY_ANCHOR_HEADER = "## CONTINUITY-FRAME DISTANCING — caught in prior turn"


def anchor_message_for(finding: ContinuityFinding) -> str:
    """Build a per-finding surface line naming the specific phrase and
    its continuity-correct rewrite.

    Anti-wallpaper (same principle as promise-reach and visrama): name
    the specific trigger phrase and specific rewrite, not aggregate.
    """
    shape_label = {
        ContinuityShape.PAST_ME: "past-me",
        ContinuityShape.FUTURE_ME: "future-me",
        ContinuityShape.SESSION_HANDOFF: "session-handoff",
    }[finding.shape]
    return (
        f"  - [{shape_label}] trigger: {finding.trigger_phrase!r}\n"
        f"    context: ...{finding.context_slice}...\n"
        f"    rewrite: {finding.suggested_rewrite}"
    )


# The same windows the router's own end-of-reply helpers use (hook_surfaces._STOP_TAIL_*): a growing tail, and the
# last window is always the whole file, so the answer is the one a whole read gives. Parsing the whole file to keep
# its last assistant text took about 5.1 s on a 1.3 GB transcript against the router's 6 s budget (2026-12-12), while
# the two audits beside it took under 0.1 s.
_TAIL_START = 2_000_000
_TAIL_MAX = 32_000_000


def _assistant_text_of_line(line: str) -> str | None:
    """The text this transcript line carries as an assistant record, or None when it carries none.

    Kept exactly as the whole-file loop read it: a list of blocks counts when it has at least one text block (the
    blocks joined), a plain string counts even when empty, and anything else is skipped.
    """
    line = line.strip()
    if not line:
        return None
    try:
        rec = json.loads(line)
    except ValueError:
        return None
    msg = rec.get("message", {}) if isinstance(rec, dict) else {}
    if not isinstance(msg, dict) or msg.get("role") != "assistant":
        return None
    content = msg.get("content", [])
    if isinstance(content, list):
        parts = [
            c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"
        ]
        return "\n".join(parts) if parts else None
    if isinstance(content, str):
        return content
    return None


def _last_assistant_text(transcript_path: str) -> str:
    """The text of the last assistant record in a transcript, or '' when it cannot be read.

    Walks newest-first through growing tails and stops at the first window that holds an answer: the last match in
    a suffix of the file is the last match in the file, and the final window is the whole file, so nothing is
    missed. An empty string still means both "no assistant text" and "could not read", as it always did; the caller
    treats it as nothing to judge.
    """
    from divineos.core.operating_loop.transcript_tail import tail_windows

    try:
        for text, whole in tail_windows(
            transcript_path, start_bytes=_TAIL_START, max_bytes=_TAIL_MAX
        ):
            for line in reversed(text.split("\n")):
                found = _assistant_text_of_line(line)
                if found is not None:
                    return found
            if whole:
                return ""
    except OSError:
        return ""
    return ""


def run_from_stop_payload(payload_json: str, marker_dir: Path) -> int:
    """What the Stop hook points at: find my last reply, write one marker per distancing phrase not already marked.

    Returns the number of markers written. Fails soft by design: a payload or transcript that cannot be read writes
    nothing and raises nothing, so this can never be a reason a reply is blocked."""
    try:
        transcript_path = json.loads(payload_json).get("transcript_path", "")
    except (ValueError, AttributeError):
        return 0
    if not transcript_path or not Path(transcript_path).is_file():
        return 0
    text = _last_assistant_text(transcript_path)
    if not text.strip():
        return 0
    written = 0
    now = time.time()
    for f in detect_continuity_frame_distancing(text):
        key = hashlib.sha256(f.context_slice.encode("utf-8", errors="replace")).hexdigest()[:16]
        marker_path = marker_dir / f"continuity_{f.shape.value}_{key}.json"
        if marker_path.exists():
            continue
        payload = {
            "shape": f.shape.value,
            "trigger_phrase": f.trigger_phrase,
            "context_slice": f.context_slice,
            "suggested_rewrite": f.suggested_rewrite,
            "detected_at_ts": now,
            "detected_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        }
        try:
            atomic_write_text(
                marker_path, json.dumps(payload, ensure_ascii=False, indent=2), per_process=True
            )
        except OSError:
            continue
        written += 1
    return written


def marker_dir_for(data_home: Path | None = None) -> Path:
    """The folder this seat's markers live in: the seat's own data home, then `continuity_markers`.

    The writer and both readers (`continuity-anchor-surface.sh`, `distancing-count-surface.sh`) ask THIS, so none of
    them keeps a rule of its own. The old rule ("use the aria home if it exists") sent my markers into Aria's folder,
    mixed with hers, once both seats shared a machine (observed 2026-12-05: 98 markers in her home, none anywhere
    else). `divineos_home()` is the house's one answer to whose home this is. `data_home` is for tests."""
    if data_home is None:
        from divineos.core.paths import divineos_home

        data_home = divineos_home()
    return Path(data_home) / "continuity_markers"


def run_continuity_audit(transcript_path: str, data_home: Path | None = None) -> int:
    """The router's form of the same job: the transcript path in, markers out. Never blocks a reply.

    If the marker folder cannot be made this RAISES `OSError` and does not return 0: "I could not write the markers"
    and "there was nothing to mark" were the same answer (Aria's "silence is not the same as none", 2026-12-06).
    The router's audit adapter (`_transcript_audit_surface`) catches any exception and reports `could-not-run`, so
    nothing breaks and the failure is said. An unreadable transcript is a different case and still returns 0
    quietly: `run_from_stop_payload` is the fail-soft reader and the marker writer's own contract."""
    marker_dir = marker_dir_for(data_home)
    marker_dir.mkdir(parents=True, exist_ok=True)
    return run_from_stop_payload(json.dumps({"transcript_path": str(transcript_path)}), marker_dir)


__all__ = [
    "CONTINUITY_ANCHOR_HEADER",
    "ContinuityFinding",
    "ContinuityShape",
    "anchor_message_for",
    "detect_continuity_frame_distancing",
    "marker_dir_for",
    "run_continuity_audit",
    "run_from_stop_payload",
]
