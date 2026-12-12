"""`target_dir` names a folder a call acts in; a file is never one (found 2026-12-04).

`test_the_target_folder_is_read_from_the_call_not_the_hook` failed on every copy of this house, because
the house lives under "C:/DIVINE OS/" and an unquoted path with a space is two words: the first word,
`C:/DIVINE`, is a zero-byte FILE on this machine (left on 2026-07-05 by some earlier unquoted write),
and `exists()` called that file the folder the call acts in. The function now asks `is_dir()`. These
tests make their own stray file, so they do not depend on what is at the root of anyone's drive.
"""

from __future__ import annotations

from pathlib import Path

from divineos.core.council_required import push_choke as pc


def _a_spaced_folder_with_a_stray_file_in_front(tmp_path: Path) -> tuple[Path, Path]:
    stray = tmp_path / "my"  # zero-byte file named like the front of the cut path
    stray.write_text("")
    spaced = tmp_path / "my repo"  # the real folder, with a space in its name
    spaced.mkdir()
    return stray, spaced


def test_a_stray_file_at_the_front_of_a_cut_path_is_not_a_folder(tmp_path):
    stray, spaced = _a_spaced_folder_with_a_stray_file_in_front(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    unquoted = f"cd {spaced.as_posix()} && git commit -qm x"  # the shell sees "cd <tmp>/my" first
    assert pc.target_dir((), unquoted, other) is None, "a file is not where a call acts"


def test_the_quoted_path_still_reads_the_real_folder(tmp_path):
    # CONTROL: the contract (quote a path with a space) must keep working unchanged.
    _, spaced = _a_spaced_folder_with_a_stray_file_in_front(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    quoted = f'cd "{spaced.as_posix()}" && git commit -qm x'
    assert pc.target_dir((), quoted, other) == spaced


def test_an_edit_whose_parent_chain_meets_a_file_does_not_return_the_file(tmp_path):
    stray = tmp_path / "blocker"
    stray.write_text("")
    # The edit's own parent does not exist; walking up meets a FILE before any real folder.
    where = pc.target_dir((str(stray / "new" / "deep.py"),), "", tmp_path)
    assert where is not None and where.is_dir()
