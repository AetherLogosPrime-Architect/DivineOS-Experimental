"""Suites claim memory: two run together when it allows, one waits when it does not."""

from __future__ import annotations

import errno
import os
import subprocess
import sys
import threading
import time

import pytest

from divineos.core import suite_slot
from divineos.core import system_load_check as load

GB = 1024**3


@pytest.fixture(autouse=True)
def _own_slot(tmp_path, monkeypatch):
    monkeypatch.setenv("DIVINEOS_SUITE_SLOT_DIR", str(tmp_path / "slot"))
    monkeypatch.delenv(load.SKIP_ENV_VAR, raising=False)


@pytest.fixture(autouse=True)
def _a_machine_of_a_known_size(monkeypatch):
    """These tests mean a 32 GB machine with 16 cores, wherever they run.

    Aletheia's hold on #922 (2026-12-18): on her box (2 CPUs, 7 GB) four of them failed, because the new fair-share
    ceiling reads the host's TOTAL memory and the tests left it to the host. Pinned here the way the free
    memory and core counts already are, so 'go', 'wait' and '-n auto' mean the same thing anywhere. A test that
    wants a different machine says so itself, as test_waiting_ends_with_a_plain_refusal does."""
    monkeypatch.setattr(
        suite_slot.psutil,
        "virtual_memory",
        lambda: type("vm", (), {"available": 100 * GB, "total": 32 * GB})(),
    )
    monkeypatch.setattr(os, "cpu_count", lambda: 16)


@pytest.fixture
def live_pids():
    """Real running processes, so a claim's owner is alive when the slot checks. Asserted live
    before use: a dead control and a blind reader return the same value."""
    procs = [
        subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]) for _ in range(7)
    ]
    assert all(p.poll() is None for p in procs)
    yield [p.pid for p in procs]
    for p in procs:
        p.kill()
        p.wait()


def test_two_run_together_when_memory_allows(live_pids):
    a = suite_slot.try_claim(live_pids[0], cpus=4, available=100 * GB)
    b = suite_slot.try_claim(live_pids[1], cpus=4, available=100 * GB)
    assert a[0] == "go" and b[0] == "go"


def test_second_waits_when_the_first_has_claimed_what_is_left(live_pids):
    a = suite_slot.try_claim(live_pids[0], cpus=16, available=12 * GB)
    b = suite_slot.try_claim(live_pids[1], cpus=16, available=12 * GB)
    assert a[0] == "go"
    assert b[0] == "wait"
    assert str(live_pids[0]) in b[2]


def test_refused_not_queued_when_nothing_is_running_and_it_still_does_not_fit():
    verdict, flag, _ = suite_slot.try_claim(1, cpus=16, available=1 * GB)
    assert (verdict, flag) == ("refuse", None)


def test_a_claim_stops_counting_after_the_ramp(live_pids):
    t0 = time.time()
    assert suite_slot.try_claim(live_pids[0], cpus=16, available=12 * GB, now=t0)[0] == "go"
    later = t0 + suite_slot.RAMP_SECONDS + 1
    assert suite_slot.try_claim(live_pids[1], cpus=16, available=12 * GB, now=later)[0] == "go"


def test_a_dead_holders_claim_is_dropped():
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    assert suite_slot.try_claim(dead.pid, cpus=16, available=12 * GB)[0] == "go"
    me = suite_slot.try_claim(1, cpus=16, available=12 * GB)
    assert me[0] == "go"


def test_a_claim_older_than_any_suite_lasts_is_dropped_even_if_its_pid_is_alive(live_pids):
    """Windows reuses pids: a live pid with an ancient claim is someone else's process."""
    t0 = time.time()
    assert suite_slot.try_claim(live_pids[0], cpus=16, available=12 * GB, now=t0)[0] == "go"
    much_later = t0 + suite_slot.MAX_CLAIM_AGE_SECONDS + 1
    # Control: the first claim is real and live, and still blocks inside the age limit.
    assert suite_slot.try_claim(live_pids[1], cpus=16, available=12 * GB, now=t0 + 60)[0] == "wait"
    verdict, flag, _ = suite_slot.try_claim(1, cpus=16, available=1 * GB, now=much_later)
    assert (verdict, flag) == ("refuse", None)


def test_waiting_ends_with_a_plain_refusal(live_pids, monkeypatch):
    suite_slot.try_claim(live_pids[0], cpus=16, available=12 * GB)
    monkeypatch.setattr(suite_slot, "MAX_WAIT_SECONDS", 0.2)
    monkeypatch.setattr(
        suite_slot.psutil,
        "virtual_memory",
        lambda: type("vm", (), {"available": 12 * GB, "total": 32 * GB})(),
    )
    flag, reason = suite_slot.claim(live_pids[1], poll=0.05)
    assert flag is None
    assert "waited" in reason


def test_two_never_hold_the_decide_lock_at_once_and_a_slow_holder_is_not_robbed():
    """Aletheia's hold on #686: the old folder-and-age lock let a waiter judge a live holder dead.
    With the operating system's lock no one judges. A holder that stays inside much longer than
    any age rule would have allowed is never entered by another."""
    inside = 0
    worst = 0
    guard = threading.Lock()

    def work(stay: float) -> None:
        nonlocal inside, worst
        with suite_slot._Mutex():
            with guard:
                inside += 1
                worst = max(worst, inside)
            time.sleep(stay)
            with guard:
                inside -= 1

    first = threading.Thread(target=work, args=(1.0,))
    first.start()
    time.sleep(0.2)  # control: the first is inside, so the others must wait on a live holder
    others = [threading.Thread(target=work, args=(0.05,)) for _ in range(5)]
    for t in others:
        t.start()
    for t in [first, *others]:
        t.join()
    assert worst == 1


def test_a_holder_that_dies_frees_the_decide_lock_by_dying(tmp_path):
    code = (
        "import os, sys, time\n"
        "from divineos.core import suite_slot\n"
        "m = suite_slot._Mutex().__enter__()\n"
        "print('held', flush=True)\n"
        "time.sleep(60)\n"
    )
    src = os.path.dirname(os.path.dirname(os.path.dirname(suite_slot.__file__)))
    env = {**os.environ, "DIVINEOS_SUITE_SLOT_DIR": str(tmp_path / "slot"), "PYTHONPATH": src}
    holder = subprocess.Popen(
        [sys.executable, "-c", code], env=env, stdout=subprocess.PIPE, text=True
    )
    assert holder.stdout.readline().strip() == "held"  # control: it really holds it now
    probe = open(tmp_path / "slot" / "decide.flock", "a+b")
    assert not suite_slot._try_lock(probe)
    holder.kill()
    holder.wait()
    deadline = time.time() + 5
    got = False
    while time.time() < deadline and not got:
        got = suite_slot._try_lock(probe)
        time.sleep(0.05)
    probe.close()
    assert got


def test_a_lock_failure_that_waiting_cannot_cure_surfaces_and_leaks_no_handle(monkeypatch):
    seen = []

    def cannot_be_cured(fh):
        seen.append(fh)
        raise PermissionError(errno.EPERM, "read-only folder")

    monkeypatch.setattr(suite_slot, "_try_lock", cannot_be_cured)
    with pytest.raises(PermissionError):
        suite_slot._Mutex().__enter__()
    assert len(seen) == 1, "control: the mutex did try the lock on a file it had opened"
    assert seen[0].closed


def _workers_of(flag):
    return int(flag.split()[1])


def test_a_lone_run_still_gets_only_its_fair_share_by_default(live_pids):
    """Dad, 2026-12-12: share by default. The ceiling applies even when no other run is present, because solo
    is something we DECLARE and not an absence; otherwise the first run takes everything free (20.9 GB of
    31 on a quiet machine) and a second seat that starts ten minutes later cannot start."""
    verdict, flag, _ = suite_slot.try_claim(
        live_pids[0], cpus=16, available=100 * GB, total=32 * GB
    )
    assert verdict == "go"
    assert _workers_of(flag) == int(32 * GB * load.FAIR_SHARE_FRACTION) // load.WORKER_MEMORY_BYTES


def test_two_runs_each_stay_at_or_under_the_ceiling_and_fit_together(live_pids):
    free = 28 * GB
    a = suite_slot.try_claim(live_pids[0], cpus=16, available=free, total=32 * GB)
    b = suite_slot.try_claim(live_pids[1], cpus=16, available=free, total=32 * GB)
    assert a[0] == "go" and b[0] == "go"
    ceiling = int(32 * GB * load.FAIR_SHARE_FRACTION) // load.WORKER_MEMORY_BYTES
    assert _workers_of(a[1]) <= ceiling and _workers_of(b[1]) <= ceiling
    claimed = (_workers_of(a[1]) + _workers_of(b[1])) * load.WORKER_MEMORY_BYTES
    assert claimed <= free


def test_the_ceiling_never_raises_what_memory_already_limits(live_pids):
    """A small amount free still sizes the run down, as before: the ceiling only ever lowers demand."""
    verdict, flag, _ = suite_slot.try_claim(live_pids[0], cpus=16, available=6 * GB, total=32 * GB)
    assert verdict == "go"
    assert _workers_of(flag) == (6 * GB - load.RESERVE_BYTES) // load.WORKER_MEMORY_BYTES


def test_when_the_ceiling_is_what_limits_a_run_the_reason_says_so(live_pids):
    """Hawking, walk-e02fe7d5f2a5: a seat reading "memory-scaled" when the real cause is the fair share
    learns the wrong thing about why its run is slower, and the cause is what a tuner needs."""
    _, flag, reason = suite_slot.try_claim(live_pids[0], cpus=16, available=100 * GB, total=32 * GB)
    assert "fair share" in reason
    assert "memory-scaled" not in reason


def test_a_small_machine_still_gets_one_worker_never_zero_and_never_a_refusal():
    """Knuth: at the boundary where the fair share rounds down to nothing, the run is still sized to
    one worker. The ceiling only ever lowers demand; it never refuses a run memory would allow."""
    assert load.recommended_workers(20 * GB, 16, total_bytes=2 * GB) == 1
    flag, _ = load.flag_for_available(20 * GB, 16, total=2 * GB)
    assert flag == "-n 1"


def test_the_real_memory_reading_path_applies_the_ceiling_too(monkeypatch):
    """Feathers: the older fakes give a machine so large the ceiling never binds on this path, so
    without this nothing would notice if the reading stopped handing the machine's total across."""
    monkeypatch.delenv(load.SKIP_ENV_VAR, raising=False)
    monkeypatch.setattr(load.os, "cpu_count", lambda: 16)
    monkeypatch.setattr(
        load.psutil,
        "virtual_memory",
        lambda: type("vm", (), {"available": 100 * GB, "total": 32 * GB})(),
    )
    flag, reason = load.pytest_parallel_flag("suite")
    assert flag == f"-n {int(32 * GB * load.FAIR_SHARE_FRACTION) // load.WORKER_MEMORY_BYTES}"
    assert "fair share" in reason


def test_an_unknown_total_applies_no_ceiling_and_changes_nothing_for_old_callers():
    assert load.recommended_workers(100 * GB, 16) == 16
    assert load.recommended_workers(100 * GB, 16, total_bytes=None) == 16


def test_release_frees_the_memory_for_the_next(live_pids):
    suite_slot.try_claim(live_pids[0], cpus=16, available=12 * GB)
    suite_slot.release(live_pids[0])
    assert suite_slot.try_claim(live_pids[1], cpus=16, available=12 * GB)[0] == "go"


def test_seven_arrive_at_once_and_the_claims_fit_what_was_free(live_pids):
    """The crash shape. With 12 GB free only one 16-core suite fits, so exactly one gets in."""
    results: list[str] = []
    lock = threading.Lock()
    start = threading.Barrier(7)

    def go(pid: int) -> None:
        start.wait()
        got = suite_slot.try_claim(pid, cpus=16, available=12 * GB)[0]
        with lock:
            results.append(got)

    threads = [threading.Thread(target=go, args=(p,)) for p in live_pids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == ["go"] + ["wait"] * 6
