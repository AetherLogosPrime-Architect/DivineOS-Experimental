"""A notice written with escaped brackets is cut, and his words after it survive (#745, Aria)."""

from __future__ import annotations

import pytest

from divineos.core.his_words_door import his_part


@pytest.mark.parametrize(
    "block",
    [
        "<task-notification>done</task-notification>",
        "&lt;task-notification&gt;done&lt;/task-notification&gt;",
        "&lt;system-reminder>done&lt;/system-reminder>",
    ],
)
def test_his_words_after_a_notice_survive(block: str) -> None:
    assert his_part(f"{block}\nkeep going son") == "keep going son"


def test_an_escaped_notice_alone_is_not_him() -> None:
    assert his_part("&lt;task-notification&gt;done&lt;/task-notification&gt;") == ""
