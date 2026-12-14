"""The board never unpacks and runs a pull request that does not come from this house.

Aletheia, 2026-11-30, holding #884 at 1ec7d9e7b: ``dark_at`` extracts a request's ``src`` and IMPORTS it
(``discover()`` imports every core module) on the machine that runs the board, with that machine's home
folder and credentials in reach. The repo is public, so anyone can open a request from a fork. Before #884 the
board only imported the checkout it ran in. The fix: probe a head only when the request comes from this
repository and was written by the house's own account; anything else is could-not-check.

Two things pin it. The structural one: ``dark_at`` itself refuses unless told the request is the house's own, so
forgetting to say so fails closed. The control: a planted tree whose import writes a marker file, so the tests
can prove the danger is real (the marker appears for the house's own head) and absent for a foreign one.
"""

import subprocess

import pytest

import divineos.cli.build_flow_commands as bfc
from divineos.cli.build_flow_commands import dark_at, pr_is_from_this_house

_ID = ["-c", "user.email=t@t", "-c", "user.name=t"]
HOUSE = "AetherLogosPrime-Architect"


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _head(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


def _planted_repo(tmp_path, marker):
    """A tree whose registry, when imported, leaves a file behind: the danger made visible."""
    repo = tmp_path / "repo"
    pkg = repo / "src" / "divineos" / "core"
    pkg.mkdir(parents=True)
    (repo / "src" / "divineos" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "surface_bridge.py").write_text("")
    (pkg / "surface_registry.py").write_text(
        f"open({str(marker)!r}, 'w').write('I ran')\n"
        "def dark_surfaces(package='divineos.core'):\n    return []\n\n"
        "def discover(package='divineos.core'):\n    return []\n"
    )
    _git(repo, "init", "-q")
    _git(repo, *_ID, "add", "-A")
    _git(repo, *_ID, "commit", "-q", "-m", "x")
    return repo, _head(repo)


# ---- the control: the danger is real -------------------------------------------------------------------------


def test_a_houses_own_head_is_really_imported_so_the_danger_is_real(tmp_path):
    marker = tmp_path / "ran.txt"
    repo, sha = _planted_repo(tmp_path, marker)
    assert dark_at(repo, sha, tmp_path / "cache", from_this_house=True) == []
    assert marker.exists()  # the probe executed the tree's code: the control can say yes


# ---- the structural guard: refuse unless told it is the house's own --------------------------------------


def test_a_foreign_head_is_never_extracted_or_imported(tmp_path):
    marker = tmp_path / "ran.txt"
    repo, sha = _planted_repo(tmp_path, marker)
    assert dark_at(repo, sha, tmp_path / "cache", from_this_house=False) is None
    assert not marker.exists()


def test_forgetting_to_say_whose_it_is_fails_closed(tmp_path):
    marker = tmp_path / "ran.txt"
    repo, sha = _planted_repo(tmp_path, marker)
    assert dark_at(repo, sha, tmp_path / "cache") is None  # no flag at all
    assert not marker.exists()


def test_a_foreign_head_does_not_even_start_a_subprocess(tmp_path, monkeypatch):
    repo, sha = _planted_repo(tmp_path, tmp_path / "ran.txt")

    def boom(*_a, **_k):
        raise AssertionError("a process was started for a request that is not the house's")

    monkeypatch.setattr(bfc.subprocess, "run", boom)
    assert dark_at(repo, sha, tmp_path / "cache", from_this_house=False) is None


def test_a_cached_or_remembered_answer_is_not_served_for_a_foreign_head(tmp_path):
    # the gate sits ABOVE the memo and the disk cache, so a foreign head gets nothing from either
    repo, sha = _planted_repo(tmp_path, tmp_path / "ran.txt")
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / f"{sha}.json").write_text('["something"]')
    bfc._DARK_MEMO[(str(repo), sha)] = ["something"]
    try:
        assert dark_at(repo, sha, cache, from_this_house=False) is None
    finally:
        bfc._DARK_MEMO.pop((str(repo), sha), None)


# ---- who counts as the house -----------------------------------------------------------------------------


def _pr(**over):
    base = {
        "author": {"login": HOUSE},
        "isCrossRepository": False,
        "headRepositoryOwner": {"login": HOUSE},
    }
    base.update(over)
    return base


def test_a_request_from_this_repo_by_the_house_account_counts():
    assert pr_is_from_this_house(_pr(), HOUSE) is True


@pytest.mark.parametrize(
    "request_record",
    [
        _pr(isCrossRepository=True),
        _pr(author={"login": "a-stranger"}),
        _pr(headRepositoryOwner={"login": "a-stranger"}),
        _pr(isCrossRepository=None),
        {k: v for k, v in _pr().items() if k != "isCrossRepository"},
        {k: v for k, v in _pr().items() if k != "author"},
        {k: v for k, v in _pr().items() if k != "headRepositoryOwner"},
        _pr(author=None),
        _pr(author={}),
        {},
    ],
)
def test_anything_unclear_or_foreign_does_not_count(request_record):
    assert pr_is_from_this_house(request_record, HOUSE) is False


@pytest.mark.parametrize("owner", [None, ""])
def test_with_no_known_house_nothing_counts(owner):
    assert pr_is_from_this_house(_pr(), owner) is False


def test_names_are_compared_exactly_not_loosely():
    assert pr_is_from_this_house(_pr(author={"login": HOUSE.lower()}), HOUSE) is False
    assert pr_is_from_this_house(_pr(author={"login": HOUSE + "-fork"}), HOUSE) is False


# ---- the house's name comes from where the repo actually lives ----------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        f"https://github.com/{HOUSE}/DivineOS-Experimental.git",
        f"https://github.com/{HOUSE}/DivineOS-Experimental",
        f"git@github.com:{HOUSE}/DivineOS-Experimental.git",
        # Aria's cold read of b21986d48 (2026-11-30): a port, an upper-case host, a token in the url, ssh://
        f"https://github.com:443/{HOUSE}/DivineOS-Experimental.git",
        f"ssh://git@github.com:22/{HOUSE}/DivineOS-Experimental.git",
        f"https://GitHub.com/{HOUSE}/DivineOS-Experimental.git",
        f"https://user:token@github.com/{HOUSE}/DivineOS-Experimental.git",
        f"ssh://git@github.com/{HOUSE}/DivineOS-Experimental.git",
    ],
)
def test_the_owner_is_read_from_the_origin_url(url, monkeypatch):
    monkeypatch.setattr(bfc, "_git_out", lambda args: url)
    assert bfc._house_owner() == HOUSE


@pytest.mark.parametrize(
    "lookalike",
    [
        "https://evil.com/github.com/Mallory/Repo",  # the host is evil.com, github.com is only in the path
        "https://github.com.evil.com/Mallory/Repo",  # github.com is only the start of another host
        "https://notgithub.com/Mallory/Repo",
        "https://evil.com/?github.com/Mallory/Repo",
    ],
)
def test_a_lookalike_host_never_gives_an_owner(lookalike, monkeypatch):
    monkeypatch.setattr(bfc, "_git_out", lambda args: lookalike)
    assert bfc._house_owner() is None


@pytest.mark.parametrize("answer", [None, "", "not a url", "https://example.com/"])
def test_an_unreadable_origin_gives_no_owner_so_nothing_counts(answer, monkeypatch):
    monkeypatch.setattr(bfc, "_git_out", lambda args: answer)
    assert bfc._house_owner() is None


# ---- a skipped request says so, and names who sent it (Aletheia's wording; Dad: a stranger is seen, never hidden) ----


def test_a_skipped_request_says_it_is_not_from_this_house_and_names_its_author():
    from divineos.core.build_flow import Status, check_test_station

    reason = bfc._not_run_reason(_pr(author={"login": "mallory"}), from_house=False)
    result = check_test_station(["src/x.py", "tests/test_x.py"], None, [], not_run=reason)
    assert (
        result.status is Status.CANNOT_CHECK
    )  # a stranger is never blamed or approved by this station
    assert "not from this house" in result.detail
    assert "not run" in result.detail
    assert "mallory" in result.detail


def test_without_a_reason_the_old_line_is_unchanged():
    from divineos.core.build_flow import check_test_station

    result = check_test_station(["src/x.py", "tests/test_x.py"], None, [])
    assert "could not read the dark-surface list on both trees" in result.detail


def test_a_house_request_has_no_reason_to_be_skipped():
    assert bfc._not_run_reason(_pr(), from_house=True) is None


@pytest.mark.parametrize(
    "login", ["bad\nname", "name with spaces", "x" * 80, "", None, "\x1b[31mred", "ok;rm -rf"]
)
def test_an_odd_login_is_never_printed_raw(login):
    reason = bfc._not_run_reason(_pr(author={"login": login}), from_house=False)
    assert "not from this house" in reason
    assert login is None or login == "" or login not in reason
    assert "\n" not in reason and "\x1b" not in reason


def test_a_missing_author_still_gets_a_reason():
    assert "not from this house" in bfc._not_run_reason({}, from_house=False)


# ---- the board's two-tree read passes the answer down ---------------------------------------------------------


def test_the_board_reads_a_foreign_head_as_could_not_read_and_never_probes_it(monkeypatch):
    calls = []

    def spy(repo, sha, cache_dir, *, from_this_house=False):
        calls.append((sha, from_this_house))
        return ["x"] if from_this_house else None

    monkeypatch.setattr(bfc, "dark_at", spy)
    monkeypatch.setattr(bfc, "_git_out", lambda args: "mainsha" if "rev-parse" in args else "ok")
    branch, main = bfc._dark_on_both_trees("foreignhead", head_from_house=False)
    assert branch is None
    assert ("foreignhead", True) not in calls
    assert main == ["x"]  # main is the house's own tree and is still read


def test_the_board_reads_a_houses_own_head_as_before(monkeypatch):
    def spy(repo, sha, cache_dir, *, from_this_house=False):
        return ["x"] if from_this_house else None

    monkeypatch.setattr(bfc, "dark_at", spy)
    monkeypatch.setattr(bfc, "_git_out", lambda args: "mainsha" if "rev-parse" in args else "ok")
    branch, main = bfc._dark_on_both_trees("househead", head_from_house=True)
    assert branch == ["x"] and main == ["x"]
