"""A task notice written with escaped brackets is still the machine starting the turn (#745)."""

from __future__ import annotations

import json

import pytest

from divineos.core.hook_surfaces import _turn_started_by_him


@pytest.mark.parametrize(
    "notice",
    [
        "<task-notification>done</task-notification>",
        "&lt;task-notification&gt;done&lt;/task-notification&gt;",
    ],
)
def test_a_notice_after_his_words_starts_a_turn_nobody_started(notice: str, tmp_path) -> None:
    path = tmp_path / "t.jsonl"
    rows = [{"message": {"role": "user", "content": t}} for t in ("keep going", notice)]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert _turn_started_by_him({"transcript_path": str(path)}) is False
