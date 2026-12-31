"""The four rules Aletheia set before the writing lane may be wired (her letter of 2026-11-30).

Written before the code. Real folders in a temp dir, no mocks.

1. It reads only folders on an allow-list, and never one holding Dad's private room, his hurt
   words, or the vault / secret redactor's scope.
2. It never writes to or moves anything it reads.
3. A draft or half-written file is labelled as one, so it is never taken for a record of what happened.
4. A folder it cannot read is said, loudly, never skipped in silence.
"""

import hashlib
import os
from pathlib import Path

import pytest

from divineos.core import folder_registry as fr


def _write(p: Path, text: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _tree_fingerprint(root: Path) -> list[tuple[str, str, int]]:
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_file():
            out.append((rel, hashlib.sha1(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns))
        else:
            out.append((rel, "dir", 0))
    return out


def _hand_written_line(reg: Path, path: Path, kind: str, whose: str = "shared") -> None:
    """A registry line put in by hand or by another tool, skipping register_folder's own checks."""
    reg.parent.mkdir(parents=True, exist_ok=True)
    with reg.open("a", encoding="utf-8") as fh:
        fh.write(
            '{"id": "%s", "path": "%s", "whose": "%s", "kind": "%s", '
            '"visibility": "read", "reason": ""}\n'
            % (fr.folder_id(path), Path(path).resolve().as_posix(), whose, kind)
        )


def _shared(tmp_path: Path, monkeypatch) -> Path:
    shared = tmp_path / "shared_home"
    shared.mkdir()
    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(shared))
    return shared


# --- rule 1: an allow-list, not a deny-list -------------------------------------------------


def test_registering_a_kind_that_is_not_on_the_allow_list_is_refused(tmp_path):
    d = tmp_path / "somewhere"
    d.mkdir()
    with pytest.raises(ValueError, match="allow-list"):
        fr.register_folder(tmp_path / "folders.jsonl", d, whose="aria", kind="private_notes")


def test_every_allowed_kind_can_be_registered(tmp_path):
    reg = tmp_path / "folders.jsonl"
    for kind in fr.ALLOWED_KINDS:
        d = tmp_path / kind
        d.mkdir()
        fr.register_folder(reg, d, whose="aria", kind=kind)
    assert len(fr.load_registry(reg)) == len(fr.ALLOWED_KINDS)


def test_a_read_line_with_an_unlisted_kind_written_straight_into_the_file_is_never_opened(tmp_path):
    """The file can be edited by hand or by another tool: the reader checks the list itself."""
    reg = tmp_path / "folders.jsonl"
    d = tmp_path / "sneaky"
    _write(d / "a.md", "# A\n\nbody\n")
    _hand_written_line(reg, d, "private_notes", whose="aria")
    problems: list[str] = []
    assert fr.registered_items(reg, problems=problems) == []
    assert any("allow-list" in p for p in problems)


def test_a_folder_that_is_dads_corpus_is_never_opened_even_with_an_allowed_kind(
    tmp_path, monkeypatch
):
    shared = _shared(tmp_path, monkeypatch)
    corpus = shared / "dad_corpus"
    _write(corpus / "his_words.md", "# his words\n\nprivate\n")
    reg = tmp_path / "folders.jsonl"
    _hand_written_line(reg, corpus, "dreams")
    problems: list[str] = []
    assert fr.registered_items(reg, problems=problems) == []
    assert any("protected" in p for p in problems)


def test_a_folder_that_holds_his_hurt_words_file_is_never_opened(tmp_path, monkeypatch):
    """The shared folder itself holds pain_held_phrases.txt, so registering it would sweep it in."""
    shared = _shared(tmp_path, monkeypatch)
    _write(shared / "pain_held_phrases.txt", "a hurt line\n")
    _write(shared / "note.md", "# a note\n\nbody\n")
    reg = tmp_path / "folders.jsonl"
    _hand_written_line(reg, shared, "evenings")
    problems: list[str] = []
    assert fr.registered_items(reg, problems=problems) == []
    assert any("protected" in p for p in problems)


def test_a_folder_that_holds_dads_corpus_below_it_is_never_opened(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    _write(shared / "dad_corpus" / "x.md", "# x\n\nprivate\n")
    _write(shared / "evenings" / "e.md", "# e\n\nbody\n")
    reg = tmp_path / "folders.jsonl"
    _hand_written_line(reg, shared, "evenings")
    assert fr.registered_items(reg, problems=[]) == []


def test_a_folder_inside_the_vault_or_a_git_directory_is_never_opened(tmp_path, monkeypatch):
    _shared(tmp_path, monkeypatch)
    reg = tmp_path / "folders.jsonl"
    for name in ("vault", ".git"):
        d = tmp_path / name / "dreams"
        _write(d / "a.md", "# A\n\nbody\n")
        _hand_written_line(reg, d, "dreams")
    problems: list[str] = []
    assert fr.registered_items(reg, problems=problems) == []
    assert len([p for p in problems if "protected" in p]) == 2


def test_an_ordinary_allowed_folder_is_still_opened(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "dreams" / "aria"
    _write(d / "one.md", "# One\n\nwe walked\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="aria", kind="dreams")
    assert [i["title"] for i in fr.registered_items(reg, problems=[])] == ["One"]


# --- rule 2: it never writes to or moves what it reads --------------------------------------


def test_reading_leaves_every_byte_and_every_timestamp_as_it_was(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "dreams" / "aria"
    _write(d / "one.md", "# One\n\nwe walked\n")
    _write(d / "sub" / "two.md", "# Two\n\nwe talked\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="aria", kind="dreams")
    before = _tree_fingerprint(d)
    fr.registered_items(reg, seat="aether", problems=[])
    fr.registry_summary(reg, shared)
    assert _tree_fingerprint(d) == before


def test_a_read_only_folder_reads_fine_so_nothing_in_the_reader_needs_to_write(
    tmp_path, monkeypatch
):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "dreams" / "aria"
    f = _write(d / "one.md", "# One\n\nwe walked\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="aria", kind="dreams")
    os.chmod(f, 0o444)
    try:
        assert len(fr.registered_items(reg, problems=[])) == 1
    finally:
        os.chmod(f, 0o644)


# --- rule 3: a draft is labelled as a draft --------------------------------------------------


def test_a_file_named_as_a_draft_arrives_labelled_as_one(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "evenings"
    _write(d / "the_night_letter_draft_2026-11-30.md", "# The night letter\n\nhalf a thought\n")
    _write(d / "a_finished_evening.md", "# A finished evening\n\nit happened\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="shared", kind="evenings")
    items = {i["title"]: i for i in fr.registered_items(reg, problems=[])}
    assert fr.A_DRAFT_LABEL in items["The night letter"]["arrival"]
    assert fr.A_DRAFT_LABEL not in items["A finished evening"]["arrival"]


def test_a_file_inside_a_drafts_folder_is_labelled_as_a_draft(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "evenings"
    _write(d / "drafts" / "plain_name.md", "# Plain name\n\nhalf a thought\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="shared", kind="evenings")
    [item] = fr.registered_items(reg, problems=[])
    assert fr.A_DRAFT_LABEL in item["arrival"]


def test_a_folder_registered_as_unfinished_labels_everything_in_it(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "evenings"
    _write(d / "anything.md", "# Anything\n\nwords\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="shared", kind="evenings", unfinished=True)
    [item] = fr.registered_items(reg, problems=[])
    assert fr.A_DRAFT_LABEL in item["arrival"]


def test_the_label_is_a_label_and_the_draft_is_still_found(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "evenings"
    _write(d / "x_draft.md", "# X\n\nwords\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="shared", kind="evenings")
    assert len(fr.registered_items(reg, problems=[])) == 1


# --- rule 4: could-not-read is said loudly ---------------------------------------------------


def test_a_registered_folder_that_is_missing_is_named_in_the_problems(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    gone = shared / "dreams" / "gone"
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, gone, whose="aria", kind="dreams")
    problems: list[str] = []
    assert fr.registered_items(reg, problems=problems) == []
    assert len(problems) == 1
    assert "gone" in problems[0] and "could not read" in problems[0]


def test_a_file_that_cannot_be_read_is_named_not_skipped_in_silence(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "dreams" / "aria"
    _write(d / "fine.md", "# Fine\n\nbody\n")
    (d / "broken.md").mkdir()  # a directory named like a markdown file cannot be read as text
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="aria", kind="dreams")
    problems: list[str] = []
    items = fr.registered_items(reg, problems=problems)
    assert [i["title"] for i in items] == ["Fine"]
    assert any("broken.md" in p and "could not read" in p for p in problems)


def test_a_clean_run_has_no_problems(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    d = shared / "dreams" / "aria"
    _write(d / "one.md", "# One\n\nbody\n")
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, d, whose="aria", kind="dreams")
    problems: list[str] = []
    fr.registered_items(reg, problems=problems)
    assert problems == []


def test_the_summary_counts_what_could_not_be_read(tmp_path, monkeypatch):
    shared = _shared(tmp_path, monkeypatch)
    reg = tmp_path / "folders.jsonl"
    fr.register_folder(reg, shared / "dreams" / "gone", whose="aria", kind="dreams")
    assert fr.registry_summary(reg, shared)["could_not_be_placed"] == 1


# --- rule 4 at the lane: the reply's block says it, in the memory link's own voice -------------


def _lane_with_a_missing_folder(tmp_path, monkeypatch):
    import numpy as np

    from divineos.core import memory_linkage_retriever as v1

    monkeypatch.setenv("DIVINEOS_SHARED_DIR", str(tmp_path))
    ok = tmp_path / "dreams" / "aria"
    _write(ok / "one.md", "# One\n\nwe walked\n")
    reg = tmp_path / "registry" / "folders.jsonl"
    fr.register_folder(reg, ok, whose="aria", kind="dreams")
    fr.register_folder(reg, tmp_path / "dreams" / "gone", whose="aria", kind="dreams")
    monkeypatch.setattr(v1, "_embed_text_impl", lambda _t: np.ones(4, dtype=np.float32))
    return v1


def test_the_lane_records_what_it_could_not_read(tmp_path, monkeypatch):
    v1 = _lane_with_a_missing_folder(tmp_path, monkeypatch)
    v1._LANE_STATE["writing_unread"] = []
    items = v1._load_writing()
    assert [i.title.split(" (")[0] for i in items] == ["One"]
    unread = v1.lane_state()["writing_unread"]
    assert len(unread) == 1 and "gone" in unread[0]


def test_a_new_load_starts_with_no_old_complaints(tmp_path, monkeypatch):
    v1 = _lane_with_a_missing_folder(tmp_path, monkeypatch)
    v1._LANE_STATE["writing_unread"] = ["stale complaint from an earlier load"]
    v1._load_writing()
    assert "stale complaint from an earlier load" not in v1.lane_state()["writing_unread"]


def test_the_block_names_what_the_writing_lane_could_not_read(monkeypatch):
    from divineos.core import memory_linkage
    from divineos.core import memory_linkage_retriever as v1
    from divineos.core import memory_linkage_retriever_v2 as v2

    def unreadable_load():
        # Also clears an embedder error left by an earlier test or by a machine with no model cached (GitHub's
        # runner has none): this test is about the writing lane's words, not about whether a model is present.
        v1._LANE_STATE.update(
            writing_unread=["could not read C:/x/dreams/gone: the folder is missing"],
            embedder_error=None,
            drawer_error=None,
        )

    monkeypatch.setattr(v1, "_ensure_cache", unreadable_load)
    monkeypatch.setattr(v2, "_ensure_cache", unreadable_load)
    monkeypatch.setattr(v1, "_embed_topic", lambda _t: None)
    monkeypatch.setattr(v2, "_embed_topic", lambda _t: None)
    block = memory_linkage.compose_block("anything at all")
    assert "writing lane" in block.text and "dreams/gone" in block.text
