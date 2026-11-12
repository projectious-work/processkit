"""Stage timers for one processkit server process: where the time of
a request goes (PK1-P8 plan review, finding 10).

    python tools/perf/stages.py --out FILE -- ARGS

Runs ``processkit ARGS`` in this interpreter after it wrapped the
functions of ``STAGES``, and writes one JSON document to FILE at the
end. Per stage it counts the calls and adds up wall-clock time and
CPU time of the calling thread (``time.thread_time``), both
inclusive (with the stages called from it) and exclusive (without
them). The stages of one thread nest, so the exclusive times of a
thread add up to its outermost stages.

The cost is two clock readings and one lock per wrapped call, about
a microsecond; a request passes about twenty wrapped calls. No
function inside a loop over items or records is wrapped. A sampling
profiler inside the process was tried first and rejected: its thread
gets the interpreter lock mostly where another thread gives it up,
that is in system calls, so it charged the time of the Python code
between two system calls to the system call that followed.

``stdio`` in ARGS measures the stdio server with the same stages.
"""

from __future__ import annotations

import importlib
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any

IDLE = "idle"
# (stage, module, attribute path). A stage that waits for a peer or
# for another thread is marked ``idle`` in its name.
STAGES: tuple[tuple[str, str, str], ...] = (
    ("tls handshake", "processkit.server.tls", "accept"),
    (
        "idle: wait for the next request head",
        "processkit.server.http11",
        "_Session.read_head",
    ),
    (
        "pipeline: checks, routing, limits",
        "processkit.server.pipeline",
        "Pipeline._handle",
    ),
    ("authentication", "processkit.server.auth.chain", "authenticate"),
    ("read request body", "processkit.server.http11", "_Session.read_body"),
    (
        "json-rpc: parse request",
        "processkit.mcp.endpoint",
        "McpEndpoint.receive",
    ),
    (
        "idle: connection thread waits for the worker",
        "processkit.server.listener",
        "ThreadRunner.run",
    ),
    (
        "json-rpc: dispatch and encode answer",
        "processkit.mcp.endpoint",
        "McpEndpoint.execute",
    ),
    (
        "session: start of request",
        "processkit.core.serving.session",
        "ServingSession.request",
    ),
    (
        "change check: stat of watched paths",
        "processkit.core.serving.snapshot",
        "SnapshotManager.current",
    ),
    (
        "load: read and validate the repository",
        "processkit.core.serving.snapshot",
        "SnapshotManager._read",
    ),
    (
        "access set computation",
        "processkit.adapters.access_rules",
        "RuleAccess.access_set",
    ),
    (
        "access set computation (local principal)",
        "processkit.adapters.access_local",
        "LocalAccess.access_set",
    ),
    (
        "tool call: argument check and the rest",
        "processkit.core.operations.serve",
        "ServingBackend.call",
    ),
    (
        "view: look up, or build on a miss",
        "processkit.core.operations.get_context",
        "open_snapshot",
    ),
    (
        "kind tables of the principal",
        "processkit.core.operations.get_context",
        "tables",
    ),
    ("cache key", "processkit.core.serving.listing", "cache_key"),
    (
        "decisions: note every candidate item",
        "processkit.core.operations.get_context",
        "decide_candidates",
    ),
    (
        "result cache lookup; assembly on a miss",
        "processkit.core.operations.get_context",
        "cached",
    ),
    (
        "decision records: build",
        "processkit.core.access.records",
        "Recorder.records",
    ),
    (
        "decision records: serialize and write",
        "processkit.adapters.log_sinks",
        "AuditSink.write",
    ),
    ("log record: emit", "processkit.adapters.log_sinks", "LockedSink.emit"),
    (
        "mcp result: text and structured content",
        "processkit.mcp.handlers",
        "Handlers.tools_call",
    ),
    (
        "write response: http and tls",
        "processkit.server.http11",
        "_Session.write",
    ),
)


class Timers:
    """Inclusive and exclusive wall and CPU time per stage."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._local = threading.local()
        self.totals: dict[str, list[float]] = {}

    def wrap(self, name: str, function: Any) -> Any:
        totals = self.totals.setdefault(name, [0, 0.0, 0.0, 0.0, 0.0])
        local = self._local
        lock = self._lock
        wall = time.perf_counter
        cpu = time.thread_time

        def timed(*args: Any, **kwargs: Any) -> Any:
            stack = getattr(local, "stack", None)
            if stack is None:
                stack = local.stack = []
            # [wall at entry, cpu at entry, wall of children, cpu of
            # children]
            frame = [wall(), cpu(), 0.0, 0.0]
            stack.append(frame)
            try:
                return function(*args, **kwargs)
            finally:
                took = wall() - frame[0]
                used = cpu() - frame[1]
                stack.pop()
                if stack:
                    stack[-1][2] += took
                    stack[-1][3] += used
                with lock:
                    totals[0] += 1
                    totals[1] += took
                    totals[2] += used
                    totals[3] += took - frame[2]
                    totals[4] += used - frame[3]

        timed.__wrapped__ = function  # type: ignore[attr-defined]
        return timed

    def install(self, stages=STAGES) -> list[str]:
        """Wrap every stage; returns the stages that were not found."""
        missing = []
        for name, module, path in stages:
            try:
                owner: Any = importlib.import_module(module)
                *parents, last = path.split(".")
                for part in parents:
                    owner = getattr(owner, part)
                function = getattr(owner, last)
            except (ImportError, AttributeError):
                missing.append(name)
                continue
            setattr(owner, last, self.wrap(name, function))
        return missing

    def record(self) -> dict[str, dict[str, float]]:
        with self._lock:
            return {
                name: {
                    "calls": int(found[0]),
                    "inclusiveWallMs": round(found[1] * 1000, 3),
                    "inclusiveCpuMs": round(found[2] * 1000, 3),
                    "exclusiveWallMs": round(found[3] * 1000, 3),
                    "exclusiveCpuMs": round(found[4] * 1000, 3),
                }
                for name, found in self.totals.items()
                if found[0]
            }


def per_request(record: dict[str, dict[str, float]], requests: int) -> list:
    """Rows of the stages, per request, largest exclusive CPU first."""
    rows = []
    for name, found in record.items():
        rows.append(
            {
                "stage": name,
                "callsPerRequest": round(found["calls"] / requests, 2),
                "exclusiveCpuMs": round(found["exclusiveCpuMs"] / requests, 3),
                "exclusiveWallMs": round(
                    found["exclusiveWallMs"] / requests, 3
                ),
                "inclusiveWallMs": round(
                    found["inclusiveWallMs"] / requests, 3
                ),
            }
        )
    rows.sort(key=lambda row: -row["exclusiveCpuMs"])
    return rows


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if "--out" not in args or "--" not in args:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(args[args.index("--out") + 1])
    timers = Timers()
    missing = timers.install()
    from processkit.__main__ import main as run

    try:
        return run(args[args.index("--") + 1 :])
    finally:
        document = {"missing": missing, "stages": timers.record()}
        out.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
