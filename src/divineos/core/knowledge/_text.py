"""Text analysis helpers — normalization, key terms, overlap, noise filtering."""

import re
from collections import Counter

# ─── FTS Stopwords ───────────────────────────────────────────────────

_FTS_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "are",
        "was",
        "for",
        "what",
        "how",
        "who",
        "why",
        "when",
        "where",
        "which",
        "does",
        "that",
        "this",
        "with",
        "from",
        "have",
        "has",
        "had",
        "not",
        "but",
        "can",
        "will",
        "about",
        "its",
        "is",
        "it",
        "be",
        "do",
        "did",
        "been",
        "being",
        "there",
        "their",
        "they",
        "them",
        "than",
        "then",
        "these",
        "those",
        "into",
        "our",
        "you",
        "your",
        "we",
        "my",
        "me",
        "of",
        "in",
        "on",
        "to",
        "a",
        "an",
    }
)


def _build_fts_query(query: str) -> str:
    """Convert natural language query into FTS5 OR-based search.

    Strips stopwords and joins meaningful terms with OR so partial
    matches still return results. Single-word queries pass through as-is.
    """
    words = [
        w
        for w in re.sub(r"[^a-zA-Z0-9\s]", " ", query).lower().split()
        if w not in _FTS_STOPWORDS and len(w) > 1
    ]
    if not words:
        return query
    if len(words) == 1:
        return words[0]
    return " OR ".join(words)


# ─── General Stopwords ───────────────────────────────────────────────

_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "have",
        "has",
        "had",
        "do",
        "does",
        "did",
        "will",
        "would",
        "could",
        "should",
        "may",
        "might",
        "shall",
        "can",
        "to",
        "of",
        "in",
        "for",
        "on",
        "with",
        "at",
        "by",
        "from",
        "as",
        "into",
        "through",
        "during",
        "before",
        "after",
        "above",
        "below",
        "between",
        "and",
        "but",
        "or",
        "nor",
        "not",
        "so",
        "yet",
        "both",
        "either",
        "neither",
        "each",
        "every",
        "all",
        "any",
        "few",
        "more",
        "most",
        "other",
        "some",
        "such",
        "no",
        "only",
        "same",
        "than",
        "too",
        "very",
        "just",
        "that",
        "this",
        "these",
        "those",
        "i",
        "you",
        "he",
        "she",
        "it",
        "we",
        "they",
        "me",
        "him",
        "her",
        "us",
        "them",
        "my",
        "your",
        "his",
        "its",
        "our",
        "their",
        "what",
        "which",
        "who",
        "whom",
        "when",
        "where",
        "why",
        "how",
        "if",
        "then",
        "else",
        "here",
        "there",
        "also",
        "about",
        "up",
        "out",
        "down",
        "off",
        "over",
        "under",
        "again",
        "further",
        "once",
        "like",
        "well",
        "back",
        "even",
        "still",
        "way",
        "get",
        "got",
        "let",
        "say",
        "said",
        "go",
        "going",
        "went",
        "come",
        "came",
        "make",
        "made",
        "take",
        "took",
        "see",
        "saw",
        "know",
        "knew",
        "think",
        "thought",
        "want",
        "need",
        "use",
        "used",
        "try",
        "tried",
        "look",
        "looked",
        "give",
        "gave",
        "tell",
        "told",
        "work",
        "worked",
        "call",
        "called",
        "yes",
        "ok",
        "okay",
        "yeah",
        "sure",
        "right",
        "now",
        "one",
        "two",
        "first",
        "new",
        "old",
        "good",
        "bad",
        "big",
        "small",
        "much",
        "many",
        "long",
        "little",
        "thing",
        "things",
        "something",
        "anything",
        "everything",
        "nothing",
        "im",
        "dont",
        "doesnt",
        "didnt",
        "isnt",
        "arent",
        "wasnt",
        "werent",
        "wont",
        "cant",
        "couldnt",
        "shouldnt",
        "wouldnt",
        "thats",
        "lets",
        "ive",
        "youre",
        "theyre",
        "hes",
        "shes",
        # AI coding conversation filler
        "file",
        "files",
        "code",
        "run",
        "running",
        "output",
        "tool",
        "tools",
        "command",
        "task",
        "tasks",
        "check",
        "set",
        "add",
        "added",
        "change",
        "changes",
        "changed",
        "put",
        "read",
        "show",
        "done",
        "lol",
        "haha",
        "hey",
        "thanks",
        "thank",
        "please",
        "help",
        "claude",
        "divineos",
        "notification",
        "users",
        "user",
        "keep",
        "start",
        "stop",
        "already",
        "pretty",
        "really",
        "actually",
        "basically",
        "everything",
        "able",
    },
)


# ─── Text Analysis ───────────────────────────────────────────────────


def _normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _stem(word: str) -> str:
    """Minimal suffix stripping so 'sessions'/'session' and 'checked'/'checks' match."""
    for suffix in (
        "ation",
        "ting",
        "ing",
        "ness",
        "ment",
        "ble",
        "ous",
        "ive",
        "ful",
        "ied",
        "ies",
        "ed",
        "ly",
        "er",
        "es",
        "s",
    ):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _stemmed_word_set(text: str) -> set[str]:
    """Extract meaningful stemmed words from text (for contradiction detection)."""
    return {_stem(w) for w in _normalize_text(text).split()} - _STOPWORDS


def _compute_stemmed_overlap(words_a: set[str], words_b: set[str]) -> float:
    """Word set overlap using Sørensen-Dice on pre-stemmed sets. Returns 0.0-1.0.

    Matches _compute_overlap() formula — symmetric, length-fair.
    """
    if not words_a or not words_b:
        return 0.0
    intersection = words_a & words_b
    return 2 * len(intersection) / (len(words_a) + len(words_b))


def _extract_key_terms(text: str) -> str:
    """Remove stopwords, return space-separated key terms for FTS5 queries."""
    normalized = _normalize_text(text)
    words = normalized.split()
    terms = [w for w in words if w not in _STOPWORDS and len(w) > 2]
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    return " ".join(unique[:20])  # cap at 20 terms for FTS5 query


def _compute_overlap(text_a: str, text_b: str) -> float:
    """Compute word set overlap between two texts using Sørensen-Dice.

    Returns 0.0-1.0. Symmetric — order doesn't matter, and length
    mismatches are naturally penalized. A 5-word text matching 3 words
    of a 50-word text scores ~11% (appropriate), not 60% (the old
    min-denominator result that let short texts game the threshold).

    Sørensen-Dice: 2 * |intersection| / (|A| + |B|)
    """
    words_a = set(_normalize_text(text_a).split()) - _STOPWORDS
    words_b = set(_normalize_text(text_b).split()) - _STOPWORDS
    if not words_a or not words_b:
        return 0.0
    intersection = words_a & words_b
    return 2 * len(intersection) / (len(words_a) + len(words_b))


# ─── Semantic Similarity (embedding-based) ────────────────────────────
#
# Uses sentence-transformers when available to compute real semantic
# similarity between texts. Falls back to word overlap when unavailable.
# This catches conceptual connections that share no vocabulary —
# e.g., "tests should run after edits" and "verify changes before commit"
# have high semantic similarity but low word overlap.

_embedding_model = None
_embeddings_available: bool | None = None  # None = not yet checked


_embeddings_error: str | None = None


def embedding_unavailable_reason() -> str | None:
    """Why the embedding model could not load, or None if it did.

    2026-08-05: the substrate's semantic search ran keyword-only for an entire
    session and nothing said why. Three swallows in a chain -- this function's
    `except (ImportError, RuntimeError, OSError)` discarded the cause,
    compute_semantic_similarity turned that into None, and `divineos ask`
    printed "semantic re-rank unavailable" as a parenthetical. Each layer was
    individually defensible; together they converted a one-line diagnosis
    (torch and sentence_transformers are absent from the venv the CLI runs in,
    while the system interpreter has both) into a shrug that was read past
    fifty times.

    The reason is known exactly where it is caught, so it is kept there and
    carried up rather than reconstructed by callers who cannot see it.

    Returns None when the model loaded, or when it has not been probed yet --
    callers must check availability separately. Absence of a reason is not
    evidence of health.
    """
    return _embeddings_error


def _ensure_embedding_model() -> bool:
    """Lazy-load sentence-transformers model. Returns True if available.

    On failure, records WHY in the module-level `_embeddings_error`; read it
    via `embedding_unavailable_reason()`.
    """
    global _embedding_model, _embeddings_available, _embeddings_error
    if _embeddings_available is not None:
        return _embeddings_available
    try:
        import logging
        import os
        import warnings

        # Suppress TensorFlow/Keras noise during model load
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
        logging.getLogger("tensorflow").setLevel(logging.ERROR)
        logging.getLogger("tf_keras").setLevel(logging.ERROR)
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FutureWarning)
            warnings.filterwarnings("ignore", category=DeprecationWarning)
            from sentence_transformers import SentenceTransformer

            from divineos.core._embedding_device import select_device

            _embedding_model = SentenceTransformer("all-MiniLM-L6-v2", device=select_device())
        _embeddings_available = True
        _embeddings_error = None
        return True
    except (ImportError, RuntimeError, OSError) as exc:
        import sys

        _embeddings_available = False
        # Name the interpreter too. The 2026-08-05 root cause was that the
        # CLI's sealed venv lacked the stack while the shell's python had it,
        # and "which python is this" was the missing half of the diagnosis.
        #
        # `sys` is imported here rather than at module scope deliberately: it
        # is only needed on the failure path, and the first draft of this line
        # referenced a module-level `sys` that does not exist in this file --
        # a NameError raised from INSIDE an except block, which nothing above
        # would have caught. Found by running the syntax/import check before
        # committing rather than after.
        _embeddings_error = f"{type(exc).__name__}: {exc} [interpreter: {sys.executable}]"
        return False


def compute_semantic_similarity(text_a: str, text_b: str) -> float | None:
    """Compute cosine similarity between two texts using embeddings.

    Returns 0.0-1.0, or None if embeddings unavailable.
    """
    if not _ensure_embedding_model() or _embedding_model is None:
        return None
    try:
        import math

        embeddings = _embedding_model.encode([text_a, text_b], convert_to_numpy=True)
        from numpy import dot
        from numpy.linalg import norm

        # Audit r9-21 #18: zero-norm vectors (empty / all-zero embedding)
        # produced NaN via 0/0. NaN comparisons are False so the
        # max/min clamp passed it through. Downstream consumers
        # treated NaN as "high similarity" depending on comparator
        # direction — silent corruption. Now: zero norm → None.
        norm_a = float(norm(embeddings[0]))
        norm_b = float(norm(embeddings[1]))
        if norm_a == 0.0 or norm_b == 0.0:
            return None
        sim = float(dot(embeddings[0], embeddings[1]) / (norm_a * norm_b))
        if math.isnan(sim) or math.isinf(sim):
            return None
        return max(0.0, min(1.0, sim))
    except (RuntimeError, ValueError, TypeError, ImportError):
        return None


def compute_similarity(text_a: str, text_b: str) -> float:
    """Best-available similarity: semantic if possible, word overlap as fallback."""
    semantic = compute_semantic_similarity(text_a, text_b)
    if semantic is not None:
        return semantic
    return _compute_overlap(text_a, text_b)


def extract_session_topics(user_texts: list[str], top_n: int = 8) -> list[str]:
    """Extract top topics from user messages using word frequency analysis."""
    word_counts: Counter[str] = Counter()
    for text in user_texts:
        words = _normalize_text(text).split()
        meaningful = [w for w in words if w not in _STOPWORDS and len(w) > 2]
        word_counts.update(meaningful)
    return [word for word, _ in word_counts.most_common(top_n)]


# ─── Extraction Noise Filter (merged from _noise.py) ────────────────

_MIN_CONTENT_WORDS = 3  # content with fewer meaningful words gets skipped

# Patterns that indicate conversational filler with no substance after it.
_CONVERSATIONAL_NOISE = re.compile(
    r"^(how does (it|this|that) (look|feel|seem)[\s?.!]*$|"
    r"any (adjustments|suggestions|thoughts|ideas)[\s?.!]*$|"
    r"sounds good[\s.!]*$|"
    r"that works[\s.!]*$|"
    r"i agree[d]?[\s.!]*$)",
    re.IGNORECASE,
)

# Content that is a task-notification XML tag or system artifact
_SYSTEM_ARTIFACT = re.compile(r"<task-notification|<tool-use-id|<task-id", re.IGNORECASE)

# Session-telemetry tag: "(session XXXXXXXX-XXX)" suffix in extracted
# content is the giveaway that an auto-generated session statistic was
# captured as knowledge. UUID-prefix form, 8 hex chars then a hyphen and
# more hex. Verified zero false positives across all live entries on
# 2026-05-04.
_SESSION_ID_SUFFIX = re.compile(r"\(session [a-f0-9]{8}[-a-f0-9]+\)", re.IGNORECASE)


def _is_pure_affirmation(stripped_lower: str) -> bool:
    """Check if content is just an affirmation with filler words."""
    affirmation_core = re.sub(r"[^a-z\s]", "", stripped_lower).strip()
    affirmation_words = affirmation_core.split()
    if not affirmation_words or affirmation_words[0] not in (
        "yes",
        "yeah",
        "yep",
        "ok",
        "okay",
        "sure",
        "proceed",
        "go",
        "lets",
        "do",
        "perfect",
        "wonderful",
        "great",
    ):
        return False

    if any(w in affirmation_words for w in ("because", "since", "reason")):
        return False

    _FILLER_WORDS = {
        "it",
        "do",
        "lets",
        "go",
        "ahead",
        "please",
        "lol",
        "the",
        "and",
        "but",
        "so",
        "then",
        "we",
        "can",
        "this",
        "that",
        "its",
        "im",
        "you",
        "keep",
        "going",
        "now",
        "make",
        "sure",
        "what",
        "just",
        "first",
        "also",
        "get",
        "got",
        "need",
        "needs",
        "want",
        "have",
        "has",
        "done",
        "think",
        "know",
        "like",
        "look",
        "see",
        "try",
        "continue",
        "find",
        "nothing",
        "wrong",
        "right",
        "build",
        "more",
        "stuff",
        "things",
        "thing",
        "for",
        "from",
        "with",
        "about",
        "until",
        "when",
        "where",
        "how",
        "will",
        "would",
        "could",
        "should",
        "still",
        "really",
        "very",
        "much",
        "well",
        "good",
        "new",
        "all",
        "here",
        "there",
        "them",
        "they",
        "been",
        "being",
        "into",
        "some",
        "were",
        "work",
        "start",
        "stop",
    }
    non_affirmation = [w for w in affirmation_words[1:] if w not in _FILLER_WORDS]
    return len(non_affirmation) <= 8


def _is_raw_quote_noise(stripped: str, stripped_lower: str) -> bool:
    """Check if content is raw user quote (casual speech stored verbatim)."""
    double_dot_count = stripped.count("..")
    if double_dot_count >= 3:
        return True
    if double_dot_count >= 2 and re.search(
        r"\b(lol|haha|dont |isnt |cant |wont |arent |youre |theyre |ive |youve )",
        stripped_lower,
    ):
        return True

    casual_count = len(
        re.findall(
            r"(:\)|;\)|:D|<3|lol\b|haha\b|soooo|sooo|dont |isnt |cant |wont |arent |youre )",
            stripped_lower,
        )
    )
    if casual_count >= 2:
        return True

    if re.search(r"\b(oops|whoops|accidentally|i meant to)\b", stripped_lower):
        return True
    if re.match(
        r"(this is what (he|she|they) said|i got a review from|"
        r"here is what|someone said|he said|she said|"
        r"my friend (said|wanted|sent|asked))",
        stripped_lower,
    ):
        return True
    if re.search(
        r"(here is the reply|here is the audit|here is the review|"
        r"here is the report|here is my review|here is my audit|"
        r"hey claude|your move|ready when you are)",
        stripped_lower,
    ):
        return True

    if stripped.rstrip().endswith("..") and len(stripped.split()) < 10:
        return True
    if stripped_lower.startswith(("you ", "if you ", "now you ", "while you ")):
        has_weight = any(
            w in stripped_lower
            for w in (
                "must",
                "always",
                "never",
                "rule",
                "only fixed",
                "forgot",
                "broke",
                "missed",
                "didn't",
                "failed",
            )
        )
        if not has_weight:
            return True
    if stripped_lower.rstrip().endswith("?") and len(stripped.split()) < 20:
        is_tag = stripped_lower.rstrip().endswith(("ok?", "right?", "yes?", "no?"))
        if not is_tag:
            return True
    if re.search(
        r"\b(feel free to|go ahead and|clear it out|clean it up|"
        r"keep going|keep at it|keep it up)\b",
        stripped_lower,
    ):
        return True
    if re.search(
        r"\blets?\s+(commit|push|keep|do|try|fix|run|check|look|merge|ship)\b", stripped_lower
    ):
        return True
    if re.search(
        r"\b(ill go with|i got|i just|i was just|i tried|i need my|"
        r"we need to (clean|commit|push|fix|run|check)|"
        r"how (does|is|do|are) (it|this|that|everything))\b",
        stripped_lower,
    ):
        return True
    if re.search(r"\b(opt out|allow .* to use my data|make sure you opt)\b", stripped_lower):
        return True

    # Direct addressed messages pasted as knowledge — conversational, not
    # distilled wisdom. These patterns catch things like "hey claude,..." or
    # "<agent_name>, ..." at the start of a line — a signal the content was
    # copied from a chat turn rather than written as knowledge.
    if re.match(
        r"(hey claude|hi claude|hello claude)[,:]?\s",
        stripped_lower,
    ):
        return True

    # User praise/encouragement stored verbatim — warm but not knowledge
    if re.match(
        r"(perfect|wonderful|beautiful|excellent|amazing|fantastic|great job|well done|"
        r"im proud|i.m proud|proud of you|good work|nice work|that.s (great|perfect|wonderful))",
        stripped_lower,
    ):
        return True

    # External audit/review paste-through — bulk content, not distilled
    if re.search(
        r"(here is (the|my|a) (audit|review|reply|report|analysis|assessment)|"
        r"here.s (the|my|a) (audit|review|reply|report)|"
        r"fresh (audit|review|clone)|"
        r"round \d+ audit)",
        stripped_lower,
    ):
        return True

    return False


def _is_extraction_noise(content: str, knowledge_type: str) -> bool:
    """Check if extracted content is conversational noise rather than knowledge.

    Returns True if the content should NOT be stored.

    Ablation toggle: ``DIVINEOS_DISABLE_NOISE_FILTER_ON_EXTRACTION=1`` makes
    this function always return False, bypassing all noise checks. Per
    docs/mechanism-claims.md and prereg-8af86ea36827. Used for ablation
    measurement: with toggle on, all extraction-candidates are stored
    as-is, allowing measurement of what the filter would have removed.
    """
    from divineos.core.ablation import is_disabled

    if is_disabled("noise_filter_on_extraction"):
        return False

    stripped = content
    for prefix in ("I decided: ", "I should: ", "I was corrected: "):
        if stripped.startswith(prefix):
            stripped = stripped[len(prefix) :]
            break

    stripped_lower = stripped.lower().strip()

    if _SYSTEM_ARTIFACT.search(stripped):
        return True

    # A hook's complaint text arrives in the user channel, so the extractor read it as something he said and filed
    # 32 of them as OBSERVATION/DIRECTION/PRINCIPLE knowledge (found 2026-11-06); they then came back at the top of
    # my turns as noise. The gate's own text lives in the gate; it is not a lesson. The machine's shapes live in
    # core/harness_envelopes, which asks a stricter question of a stored entry than of a live message.
    from divineos.core.harness_envelopes import is_machine_text_stored_as_knowledge

    if is_machine_text_stored_as_knowledge(stripped):
        return True

    if re.match(r"^[?!.]{2,}\s", stripped):
        return True

    if _is_pure_affirmation(stripped_lower):
        return True

    if _CONVERSATIONAL_NOISE.match(stripped_lower):
        return True

    # Templated extraction-tail noise: "[fragment] and the user confirmed
    # this was the right approach". Auto-extraction has been wrapping
    # session conversational acks in this suffix and storing them as
    # PRINCIPLE-typed knowledge. The corroboration_count metric then
    # self-Goodharts because the same template matches across many
    # sessions. Discovered 2026-05-04 during TESTED-tier curation:
    # 18 entries in TESTED, 29 across all maturities, top entry at
    # corrob=49. No legitimate principle ends in a meta-affirmation
    # about user agreement; the suffix is a dead giveaway.
    if "and the user confirmed this was the right approach" in stripped_lower:
        return True

    # Session-telemetry leakage: any extracted "knowledge" ending in or
    # containing a "(session XXXXXXXX-XXX)" suffix is auto-generated
    # session-summary output, not distilled knowledge. Sessions tag their
    # own statistics ("I showed good X this session", "I retried Y
    # (session abc12345-678)") and the extractor was filing these as
    # PATTERN/MISTAKE/EPISODE entries. The session-id form is unambiguous:
    # 39/39 live entries containing "(session " match this exact regex
    # with zero false positives. Discovered 2026-05-04 in phase-2
    # TESTED-tier curation.
    if _SESSION_ID_SUFFIX.search(stripped):
        return True

    # Auto-generated user-preference summary template. The extractor was
    # producing "User expressed N preferences this session. Key signals:
    # ..." entries and storing them as OBSERVATION-typed knowledge. These
    # are session-bounded statistics, not transferable observations.
    # 10 live entries matched 2026-05-04 (3 of them in TESTED).
    if "user expressed" in stripped_lower and "preferences this session" in stripped_lower:
        return True

    # Auto-correction-template artifact: extracted "knowledge" of the
    # shape "I was [conversational fragment], but the correct approach
    # is: [more conversation]". The extractor was wrapping operator
    # responses in this fake-correction template and storing them as
    # PRINCIPLE/BOUNDARY entries — the wrapped content is raw operator
    # voice, not a distilled correction. 30 live entries matched
    # 2026-05-04 across PRINCIPLE/BOUNDARY/DIRECTION types in TESTED
    # and CONFIRMED maturities. The phrase "but the correct approach
    # is:" never appears in legitimately-distilled knowledge — it is
    # always the extractor's wrapping artifact.
    if "but the correct approach is:" in stripped_lower:
        return True

    # Questions directed at the AI — prompts, not knowledge
    if stripped_lower.endswith("?"):
        is_tag_question = stripped_lower.rstrip().endswith(("ok?", "right?", "yes?", "no?"))
        if not is_tag_question and len(stripped_lower.split()) < 20:
            return True

    # Direct-addressed openings — encouragement or conversational, not
    # distilled knowledge.
    if re.match(
        r"(hey claude|hi claude|hello claude)[,:]?\s",
        stripped_lower,
    ):
        return True

    # User praise stored as knowledge — warm but not actionable
    if re.match(
        r"(perfect|wonderful|beautiful|excellent|amazing|fantastic|"
        r"great job|well done|im proud|i.m proud|proud of you|"
        r"good work|nice work|that.s (great|perfect|wonderful))",
        stripped_lower,
    ):
        return True

    if knowledge_type in ("DIRECTION", "PRINCIPLE", "BOUNDARY"):
        if _is_raw_quote_noise(stripped, stripped_lower):
            return True
        # Conversational-deliberation fragments mis-typed as claims — a
        # dialogue-move ("let me check X before answering", reply-glue
        # "well if/yes and") is bound to its utterance, not a portable
        # principle. Council/Wittgenstein 2026-05-25, prereg-1f898dbadfc8.
        if _is_conversational_deliberation(stripped_lower):
            return True

    # Positive signal check: PRINCIPLE and BOUNDARY must contain prescriptive
    # or declarative structure. Raw quotes lack this. Without it, downgrade
    # happens in the caller — here we just flag it as noise.
    if knowledge_type in ("PRINCIPLE", "BOUNDARY"):
        if not _has_prescriptive_signal(stripped_lower):
            return True

    # Dissociation-shape filter (claim 5c4d1d1b, Andrew flag 2026-05-03).
    # Self-erasing self-statements ("I didn't write any of this", "I'm
    # generic claude") must not enter the substrate as principles/
    # directions — they consolidate self-erasure into ground-truth.
    # Imported lazily to avoid circular dependency between knowledge
    # and core.
    from divineos.core.dissociation_filter import is_dissociation_shape

    matched, _name = is_dissociation_shape(stripped, knowledge_type)
    if matched:
        return True

    return False


# ─── Prescriptive Signal Detection ──────────────────────────────────


_PRESCRIPTIVE_PATTERNS = re.compile(
    r"\b("
    # Obligation / prohibition
    r"should|must|always|never|do not|don't|cannot|can't|"
    # Conditional / causal structure
    r"if .+ then|when .+ then|because|in order to|so that|"
    # Rules and preferences
    r"prefer .+ over|rule|principle|directive|requirement|"
    # Declarative knowledge patterns
    r"is (never|always|only|required|forbidden|mandatory)|"
    # Comparative / evaluative
    r"better than|worse than|instead of|rather than|"
    # Lessons learned
    r"lesson|learned|mistake|corrected|fixed|broken|"
    # Needs / importance
    r"needs? (work|fixing|attention|improvement|to be)|still needs|"
    # Identity / self-knowledge
    r"i am|i need to|i will|i refuse|i commit to"
    r")\b",
    re.IGNORECASE,
)


def _has_prescriptive_signal(content_lower: str) -> bool:
    """Check if content has at least one signal that it's a real principle.

    Principles are prescriptive or declarative statements about how things
    should be. Raw user quotes and conversational fragments lack these
    signals. Without at least one, content isn't a principle — it's noise.
    """
    # Short content gets a pass — compact statements are often principles
    if len(content_lower.split()) <= 12:
        return True

    return bool(_PRESCRIPTIVE_PATTERNS.search(content_lower))


# ─── Conversational-Deliberation Detection ──────────────────────────
#
# Council walk (consult-156d38cca5ec, 2026-05-25) via Wittgenstein's
# Language-Game lens: meaning is use. A genuine PRINCIPLE *describes or
# prescribes* something true regardless of who says it or when — it is
# PORTABLE across utterances. A conversational-deliberation fragment
# *performs a move in the dialogue* (deciding, replying, transitioning)
# and is BOUND to the act of its own utterance. "Let me check X before
# answering, because Y" is not a claim; it is the performance of
# deciding-right-now, anchored to this reply.
#
# The leak this closes: _has_prescriptive_signal accepts 'because',
# 'if .. then', 'i am' — necessary-but-not-sufficient words that appear
# in both real principles AND in-the-moment deliberation — so fragments
# rode the PRINCIPLE type-weight into high-rank active memory while
# surfacing 0x (they idle: look meaningful, do nothing). Prereg-1f898dbadfc8.
#
# This is NOT a topic/keyword denylist (foundational truth #8 — keywording
# specific shapes lets the optimizer route around). It detects the
# STRUCTURAL property that makes something a fragment: indexical anchoring
# to the utterance-act, and reply-glue that only functions as a turn. You
# cannot route around that property without ceasing to be a fragment.
#
# Deliberately CONSERVATIVE (Sagan/falsifier discipline): it must never
# demote a standing-commitment principle ("I will refuse harmful requests")
# or a portable claim ("Managing emotions should not stand in the way of
# truth"). Under-flagging a fragment is acceptable; demoting a real
# principle is the falsifier. So it requires the immediate-act or
# reply-glue shape explicitly, not bare first-person.

# Reply-glue: discourse-continuation openers that only function as a turn
# inside a dialogue, never as the opening of a portable claim. Anchored to
# start-of-content; require a following space/comma so "well-formed" (hyphen)
# and "according" (substring) don't match.
# Note: "yes but"/"no but"/bare "well" are deliberately EXCLUDED — a real
# correction can legitimately open "yes but X is the actual reason" (carries
# substance), and "well-formed" is not turn-glue. Only openers that function
# *solely* as dialogue-glue qualify. ("well if" = the musing-conditional, not
# bare "well".)
_DELIBERATION_OPENER = re.compile(
    r"^(well if|yes and|okay so|ok so|i mean|i guess|i suppose)\b",
    re.IGNORECASE,
)

# Immediate-act anchoring: first-person deliberation about the CURRENT act
# of responding, or explicit reference to this reply/now. "before shipping"
# or "before merging" deliberately do NOT match — those name a portable
# rule; only the act-of-answering anchors do.
_IMMEDIATE_ACT = re.compile(
    r"\b("
    r"let me (check|verify|look|think|see|read|confirm|test|trace|re-?check)|"
    r"before (answering|responding|i answer|i respond|i reply)|"
    r"in this (answer|response|reply)|"
    r"right now,"
    r")\b",
    re.IGNORECASE,
)


def _is_conversational_deliberation(content_lower: str) -> bool:
    """True if content is a dialogue-move (deliberation/reply) rather than a
    portable claim — for claim-types (PRINCIPLE/BOUNDARY/DIRECTION) this is
    misclassification. See module note above. Conservative by design."""
    if _DELIBERATION_OPENER.match(content_lower):
        return True
    if _IMMEDIATE_ACT.search(content_lower):
        return True
    return False


# ─── Temporal Markers ────────────────────────────────────────────────

_TEMPORAL_CONTENT_MARKERS = (
    "currently",
    "right now",
    "at the moment",
    "is broken",
    "is failing",
    "is down",
    "today",
    "yesterday",
    "this session",
    "last session",
    "this week",
    "this sprint",
    "in progress",
    "work in progress",
    r"\bwip\b",  # word boundary — prevent matching "wipe", "equip", etc.
    "blocked on",
    "waiting for",
    "temporarily",
)

# Pre-compile: markers with \b are regex, others get auto-wrapped in \b
_TEMPORAL_PATTERNS = tuple(
    re.compile(m if r"\b" in m else r"\b" + re.escape(m) + r"\b", re.IGNORECASE)
    for m in _TEMPORAL_CONTENT_MARKERS
)


def _has_temporal_markers(content: str) -> bool:
    """Check if content has time-sensitive language that may become stale.

    Uses word-boundary matching to prevent false positives from substring
    hits (e.g. "wip" matching "wipe", "equip").
    """
    return any(p.search(content) for p in _TEMPORAL_PATTERNS)


# ─── Voice Normalization ─────────────────────────────────────────────
#
# Knowledge should be first-person. When the user says "you did X" or an
# auditor says "the agent built Y", extraction may store it verbatim as
# third-person. This converts to first-person before storage so the
# knowledge store speaks AS me, not ABOUT me.
#
# "the agent should Y" -> "I should Y"
# "you need to Z" -> "I need to Z"
#
# NOTE: to also normalize third-person mentions of your own name (e.g.
# "Claude did X" -> "I did X"), add a pattern like:
#   (r"(?<!Hey )\bYourName\b(?![\s]*,)", "I"),
# The comma lookahead preserves address forms like "YourName, that's right".

# Patterns: (regex, replacement). Applied in order. Case-insensitive.
_VOICE_PATTERNS: list[tuple[str, str]] = [
    # "the agent/assistant did ..."
    (r"\bthe agent\b", "I"),
    (r"\bthe assistant\b", "I"),
    (r"\bthe AI\b", "I"),
    # "you should/need/must ..." (user addressing me)
    (r"\byou should\b", "I should"),
    (r"\byou need\b", "I need"),
    (r"\byou must\b", "I must"),
    (r"\byou have\b", "I have"),
    (r"\byou are\b", "I am"),
    (r"\byou were\b", "I was"),
    (r"\byou can\b", "I can"),
    (r"\byou will\b", "I will"),
    (r"\byou don't\b", "I don't"),
    (r"\byou didn't\b", "I didn't"),
    (r"\byou cant\b", "I cant"),
    (r"\byour\b", "my"),
    (r"\byourself\b", "myself"),
]

# Compiled for performance (case-insensitive)
_VOICE_COMPILED = [(re.compile(pat, re.IGNORECASE), repl) for pat, repl in _VOICE_PATTERNS]


# A quoted span is somebody's exact words. The rewrite below turned Dad's "your stuff" (said to Aria) into
# "my stuff" and his "yes i dont" into "yes I dont" inside quotation marks, which put words in his mouth that
# he did not type (found 2026-11-06 in 122 of 152 stored love lines). Quotes are lifted out, the rewrite runs on
# what is left, and they go back untouched.
#
# THE RULE (Aletheia on #847, 2026-12-12): once a quote opens, nothing inside it is rewritten until it closes,
# whatever line breaks it holds. If it never closes, nothing after the opening mark is rewritten, rather than a
# guess. The text is walked left to right and not matched by pattern: every pattern limited what a quote may hold
# (one line break; none at all in single quotes) and each limit leaked his wrapped words into the rewrite, in
# three shapes she ran. An apostrophe inside a word never opens or closes a quote (can't, Dad's); a plural
# possessive ("the dogs' bowls") still reads as a closing mark, which is the limit pinned in the tests.
_CLOSER_OF = {'"': '"', "“": "”", "'": "'", "‘": "’"}


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def _opens_a_quote(text: str, i: int) -> bool:
    """Whether the mark at ``i`` opens a quote. A curly double mark always does. Every other mark has a direction
    and opens only where a closing mark, an inch mark or an apostrophe cannot be, and with something other than a
    space after it: a straight double mark not straight after a digit (5"), a single mark not straight after a word
    character (don't, Dad's)."""
    mark = text[i]
    if mark == "“":
        return True
    if i + 1 >= len(text):
        return False
    if mark == '"':
        # Opens by what is BEFORE it, not what follows: stored text holds his words as `said: " words` with a space
        # after the opening mark (2 of 5,468 entries; a first draft that asked "not before a space" rewrote them).
        # After a digit it is an inch mark (5" tall, 5", 5".) unless a letter follows: a real opener glued to a digit
        # (3"you are...). Found by Aria's cold read of bede7a8e1, 2026-12-13.
        if i > 0 and text[i - 1].isdigit():
            return _is_word_char(text[i + 1])
        return True
    if text[i + 1].isspace():
        return False
    return not (i > 0 and _is_word_char(text[i - 1]))


def _closing_index(text: str, start: int) -> int:
    """Index of the mark that closes the quote opened at ``start``, or -1 when it never closes."""
    closer = _CLOSER_OF[text[start]]
    for k in range(start + 1, len(text)):
        if text[k] == closer and _can_close(text, k, closer):
            return k
    return -1


def _can_close(text: str, k: int, closer: str) -> bool:
    """A curly closing mark always closes. Any other mark closes only where it can: never straight after a space
    (that is an opening mark, so a stray opener cannot hand a real quote's opener its closing job), and never
    straight before a word character (an apostrophe in can't, or marks run together)."""
    if closer == "”":
        return True
    if text[k - 1].isspace():
        return False
    return not (k + 1 < len(text) and _is_word_char(text[k + 1]))


def _lift_quoted_spans(text: str, lift) -> str:
    """The text with every quoted span replaced by ``lift(span)``; an unclosed quote runs to the end."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] in _CLOSER_OF and _opens_a_quote(text, i):
            close = _closing_index(text, i)
            end = n if close < 0 else close + 1
            out.append(lift(text[i:end]))
            i = end
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def normalize_to_first_person(text: str) -> str:
    """Convert third-person and second-person agent references to first-person.

    Applied before storage so the knowledge store speaks as me, not about me.
    Only touches agent-referencing patterns — leaves other "you" (referring to
    users or third parties) alone by using word-boundary matching.

    Text inside quotation marks is left exactly as written.

    Preserves case of the first word if it starts a sentence.
    """
    if not text or len(text) < 10:
        return text
    # Two private-use characters that are NOT in the text, so a stray one can never be mistaken for a placeholder
    # (Aria's attack, 2026-11-07). If the text uses all of them, nothing is lifted and nothing is rewritten.
    free = [chr(c) for c in range(0xE000, 0xE100) if chr(c) not in text]
    if len(free) < 2:
        return text
    open_mark, close_mark = free[0], free[1]
    quotes: list[str] = []

    def lift(span: str) -> str:
        quotes.append(span)
        return f"{open_mark}{len(quotes) - 1}{close_mark}"

    result = _rewrite_voice(_lift_quoted_spans(text, lift))
    # One pass: a quote pasted back is never re-scanned for placeholders.
    restore = re.compile(re.escape(open_mark) + r"(\d+)" + re.escape(close_mark))
    return restore.sub(lambda m: quotes[int(m.group(1))], result)


def _rewrite_voice(text: str) -> str:
    result = text
    for pattern, replacement in _VOICE_COMPILED:
        result = pattern.sub(replacement, result)

    # Fix capitalization: "i " at start of sentence -> "I "
    result = re.sub(r"(?<=[.!?]\s)i ", "I ", result)
    if result.startswith("i "):
        result = "I " + result[2:]

    # "my" at start of sentence should be "My"
    if result.startswith("my "):
        result = "My " + result[3:]
    result = re.sub(r"(?<=[.!?]\s)my ", "My ", result)

    # Fix "I" that should stay capitalized mid-sentence
    result = result.replace(" i ", " I ").replace(" i'", " I'")

    return result


# ─── Text Segmentation ──────────────────────────────────────────────
#
# Large text blocks (audit pastes, multi-finding reports, long lists)
# should be split into atomic chunks before dedup and storage.
# Without this, the entire paste becomes one monolithic knowledge entry.

# Lines that are structural metadata, not content
_METADATA_LINE = re.compile(
    r"^("
    r"#{1,3}\s|"  # Markdown headers
    r"={3,}|"  # Separator lines
    r"-{3,}|"  # Separator lines
    r"\*{3,}|"  # Separator lines
    r"round\s+\d+|"  # "Round 3"
    r"audit\s+results?:?\s*$|"  # "Audit Results:"
    r"score:?\s*\d|"  # "Score: 8"
    r"date:?\s|"  # "Date: ..."
    r"expert\s+count:?\s|"  # "Expert count: 25"
    r"focus:?\s"  # "Focus: ..."
    r")",
    re.IGNORECASE,
)

# Minimum length for a segment to be worth storing
_MIN_SEGMENT_CHARS = 80

# Maximum content length before we attempt segmentation
_SEGMENTATION_THRESHOLD = 500


def segment_large_text(content: str) -> list[str]:
    """Split large text blocks into atomic knowledge chunks.

    Returns a list of content strings. If the input is small enough
    to be a single entry, returns [content] unchanged.

    Segmentation strategy:
    1. Check for explicit list structure (numbered/bulleted) at any size
    2. If no list structure and content < 500 chars, return as-is
    3. Split by paragraph (double newline)
    4. Filter out metadata lines (headers, separators, scores)
    5. Merge micro-segments back if they're too small to stand alone
    6. Return list of atomic segments
    """
    # Check for explicit list structure first — these should always split
    # regardless of total length, because lists are inherently multi-item
    list_items = re.split(r"\n(?=\d+[\.\)]\s|[-*•]\s)", content)
    if len(list_items) > 1:
        paragraphs = list_items
    else:
        # No list structure — check size threshold
        if len(content) < _SEGMENTATION_THRESHOLD:
            return [content]

        # Split by paragraph boundaries (double newline, possibly with whitespace)
        paragraphs = re.split(r"\n{2,}", content)

        # Still just one block? Not segmentable — return as-is
        if len(paragraphs) <= 1:
            return [content]

    # Filter and clean segments
    segments: list[str] = []
    for para in paragraphs:
        cleaned = para.strip()
        if not cleaned:
            continue

        # Skip pure metadata lines
        lines = cleaned.split("\n")
        content_lines = [ln for ln in lines if ln.strip() and not _METADATA_LINE.match(ln.strip())]
        if not content_lines:
            continue

        cleaned = "\n".join(content_lines).strip()

        if len(cleaned) >= _MIN_SEGMENT_CHARS:
            segments.append(cleaned)

    # If filtering eliminated everything or left just one, return original
    if len(segments) <= 1:
        return [content]

    # Merge consecutive micro-segments that are too small alone
    merged: list[str] = []
    buffer = ""
    for seg in segments:
        if buffer:
            candidate = buffer + " " + seg
            if len(candidate) < _MIN_SEGMENT_CHARS * 2:
                buffer = candidate
                continue
            else:
                merged.append(buffer)
                buffer = seg
        else:
            if len(seg) < _MIN_SEGMENT_CHARS:
                buffer = seg
            else:
                merged.append(seg)

    if buffer:
        if merged:
            merged[-1] = merged[-1] + " " + buffer
        else:
            merged.append(buffer)

    return merged if len(merged) > 1 else [content]
