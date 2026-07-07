"""
watchdog.py — the always-on resilience layer (guide §10).

Three lessons that only reveal themselves after something breaks, each a small
piece of code:

  1. BIND-TEST liveness, not connect-test. A hung process still accepts
     connections, so a connect-test reports zombies as healthy. Try to *bind*
     the daemon's port: if the bind succeeds, nothing is holding it -> the
     daemon is genuinely gone. If the bind fails, the daemon is really there.

  2. RESTART-BREAKER. If a daemon has been restarted more than N times in a
     short window, stop restarting and raise an alarm. Otherwise a crash-on-
     startup becomes a restart storm that pins the machine and fixes nothing.

  3. SINGLETON LOCK. On startup a daemon grabs an exclusive hold on its port so
     a second copy can't run. On Windows the default socket options can let a
     second bind succeed on a held port — so we must NOT set SO_REUSEADDR, or
     the lock silently isn't exclusive.

This file is a self-contained DEMO: it simulates a dead daemon and shows the
breaker tripping, without needing real long-running processes.
"""
from __future__ import annotations

import socket
import time
from collections import deque

from notify import notify


# --- 1. Bind-test liveness ---------------------------------------------------

def port_is_held(port: str | int, host: str = "127.0.0.1") -> bool:
    """True if something already holds `port` (i.e. the daemon is alive).

    We ask the question we actually care about — 'is the owner holding the
    port?' — by trying to bind it ourselves. Success binding == nobody home.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # IMPORTANT: do NOT set SO_REUSEADDR here. On Windows that would let this
    # bind succeed on a port another process already holds, defeating both the
    # liveness check and the singleton lock (guide §10 gotcha).
    try:
        s.bind((host, int(port)))
    except OSError:
        return True   # bind failed -> port is taken -> daemon is alive
    else:
        return False  # bind succeeded -> nothing holding it -> daemon is gone
    finally:
        s.close()


def is_alive(port: str | int) -> bool:
    """Liveness = the daemon is holding its port."""
    return port_is_held(port)


# --- 3. Singleton lock -------------------------------------------------------

class SingletonLock:
    """Hold a port exclusively so a second copy of a daemon can't start.

    Usage:
        lock = SingletonLock(8900)
        if not lock.acquire():
            sys.exit("already running")   # another copy holds the port
    """

    def __init__(self, port: int, host: str = "127.0.0.1"):
        self.port = port
        self.host = host
        self._sock: socket.socket | None = None

    def acquire(self) -> bool:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Again: no SO_REUSEADDR, so this bind is genuinely exclusive.
        try:
            s.bind((self.host, self.port))
        except OSError:
            s.close()
            return False   # someone else already holds it -> we're the 2nd copy
        self._sock = s
        return True

    def release(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None


# --- 2. Restart-breaker ------------------------------------------------------

class RestartBreaker:
    """Stop restarting after too many failures in a window; escalate instead.

    'More than N restarts in W seconds means this isn't a blip, it's broken.'
    The breaker converts an infinite loop into a single clear signal.
    """

    def __init__(self, max_restarts: int = 2, window_seconds: float = 15 * 60):
        self.max_restarts = max_restarts
        self.window = window_seconds
        self._events: deque[float] = deque()
        self.tripped = False

    def record_restart(self, *, at: float | None = None) -> bool:
        """Record a restart. Returns True if the breaker is now TRIPPED.

        Trips when the count within the trailing window exceeds max_restarts.
        """
        at = time.time() if at is None else at
        self._events.append(at)
        # Drop events older than the window.
        while self._events and at - self._events[0] > self.window:
            self._events.popleft()
        if len(self._events) > self.max_restarts:
            self.tripped = True
        return self.tripped


def supervise(name: str, port: int, breaker: RestartBreaker, restart_fn, *, at=None) -> str:
    """One watchdog tick: if the daemon is dead, restart it — unless the breaker
    has tripped, in which case alarm and stop trying."""
    if is_alive(port):
        return "healthy"
    if breaker.tripped:
        notify(f"BREAKER: {name} keeps dying — stopped restarting, needs a human")
        return "given_up"
    tripped = breaker.record_restart(at=at)
    if tripped:
        notify(f"BREAKER: {name} restarted too many times — escalating")
        return "given_up"
    restart_fn()
    return "restarted"


# --- Self-contained demo -----------------------------------------------------

def demo() -> dict:
    """Simulate a daemon that crashes on startup every time, and watch the
    breaker convert the restart storm into one alarm.

    We use a free port that nothing holds, so `is_alive` always reports 'dead',
    standing in for a daemon that never manages to stay up.
    """
    from common import configure_utf8_stdout

    configure_utf8_stdout()

    dead_port = 59999  # nothing binds this in the demo -> always 'dead'
    breaker = RestartBreaker(max_restarts=2, window_seconds=60)
    restarts = {"count": 0}

    def fake_restart():
        restarts["count"] += 1
        print(f"  watchdog: restarting fake-daemon (attempt {restarts['count']})")

    outcomes = []
    base = time.time()
    for i in range(6):
        outcome = supervise("fake-daemon", dead_port, breaker, fake_restart, at=base + i)
        outcomes.append(outcome)
        print(f"  tick {i}: {outcome}")
        if outcome == "given_up":
            break

    # Show the singleton lock working: first acquire wins, second is refused.
    lock_a = SingletonLock(59998)
    lock_b = SingletonLock(59998)
    first = lock_a.acquire()
    second = lock_b.acquire()
    print(f"  singleton: first copy acquired={first}, second copy acquired={second}")
    lock_a.release()

    return {"outcomes": outcomes, "restarts": restarts["count"], "breaker_tripped": breaker.tripped,
            "singleton_first": first, "singleton_second": second}


if __name__ == "__main__":
    demo()
