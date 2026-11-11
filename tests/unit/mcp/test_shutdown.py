"""Ordered shutdown of the stdio server: no abort, no lost response
(PK-MCP-043; returned by integration after loop 1)."""

from __future__ import annotations

import json
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from fakes import FakeTimer
from fakes.context import services
from fakes.gitrepo import git
from fakes.mcpclient import Client, environment, write_repo
from processkit.mcp import jsonrpc
from processkit.mcp.framing import LineWriter
from processkit.mcp.jsonrpc import Message
from processkit.mcp.scheduler import Scheduler

S = services()
REQUESTS = 5


def session_bytes() -> bytes:
    messages = [
        {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}
    ]
    messages += [
        {
            "jsonrpc": "2.0",
            "id": index,
            "method": "tools/call",
            "params": {
                "name": "get_context",
                "arguments": {"task": f"triage ticket w{index}", "level": 1},
            },
        }
        for index in range(1, REQUESTS + 1)
    ]
    return "".join(json.dumps(m) + "\n" for m in messages).encode()


@pytest.fixture()
def governed(repo: Path) -> Path:
    write_repo(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    return repo


def test_a_response_is_written_before_the_scheduler_is_idle() -> None:
    seen: list[bool] = []
    holder: dict[str, Scheduler] = {}
    release = threading.Event()

    def write(raw: bytes) -> None:
        assert release.wait(10)
        seen.append(holder["s"].wait(0))

    def execute(message: Message, token) -> bytes:
        return jsonrpc.encode(jsonrpc.result_response(message.id, {}))

    scheduler = Scheduler(
        execute=execute,
        write=write,
        error=lambda i, c, d: b"{}",
        make=S.catalog.make,
        timer=FakeTimer(),
        max_concurrent=4,
        timeout_seconds=30,
    )
    holder["s"] = scheduler
    for index in range(3):
        scheduler.submit(Message("request", "ping", None, index))
    assert scheduler.wait(0.2) is False
    release.set()
    assert scheduler.wait(10) is True
    assert seen == [False, False, False]
    assert scheduler.join(5) is True


def test_stop_cancels_running_requests_and_silences_them() -> None:
    gate = threading.Event()
    written: list[bytes] = []
    tokens = []

    def execute(message: Message, token) -> bytes:
        tokens.append(token)
        gate.wait(10)
        return b"late"

    scheduler = Scheduler(
        execute=execute,
        write=written.append,
        error=lambda i, c, d: b"{}",
        make=S.catalog.make,
        timer=FakeTimer(),
        max_concurrent=4,
        timeout_seconds=30,
    )
    scheduler.submit(Message("request", "x", None, 1))
    deadline = time.monotonic() + 5
    while not tokens and time.monotonic() < deadline:
        time.sleep(0.005)
    scheduler.stop()
    assert tokens[0].requested() is not None
    assert scheduler.join(0.05) is False
    gate.set()
    assert scheduler.join(5) is True and written == []
    scheduler.submit(Message("request", "x", None, 2))
    assert scheduler.join(5) is True and written == []
    writer_out = []

    class Stream:
        def write(self, data: bytes) -> None:
            writer_out.append(data)

        def flush(self) -> None:
            pass

    writer = LineWriter(Stream())
    writer.write(b"a")
    writer.close()
    writer.write(b"b")
    assert writer_out == [b"a\n"]


def one_session(governed: Path, _: int) -> tuple[int, int, str]:
    done = subprocess.run(
        [sys.executable, "-m", "processkit", "mcp", "serve", "--stdio"],
        cwd=governed,
        input=session_bytes(),
        capture_output=True,
        env=environment(),
        timeout=120,
    )
    lines = done.stdout.splitlines()
    for line in lines:
        json.loads(line)
    return done.returncode, len(lines), done.stderr.decode()


@pytest.mark.req("PK-MCP-043")
def test_many_sessions_closed_with_requests_in_flight(governed: Path) -> None:
    """End of input right after the requests were sent: every admitted
    request is answered, then the server exits with code 0."""
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda i: one_session(governed, i), range(48)))
    for code, lines, err in results:
        assert code == 0, err[-600:]
        assert lines == REQUESTS + 1
        assert err == ""


def one_signal(governed: Path, number: int) -> tuple[int, str, bytes]:
    made = Client(governed, "--stdio")
    try:
        made.initialize()
        made.send(session_bytes().split(b"\n", 1)[1].rstrip(b"\n"))
        made.process.send_signal(number)
        code = made.process.wait(60)
        assert made.process.stdout and made.process.stderr
        rest = made.process.stdout.read()
        err = made.process.stderr.read().decode()
    finally:
        made.kill()
    return code, err, rest


@pytest.mark.req("PK-MCP-043")
def test_many_sessions_ended_by_a_signal(governed: Path) -> None:
    """SIGTERM and SIGINT with requests in flight: exit 143 or 130 (the
    cli@v1 exit codes), complete lines only, no abort, no traceback."""
    numbers = [signal.SIGTERM, signal.SIGINT] * 12
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda n: one_signal(governed, n), numbers))
    for number, (code, err, rest) in zip(numbers, results, strict=True):
        assert code == (143 if number == signal.SIGTERM else 130), err[-600:]
        assert "Fatal" not in err and "Traceback" not in err
        assert rest == b"" or rest.endswith(b"\n")
        for line in rest.splitlines():
            json.loads(line)


def test_a_signal_during_submit_does_not_break_the_shutdown(
    monkeypatch,
) -> None:
    """A thread that was registered but never started (the signal
    raised inside ``submit``) is skipped when the threads are joined."""
    scheduler = Scheduler(
        execute=lambda message, token: b"{}",
        write=lambda raw: None,
        error=lambda i, c, d: b"{}",
        make=S.catalog.make,
        timer=FakeTimer(),
        max_concurrent=4,
        timeout_seconds=30,
    )

    def interrupted(self) -> None:
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(threading.Thread, "start", interrupted)
        with pytest.raises(KeyboardInterrupt):
            scheduler.submit(Message("request", "x", None, 1))
    scheduler.stop()
    assert scheduler.join(1) is True
