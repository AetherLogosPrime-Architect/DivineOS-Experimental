"""The reach reads the draft pile by meaning, so a new build answers for old drafts.

Dad 2026-11-30: the draft check asks whether the thing is built and never
whether a draft already exists, so twenty-six drafts piled up on one job. The
door every build passes is ``reach_check.open_check``; its prior-art axes were
code, git, commit subjects, LOADOUT and the CLI, and it said in its own output
that prose was not queried. ``docs/drafts`` is prose.

THE CONTROLS ARE THE POINT. A search that finds nothing proves nothing until
the same search has been shown to find something that is there. Each finding
test here has an opposite: the same query against a pile with the relevant
draft removed finds nothing.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from divineos.core import reach_check
from divineos.core.semantic_store import model_status

# The first test in a process pays for loading the embedding model, which on a loaded
# machine has run past the suite's 30-second default. A longer limit here costs nothing
# when the model is absent (those tests skip) and keeps a slow load from reading as a defect.
pytestmark = pytest.mark.timeout(180)

_ROUTER_DRAFT = (
    "# Fold the stop hooks into the router\n\n"
    "Every stop hook is its own process, so each reply starts dozens of them and the "
    "checks run out of time. Move the stop hooks into the one router so a single "
    "call runs them all and nothing times out.\n"
)
_ROUTER_DRAFT_TWO = (
    "# The stall hold moves into the router\n\n"
    "The stall hold is a separate stop hook. Fold it into the router as a surface so "
    "the stop hooks stop timing out one after another.\n"
)
_UNRELATED_DRAFT = (
    "# A poker table banner\n\n"
    "Show the pot size above the cards at the poker table, and keep the dealer "
    "button visible when a hand is folded.\n"
)
_SYMPTOM = "fold the stop hooks into the router so the hooks stop timing out"


def _model_or_skip() -> None:
    available, detail = model_status()
    if not available:
        pytest.skip(f"embedding model unavailable in this environment: {detail}")


def _pile(tmp_path: Path, **drafts: str) -> Path:
    folder = tmp_path / "drafts"
    folder.mkdir()
    for name, text in drafts.items():
        (folder / f"{name}.md").write_text(text, encoding="utf-8")
    return folder


def test_a_close_draft_is_filed_and_an_unrelated_one_is_not(tmp_path: Path):
    _model_or_skip()
    pile = _pile(
        tmp_path,
        fold_stop_hooks_draft=_ROUTER_DRAFT,
        stall_hold_into_router_draft=_ROUTER_DRAFT_TWO,
        poker_banner_draft=_UNRELATED_DRAFT,
    )
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    artifacts = " ".join(artifact for artifact, _origin in items)
    assert "fold_stop_hooks_draft.md" in artifacts
    assert "stall_hold_into_router_draft.md" in artifacts
    assert "poker_banner_draft.md" not in artifacts
    assert all(origin.startswith("draft-pile:") for _a, origin in items)


def test_control_the_same_query_finds_nothing_once_the_relevant_drafts_are_gone(tmp_path: Path):
    """Without this, the test above could pass for a search that returns everything."""
    _model_or_skip()
    pile = _pile(tmp_path, poker_banner_draft=_UNRELATED_DRAFT)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert items == []


def test_an_empty_pile_files_nothing_and_does_not_need_the_model(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(reach_check, "model_status", lambda: (False, "no model here"))
    pile = _pile(tmp_path)
    assert (
        reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db") == []
    )


def test_when_the_model_cannot_run_the_door_says_so_as_an_item(tmp_path: Path, monkeypatch):
    """Could-not-look is not found-nothing. It must be an item that has to be answered."""
    monkeypatch.setattr(reach_check, "model_status", lambda: (False, "no model here"))
    pile = _pile(tmp_path, fold_stop_hooks_draft=_ROUTER_DRAFT)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert items, "a draft pile that could not be searched must not read as a clean pile"
    artifact, origin = items[0]
    assert origin == "draft-pile:could-not-look"
    assert "NOT SEARCHED BY MEANING" in artifact
    assert "no model here" in artifact


def test_a_finished_draft_in_the_archive_is_still_found_and_marked(tmp_path: Path):
    _model_or_skip()
    pile = _pile(tmp_path, poker_banner_draft=_UNRELATED_DRAFT)
    (pile / "archive").mkdir()
    (pile / "archive" / "fold_stop_hooks_draft.md").write_text(_ROUTER_DRAFT, encoding="utf-8")
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert items[0][0].startswith("docs/drafts/archive/fold_stop_hooks_draft.md")
    assert items[0][0].endswith("[finished]")


def test_a_search_that_cannot_encode_says_so_instead_of_finding_nothing(
    tmp_path: Path, monkeypatch
):
    from divineos.core import semantic_search

    monkeypatch.setattr(reach_check, "model_status", lambda: (True, "ready"))
    monkeypatch.setattr(semantic_search, "embed", lambda *a, **k: None)
    pile = _pile(tmp_path, fold_stop_hooks_draft=_ROUTER_DRAFT)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert [origin for _artifact, origin in items] == ["draft-pile:could-not-look"]


def test_paragraphs_that_failed_to_encode_are_said_and_counted(tmp_path: Path, monkeypatch):
    """Aletheia, 2026-12-24: ignoring the failed count went unnoticed."""
    from divineos.core import semantic_search

    monkeypatch.setattr(reach_check, "model_status", lambda: (True, "ready"))
    monkeypatch.setattr(semantic_search, "index_corpus", lambda *a, **k: {"chunks_failed": 3})
    monkeypatch.setattr(semantic_search, "search", lambda *a, **k: [])
    monkeypatch.setattr(semantic_search, "embed", lambda *a, **k: [1.0])
    pile = _pile(tmp_path, fold_stop_hooks_draft=_ROUTER_DRAFT)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert [origin for _artifact, origin in items] == ["draft-pile:could-not-look"]
    assert "3 paragraphs could not be encoded" in items[0][0]


def test_an_archived_draft_that_main_carries_is_labelled_on_main(tmp_path: Path, monkeypatch):
    """Aletheia, 2026-12-24: reading main's drafts without the archive went unnoticed."""
    _model_or_skip()

    def fake_git(args):
        names = ["docs/drafts/top.md"]
        if "-r" in args:
            names.append("docs/drafts/archive/fold_stop_hooks_draft.md")
        return "\n".join(names)

    monkeypatch.setattr(reach_check, "_git", fake_git)
    pile = _pile(tmp_path)
    (pile / "archive").mkdir()
    (pile / "archive" / "fold_stop_hooks_draft.md").write_text(_ROUTER_DRAFT, encoding="utf-8")
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert "[on-main]" in items[0][0]


def test_a_flood_is_capped_and_the_cap_is_said(tmp_path: Path):
    """Beer: twenty-six items would be answered in bulk. Cap, and never cap silently."""
    _model_or_skip()
    many = {
        f"hook_fold_{n:02d}_draft": _ROUTER_DRAFT.replace("Fold", f"Fold {n}") for n in range(12)
    }
    pile = _pile(tmp_path, **many)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    real = [i for i in items if i[1] != "draft-pile:hidden"]
    hidden = [i for i in items if i[1] == "draft-pile:hidden"]
    assert len(real) == reach_check.DRAFT_PILE_CAP
    assert len(hidden) == 1
    assert str(12 - reach_check.DRAFT_PILE_CAP) in hidden[0][0]


def test_each_item_shows_the_title_line_so_it_cannot_be_answered_by_file_name(tmp_path: Path):
    _model_or_skip()
    pile = _pile(tmp_path, fold_stop_hooks_draft=_ROUTER_DRAFT)
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    assert "Fold the stop hooks into the router" in items[0][0]


# A draft item must be ANSWERABLE, not only filed. Found live 2026-12-01: the item carries the title and
# date after the path, so the doorman matched on the wrong part and every draft item was undisposable.


def _filed_item(artifact: str, origin: str) -> reach_check.ReachItem:
    import time
    import uuid

    from divineos.core.knowledge import _get_connection

    reach_check.init_reach_tables()
    check_id, item_id = f"reach-test-{uuid.uuid4().hex[:8]}", f"ri-test-{uuid.uuid4().hex[:8]}"
    conn = _get_connection()
    conn.execute(
        "INSERT INTO reach_checks (check_id, symptom, opened_at) VALUES (?, ?, ?)",
        (check_id, "a symptom about drafts", time.time()),
    )
    conn.execute(
        "INSERT INTO reach_items (item_id, check_id, artifact, origin) VALUES (?, ?, ?, ?)",
        (item_id, check_id, artifact, origin),
    )
    conn.commit()
    return reach_check.ReachItem(item_id, check_id, artifact, origin)


_DRAFT_ARTIFACT = (
    "docs/drafts/fold_the_stop_hooks_draft_2026-11-17.md  — Fold the stop hooks into the router"
    "  [2026-11-17] [not-on-main]"
)
_REASON = "read it end to end; it covers the case and I applied it here"


def test_a_draft_item_is_disposed_after_the_draft_was_read():
    item = _filed_item(_DRAFT_ARTIFACT, "draft-pile:0.65")
    calls = (("Read", "C:/repo/docs/drafts/fold_the_stop_hooks_draft_2026-11-17.md"),)
    done = reach_check.dispose(item.item_id, reach_check.APPLIED, _REASON, tool_calls_in_turn=calls)
    assert done.disposition == reach_check.APPLIED


def test_a_draft_item_is_refused_when_another_draft_was_read():
    item = _filed_item(_DRAFT_ARTIFACT, "draft-pile:0.65")
    calls = (("Read", "C:/repo/docs/drafts/some_other_draft_2026-11-17.md"),)
    with pytest.raises(reach_check.ReachCheckError):
        reach_check.dispose(item.item_id, reach_check.APPLIED, _REASON, tool_calls_in_turn=calls)


def test_a_title_that_names_another_draft_is_not_reading_it():
    item = _filed_item(
        "docs/drafts/the_real_one_draft_2026-11-17.md  — see also other_one_draft_2026-11-17.md  "
        "[2026-11-17] [on-main]",
        "draft-pile:0.60",
    )
    calls = (("Read", "C:/repo/docs/drafts/other_one_draft_2026-11-17.md"),)
    with pytest.raises(reach_check.ReachCheckError):
        reach_check.dispose(item.item_id, reach_check.APPLIED, _REASON, tool_calls_in_turn=calls)


@pytest.mark.parametrize("origin", ["draft-pile:hidden", "draft-pile:could-not-look"])
def test_an_item_with_no_file_is_answered_by_searching_the_folder(origin: str):
    artifact = "docs/drafts/  (4 more close drafts, hidden by the cap; search the folder for them)"
    with pytest.raises(reach_check.ReachCheckError):
        reach_check.dispose(_filed_item(artifact, origin).item_id, reach_check.APPLIED, _REASON)
    twin = _filed_item(artifact, origin)
    done = reach_check.dispose(
        twin.item_id,
        reach_check.APPLIED,
        _REASON,
        tool_calls_in_turn=(("Grep", "C:/repo/docs/drafts"),),
    )
    assert done.disposition == reach_check.APPLIED


def test_the_folders_own_readme_is_not_a_draft(tmp_path: Path):
    """The README describes the pile; the live run showed it coming back as prior art."""
    _model_or_skip()
    pile = _pile(
        tmp_path,
        fold_stop_hooks_draft=_ROUTER_DRAFT,
        README=(
            "# docs/drafts\n\nThe folder for drafts. Fold the stop hooks into the router so the "
            "stop hooks stop timing out, and the reach reads every draft here.\n"
        ),
    )
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=tmp_path / "d.db")
    names = " ".join(a for a, _o in items)
    assert "fold_stop_hooks_draft.md" in names
    assert "README.md" not in names


def test_a_leading_tag_comment_is_not_taken_for_the_title(tmp_path: Path):
    """The live run showed items whose 'title' was the opening of an HTML tag comment."""
    draft = tmp_path / "tagged_draft.md"
    draft.write_text(
        "<!-- tags: hooks, timeouts -->\n\n# The real title\n\nBody.\n", encoding="utf-8"
    )
    assert reach_check._draft_title(draft) == "The real title"
    bare = tmp_path / "comment_only_draft.md"
    bare.write_text("<!-- tags: only -->\n", encoding="utf-8")
    assert reach_check._draft_title(bare) == "(empty)"


def test_the_reach_command_does_not_tell_me_to_index_drafts_in_the_loadout(monkeypatch):
    """A surfaced draft is a working note; 'divineos loadout refresh' is the wrong advice for it."""
    import time

    from click.testing import CliRunner

    from divineos.cli import cli

    item = reach_check.ReachItem(
        "ri-test-1",
        "reach-test-1",
        "docs/drafts/some_unindexed_draft_2026-11-30.md  — A title  [2026-11-30] [not-on-main]",
        "draft-pile:0.61",
    )
    check = reach_check.ReachCheck("reach-test-1", "symptom", time.time(), [item])
    monkeypatch.setattr(reach_check, "open_check", lambda symptom: check)
    result = CliRunner().invoke(cli, ["reach", "open", "a symptom long enough to be a symptom"])
    assert result.exit_code == 0, result.output
    assert "some_unindexed_draft_2026-11-30.md" in result.output
    assert "LOADOUT GAP" not in result.output


def test_a_draft_written_after_the_first_search_is_found_by_the_next(tmp_path: Path):
    """The index is refreshed on every ask, so a new draft cannot be invisible to its successor."""
    _model_or_skip()
    pile = _pile(tmp_path, poker_banner_draft=_UNRELATED_DRAFT)
    db = tmp_path / "d.db"
    assert reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=db) == []
    (pile / "fold_stop_hooks_draft.md").write_text(_ROUTER_DRAFT, encoding="utf-8")
    items = reach_check.find_in_draft_pile(_SYMPTOM, drafts_dir=pile, db_path=db)
    assert "fold_stop_hooks_draft.md" in " ".join(a for a, _o in items)


def test_open_check_files_draft_hits_as_their_own_items_not_folded_into_a_folder(
    tmp_path: Path, monkeypatch
):
    """The directory collapse would turn eight drafts into one line naming the folder."""
    _model_or_skip()
    pile = _pile(
        tmp_path,
        fold_stop_hooks_draft=_ROUTER_DRAFT,
        stall_hold_into_router_draft=_ROUTER_DRAFT_TWO,
    )
    monkeypatch.setattr(reach_check, "DRAFTS_DIR", pile)
    monkeypatch.setattr(reach_check, "DRAFT_DB", tmp_path / "d.db")
    check = reach_check.open_check(_SYMPTOM)
    draft_items = [i for i in check.items if i.origin.startswith("draft-pile:")]
    names = " ".join(i.artifact for i in draft_items)
    assert "fold_stop_hooks_draft.md" in names
    assert "stall_hold_into_router_draft.md" in names
    assert all("matching files" not in i.artifact for i in draft_items)
    assert all(not i.disposed for i in draft_items)
