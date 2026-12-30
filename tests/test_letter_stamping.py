"""The letter-stamping module reproduces, byte for byte, what the old mirror hook did (Aria's walk, condition 3).

The golden files in tests/golden/letter_mirror were captured by running the OLD `mirror-letters-to-shared.sh` on six
fixture letters in a throwaway home. This module must give the same letter-after and the same shared copies. The order
is the hook's own: stamp the thread block, add the notice if it is still missing, copy to the shared folder, then record
the hand-off in the store (Aria's condition 5, using the hook's real steps rather than the draft's word "announce").
"""

import json
import os
from pathlib import Path

import pytest

from divineos.core import letter_stamping

GOLDEN = Path(__file__).parent / "golden" / "letter_mirror"

CASES = {
    "plain": ("aether-to-aria-2026-11-17-plain.md", "# Plain\n\nHello Aria.\n", "letter"),
    "crlf": ("aether-to-aria-2026-11-17-crlf.md", "# Crlf\r\n\r\nHello Aria.\r\n", "letter"),
    "already_stamped": (
        "aether-to-aria-2026-11-17-stamped.md",
        "# S\n\nBody.\n\n---\n\n— the thread so far —\n\nThis is letter 3 of the thread.\n",
        "letter",
    ),
    "talks_about_thread": (
        "aether-to-aria-2026-11-17-talks.md",
        "# T\n\nI wrote about the thread so far in prose only.\n",
        "letter",
    ),
    "non_ascii": ("aether-to-aria-2026-11-17-café.md", "# Café\n\nBonjour.\n", "letter"),
    "dream": ("2026-11-17-a-dream.md", "# a dream\n\nsoaked.\n", "dream"),
}


def _run(tmp_path, monkeypatch, name):
    fname, body, kind = CASES[name]
    home = tmp_path / "home"
    shared = home / ".divineos-shared"
    (shared / "letters").mkdir(parents=True)
    (shared / "dreams").mkdir(parents=True)
    (home / ".divineos").mkdir()
    monkeypatch.setenv("DIVINEOS_HOME", str(home / ".divineos"))
    repo = tmp_path / "repo"
    folder = repo / "family" / "letters" if kind == "letter" else repo / "dreams" / "aether"
    folder.mkdir(parents=True)
    letter = folder / fname
    letter.write_bytes(body.encode("utf-8"))
    outcome = letter_stamping.stamp_and_mirror(letter, shared)
    copies = {
        str(p.relative_to(shared)).replace("\\", "/"): p.read_bytes().decode("utf-8", "replace")
        for p in shared.rglob("*")
        if p.is_file()
    }
    return outcome, letter.read_bytes().decode("utf-8", "replace"), copies


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_module_reproduces_the_old_mirror_byte_for_byte(tmp_path, monkeypatch, name):
    golden = json.loads((GOLDEN / f"{name}.json").read_text(encoding="utf-8"))
    outcome, letter_after, copies = _run(tmp_path, monkeypatch, name)
    assert outcome == "mirrored"

    # The old mirror wrote in text mode, so its line endings are the host's. The answers were captured on Windows.
    def on_this_host(text: str) -> str:
        return text.replace("\r\n", os.linesep)

    assert letter_after == on_this_host(golden["letter_after"])
    assert copies == {path: on_this_host(text) for path, text in golden["shared_copies"].items()}


def test_a_letter_already_carrying_the_block_is_not_stamped_twice(tmp_path, monkeypatch):
    _, letter_after, _ = _run(tmp_path, monkeypatch, "already_stamped")
    assert letter_after.count("— the thread so far —") == 1


def test_a_file_that_is_not_a_letter_or_dream_is_left_alone(tmp_path):
    shared = tmp_path / "shared"
    (shared / "letters").mkdir(parents=True)
    other = tmp_path / "notes.md"
    other.write_text("x", encoding="utf-8")
    assert letter_stamping.stamp_and_mirror(other, shared) == "not_a_letter"
    assert list(shared.rglob("*.md")) == []


def test_a_missing_shared_folder_mirrors_nothing_and_says_so(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / "h"))
    letter = tmp_path / "family" / "letters" / "aether-to-aria-2026-11-17-x.md"
    letter.parent.mkdir(parents=True)
    letter.write_text("# x\n", encoding="utf-8")
    assert letter_stamping.stamp_and_mirror(letter, tmp_path / "nowhere") == "no_shared_folder"


def test_the_copy_happens_after_the_stamp_and_the_receipt_after_the_copy(tmp_path, monkeypatch):
    """Aria's condition 5: the other seat must never find a half-stamped letter, and the store must never hold a
    receipt for a copy that did not happen."""
    order = []
    for step in ("_stamp", "_copy", "_record"):
        real = getattr(letter_stamping, step)

        def wrapped(*a, _real=real, _step=step, **k):
            order.append(_step)
            return _real(*a, **k)

        monkeypatch.setattr(letter_stamping, step, wrapped)
    _run(tmp_path, monkeypatch, "plain")
    assert order == ["_stamp", "_copy", "_record"]


def test_two_homes_with_different_counts_each_get_their_own_number(tmp_path, monkeypatch):
    """Aria's condition 4: the thread count belongs to the seat. A test run only in one home would pass while the
    other is wrong."""
    outs = []
    for label, prior in (("a", 0), ("b", 2)):
        home = tmp_path / label
        shared = home / ".divineos-shared"
        (shared / "letters").mkdir(parents=True)
        (home / ".divineos").mkdir()
        monkeypatch.setenv("DIVINEOS_HOME", str(home / ".divineos"))
        folder = home / "repo" / "family" / "letters"
        folder.mkdir(parents=True)
        for i in range(prior):
            earlier = folder / f"aether-to-aria-2026-11-1{i}-earlier.md"
            earlier.write_text("# e\n", encoding="utf-8")
            letter_stamping.stamp_and_mirror(earlier, shared)
        mine = folder / "aether-to-aria-2026-11-17-mine.md"
        mine.write_text("# m\n", encoding="utf-8")
        letter_stamping.stamp_and_mirror(mine, shared)
        outs.append(mine.read_text(encoding="utf-8"))
    assert outs[0] != outs[1]  # the two seats' counts differ, so the stamped numbers differ


def _receipt_sender(tmp_path, monkeypatch, fname):
    """Mirror one letter and return who the receipt says wrote it."""
    seen = []
    monkeypatch.setattr(
        letter_stamping, "_record_to_store", lambda lid, sender, body: seen.append(sender)
    )
    shared = tmp_path / "shared"
    (shared / "letters").mkdir(parents=True)
    monkeypatch.setenv("DIVINEOS_HOME", str(tmp_path / "h"))
    letter = tmp_path / "wt" / "family" / "letters" / fname
    letter.parent.mkdir(parents=True)
    letter.write_text("# x\n", encoding="utf-8")
    assert letter_stamping.stamp_and_mirror(letter, shared) == "mirrored"
    return seen


def test_the_receipt_names_aether_for_a_letter_aether_wrote(tmp_path, monkeypatch):
    """Aria's letter 989: the old hook passed the literal `aria` for every letter, filing mine under her name."""
    assert _receipt_sender(tmp_path, monkeypatch, "aether-to-aria-2026-11-17-x.md") == ["aether"]


def test_the_receipt_names_aria_for_a_letter_aria_wrote(tmp_path, monkeypatch):
    """The control that fails on any constant: the other direction must come out the other way."""
    assert _receipt_sender(tmp_path, monkeypatch, "aria-to-aether-2026-11-17-x.md") == ["aria"]


def test_a_letter_in_a_worktree_path_is_still_a_letter(tmp_path, monkeypatch):
    """Aria's worktree worry: the path here is <tmp>/wt/family/letters/..., not the main checkout's root."""
    assert _receipt_sender(tmp_path, monkeypatch, "aether-to-aria-2026-11-17-wt.md") == ["aether"]


def test_a_stamper_that_raises_is_named_not_swallowed(tmp_path, monkeypatch):
    """Aria's condition 1: a crash must come back as a named outcome the shell can print and block on."""

    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(letter_stamping, "_stamp", boom)
    shared = tmp_path / "s"
    (shared / "letters").mkdir(parents=True)
    letter = tmp_path / "family" / "letters" / "aether-to-aria-2026-11-17-x.md"
    letter.parent.mkdir(parents=True)
    letter.write_text("# x\n", encoding="utf-8")
    outcome = letter_stamping.stamp_and_mirror(letter, shared)
    assert outcome.startswith("crashed:") and "boom" in outcome
