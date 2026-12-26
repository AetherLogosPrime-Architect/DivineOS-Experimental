"""An escaped notice in front of his words is cut, and his words stay.

Aletheia's hold on #745: the escaped opener counted as a notice, but only the plain
spelling could be cut, so everything after it was dropped with it.
"""

import pytest

from divineos.core.harness_envelopes import strip_envelopes
from divineos.core.his_message import typed_part


@pytest.mark.parametrize(
    "text",
    [
        "&lt;system-reminder&gt;x&lt;/system-reminder&gt; i am back",
        "&lt;system-reminder>x&lt;/system-reminder> i am back",
        "<system-reminder>x</system-reminder> i am back",
    ],
)
def test_his_words_after_a_notice_are_kept(text):
    assert typed_part(text) == "i am back"
    assert strip_envelopes(text) == "i am back"
