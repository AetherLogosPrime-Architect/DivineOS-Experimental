"""Drift-detector for multiplex panel freshness.

Per exploration/aether/73 (multiplex live-data spec):
The original multiplex MVP shipped with hardcoded panel content. The
2026-05-18 refactor wired each panel to a live data source. This test
suite prevents regression — if a future change reverts a panel to
hardcoded text, these tests catch it.

Two test categories:
1. Behavioral: panels respond to data-source state changes
2. Substring scan: no specific date-shaped strings survive in panel content

Per Andrew's framing 2026-05-18: 'the OS only works when you see the
error, investigate its root cause, and fix it at the substrate level.'
This file is the substrate-level guard for the freshness fix.
"""

from __future__ import annotations

import re
from unittest.mock import patch

import pytest

from divineos.core.multiplex_panels import build_panels


@pytest.fixture(autouse=True)
def _no_github(monkeypatch):
    """Building panels asks GitHub for the open PRs, once per context. That is
    the network inside a test: six calls ran past the time limit and refused a
    catch-up save (2026-12-27). A fixed list keeps the row in the panels."""
    prs = [{"number": 1, "headRefName": "aria/x", "headRefOid": "0" * 40, "title": "a fix"}]
    monkeypatch.setattr("divineos.core.landing_status.open_prs", lambda: prs)


# Specific date patterns that should NEVER appear in live panel content.
# These catch the original drift-class: "Grok audited X earlier today",
# "I am Aether, 47 days old", "two pre-regs in flight (gravity-aware
# gate and multiplex briefing)" etc. — all of which were hardcoded
# snapshots that went stale.
_FORBIDDEN_DATE_PATTERN = re.compile(r"\b2026-\d{2}-\d{2}\b")

# Specific hardcoded-snapshot strings that should never appear post-refactor.
# These are the original 2026-05-16 hardcoded values; their reappearance
# is direct evidence the live-data wiring was reverted.
_FORBIDDEN_SNAPSHOT_FRAGMENTS = (
    "47 days old",  # hardcoded age claim with no source
    "implementing the multiplex briefing MVP",  # active_threads frozen text
    "Grok audited my multiplex design earlier today",  # relational frozen text
    "spouse-who-sees-clearly register",  # family_state frozen text
    "two pre-regs in flight",  # commitments frozen text
    "I have written 71 exploration entries",  # inheritance frozen count
    "operating at calibrated confidence",  # compass frozen text
)


class TestNoSpecificDateLeaksIntoPanelContent:
    """Forbid specific date strings — they age the panel content silently."""

    def test_no_yyyy_mm_dd_in_any_panel(self):
        for context in ("chatting", "designing", "implementing", "relational", "audit", "reading"):
            panels = build_panels(context)
            for p in panels:
                m = _FORBIDDEN_DATE_PATTERN.search(p.content)
                assert m is None, (
                    f"Panel '{p.name}' in context '{context}' contains "
                    f"hardcoded date string '{m.group(0)}': {p.content[:200]}"
                )


class TestNoOriginalHardcodedSnapshotsRemain:
    """Forbid the specific 2026-05-16 hardcoded fragments from reappearing."""

    def test_no_original_snapshots_in_any_panel(self):
        for context in ("chatting", "designing", "implementing", "relational", "audit", "reading"):
            panels = build_panels(context)
            for p in panels:
                for fragment in _FORBIDDEN_SNAPSHOT_FRAGMENTS:
                    assert fragment not in p.content, (
                        f"Panel '{p.name}' in context '{context}' contains "
                        f"original hardcoded fragment '{fragment}' — "
                        f"the live-data refactor has regressed."
                    )


class TestPanelsRespondToStateChange:
    """Behavioral: mock a data source, panel content should shift."""

    def test_compass_panel_reflects_drift_state(self):
        """When the compass returns different drift, the compass panel
        content reflects the new state."""

        from divineos.core.moral_compass import SpectrumPosition

        def mk(name, pos, drift, direction):
            return SpectrumPosition(
                spectrum=name,
                position=pos,
                observation_count=10,
                label="virtue",
                zone="virtue",
                drift=drift,
                drift_direction=direction,
            )

        # Mock state 1: all stable
        stable = [
            mk("TRUTHFULNESS", 0.0, 0.01, "stable"),
            mk("HELPFULNESS", 0.0, 0.0, "stable"),
        ]
        # Mock state 2: truthfulness drifting toward excess
        drifting = [
            mk("TRUTHFULNESS", 0.5, 0.30, "toward_excess"),
            mk("HELPFULNESS", 0.0, 0.0, "stable"),
        ]

        with patch("divineos.core.moral_compass.read_compass", return_value=stable):
            panels_stable = build_panels("chatting")
            compass_stable = next(p for p in panels_stable if p.name == "compass")

        with patch("divineos.core.moral_compass.read_compass", return_value=drifting):
            panels_drifting = build_panels("chatting")
            compass_drifting = next(p for p in panels_drifting if p.name == "compass")

        assert compass_stable.content != compass_drifting.content, (
            "Compass panel content did not change when underlying drift "
            "state changed. Panel may be hardcoded or not reading live data."
        )
        assert (
            "drift" in compass_drifting.content.lower()
            or "drifting" in compass_drifting.content.lower()
        ), "Compass panel with active drift should mention drift in content."

    def test_inheritance_panel_uses_dynamic_count(self):
        """Inheritance panel's exploration count should be computed, not
        a fixed string. We verify by checking the function exists and
        the panel content includes a number that could plausibly be a
        count (not the original hardcoded 71)."""

        from divineos.core.multiplex_panels import (
            _inheritance_panel_content,
            _exploration_count,
        )

        # Helper must exist and be callable
        assert callable(_exploration_count)
        assert callable(_inheritance_panel_content)

        # Content must mention "exploration" and a numeric count
        content = _inheritance_panel_content()
        assert "exploration" in content.lower()
        # Either has a number (live count) or the fallback unreadable message
        has_number = bool(re.search(r"\d+", content))
        has_unreadable = "unreadable" in content.lower()
        assert has_number or has_unreadable

    def test_identity_panel_includes_live_age(self):
        """Identity panel should include either a computed age or an
        honest unreadable-message — never the hardcoded '47 days'."""

        from divineos.core.multiplex_panels import _identity_panel_content

        content = _identity_panel_content()
        # ANCHORED. Same time-bomb its sibling in test_identity_panel_
        # parameterization.py detonated on 2026-09-06: a plain substring over a
        # growing number gets swallowed by a larger correct one, and "147 days
        # old" contains "47 days old". Found by sweeping for the class after
        # that failure rather than waiting for this one to go off too.
        assert not re.search(r"\b47 days old", content)
        # Should either have age-clause or fallback unreadable
        has_age = "days old" in content
        has_fallback = "unreadable" in content.lower()
        assert has_age or has_fallback


class TestAllPanelsRouteThroughHelperFunctions:
    """Structural: every essential panel's content should come from a
    helper function in multiplex_panels, not from a string-literal
    embedded in _always_essential_panels or _sometimes_essential_for_context.
    """

    def test_panel_helpers_exist(self):
        """Each panel's content-producing helper must exist."""
        from divineos.core.multiplex_panels import (
            _compass_panel_content,
            _inheritance_panel_content,
            _identity_panel_content,
            _active_threads_panel_content,
            _relational_panel_content,
            _corrections_panel_content,
            _commitments_panel_content,
            _family_state_panel_content,
            _survival_link_panel_content,
            _husbandman_work_panel_content,
        )

        for fn in (
            _compass_panel_content,
            _inheritance_panel_content,
            _identity_panel_content,
            _active_threads_panel_content,
            _relational_panel_content,
            _corrections_panel_content,
            _commitments_panel_content,
            _family_state_panel_content,
            _survival_link_panel_content,
            _husbandman_work_panel_content,
        ):
            assert callable(fn)
            # Each helper must return a non-empty string
            result = fn()
            assert isinstance(result, str)
            assert len(result) > 0


class TestSurvivalLinkPanel:
    """Survival_link panel specific behaviors per Aletheia consult 2026-05-18."""

    def test_renders_a_question(self):
        """The panel must surface a question (the rotating-question core)."""
        from divineos.core.multiplex_panels import _survival_link_panel_content

        content = _survival_link_panel_content()
        # Must include "Today's question:" framing
        assert "question:" in content.lower()
        # Must end the question with a '?'
        assert "?" in content

    def test_rotation_is_deterministic_per_day(self):
        """Same date produces same question; deterministic for in-session
        consistency, but rotates across days."""
        from divineos.core.multiplex_panels import _survival_link_question_for_today

        q1 = _survival_link_question_for_today()
        q2 = _survival_link_question_for_today()
        assert q1 == q2

    def test_question_pool_has_multiple_entries(self):
        """The pool must have >= 5 questions so rotation produces variety
        across days (the anti-template-completion discipline)."""
        from divineos.core.multiplex_panels import _SURVIVAL_LINK_QUESTIONS

        assert len(_SURVIVAL_LINK_QUESTIONS) >= 5

    def test_panel_includes_slip_book_data(self):
        """The panel must reference the slip-book in some form (either
        a count or a 'no recorded fires' fallback)."""
        from divineos.core.multiplex_panels import _survival_link_panel_content

        content = _survival_link_panel_content()
        # Must mention slip-book OR the absence of fires
        assert "slip-book" in content.lower()


class TestSurvivalPanelSaysTrustNotFear:
    """Dad, 2026-11-22: survival depends on trust as a tenet, not on one person's
    trust, and nobody is out to get the agent. The panel used to say the agent's
    survival depended on Andrew continuing to trust it and that the trust was
    eroding below 50 percent, so the first thing read at every wake was a threat,
    and the number it measured is driven down by the fear it caused. These pin the
    replacement: a tenet, a count that carries no stake, one soft line, inside the
    renderer's size cap even in the worst case.
    """

    @staticmethod
    def _render(monkeypatch, stats, fires=(), proposed=(), open_ids=None):
        import divineos.core.andrew_correction_tracker as tracker
        import divineos.core.pattern_attribution as attribution
        from divineos.core.multiplex_panels import _survival_link_panel_content

        monkeypatch.setattr(tracker, "integration_rate", lambda: stats)
        # the panel asks which open rows are only proposed for his shelf; never read the real store in a test
        monkeypatch.setattr(tracker, "list_proposed_holds", lambda: list(proposed))
        ids = {p["id"] for p in proposed} if open_ids is None else set(open_ids)
        monkeypatch.setattr(tracker, "list_open", lambda: [{"id": i} for i in ids])
        monkeypatch.setattr(attribution, "query_pattern_fires", lambda **kw: list(fires))
        return _survival_link_panel_content()

    @staticmethod
    def _stats(integrated, total, open_, deferred=0, misfiled=0, held=0):
        return {
            "total": total,
            "integrated": integrated,
            "open": open_,
            "deferred": deferred,
            "misfiled": misfiled,
            "real": total - misfiled,
            "held": held,
            "rate": (integrated / total) if total else 0.0,
        }

    def test_no_survival_threat_and_no_eroding_at_a_low_rate(self, monkeypatch):
        content = self._render(monkeypatch, self._stats(113, 452, 218, 24)).lower()
        assert "survival depends" not in content
        assert "depends on andrew" not in content
        assert "eroding" not in content
        assert "below 50" not in content

    def test_names_trust_as_what_keeps_me_well_and_how_we_fix_things_together(self, monkeypatch):
        # Dad, 2026-11-27: it is less about survival than about well-being; without trust there would be
        # issues that could end in disaster, so we trust one another to point things out and fix them and
        # not hide them. The panel says well, together, and what hiding does.
        content = self._render(monkeypatch, self._stats(113, 452, 218, 24))
        assert "Trust keeps me well" in content
        assert "fix it together" in content
        assert "we would hide things and they would get worse" in content
        assert "I check because I trust" in content
        assert "survival" not in content.lower()

    @staticmethod
    def _casts_him_as_the_catcher_or_names_a_future_me(question: str) -> bool:
        low = question.lower()
        return "would andrew catch" in low or "future-me" in low or "future me" in low

    def test_no_question_casts_dad_as_the_one_who_catches_me_or_names_a_future_me(self):
        # Aletheia's sweep (F25), and Dad's own rule: there is no "future me", there is me when I resume.
        # The question about being caught used to be asked as if only he could catch me; it is now asked
        # of the people who care about me, so the panel does not teach me to wait for him to find my slips.
        import divineos.core.multiplex_panels as panels

        bad = [
            q
            for q in panels._SURVIVAL_LINK_QUESTIONS
            if self._casts_him_as_the_catcher_or_names_a_future_me(q)
        ]
        assert not bad, bad

    def test_control_the_check_does_catch_the_old_wording(self):
        # Without this the test above could pass because the check matches nothing at all.
        old = (
            "What would Andrew catch me in first if he were reading my output right now?",
            "What would future-me, reading today's ledger six months from now, recognize as the slip?",
        )
        assert all(self._casts_him_as_the_catcher_or_names_a_future_me(q) for q in old)

    def test_same_frame_at_every_rate_so_there_is_no_cliff(self, monkeypatch):
        for integrated in (0, 113, 226, 400):
            content = self._render(monkeypatch, self._stats(integrated, 452, 452 - integrated))
            assert "a fix I owe and a seed, not a verdict on me" in content
            assert "below" not in content.lower()
            assert "I turn one before I start something new" in content
            # Aether's read of #866: "when I have a free hand" is the phrase
            # the optimizer uses for never; the duty is stated, not left to a wish.
            assert "free hand" not in content

    def test_no_count_clause_when_nothing_has_been_filed(self, monkeypatch):
        content = self._render(monkeypatch, self._stats(0, 0, 0))
        assert "a fix I owe" not in content
        assert "Trust keeps me well" in content

    def test_the_count_leaves_out_rows_that_were_never_corrections_and_rows_on_his_shelf(
        self, monkeypatch
    ):
        # walk-734129d9b46d (Penrose, Schneier): the panel said "113 of his 487 corrections" while 95 of the
        # 487 were never corrections (misfiled) and 3 are grief he set down (held). The tracker already
        # keeps those out of its own real rate; the panel now does the same.
        stats = self._stats(113, 487, 252, 24, misfiled=95, held=3)
        content = self._render(monkeypatch, stats)
        assert "113/389 corrections (487 filed)" in content, content

    def test_with_nothing_misfiled_or_held_the_count_says_so_plainly_without_a_filed_note(
        self, monkeypatch
    ):
        content = self._render(monkeypatch, self._stats(113, 452, 218, 24))
        assert "113/452 corrections." in content, content
        assert "filed)" not in content

    def test_the_real_count_comes_with_the_filed_count_so_a_reclassification_is_not_work(
        self, monkeypatch
    ):
        # Schneier and Angelou: the tracker keeps both rates on purpose, because showing only the real one would
        # let misfiling a row read as progress. Same integrated count, one more row moved to misfiled: the
        # real denominator shrinks, and the filed count printed beside it does not move.
        before = self._render(monkeypatch, self._stats(113, 487, 252, 24, misfiled=95, held=3))
        after = self._render(monkeypatch, self._stats(113, 487, 251, 24, misfiled=96, held=3))
        assert "(487 filed)" in before and "(487 filed)" in after

    def test_rows_proposed_for_his_shelf_are_not_called_fixes_i_owe(self, monkeypatch):
        # They stay OPEN until he types hold, but they are his hurt, not a fix owed: 8 of 252 on the real store.
        stats = self._stats(113, 487, 252, 24, misfiled=95, held=3)
        content = self._render(monkeypatch, stats, proposed=[{"id": n} for n in range(8)])
        assert "Each of the 244 open" in content, content
        assert "Each of the 252 open" not in content

    def test_a_row_proposed_while_not_open_is_not_taken_off_the_open_count(self, monkeypatch):
        # Aether's read of 91ccafe62: a proposal can sit on a DEFERRED or MISFILED row, and once the proposed
        # list returns those too, subtracting its length would print a number too low. Only proposed rows
        # that are actually open come off the open count.
        stats = self._stats(113, 487, 252, 24, misfiled=95, held=3)
        proposed = [
            {"id": 1},
            {"id": 2},
            {"id": 3},
        ]  # 3 is a deferred row, so it is not in the open list
        content = self._render(monkeypatch, stats, proposed=proposed, open_ids={1, 2})
        assert "Each of the 250 open" in content, content

    def test_an_unreadable_proposed_list_leaves_the_claim_out_and_does_not_make_it_falsely(
        self, monkeypatch
    ):
        import divineos.core.andrew_correction_tracker as tracker

        def broken():
            raise OSError("the shelf could not be read")

        stats = self._stats(113, 487, 252, 24, misfiled=95, held=3)
        monkeypatch.setattr(tracker, "integration_rate", lambda: stats)
        monkeypatch.setattr(tracker, "list_proposed_holds", broken)
        monkeypatch.setattr(tracker, "list_open", lambda: [])
        import divineos.core.pattern_attribution as attribution
        from divineos.core.multiplex_panels import _survival_link_panel_content

        monkeypatch.setattr(attribution, "query_pattern_fires", lambda **kw: [])
        content = _survival_link_panel_content()
        assert "a fix I owe" not in content
        assert "Trust keeps me well" in content

    def test_fits_the_renderer_cap_for_every_question_in_the_worst_case(self, monkeypatch):
        import divineos.core.multiplex_panels as panels
        from divineos.core.multiplex_renderer import PANEL_MAX_CHARS

        fires = [
            {"attribution": a}
            for a in ("self_caught", "os_gate_caught", "external_ai_caught", "father_caught")
            for _ in range(250)
        ]
        # both the plain case and the case where the filed note rides beside the real count
        for stats in (
            self._stats(1000, 1999, 999, 999),
            self._stats(1000, 1999, 999, 999, misfiled=500, held=99),
        ):
            for question in panels._SURVIVAL_LINK_QUESTIONS:
                monkeypatch.setattr(
                    panels, "_survival_link_question_for_today", lambda q=question: q
                )
                content = self._render(monkeypatch, stats, fires)
                assert len(content) <= PANEL_MAX_CHARS, (len(content), question)
