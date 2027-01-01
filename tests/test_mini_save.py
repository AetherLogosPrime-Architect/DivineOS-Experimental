"""Tests for mini session save and token estimation."""

import pytest

from divineos.core.knowledge import init_knowledge_table
from divineos.core.session_checkpoint import (
    CHARS_PER_TOKEN,
    USABLE_CONTEXT_CHARS,
    _load_state,
    _save_state,
    estimate_token_usage,
    record_tool_result_size,
    reset_state,
    run_mini_session_save,
)


@pytest.fixture(autouse=True)
def _init():
    init_knowledge_table()
    reset_state()


class TestTokenEstimation:
    def test_zero_chars_returns_ok(self):
        result = estimate_token_usage()
        assert result["level"] == "ok"
        assert result["estimated_tokens"] == 0
        assert result["estimated_pct"] == 0

    def test_record_and_estimate(self):
        record_tool_result_size(10000)
        result = estimate_token_usage()
        assert result["chars_tracked"] == 10000
        assert result["estimated_tokens"] > 0

    def test_accumulates(self):
        record_tool_result_size(5000)
        record_tool_result_size(5000)
        state = _load_state()
        assert state.get("chars_in", 0) == 10000

    def test_warn_level_at_40_pct(self):
        # 40% of usable context / 1.7 scaling = chars needed
        chars_needed = int(USABLE_CONTEXT_CHARS * 0.40 / 1.7) + 1000
        _save_state({"chars_in": chars_needed, "tool_calls": 0, "edits": 0})
        result = estimate_token_usage()
        assert result["level"] in ("warn", "urgent", "critical")

    def test_critical_at_80_pct(self):
        chars_needed = int(USABLE_CONTEXT_CHARS * 0.80 / 1.7) + 1000
        _save_state({"chars_in": chars_needed, "tool_calls": 0, "edits": 0})
        result = estimate_token_usage()
        assert result["level"] == "critical"

    def test_constants_defined(self):
        assert CHARS_PER_TOKEN == 4
        assert USABLE_CONTEXT_CHARS == 180_000 * 4


class TestMiniSessionSave:
    # These tests used to call run_mini_session_save() with nothing patched, so it read whatever session file
    # was newest in the REAL ~/.claude/projects folder. On a long-lived seat that file is a live transcript
    # (1.8 GB on 2026-12-10), and run_all_checks reads all of it: the test hung, and the worker running it died
    # taking its neighbours with it ("node down: Not properly terminated", 7 victims, the push blocked).
    # The October page that first met this (a_dropped_worker_is_not_a_failed_test) blamed machine memory;
    # the cause was that the test was not isolated from the real folder. Only the folder lookup is replaced
    # here; the function under test runs for real.
    @pytest.fixture(autouse=True)
    def _isolated_session_folder(self, monkeypatch, tmp_path):
        import divineos.analysis.session_discovery as discovery

        self.session_dir = tmp_path / "projects"
        self.session_dir.mkdir()
        real_find = discovery.find_sessions
        monkeypatch.setattr(
            discovery, "find_sessions", lambda search_dir=None: real_find(self.session_dir)
        )

    def test_no_session_files_returns_error(self):
        result = run_mini_session_save()
        assert result["error"] == "No session files found"
        assert result["knowledge_extracted"] == 0

    def test_result_structure(self):
        result = run_mini_session_save()
        assert "knowledge_extracted" in result
        assert "episode_stored" in result
        assert "curation" in result
        assert "handoff_saved" in result
        assert "error" in result

    def test_a_small_real_session_is_read_and_saved(self):
        # The success path, on purpose and on a small file: the old tests reached it only when the real
        # folder happened to hold a session.
        (self.session_dir / "s1.jsonl").write_text(
            '{"type": "user", "timestamp": "2026-12-10T10:00:00Z", '
            '"message": {"role": "user", "content": "please fix the parser"}}\n'
            '{"type": "assistant", "timestamp": "2026-12-10T10:00:05Z", '
            '"message": {"role": "assistant", "content": [{"type": "text", "text": "Fixed."}]}}\n',
            encoding="utf-8",
        )
        result = run_mini_session_save()
        assert result["error"] is None
        assert result["episode_stored"] is True
        assert result["handoff_saved"] is True
