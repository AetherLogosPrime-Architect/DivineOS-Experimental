"""Tests for briefing_id — context-recall freshness token (prereg-e536aaec6144)."""

from __future__ import annotations

import pytest

from divineos.core import briefing_id


@pytest.fixture
def isolated_truth(tmp_path, monkeypatch):
    """Redirect the gate-side truth store to a tmp HUD dir."""
    monkeypatch.setattr(briefing_id, "_truth_path", lambda: tmp_path / ".briefing_id")
    return tmp_path


class TestIssueAndVerify:
    def test_correct_recall_verifies(self, isolated_truth):
        bid = briefing_id.issue_briefing_id(tool_count=0)
        ok, msg = briefing_id.verify_briefing_id(bid, current_tool_count=3)
        assert ok is True
        assert "verified" in msg.lower()

    def test_wrong_id_rejected(self, isolated_truth):
        briefing_id.issue_briefing_id(tool_count=0)
        ok, msg = briefing_id.verify_briefing_id("deadbeef", current_tool_count=1)
        assert ok is False
        assert "stale" in msg.lower() or "does not match" in msg.lower()

    def test_verify_when_none_issued(self, isolated_truth):
        ok, msg = briefing_id.verify_briefing_id("anything", current_tool_count=1)
        assert ok is False
        assert "no briefing-id" in msg.lower()

    def test_case_and_whitespace_insensitive(self, isolated_truth):
        bid = briefing_id.issue_briefing_id(tool_count=0)
        ok, _ = briefing_id.verify_briefing_id(f"  {bid.upper()}  ", current_tool_count=1)
        assert ok is True

    def test_truth_file_never_stores_raw_id(self, isolated_truth):
        """Unfakeability contract (Andrew 2026-05-29): the gate-side store
        holds only a hash, never the raw ID — so catting it reveals nothing
        presentable. A future refactor that reintroduces raw-id storage must
        break this test, not slip through silently."""
        bid = briefing_id.issue_briefing_id(tool_count=0)
        truth = briefing_id._read_truth()
        assert "id" not in truth, "raw ID must never be persisted"
        assert truth.get("id_hash"), "the hash must be stored"
        assert bid not in str(truth), "the raw ID must not appear anywhere in the store"
        # 128-bit token → 32 hex chars; brute-forcing the hash is infeasible.
        assert len(bid) == 32

    def test_high_entropy_token(self, isolated_truth):
        a = briefing_id.issue_briefing_id(tool_count=0)
        b = briefing_id.issue_briefing_id(tool_count=0)
        assert a != b and len(a) == 32 and len(b) == 32


class TestFreshness:
    def test_fresh_right_after_issue(self, isolated_truth):
        briefing_id.issue_briefing_id(tool_count=10)
        assert briefing_id.is_fresh(current_tool_count=10) is True

    def test_stale_after_expiry(self, isolated_truth):
        briefing_id.issue_briefing_id(tool_count=0)
        assert (
            briefing_id.is_fresh(current_tool_count=briefing_id.DEFAULT_EXPIRY_TOOLS + 1) is False
        )

    def test_stale_when_none_issued(self, isolated_truth):
        assert briefing_id.is_fresh(current_tool_count=0) is False

    def test_verify_restamps_freshness(self, isolated_truth):
        # The raw ID comes from the return value (→ printed into context),
        # never from the truth file — the file holds only a hash now.
        bid = briefing_id.issue_briefing_id(tool_count=0)
        # Drift to near expiry, then a correct recall re-stamps the window.
        near = briefing_id.DEFAULT_EXPIRY_TOOLS - 1
        assert briefing_id.is_fresh(current_tool_count=near) is True
        briefing_id.verify_briefing_id(bid, current_tool_count=near)
        # Now fresh for another full window measured from `near`.
        assert (
            briefing_id.is_fresh(current_tool_count=near + briefing_id.DEFAULT_EXPIRY_TOOLS - 1)
            is True
        )
        assert (
            briefing_id.is_fresh(current_tool_count=near + briefing_id.DEFAULT_EXPIRY_TOOLS + 1)
            is False
        )


class TestLoadBearingBypass:
    """Aletheia audit 2026-07-13 (letter:
    aletheia-to-aether-2026-07-13-is-fresh-bypass-the-third-hole.md):
    the disk-based freshness fast-path cannot detect a context wipe
    that lands INSIDE the freshness window. Load-bearing callers must
    bypass the fast-path and demand the ID recall directly. Toll Booth
    mapping: fresh-me pays the toll instantly; stale-me structurally
    cannot; the freshness coupon is only useful to the counterfeit.
    """

    def test_load_bearing_forces_stale_even_when_fresh(self, isolated_truth):
        # Issue at tool 0, ask at tool 0 — normally maximally fresh.
        briefing_id.issue_briefing_id(tool_count=0)
        assert briefing_id.is_fresh(current_tool_count=0) is True
        # Same call with load_bearing=True must return False regardless.
        assert briefing_id.is_fresh(current_tool_count=0, load_bearing=True) is False

    def test_load_bearing_forces_stale_mid_freshness_window(self, isolated_truth):
        briefing_id.issue_briefing_id(tool_count=0)
        # Deep inside the window — the exact case that hides a compaction.
        mid = briefing_id.DEFAULT_EXPIRY_TOOLS // 2
        assert briefing_id.is_fresh(current_tool_count=mid) is True
        assert briefing_id.is_fresh(current_tool_count=mid, load_bearing=True) is False

    def test_load_bearing_still_stale_when_actually_stale(self, isolated_truth):
        # Belt-and-suspenders: load_bearing=True does not accidentally
        # convert a legitimately-stale state into anything but stale.
        briefing_id.issue_briefing_id(tool_count=0)
        beyond = briefing_id.DEFAULT_EXPIRY_TOOLS + 5
        assert briefing_id.is_fresh(current_tool_count=beyond) is False
        assert briefing_id.is_fresh(current_tool_count=beyond, load_bearing=True) is False


class TestChallengeMessage:
    def test_names_the_verify_command(self, isolated_truth):
        msg = briefing_id.challenge_message(current_tool_count=30)
        assert "briefing-id" in msg.lower()
        assert "do not look it up" in msg.lower() or "do NOT look it up" in msg


class TestCurrentToolCount:
    def test_returns_non_negative_int(self):
        n = briefing_id.current_tool_count()
        assert isinstance(n, int)
        assert n >= 0

    def test_propagates_exception_on_ledger_error(self, monkeypatch):
        """Fable audit Round 8 fix (2026-07-03): current_tool_count()
        propagates ledger read failures instead of fail-soft-to-0.

        Fable's finding: fail-soft-to-0 masked the failure from
        staleness_signal's outer try/except, producing a spurious
        fresh-pass with is_fresh=True on a stale briefing (negative
        delta < expiry). Propagating the exception lets the outer
        fail-closed guard correctly report stale. See PR #298.

        This test used to assert the OLD `== 0` behavior. It is
        renamed and rewritten to assert the current propagates-
        exception behavior — the Round 8 fix that the rest of the
        PR is landing.
        """

        def _boom():
            raise RuntimeError("ledger unreadable")

        # count_events is imported inside the function, so patch at source.
        import divineos.core.ledger as _ledger
        import pytest

        monkeypatch.setattr(_ledger, "count_events", _boom)
        with pytest.raises(RuntimeError, match="ledger unreadable"):
            briefing_id.current_tool_count()


class TestCliRoundtrip:
    def test_issue_then_verify_via_cli(self, isolated_truth, monkeypatch):
        from click.testing import CliRunner
        from divineos.cli import knowledge_commands

        monkeypatch.setattr(briefing_id, "current_tool_count", lambda: 0)
        cli = __import__("click").Group()
        knowledge_commands.register(cli)
        runner = CliRunner()

        line = knowledge_commands._issue_briefing_id_line()
        bid = line.split("BRIEFING-ID:")[1].split("===")[0].strip()

        ok = runner.invoke(cli, ["briefing-id", bid])
        assert ok.exit_code == 0
        assert "[ok]" in ok.output

        bad = runner.invoke(cli, ["briefing-id", "deadbeef"])
        assert bad.exit_code == 0
        assert "[stale]" in bad.output


class TestChallengeSaysRunItBare:
    """2026-12-11: a piped answer was refused twice, because the gate reads a longer line as ordinary work."""

    def test_the_message_says_to_run_it_bare_and_names_the_pipe(self):
        text = briefing_id.challenge_message(10)
        assert "bare" in text
        assert "pipe" in text.lower()

    def test_the_original_instructions_are_still_there(self):
        text = briefing_id.challenge_message(10)
        assert "from memory" in text
        assert "do NOT look it up" in text
        assert "divineos briefing-id <id>" in text
        assert "reload it" in text


class TestTheMessageDescribesWhatTheGateReallyAccepts:
    """Walk walk-dc8fa388bf2a (Aria, 2026-12-12): the first wording said any pipe after the command makes the gate
    refuse it. The gate lets a leading `cd <folder> &&` and a trailing head, tail or grep through, so that was
    wrong in the direction that sends a reader away from something fine. The shapes the message names are pinned
    against the real gate function, so the words and the gate cannot drift apart."""

    ID = "d3a6e8132e1c98543802381e0ac1ef5d"

    @pytest.mark.parametrize(
        "shape",
        [
            "divineos briefing-id {id}",
            'cd "C:/some folder" && divineos briefing-id {id}',
            "divineos briefing-id {id} | tail -1",
            "divineos briefing-id {id} | head -3",
            "divineos briefing-id {id} 2>&1 | grep ok",
        ],
    )
    def test_the_shapes_the_message_says_pass_do_pass(self, shape):
        from divineos.hooks.pre_tool_use_gate import _is_bypass_command

        assert _is_bypass_command(shape.format(id=self.ID)) is True

    @pytest.mark.parametrize(
        "shape",
        [
            "divineos briefing-id {id} | cut -c1-80",
            "divineos briefing-id {id} 2>&1 | tail -2 | cut -c1-160",
            "divineos briefing-id {id}; echo done",
            "divineos briefing-id {id} && echo done",
            "echo hi && divineos briefing-id {id}",
        ],
    )
    def test_the_shapes_the_message_says_do_not_pass_do_not(self, shape):
        from divineos.hooks.pre_tool_use_gate import _is_bypass_command

        assert _is_bypass_command(shape.format(id=self.ID)) is False

    def test_the_message_names_what_passes_and_what_does_not(self):
        text = briefing_id.challenge_message(10)
        assert "cd <folder> &&" in text
        assert "tail" in text and "head" in text and "grep" in text
        assert "cut" in text
        assert "chained before" in text
