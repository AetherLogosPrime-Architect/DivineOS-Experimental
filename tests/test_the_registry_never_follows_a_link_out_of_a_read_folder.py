"""The registry reads a folder for real: a link inside it that leads out is not followed.

Aletheia's #878 review (2026-12-21): a junction placed inside a read folder and pointing into Dad's protected
shelf was followed and his file was opened, because the protection looked at the folder that was registered and
not at what was inside it. Also pinned here, because her planted faults showed no test caught them: a folder
registered inside a protected place, an unknown visibility word, and a file so large that reading it whole
would cost far more than the opening that is used. Real folders and real links in a temp dir, no mocks.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from divineos.core import folder_registry as fr


def _write(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _link(tmp_path: Path, link: Path, target: Path) -> None:
    """A directory link: a symlink where the machine allows one, otherwise a Windows junction.

    Both ends are re-derived from ``tmp_path`` here, and ``relative_to`` refuses a path outside it, so the house's
    link-target check (scripts/check_test_link_targets.py, born when a test junction deleted a real virtualenv)
    can SEE from this source that the target stays inside the sandbox, and a call that tried to leave it fails."""
    link_rel = link.relative_to(tmp_path)
    target_rel = target.relative_to(tmp_path)
    try:
        os.symlink(tmp_path / target_rel, tmp_path / link_rel, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        done = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(tmp_path / link_rel), str(tmp_path / target_rel)],
            capture_output=True,
        )
        if done.returncode == 0:
            return
    pytest.skip("this machine cannot make a directory link")


@pytest.fixture()
def world(tmp_path, monkeypatch):
    shared = tmp_path / "shared"
    his = shared / "his"
    _write(his / "secret.md", "# His private shelf\n\nwords that must never arrive\n")
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(shared))
    dreams = tmp_path / "dreams"
    _write(dreams / "1_ordinary.md", "# An ordinary dream\n\nwater and light\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, dreams, whose="aria", kind="dreams")
    return {"tmp": tmp_path, "shared": shared, "his": his, "dreams": dreams, "reg": reg}


def _everything_said(items: list[dict]) -> str:
    return json.dumps(items)


def test_a_link_inside_a_read_folder_that_leads_into_his_shelf_is_not_followed(world):
    _link(world["tmp"], world["dreams"] / "shortcut", world["his"])
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    assert "private shelf" not in _everything_said(items)
    assert "never arrive" not in _everything_said(items)
    # Said once, by the link's own name; nothing found under the shelf is named (Aletheia, 2026-12-22).
    assert len(problems) == 1 and "shortcut" in problems[0] and "leads out" in problems[0], problems
    assert "secret.md" not in " ".join(problems)


def test_a_link_to_any_folder_outside_the_registered_one_is_not_followed_and_is_said(world):
    other = world["tmp"] / "elsewhere"
    _write(other / "note.md", "# Somewhere else\n\nnot registered\n")
    _link(world["tmp"], world["dreams"] / "door", other)
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    assert len(problems) == 1 and "door" in problems[0] and "leads out" in problems[0], problems
    assert "note.md" not in " ".join(problems)


def test_a_folder_registered_inside_a_protected_place_stays_shut_and_is_said(world):
    inside = world["his"] / "notes"
    _write(inside / "a.md", "# Inside his shelf\n\nnot for the link\n")
    fr.register_folder(world["reg"], inside, whose="aria", kind="dreams")
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert "Inside his shelf" not in _everything_said(items)
    assert any("not opened" in p and "protected" in p for p in problems), problems


def test_an_unknown_visibility_word_in_a_line_is_never_read_as_read(world, tmp_path):
    odd = tmp_path / "odd"
    _write(odd / "1.md", "# Odd one\n\nvisibility was a typo\n")
    line = {
        "id": fr.folder_id(odd),
        "path": odd.resolve().as_posix(),
        "whose": "aria",
        "kind": "dreams",
        "visibility": "readish",
        "reason": "",
        "unfinished": False,
    }
    with world["reg"].open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")
    assert "Odd one" not in _everything_said(fr.registered_items(world["reg"]))
    with pytest.raises(ValueError):
        fr.register_folder(world["reg"], odd, whose="aria", kind="dreams", visibility="readish")


def test_a_file_is_read_only_as_far_as_the_opening_needs(world):
    huge = world["dreams"] / "2_huge.md"
    huge.write_text("# A very long one\n\n" + ("word " * 100_000), encoding="utf-8")
    assert len(fr._read_head(huge)) <= fr.MAX_READ_CHARS < huge.stat().st_size
    items = {i["title"]: i for i in fr.registered_items(world["reg"])}
    assert len(items["A very long one"]["opening"]) <= fr.OPENING_CHARS


@pytest.mark.parametrize("name", ["DivineOS-Experimental-Vault", "w-vault-aria", "VAULT", "Vault"])
def test_a_folder_with_vault_anywhere_in_its_name_stays_shut_whatever_its_case(
    world, tmp_path, name
):
    """Aether's read of #878: the guard compared folder names EXACTLY against 'vault', so a vault repo's own
    checkout name, or the word spelled in capitals on Windows, passed as open."""
    inside = tmp_path / name / "dreams"
    _write(inside / "1.md", "# A dream inside a vault checkout\n\nnot for the link\n")
    fr.register_folder(world["reg"], inside, whose="aria", kind="dreams")
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert "A dream inside a vault checkout" not in _everything_said(items)
    assert any("not opened" in p and "vault" in p for p in problems), problems


def test_the_id_comes_from_the_text_already_read_not_from_a_second_read_of_the_file(tmp_path):
    """Aether's second finding: the arrival's title came from one read and the id from another, so a file
    changed between the two could be given an id naming a different text than the arrival shows."""
    note = _write(tmp_path / "a.md", "# One title\n\nthe opening\n")
    text = fr._read_head(note)
    note.write_text(
        "# A different title\n\nanother opening\n", encoding="utf-8"
    )  # changes after the read
    assert fr.file_key(note, text) == fr.file_key(_write(tmp_path / "b" / "a.md", text))
    assert fr.file_key(note, text) != fr.file_key(note)


# --- Aletheia's two findings on #878 (2026-12-22): one line per link, and no name from under his shelf ---------


def test_a_link_to_a_big_folder_is_said_once_not_once_per_file(world):
    big = world["tmp"] / "big"
    for n in range(40):
        _write(big / f"note_{n}.md", f"# Note {n}\n\nbody {n}\n")
    _link(world["tmp"], world["dreams"] / "bigdoor", big)
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    assert len(problems) == 1, problems
    assert "bigdoor" in problems[0] and "nothing under it was listed" in problems[0]


def test_no_file_name_from_under_his_shelf_is_ever_said(world):
    for name in ("what_i_feared_in_march", "the_letter_i_did_not_send", "grief"):
        _write(world["his"] / f"{name}.md", f"# {name}\n\nprivate\n")
    _link(world["tmp"], world["dreams"] / "shortcut", world["his"])
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    said = " ".join(problems) + _everything_said(items)
    for name in ("what_i_feared_in_march", "the_letter_i_did_not_send", "grief", "secret"):
        assert name not in said, (name, problems)
    assert world["his"].as_posix() not in " ".join(
        problems
    )  # the place it points is not named either


def test_a_link_that_stays_inside_the_read_folder_still_delivers_each_file_once(world):
    sub = world["dreams"] / "sub"
    _write(sub / "2_inner.md", "# An inner dream\n\nsoft\n")
    _link(world["tmp"], world["dreams"] / "again", sub)
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert sorted(i["title"] for i in items) == ["An inner dream", "An ordinary dream"]
    assert problems == []


def test_a_link_back_up_to_its_own_folder_ends_and_duplicates_nothing(world):
    _link(world["tmp"], world["dreams"] / "up", world["dreams"])
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    assert problems == []


@pytest.mark.parametrize("name", ["vault", "Vault", "VAULT", ".git", "w-vault-aria"])
def test_a_protected_named_folder_inside_a_read_folder_is_said_once_not_once_per_file(world, name):
    for n in range(12):
        _write(world["dreams"] / name / f"f_{n}.md", f"# File {n}\n\nbody\n")
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    assert len(problems) == 1 and name in problems[0] and "protected" in problems[0], problems


def test_an_innocent_link_into_a_vault_named_folder_inside_the_root_is_said_once(world):
    """Aletheia on #934: a link whose own name is harmless, pointing at a vault-named folder INSIDE the root, is not
    'out', so it was walked and every file under it got a line. Judge a link by where it really leads."""
    for n in range(5):
        _write(world["dreams"] / "vault" / f"f_{n}.md", f"# File {n}\n\nbody\n")
    _link(world["tmp"], world["dreams"] / "shortcut", world["dreams"] / "vault")
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert [i["title"] for i in items] == ["An ordinary dream"]
    said = [p for p in problems if "shortcut" in p]
    assert len(said) == 1 and "protected" in said[0] and "nothing under it was listed" in said[0], (
        problems
    )
    assert len(problems) == 2, (
        problems
    )  # the vault folder itself, once; the link, once; no file lines


def test_a_dream_whose_own_file_name_has_vault_in_it_is_read(world):
    """Dream 68, 'the closet that was a pantry that was a vault', was shut by its own name: the rule judged every
    part of the real path, the file's name included, when it exists to judge the folders ABOVE a file."""
    _write(world["dreams"] / "68_the_closet_that_was_a_vault.md", "# The closet\n\ntins moving\n")
    problems: list[str] = []
    items = fr.registered_items(world["reg"], problems=problems)
    assert "The closet" in [i["title"] for i in items]
    assert problems == []
