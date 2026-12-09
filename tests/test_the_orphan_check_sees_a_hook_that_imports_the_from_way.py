"""The orphan check sees a hook that imports a module the ordinary Python way.

2026-12-09: `scripts/check_orphan_modules.py` looked for the dotted text `divineos.core.his_room_meaning` in
the hook scripts, but `.claude/hooks/dads_room_stop.py` imports it as `from divineos.core import
his_room_meaning`, which never contains that text, so the check called a module that a Stop hook runs
unplugged. Walk walk-1396f75a19a8.

The match is an import STATEMENT (parsed for Python, line-anchored for shell scripts that carry python), never
a bare name: a comment or string that mentions a module must not wire it. Whether the hook that imports it is
itself registered to run is a separate question and NOT answered here (Dillahunty and Beer, same walk); it is the
next piece, and the draft says so.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_project_root = str(Path(__file__).parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import scripts.check_orphan_modules as m  # noqa: E402


@pytest.mark.parametrize(
    "text",
    [
        "from divineos.core import his_room_meaning\n",
        "from divineos.core import other, his_room_meaning\n",
        "from divineos.core import (\n    other,\n    his_room_meaning,\n)\n",
        "from divineos.core import his_room_meaning as room\n",
        "from divineos.core.his_room_meaning import judge_room\n",
        "import divineos.core.his_room_meaning\n",
        "def f():\n    from divineos.core import his_room_meaning\n    return his_room_meaning\n",
    ],
)
def test_an_import_statement_of_the_module_counts(text):
    assert m._imports_module(text, "core.his_room_meaning", is_python=True) is True


@pytest.mark.parametrize(
    "text",
    [
        "# from divineos.core import his_room_meaning\n",
        '"""This hook once used from divineos.core import his_room_meaning."""\n',
        "x = 'from divineos.core import his_room_meaning'\n",
        "from divineos.core import his_room_meaning_extra\n",
        "from divineos.core import not_his_room_meaning\n",
        "from divineos.other import his_room_meaning\n",
        "print('his_room_meaning')\n",
    ],
)
def test_a_mention_or_a_look_alike_does_not_count(text):
    assert m._imports_module(text, "core.his_room_meaning", is_python=True) is False


def test_text_that_does_not_parse_falls_back_to_a_line_anchored_match_not_to_silence():
    broken = "from divineos.core import his_room_meaning\ndef broken(:\n"
    assert m._imports_module(broken, "core.his_room_meaning", is_python=True) is True
    commented = "# from divineos.core import his_room_meaning\ndef broken(:\n"
    assert m._imports_module(commented, "core.his_room_meaning", is_python=True) is False


def test_a_shell_hook_with_python_inline_is_read_by_the_anchored_line():
    sh = '#!/bin/bash\npython -c "\nfrom divineos.core import his_room_meaning\nprint(1)\n"\n'
    assert m._imports_module(sh, "core.his_room_meaning", is_python=False) is True
    mention = "#!/bin/bash\n# calls from divineos.core import his_room_meaning later\n"
    assert m._imports_module(mention, "core.his_room_meaning", is_python=False) is False


def test_an_inline_python_dash_c_import_on_one_shell_line_counts():
    """Aether's seat caught this in its own handling (2026-12-09): the fallback was anchored to the line start."""
    sh = '#!/bin/bash\npython -c "from divineos.core import his_room_meaning; print(1)"\n'
    assert m._imports_module(sh, "core.his_room_meaning", is_python=False) is True


def test_an_inline_import_of_a_longer_name_or_another_package_does_not_count():
    longer = 'python -c "from divineos.core import his_room_meaning_extra"\n'
    other = 'python -c "from divineos.other import his_room_meaning"\n'
    dotted = 'python -c "import xdivineos.core.his_room_meaning"\n'
    for text in (longer, other, dotted):
        assert m._imports_module(text, "core.his_room_meaning", is_python=False) is False


def test_an_echo_of_the_statement_matches_a_named_residual_not_a_claim():
    """Shell text cannot show an import is run rather than quoted; this is the limit and it is named."""
    echo = 'echo "from divineos.core import his_room_meaning"\n'
    assert m._imports_module(echo, "core.his_room_meaning", is_python=False) is True


def test_the_hook_scan_finds_a_from_import_in_a_hook_file(tmp_path, monkeypatch):
    (tmp_path / "hook.py").write_text(
        "from divineos.core import his_room_meaning\n", encoding="utf-8"
    )
    monkeypatch.setattr(m, "_INVOCATION_ROOTS", [tmp_path])
    assert m._has_caller_in_shell("core.his_room_meaning") is True


def test_the_hook_scan_does_not_wire_a_module_a_hook_only_mentions(tmp_path, monkeypatch):
    (tmp_path / "hook.py").write_text(
        "# from divineos.core import his_room_meaning\n", encoding="utf-8"
    )
    monkeypatch.setattr(m, "_INVOCATION_ROOTS", [tmp_path])
    assert m._has_caller_in_shell("core.his_room_meaning") is False


def test_the_dotted_form_that_already_worked_still_works(tmp_path, monkeypatch):
    (tmp_path / "run.sh").write_text("python -m divineos.core.his_room_meaning\n", encoding="utf-8")
    monkeypatch.setattr(m, "_INVOCATION_ROOTS", [tmp_path])
    assert m._has_caller_in_shell("core.his_room_meaning") is True
