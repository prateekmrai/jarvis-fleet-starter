"""Watchdog restart-breaker + singleton logic (guide §10)."""
import watchdog as wd


def test_breaker_trips_after_too_many_restarts():
    b = wd.RestartBreaker(max_restarts=2, window_seconds=60)
    # 2 restarts inside the window are tolerated; the 3rd trips it.
    assert b.record_restart(at=0) is False
    assert b.record_restart(at=1) is False
    assert b.record_restart(at=2) is True
    assert b.tripped is True


def test_breaker_does_not_trip_when_spread_out():
    b = wd.RestartBreaker(max_restarts=2, window_seconds=60)
    # Restarts far apart fall outside the trailing window -> no storm.
    assert b.record_restart(at=0) is False
    assert b.record_restart(at=100) is False
    assert b.record_restart(at=200) is False
    assert b.tripped is False


def test_singleton_lock_refuses_second_copy():
    a = wd.SingletonLock(59321)
    b = wd.SingletonLock(59321)
    try:
        assert a.acquire() is True     # first copy wins
        assert b.acquire() is False    # second copy is refused
    finally:
        a.release()
        b.release()


def test_bind_test_reports_free_port_as_dead():
    # A port nobody holds must read as 'not alive' (bind would succeed).
    assert wd.is_alive(59322) is False


def test_supervise_gives_up_when_breaker_tripped():
    b = wd.RestartBreaker(max_restarts=1, window_seconds=60)
    calls = {"n": 0}
    # dead port -> daemon always 'gone'; drive supervise until it gives up.
    outcomes = [wd.supervise("d", 59323, b, lambda: calls.__setitem__("n", calls["n"] + 1), at=i)
                for i in range(5)]
    assert "given_up" in outcomes
