"""The mirror hook is only a call into `letter_stamping.main` now: it reads the PostToolUse payload, mirrors the file,
and says out loud anything that is not a clean mirror (Aria's letters 988 and 989). Exit stays 0: a PostToolUse hook
must never break the tool flow; the blocking half belongs to the Stop hook.
"""

import io
import json

from divineos.core import letter_stamping


def _setup(tmp_path, monkeypatch, with_shared=True):
    home = tmp_path / "home"
    (home / ".divineos").mkdir(parents=True)
    if with_shared:
        (home / ".divineos-shared" / "letters").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv(
        "USERPROFILE", str(tmp_path / "some_other_profile")
    )  # the trap: Windows Python's own home
    monkeypatch.setenv("DIVINEOS_HOME", str(home / ".divineos"))
    folder = tmp_path / "repo" / "family" / "letters"
    folder.mkdir(parents=True)
    return home, folder


def _run(monkeypatch, capsys, payload):
    monkeypatch.setattr(
        "sys.stdin", io.StringIO(payload if isinstance(payload, str) else json.dumps(payload))
    )
    code = letter_stamping.main()
    return code, capsys.readouterr().err


def test_a_letter_payload_is_mirrored_to_the_folder_HOME_names(tmp_path, monkeypatch, capsys):
    home, folder = _setup(tmp_path, monkeypatch)
    letter = folder / "aether-to-aria-2026-11-17-entry.md"
    letter.write_text("# x\n", encoding="utf-8")
    code, err = _run(monkeypatch, capsys, {"tool_input": {"file_path": str(letter)}})
    assert code == 0 and err == ""
    assert (home / ".divineos-shared" / "letters" / letter.name).is_file()  # HOME, not USERPROFILE


def test_backslash_paths_from_windows_payloads_are_understood(tmp_path, monkeypatch, capsys):
    home, folder = _setup(tmp_path, monkeypatch)
    letter = folder / "aether-to-aria-2026-11-17-bs.md"
    letter.write_text("# x\n", encoding="utf-8")
    code, err = _run(
        monkeypatch, capsys, {"tool_input": {"file_path": str(letter).replace("/", "\\")}}
    )
    assert code == 0 and (home / ".divineos-shared" / "letters" / letter.name).is_file()


def test_a_missing_shared_folder_is_said_out_loud(tmp_path, monkeypatch, capsys):
    _, folder = _setup(tmp_path, monkeypatch, with_shared=False)
    letter = folder / "aether-to-aria-2026-11-17-gone.md"
    letter.write_text("# x\n", encoding="utf-8")
    code, err = _run(monkeypatch, capsys, {"tool_input": {"file_path": str(letter)}})
    assert code == 0
    assert "did not travel" in err


def test_a_crash_is_named_on_stderr(tmp_path, monkeypatch, capsys):
    _, folder = _setup(tmp_path, monkeypatch)
    letter = folder / "aether-to-aria-2026-11-17-boom.md"
    letter.write_text("# x\n", encoding="utf-8")

    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(letter_stamping, "_stamp", boom)
    code, err = _run(monkeypatch, capsys, {"tool_input": {"file_path": str(letter)}})
    assert code == 0
    assert "could not stamp" in err and "boom" in err


def test_a_non_letter_or_bad_payload_prints_nothing(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch)
    other = tmp_path / "notes.md"
    other.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, capsys, {"tool_input": {"file_path": str(other)}}) == (0, "")
    assert _run(monkeypatch, capsys, "not json") == (0, "")
    assert _run(monkeypatch, capsys, {}) == (0, "")
