"""Access limits (WP5-06; PK-ACC-033, PK-ACC-051; baseline N-14;
review F-14)."""

from __future__ import annotations

import threading

import pytest

from fakes import FakeTimer
from processkit.server.limits import Limiter, Over, Ticket

A = ("oidc", "alice")
B = ("x509", "ci-bot")


def limiter(timer, rate=5, concurrent=8, server=8, active=64) -> Limiter:
    return Limiter(
        timer,
        principal_rate=rate,
        principal_concurrent=concurrent,
        server_rate=server,
        server_concurrent=active,
    )


def served(limits: Limiter, identity) -> Ticket | Over:
    found = limits.admit(identity)
    if isinstance(found, Ticket):
        limits.release(found)
    return found


@pytest.mark.req("PK-ACC-051", "PK-ACC-033")
def test_journey_11_rates() -> None:
    timer = FakeTimer(100.0)
    limits = limiter(timer)
    codes = []
    for _ in range(7):
        timer.now += 1
        found = served(limits, A)
        codes.append(found.code if isinstance(found, Over) else "ok")
    assert codes == ["ok"] * 5 + ["access.principal-limit"] * 2
    # The 6th request came 5 s after the 1st: 55 s until it leaves.
    assert limits.admit(A) == Over("access.principal-limit", 54)
    for _ in range(2):
        assert isinstance(served(limits, B), Ticket)
    # The server has accepted 7 requests: one more, then the limit.
    assert isinstance(served(limits, B), Ticket)
    found = served(limits, B)
    assert isinstance(found, Over) and found.code == "access.server-limit"
    assert found.retry_after >= 1
    # A rejected request counted nowhere: B still has two of five left
    # once the server window moves on.
    timer.now += 60
    for _ in range(5):
        assert isinstance(served(limits, A), Ticket)
    assert isinstance(served(limits, A), Over)


@pytest.mark.req("PK-ACC-051")
def test_the_window_slides_and_retry_after_is_whole_seconds() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=2, server=100)
    assert isinstance(served(limits, A), Ticket)
    timer.now = 10.5
    assert isinstance(served(limits, A), Ticket)
    timer.now = 20.0
    assert limits.admit(A) == Over("access.principal-limit", 40)
    timer.now = 59.9
    assert limits.admit(A) == Over("access.principal-limit", 1)
    timer.now = 60.0
    assert isinstance(served(limits, A), Ticket)
    assert limits.admit(A) == Over("access.principal-limit", 11)
    timer.now = 70.5
    assert isinstance(served(limits, A), Ticket)


@pytest.mark.req("PK-ACC-051")
def test_a_rejected_request_counts_against_no_limit() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=1, server=2)
    assert isinstance(served(limits, A), Ticket)
    for _ in range(10):
        assert isinstance(served(limits, A), Over)
    # Ten rejections of A did not use up the server window.
    assert isinstance(served(limits, B), Ticket)
    found = served(limits, ("oidc", "carol"))
    assert isinstance(found, Over) and found.code == "access.server-limit"
    # ... and the server rejections did not count for carol.
    timer.now = 61
    assert isinstance(served(limits, ("oidc", "carol")), Ticket)


@pytest.mark.req("PK-ACC-051")
def test_the_principal_limit_is_reported_before_the_server_limit() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=1, server=1)
    assert isinstance(served(limits, A), Ticket)
    assert limits.admit(A).code == "access.principal-limit"
    assert limits.admit(B).code == "access.server-limit"


@pytest.mark.req("PK-ACC-051", "PK-ACC-033")
def test_concurrency_per_principal_and_release_on_every_path() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=100, concurrent=1, server=100)
    first = limits.admit(A)
    assert isinstance(first, Ticket)
    assert limits.admit(A) == Over("access.principal-limit", 1)
    assert isinstance(limits.admit(B), Ticket)
    limits.release(first)
    limits.release(first)  # idempotent
    second = limits.admit(A)
    assert isinstance(second, Ticket)
    assert limits.active == 2
    limits.release(second)
    assert limits.active == 1


@pytest.mark.req("PK-MCP-040", "PK-MCP-071")
def test_the_server_concurrency_comes_last_and_counts_nothing() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=2, concurrent=2, server=100, active=1)
    held = limits.admit(B)
    assert isinstance(held, Ticket)
    for _ in range(5):
        assert limits.admit(A) == Over(
            "mcp-context-serving.concurrency-limit", 1
        )
    limits.release(held)
    assert isinstance(served(limits, A), Ticket)
    assert isinstance(served(limits, A), Ticket)
    assert limits.admit(A).code == "access.principal-limit"


@pytest.mark.req("PK-ACC-051")
def test_a_dry_admission_and_a_refund_count_nothing() -> None:
    """Review F-14: a request rejected with an HTTP 4xx before the
    endpoint runs leaves the windows."""
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=1, server=1)
    for _ in range(3):
        dry = limits.admit(A, count=False)
        assert isinstance(dry, Ticket)
        limits.release(dry)
    assert limits.active == 0
    ticket = limits.admit(A)
    assert isinstance(ticket, Ticket)
    limits.refund(ticket)
    limits.refund(ticket)
    limits.release(ticket)
    assert isinstance(served(limits, A), Ticket)
    assert isinstance(served(limits, A), Over)


@pytest.mark.req("PK-ACC-051")
def test_identity_is_authenticator_and_user() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=1, server=100)
    assert isinstance(served(limits, ("oidc", "alice")), Ticket)
    assert isinstance(served(limits, ("x509", "alice")), Ticket)
    assert isinstance(served(limits, ("oidc", "alice")), Over)
    anonymous = ("anonymous", "system:anonymous")
    assert isinstance(served(limits, anonymous), Ticket)
    assert isinstance(served(limits, anonymous), Over)


@pytest.mark.req("PK-ACC-033")
def test_idle_entries_are_dropped() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=5, server=100000)
    for index in range(500):
        assert isinstance(served(limits, ("oidc", f"user-{index}")), Ticket)
    assert limits.principals == 500
    timer.now = 200.0
    assert isinstance(served(limits, A), Ticket)
    assert limits.principals == 1


@pytest.mark.req("PK-ACC-051", "PK-MCP-041")
def test_sixteen_threads_never_admit_more_than_the_limit() -> None:
    timer = FakeTimer(0.0)
    limits = limiter(timer, rate=40, concurrent=3, server=10000)
    admitted = []
    peak = [0]
    running = [0]
    guard = threading.Lock()

    def work() -> None:
        for _ in range(50):
            found = limits.admit(A)
            if isinstance(found, Ticket):
                with guard:
                    running[0] += 1
                    peak[0] = max(peak[0], running[0])
                    admitted.append(found)
                with guard:
                    running[0] -= 1
                limits.release(found)

    threads = [threading.Thread(target=work) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(admitted) == 40
    assert peak[0] <= 3
    assert limits.active == 0
