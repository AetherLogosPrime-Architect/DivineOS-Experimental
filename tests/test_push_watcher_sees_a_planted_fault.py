"""The real sampler, against a real killed worker, against its absence, and against someone else's worker.

Turing's finding (walk-193e1c70464f): a watcher that works and one that merely runs return the same value on a quiet
push, so the only proof is to plant the fault AND its absence. The first test kills a helper on purpose while its
parent and its sibling keep running and asserts the report names it. The second runs the identical setup with no kill
and asserts the report names nothing. The third kills a helper that belongs to ANOTHER push running at the same time
and asserts the report still names nothing: found when three copies of this file ran at once and each watcher blamed
the others' deaths on its own push, which is exactly Dad and Aether pushing together.

The stand-in "workers" carry the signature in their command line, which is all the sampler keys on. They are real
processes; nothing here imitates a process table.

WHAT THIS DOES NOT COVER: Windows' own way of ending a worker (a job object closing), which leaves no entry the sampler
could miss or catch differently. That is the named limit printed with every NOTHING_SEEN.
"""

import importlib.util
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

psutil = pytest.importorskip("psutil")

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "push_watcher.py"
_spec = importlib.util.spec_from_file_location("push_watcher_real", _PATH)
pw = importlib.util.module_from_spec(_spec)
sys.modules["push_watcher_real"] = pw
_spec.loader.exec_module(pw)

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# How long the stand-in processes live if nothing kills them. This was 60 s, which looked like "longer than any test",
# and is the real reason the planted-fault test failed under load (found 2026-12-21 by running the watcher beside busy
# loops and finding it healthy while the test said it had stopped looking): on a busy machine one look takes 10 to 35 s,
# the scenario outlives 60 s, the hook stand-in exits BY ITSELF, and the watcher correctly stops because its parent is
# gone. A stand-in that dies of old age is an unplanted fault. The test's own cleanup kills every one of them.
_LIFETIME = 1800


def _codes(marker=""):
    """The three stand-in programs, each carrying `marker` in its command line when one is given.

    A marker makes every process a scenario starts findable afterwards, which is how the scenario proves it left none
    behind: a stand-in that outlives its test holds a handle on the folder it started in, and a live one on Windows
    stops a work copy being deleted (Aletheia, 2026-12-21: sixteen of them were alive after two runs of this file)."""
    tag = f"  # {marker}" if marker else ""
    sleeper = f"import time; time.sleep({_LIFETIME})  # " + pw.SIGNATURE + tag
    # A test run: starts two workers, prints their pids, then idles. It outlives a dead worker, as a real run does.
    parent_run = (
        "import subprocess, sys, time\n"
        f"kids = [subprocess.Popen([sys.executable, '-c', {sleeper!r}]) for _ in range(2)]\n"
        "print(' '.join(str(k.pid) for k in kids), flush=True)\n"
        f"time.sleep({_LIFETIME})\n"
    )
    # The push hook stand-in: starts a test run as its child, passes the worker pids on, then idles.
    hook = (
        "import subprocess, sys, time\n"
        f"run = subprocess.Popen([sys.executable, '-c', {parent_run!r}], stdout=subprocess.PIPE, text=True)\n"
        "print(run.stdout.readline().strip(), flush=True)\n"
        f"time.sleep({_LIFETIME})\n"
    )
    return sleeper, parent_run, hook


_SLEEP, _PARENT_RUN, _HOOK = _codes()


def _kill_tree(proc):
    """Kill a process AND everything it started. Killing only the parent leaves its child alive on Windows."""
    try:
        parent = psutil.Process(proc.pid)
        victims = parent.children(recursive=True) + [parent]
    except psutil.Error:
        return
    for victim in victims:
        try:
            victim.kill()
        except psutil.Error:
            pass


def _alive_carrying(marker):
    """Pids of live processes whose command line carries `marker`."""
    found = []
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            if marker in " ".join(proc.info.get("cmdline") or []):
                found.append(proc.info["pid"])
        except psutil.Error:
            continue
    return found


def _wait_none_left(marker, seconds=10.0):
    """The pids still alive carrying `marker` after up to `seconds` for the kills to be collected."""
    deadline = time.time() + seconds
    left = _alive_carrying(marker)
    while left and time.time() < deadline:
        time.sleep(0.2)
        left = _alive_carrying(marker)
    return left


def _spawn(*argv):
    return subprocess.Popen(
        list(argv), creationflags=_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def _start_run(code):
    proc = subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, creationflags=_NO_WINDOW, text=True
    )
    return proc, [int(x) for x in proc.stdout.readline().split()]


# The waits below are for LOOKS, not seconds. A fixed pause is a guess about how fast the watcher looks, and a busy
# machine (a push running the whole suite beside this test) makes the guess wrong in both directions: it killed the
# helper before the first look, or it ended the run before the settle window had been looked at. These bounds are
# only the point at which a watcher that has truly stopped looking is declared stopped; a healthy one never reaches them.
#
# Measured 2026-12-21 under 24 busy loops on a 16-core machine: one look of the watcher took 10 to 35 s (it walks the
# whole process table each time), so the eight looks of the settle window alone are minutes. A fixed total wait fails
# there for the wrong reason, so the bound is on STALL, not on total time: the wait fails when the watcher has made no
# new look for `_STALL` seconds (it has stopped looking, which is the fault worth failing on), and only a hard ceiling
# bounds a watcher that keeps crawling for ever.
_STALL = 300.0  # the watcher writes a heartbeat every 4 looks, and a look can take 35 s: 140 s between lines is health
_CEILING = 900.0
_TEST_BUDGET = 1200  # seconds: far beyond the 30 s default meant for quiet tests, above the ceiling plus the setup
_LONG = _STALL
_LOOKS_AFTER_THE_PLANT = 3


def _wait_until(what, done, timeout=_STALL, progress=None, ceiling=_CEILING):
    """Block until done() is true; fail naming `what` if the watcher stalls (no new `progress()` for `timeout`)."""
    start = time.time()
    last_value, last_change = None, start
    while time.time() - start < ceiling:
        if done():
            return
        value = progress() if progress else None
        if value != last_value:
            last_value, last_change = value, time.time()
        if time.time() - last_change > timeout:
            raise AssertionError(f"the watcher never reached: {what} (no new look for {timeout}s)")
        time.sleep(0.2)
    raise AssertionError(f"the watcher never reached: {what} (ceiling {ceiling}s)")


def _looks_in(raw):
    """The progress signal for a wait: how many looks the watcher's log shows it has taken."""
    return lambda: pw.samples_taken(pw.read_raw(raw))


def _wait_until_seen(raw, pids, timeout=_LONG):
    """Block until the watcher's log shows every stand-in worker as present: the plant waits for the instrument.

    This test once failed one run in five because it killed the helper after a fixed 1.5 s, before a loaded machine
    let the watcher finish its first look. A kill before the baseline is not a missed death, it is an unplanted fault.
    """

    def seen_all():
        seen = {
            int(e["pid"]) for e in pw.read_raw(raw) if e.get("k") == "present" and e.get("worker")
        }
        return set(pids) <= seen

    _wait_until(
        f"the workers {pids} recorded as present", seen_all, timeout, progress=_looks_in(raw)
    )


def _wait_for_looks(raw, count, timeout=_LONG):
    """Block until the watcher has taken at least `count` looks in all (its own heartbeat counts them)."""
    _wait_until(
        f"{count} looks taken",
        lambda: pw.samples_taken(pw.read_raw(raw)) >= count,
        timeout,
        progress=_looks_in(raw),
    )


def _wait_until_ended(raw, pid, timeout=_LONG):
    """Block until the watcher has recorded that worker `pid` ended."""
    _wait_until(
        f"worker {pid} recorded as ended",
        lambda: any(
            e.get("k") == "ended" and int(e.get("pid", -1)) == pid for e in pw.read_raw(raw)
        ),
        timeout,
        progress=_looks_in(raw),
    )


def _run_scenario(tmp_path, kill_own=False, kill_decoy=False):
    raw = tmp_path / "raw.jsonl"
    marker = f"standin-{uuid.uuid4().hex}"
    descendants: list[int] = []
    _, parent_run, hook_code = _codes(marker)
    hook, own = _start_run(hook_code)  # the watched push: hook -> test run -> two workers
    decoy, others = _start_run(parent_run)  # ANOTHER push's run, not under the hook
    watcher = _spawn(
        sys.executable, str(_PATH), "start", "--parent", str(hook.pid), "--raw", str(raw)
    )
    try:
        _wait_until_seen(raw, own)
        if kill_own:
            psutil.Process(own[0]).kill()
            _wait_until_ended(raw, own[0])
        if kill_decoy:
            psutil.Process(others[0]).kill()
        # A few more looks after the plant, counted in LOOKS and not seconds, so the parent and the sibling are seen still
        # alive however long those looks take on a busy machine. The report's own check is clamped to the last look
        # (real_deaths: min(n + settle, last)), so the full eight-look settle window is not needed to exercise it, and
        # waiting for it cost twenty extra quiet seconds in each of four tests on every push.
        _wait_for_looks(raw, pw.samples_taken(pw.read_raw(raw)) + _LOOKS_AFTER_THE_PLANT)
        # The hook's descendants are written down BEFORE it dies: once it is gone its child (the test run) belongs to
        # nobody, no tree walk can reach it, and it was the one stand-in this cleanup used to miss (Aletheia, 2026-12-21).
        try:
            descendants = [c.pid for c in psutil.Process(hook.pid).children(recursive=True)]
        except psutil.Error:
            pass
        hook.kill()  # the push is over: the watcher must notice its parent is gone and stop on its own
        watcher.wait(timeout=_LONG)
    finally:
        for proc in (hook, decoy, watcher):
            _kill_tree(proc)
        for pid in descendants + own + others:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass
        left = _wait_none_left(marker)
        for pid in left:  # a leak must not outlive the failure that reports it
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass
        if left and sys.exc_info()[0] is None:
            raise AssertionError(f"this scenario left stand-in processes alive: {left}")
    return own, pw.assemble(pw.read_raw(raw), 1, "odd failure")


def test_the_leak_check_can_see_a_leak_and_the_tree_kill_removes_a_child_too(tmp_path):
    """Controls for the cleanup. (1) The check must be able to FAIL: a stand-in left running is found by its marker.
    (2) Killing only a parent leaves its child alive on Windows, which is the leak; _kill_tree removes both."""
    marker = f"standin-control-{uuid.uuid4().hex}"
    lone = subprocess.Popen(
        [sys.executable, "-c", f"import time; time.sleep(120)  # {marker}"],
        creationflags=_NO_WINDOW,
    )
    try:
        deadline = time.time() + 20
        while lone.pid not in _alive_carrying(marker) and time.time() < deadline:
            time.sleep(0.1)
        assert lone.pid in _alive_carrying(marker), (
            "the check cannot see a stand-in that is running"
        )
    finally:
        _kill_tree(lone)
    assert _wait_none_left(marker) == [], "the tree kill left the stand-in running"

    marker2 = f"standin-control-{uuid.uuid4().hex}"
    spawner = (
        "import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)  # {marker2}'])\n"
        f"time.sleep(120)  # {marker2}\n"
    )
    parent = subprocess.Popen([sys.executable, "-c", spawner], creationflags=_NO_WINDOW)
    try:
        deadline = time.time() + 20
        while len(_alive_carrying(marker2)) < 2 and time.time() < deadline:
            time.sleep(0.1)
        assert len(_alive_carrying(marker2)) >= 2, "the premise: parent and child are both running"
    finally:
        _kill_tree(parent)
    assert _wait_none_left(marker2) == [], "killing the parent's tree left its child alive"


def test_a_wait_for_looks_can_fail_when_the_watcher_never_looks(tmp_path):
    """Control: a wait that can never fail proves nothing. A log with no looks in it must fail the waits, and say which."""
    raw = tmp_path / "raw.jsonl"
    raw.write_text('{"k": "present", "n": 0, "pid": 1, "worker": true}\n', encoding="utf-8")
    with pytest.raises(AssertionError, match="looks taken"):
        _wait_for_looks(raw, 3, timeout=0.5)
    with pytest.raises(AssertionError, match="recorded as ended"):
        _wait_until_ended(raw, 1, timeout=0.5)
    with pytest.raises(AssertionError, match="recorded as present"):
        _wait_until_seen(raw, [2], timeout=0.5)
    raw.write_text(
        '{"k": "present", "n": 0, "pid": 1, "worker": true}\n'
        '{"k": "ended", "n": 4, "pid": 1, "worker": true}\n'
        '{"k": "tick", "n": 9}\n',
        encoding="utf-8",
    )
    _wait_for_looks(raw, 9, timeout=0.5)  # and the same waits pass when the log does say so
    _wait_until_ended(raw, 1, timeout=0.5)
    _wait_until_seen(raw, [1], timeout=0.5)


@pytest.mark.timeout(_TEST_BUDGET)
def test_planted_fault_the_killed_helper_is_named(tmp_path):
    own, report = _run_scenario(tmp_path, kill_own=True)
    assert report["outcome"] == pw.NAMED, report
    assert [d["pid"] for d in report["deaths"]] == [own[0]]
    assert report["samples"] > 0


@pytest.mark.timeout(_TEST_BUDGET)
def test_planted_absence_nothing_is_named_when_nothing_died(tmp_path):
    _, report = _run_scenario(tmp_path)
    assert report["outcome"] == pw.NOTHING_SEEN, report
    assert report["deaths"] == [] and report["samples"] > 0


@pytest.mark.timeout(_TEST_BUDGET)
def test_another_pushes_dead_helper_is_not_this_pushes_death(tmp_path):
    """Concurrent pushes: a worker that is not under the watched hook ending is none of this watcher's business."""
    _, report = _run_scenario(tmp_path, kill_decoy=True)
    assert report["deaths"] == [], report
    assert report["outcome"] == pw.NOTHING_SEEN, report


def test_a_process_number_handed_to_someone_else_is_not_my_hook():
    """Aletheia, 2026-10-23: 'is my parent alive?' must mean THAT parent. The start time pins it."""
    me = psutil.Process()
    assert pw._alive(me.pid), "control: the running test process is alive"
    assert pw._alive(me.pid, created=me.create_time()), (
        "control: the same process, correctly pinned, is alive"
    )
    assert not pw._alive(me.pid, created=0.0), (
        "a number held by a process that started at another time is not it"
    )
    assert not pw._alive(2**22 + 12345), "a number nobody holds is gone"


@pytest.mark.skipif(
    sys.platform == "win32", reason="a program run under another name needs a Unix symlink"
)
@pytest.mark.parametrize("alias", ["python3", "python3.12", "python"])
def test_a_worker_is_seen_whatever_the_interpreter_is_called(tmp_path, alias):
    """Aletheia, 2026-10-23: the watcher listed Python as python / python.exe only, so on a machine where it runs as
    python3 it never saw a worker and said 'nothing seen' while blind. A real child, started through a link NAMED
    `alias`, must be recognised. The premise (what name the system reports) is asserted, and 'python' is the control that
    the old list also passed."""
    link = tmp_path / alias
    # link-target-outside-tmp: the link points at the interpreter FILE, never a folder, so cleanup can only remove the link; it is also removed below
    link.symlink_to(sys.executable)
    child = subprocess.Popen(
        [str(link), "-c", _SLEEP], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        time.sleep(1.0)
        assert psutil.Process(child.pid).name() == alias, (
            "the premise: the system reports the link's name"
        )
        seen = pw._snapshot({}, None)
        assert child.pid in seen and seen[child.pid]["worker"], (
            f"a worker under the name {alias!r} was not recognised"
        )
    finally:
        child.kill()
        child.wait()
        link.unlink()  # remove the link itself, which is all this does: it never touches the file it points at


@pytest.mark.skipif(
    sys.platform == "win32", reason="a zombie (killed, not yet collected) only exists on Unix"
)
def test_a_killed_process_nobody_has_collected_counts_as_gone():
    """The Linux leak: pid_exists calls a zombie alive, so the watcher never noticed its hook was gone and ran on for ever.

    The control is the same call on the same child while it is alive, which must say alive."""
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        time.sleep(0.5)
        assert pw._alive(child.pid), "control: a live child is alive"
        child.kill()
        time.sleep(0.5)  # killed, and nobody has called wait(): it is now a zombie
        assert psutil.pid_exists(child.pid), "the premise: pid_exists still says yes for it"
        assert not pw._alive(child.pid), "a zombie is a hook that has exited"
    finally:
        child.wait()


@pytest.mark.timeout(_TEST_BUDGET)
def test_the_watcher_stops_by_itself_when_its_parent_is_gone(tmp_path):
    """Exits-when-parent-gone: a killed push cannot leave a stale watcher. _run_scenario would time out otherwise."""
    _run_scenario(tmp_path)
