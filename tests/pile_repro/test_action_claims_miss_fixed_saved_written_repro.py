"""The claims the old word list let through ("I've fixed / saved / written"), now stopped.

The old gate matched a short list of verbs and allowed these with "no action-claim words in reply"
(pile rows psf-e01ebb81, psf-bd74d0ea). The gate now asks what the reply means. The model is stood in
for here, so this pins that no word list filters a reply before the model is asked.
"""

from __future__ import annotations

import pytest

from divineos.core.operating_loop.shoggoth_gate import decide


@pytest.mark.parametrize(
    "sentence",
    ["I've fixed the gate.", "I've saved the notes.", "I've written the fix."],
)
def test_a_done_claim_with_no_tool_call_reaches_the_reader_and_is_stopped(sentence):
    asked: list[str] = []

    def ask(prompt):
        asked.append(prompt)
        return "yes"

    assert decide(sentence, (), ask).action == "block"
    assert sentence in asked[0]
