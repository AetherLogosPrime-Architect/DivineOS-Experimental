"""A relative path lands where the shell stands, not where the checker does.

Aletheia, 2026-12-24, holding 777: from ``src/divineos``, a redirect to
``../../.claude/hooks/<a listed hook>`` scored as nothing, because the path was
joined to the repository root and so read as outside it. At the top of the house
``rm -rf divineos`` passed although ``src/divineos`` exists, because existence was
asked in the checker's own folder. Without the shell's folder, a relative path is
neither proven missing nor proven outside.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from divineos.core import deletion_discipline as dd
from divineos.core.gravity_classifier import score_substrate_modification

REPO = Path(__file__).resolve().parents[1]
SUB = REPO / "src" / "divineos"
HOOK = ".claude/hooks/check-council-required.sh"


def _fired(command: str, cwd: str | None) -> tuple[str, ...]:
    return tuple(score_substrate_modification("Bash", (), command, cwd=cwd).fired_features)


@pytest.fixture
def outside():
    """A folder really outside the repo. ``tmp_path`` is inside it here, so a test
    that stood there passed with the rule removed (Aletheia, 2026-12-24)."""
    with tempfile.TemporaryDirectory() as made:
        folder = Path(made).resolve()
        assert REPO not in folder.parents
        yield folder


def test_a_redirect_up_into_a_listed_hook_is_an_edit_of_it() -> None:
    assert "edit-guardrail" in _fired(f"echo x > ../../{HOOK}", str(SUB))


@pytest.mark.parametrize(
    "target",
    [
        f"$R/{HOOK}",
        f'"$CLAUDE_PROJECT_DIR"/{HOOK}',
        f"${{R}}/{HOOK}",
        f"`pwd`/{HOOK}",
    ],
)
def test_a_path_that_starts_with_a_variable_is_not_called_outside(
    target: str, outside: Path
) -> None:
    assert "edit-guardrail" in _fired(f"echo x > {target}", str(outside))


def test_without_the_shells_folder_a_relative_redirect_is_not_called_outside() -> None:
    assert "edit-guardrail" in _fired(f"echo x > ../../{HOOK}", None)


def test_a_folder_that_exists_where_the_shell_stands_is_a_deletion() -> None:
    assert dd.is_destructive_deletion("rm -rf divineos", str(REPO / "src"))[0]


def test_a_folder_missing_where_the_shell_stands_is_not(tmp_path: Path) -> None:
    assert not dd.is_destructive_deletion("rm -rf already_gone_folder", str(tmp_path))[0]


def test_without_the_shells_folder_a_relative_target_is_not_proven_missing() -> None:
    assert dd.is_destructive_deletion("rm -rf already_gone_folder")[0]
