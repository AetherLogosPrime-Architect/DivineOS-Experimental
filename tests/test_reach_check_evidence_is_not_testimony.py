"""The doorman must not accept a string I typed as proof I opened something.

reach_check's own docstring: *"a self-reported disposition answers the
question. Reading the action-stream produces the finding."* The CLI then
shipped `--opened`, whose value I type by hand, as the ONLY source of that
action-stream. Saying so, exactly -- the gate that refuses self-report as
evidence accepted self-report as evidence one layer down. I used it five times
on 2026-08-17 before noticing, reported it rather than fixing it, and Andrew
said fix it.

HOW IT GOT THERE, because the shape matters more than the instance. `dispose()`
was written to RECEIVE an action-stream, which is correct, and nothing existed
that could PRODUCE one -- so the CLI filled the parameter from a flag. The
architecture was right and the only available supplier was me. A gate is only
as honest as its cheapest source of evidence.

The transcript is written by the harness as tools fire. A command that never
ran cannot appear in it. That is the whole difference between evidence and
testimony, and it is the only claim this module makes.

SECOND DEFECT, caught by running the thing rather than reasoning about it. The
first reader used `context_tokens._find_active_transcript`, which encodes the
cwd into ONE project directory. This session runs in a worktree; invoked from
the main checkout it opened the main directory and returned its newest file --
dated 2026-08-06, eleven days stale. It parsed perfectly and yielded zero
in-window calls with NO error, so the gate would have fallen back to
self-attestation on every call while looking repaired. A silent wrong answer
wearing a correct one. Verifying meant asking whether it could catch me lying,
not whether it ran.
"""

from __future__ import annotations

import json
import time

from divineos.core import reach_check as R


def _tool_use_line(name, key, value, *, when=None):
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(when or time.time())) + ".000Z"
    return json.dumps(
        {
            "type": "assistant",
            "timestamp": stamp,
            "message": {"content": [{"type": "tool_use", "name": name, "input": {key: value}}]},
        }
    )


def _transcript(tmp_path, monkeypatch, *lines):
    p = tmp_path / "session.jsonl"
    p.write_text("\n".join(lines), encoding="utf-8")
    monkeypatch.setattr(R, "_active_transcript_including_worktrees", lambda: p)
    return p


class TestTheTranscriptIsTheEvidence:
    def test_a_command_that_ran_is_found(self, tmp_path, monkeypatch):
        _transcript(
            tmp_path, monkeypatch, _tool_use_line("Bash", "command", "divineos affect summary")
        )
        calls, why = R.action_stream_from_transcript()
        assert why == ""
        assert R._opened_in_stream("cli:affect", calls, tuple(t for _, t in calls)) == "cmd:affect"

    def test_a_command_that_never_ran_is_not_found(self, tmp_path, monkeypatch):
        """The honesty test. This is the whole point of the module."""
        _transcript(
            tmp_path, monkeypatch, _tool_use_line("Bash", "command", "divineos affect summary")
        )
        calls, _ = R.action_stream_from_transcript()
        assert R._opened_in_stream("cli:tarot", calls, tuple(t for _, t in calls)) is None

    def test_file_reads_are_captured_too(self, tmp_path, monkeypatch):
        _transcript(
            tmp_path, monkeypatch, _tool_use_line("Read", "file_path", "/repo/docs/plan.md")
        )
        calls, _ = R.action_stream_from_transcript()
        assert R._opened_in_stream("docs/plan.md", calls, ()) == "tool:Read:plan.md"

    def test_calls_outside_the_window_do_not_count(self, tmp_path, monkeypatch):
        """A thing opened days ago is not a thing opened for this check."""
        _transcript(
            tmp_path,
            monkeypatch,
            _tool_use_line("Bash", "command", "divineos affect summary", when=time.time() - 86400),
        )
        calls, _ = R.action_stream_from_transcript()
        assert calls == ()


class TestALongRecordIsReadFromItsEnd:
    """2.4 GB of record killed the whole-file read with MemoryError (2026-12-25)."""

    @staticmethod
    def _filler(when):
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(when)) + ".000Z"
        return json.dumps({"type": "user", "timestamp": stamp, "pad": "x" * 200})

    def _long(self, tmp_path, monkeypatch, *tail):
        monkeypatch.setattr(R, "TRANSCRIPT_WINDOWS", (2_000, 8_000, 32_000))
        old = [self._filler(time.time() - 86400)] * 400
        p = _transcript(tmp_path, monkeypatch, *old, *tail)

        def never(*_a, **_k):
            raise AssertionError("the whole record was read")

        monkeypatch.setattr(type(p), "read_text", never)

    def test_a_recent_call_is_found_without_a_whole_read(self, tmp_path, monkeypatch):
        self._long(tmp_path, monkeypatch, _tool_use_line("Bash", "command", "divineos affect"))
        calls, why = R.action_stream_from_transcript()
        assert why == ""
        assert ("Bash", "divineos affect") in calls

    def test_a_call_past_the_first_window_but_inside_the_time_is_found(self, tmp_path, monkeypatch):
        recent = [self._filler(time.time() - 60)] * 20
        self._long(
            tmp_path, monkeypatch, _tool_use_line("Read", "file_path", "/repo/plan.md"), *recent
        )
        calls, _ = R.action_stream_from_transcript()
        assert ("Read", "/repo/plan.md") in calls


class TestUnreadableIsNotEmpty:
    def test_a_missing_transcript_reports_a_reason(self, monkeypatch):
        """Could-not-look must never render as you-opened-nothing."""
        monkeypatch.setattr(R, "_active_transcript_including_worktrees", lambda: None)
        calls, why = R.action_stream_from_transcript()
        assert calls == ()
        assert why, "a gate that cannot see must say so, not report a clean scan"

    def test_a_readable_transcript_with_no_calls_reports_no_reason(self, tmp_path, monkeypatch):
        """The other side of the same distinction: really nothing there."""
        _transcript(tmp_path, monkeypatch, json.dumps({"type": "user", "message": {"content": []}}))
        calls, why = R.action_stream_from_transcript()
        assert calls == ()
        assert why == ""

    def test_malformed_lines_do_not_kill_the_scan(self, tmp_path, monkeypatch):
        _transcript(
            tmp_path,
            monkeypatch,
            "{not json at all",
            _tool_use_line("Bash", "command", "divineos sleep"),
        )
        calls, _ = R.action_stream_from_transcript()
        assert len(calls) == 1

    def test_an_unparseable_timestamp_keeps_the_call(self, tmp_path, monkeypatch):
        """Erring toward INCLUDING is safe; the call still has to match.

        Dropping rows on a date-format change would silently make the gate
        stricter for a reason nobody could see -- the same invisible-frame
        failure this whole day was about.
        """
        line = json.dumps(
            {
                "timestamp": "not-a-date",
                "message": {
                    "content": [
                        {"type": "tool_use", "name": "Bash", "input": {"command": "divineos sleep"}}
                    ]
                },
            }
        )
        _transcript(tmp_path, monkeypatch, line)
        assert len(R.action_stream_from_transcript()[0]) == 1


def test_the_worktree_directory_is_searched_too():
    """The stale-transcript bug, pinned at the resolver.

    Encoding the cwd yields ONE project directory. A worktree session writes to
    a sibling whose name extends it. Matching only the exact name returned an
    eleven-day-old file that parsed fine and answered zero.
    """
    import inspect

    src = inspect.getsource(R._active_transcript_including_worktrees)
    assert "startswith(encoded)" in src, (
        "must prefix-match so worktree project dirs are included, not exact-match the main checkout"
    )
    assert "st_mtime" in src


def test_the_cli_prefers_the_transcript_over_the_flag():
    """The library fix is inert if the CLI still trusts what I typed."""
    import inspect

    from divineos.cli import reach_commands

    src = inspect.getsource(reach_commands)
    assert "action_stream_from_transcript()" in src, "the CLI must ask the transcript"
    assert src.index("action_stream_from_transcript()") < src.index("SELF-ATTESTED"), (
        "and ask it BEFORE reaching for the typed fallback"
    )
    assert "SELF-ATTESTED" in src, "a fallback to testimony must announce itself"


class TestTheStreamIsMineNotWhoeverSpokeLast:
    """The check judged my dispositions by Aria's commands (2026-10-08).

    It took the newest transcript among every project folder whose name starts
    with this project's name, and her workspace folder starts with the same name.
    `rate` was refused though I had run it three times; `council`, `walk` and
    `list` passed because her commands happened to mention them. It failed in
    BOTH directions, which is why a refusal alone would not have shown it.

    A session's transcript is named by its own id, and the harness publishes the
    id. The resolver now asks for that first and, when the id is set but its file
    is not on disk, returns nothing instead of a neighbour's: not finding mine is
    a different finding from finding hers.
    """

    MINE = "89616c8f-22ab-43c4-84ba-185b8faa991b"
    HERS = "5be1a7d0-0000-4000-8000-00000000aria"

    def _two_seats(self, tmp_path, *, hers_is_newer: bool):
        from divineos.core.context_tokens import _encode_cwd_for_claude

        encoded = _encode_cwd_for_claude()
        main_dir = tmp_path / encoded
        her_dir = tmp_path / (encoded + "-Aria-new")
        main_dir.mkdir()
        her_dir.mkdir()
        mine = main_dir / f"{self.MINE}.jsonl"
        hers = her_dir / f"{self.HERS}.jsonl"
        mine.write_text(_tool_use_line("Bash", "command", "divineos rate --help"), encoding="utf-8")
        hers.write_text(_tool_use_line("Bash", "command", "divineos list --help"), encoding="utf-8")
        import os

        now = time.time()
        older, newer = (mine, hers) if hers_is_newer else (hers, mine)
        os.utime(older, (now - 600, now - 600))
        os.utime(newer, (now, now))
        return mine, hers

    def test_my_id_picks_mine_even_when_hers_is_newer(self, tmp_path):
        mine, _hers = self._two_seats(tmp_path, hers_is_newer=True)
        found = R._active_transcript_including_worktrees(
            projects_dir=tmp_path, session_id=self.MINE
        )
        assert found == mine

    def test_her_id_picks_hers(self, tmp_path):
        """CONTROL: a resolver that always answered 'mine' would pass the test
        above and be wrong. It must follow the id, not a favourite."""
        _mine, hers = self._two_seats(tmp_path, hers_is_newer=True)
        found = R._active_transcript_including_worktrees(
            projects_dir=tmp_path, session_id=self.HERS
        )
        assert found == hers

    def test_an_id_with_no_file_returns_nothing_not_a_neighbour(self, tmp_path):
        self._two_seats(tmp_path, hers_is_newer=True)
        found = R._active_transcript_including_worktrees(
            projects_dir=tmp_path, session_id="00000000-0000-4000-8000-000000000000"
        )
        assert found is None

    def test_with_no_id_the_old_newest_guess_is_unchanged(self, tmp_path, monkeypatch):
        monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
        monkeypatch.delenv("CLAUDE_SESSION_ID", raising=False)
        _mine, hers = self._two_seats(tmp_path, hers_is_newer=True)
        assert R._active_transcript_including_worktrees(projects_dir=tmp_path) == hers

    def test_the_stream_that_comes_out_is_mine(self, tmp_path, monkeypatch):
        """The whole path: her newer transcript says `list`, mine says `rate`."""
        from pathlib import Path

        home = tmp_path / "home"
        projects = home / ".claude" / "projects"
        projects.mkdir(parents=True)
        self._two_seats(projects, hers_is_newer=True)
        monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", self.MINE)
        calls, why = R.action_stream_from_transcript()
        assert why == ""
        commands = " ".join(target for _tool, target in calls)
        assert "divineos rate --help" in commands
        assert "divineos list --help" not in commands
