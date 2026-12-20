"""Measurement of PK-PERF-001 and PK-PERF-002 over stdio with the
real server process, by ``performance.method`` of
``mcp-context-serving@v1`` (``interfaces.yaml``). Not a gate: the
objectives hold for the reference host of the method only.

    uv run python tools/perf/mcp_smoke.py [--seed N] [--upstreams 0|2]
        [--samples N] [--runs N] [--repeat N] [--directory DIR]
        [--stages FILE] [--cmd PROGRAM]

From the method: the corpus of ``tools/perf/corpus.py`` (500 items;
``--upstreams 2`` splits it over the repository and two locked,
fetched upstreams); start-up is the time from process start to the
``initialize`` result with instructions, one discarded run, then the
median of ``--runs`` (10) runs; cached is the p95 of ``--samples``
(200) identical ``get_context`` calls after one warm-up call;
uncached is the p95 of ``--samples`` calls with distinct ``task``
values.

Choices where the method is silent: the percentile is nearest-rank;
``get_context`` is called with ``task`` only (level 0 by default);
each class is measured in the server process that also served the
warm-up call; standard error of the server goes to the null device;
the measurement starts ``corpus.SETTLE`` seconds after the corpus was
written, because the server reads the repository again on every
request while a watched file is younger than two seconds;
``--repeat`` (1) repeats the whole measurement on the same corpus
with new server processes and reports median, minimum, and maximum
over the repetitions. ``--stages FILE`` runs the server of the
cached and uncached calls under ``tools/perf/stages.py`` and writes
its stage timers to FILE. ``--cmd`` names the program under test (for
example the ``processkit`` of an installed wheel); the default is
this source tree with the running interpreter.

Prints one JSON document with host, operating system, Python,
filesystem, seed, corpus digest, sample counts, p50, p95, and
maximum in milliseconds.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.perf import corpus, stats  # noqa: E402

TASK = "release ticket"
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 0,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-11-25",
        "capabilities": {},
        "clientInfo": {"name": "perf", "version": "0"},
    },
}


def _start(
    root: Path, cmd: Sequence[str] | None, stages: Path | None = None
) -> subprocess.Popen:
    command, env = corpus.program(cmd)
    if stages is not None:
        if cmd:
            raise ValueError("--stages needs the source tree")
        wrapper = str(REPO / "tools" / "perf" / "stages.py")
        command = [sys.executable, wrapper, "--out", str(stages), "--"]
    return subprocess.Popen(
        [*command, "mcp", "serve", "--stdio"],
        cwd=root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=env,
    )


def _exchange(process: subprocess.Popen, message: dict) -> dict:
    assert process.stdin and process.stdout
    process.stdin.write(json.dumps(message).encode() + b"\n")
    process.stdin.flush()
    return json.loads(process.stdout.readline())


def _stop(process: subprocess.Popen) -> None:
    assert process.stdin
    process.stdin.close()
    process.wait(60)
    if process.stdout:
        process.stdout.close()


def call(
    process: subprocess.Popen, serial: int, arguments: dict
) -> tuple[float, dict]:
    """One ``get_context`` call: milliseconds and the result."""
    message = {
        "jsonrpc": "2.0",
        "id": serial,
        "method": "tools/call",
        "params": {"name": "get_context", "arguments": arguments},
    }
    began = time.perf_counter()
    reply = _exchange(process, message)
    elapsed = (time.perf_counter() - began) * 1000
    assert reply["result"]["isError"] is False, reply
    return elapsed, reply["result"]


def startup(root: Path, cmd: Sequence[str] | None) -> tuple[float, int]:
    """Milliseconds from process start to the ``initialize`` result,
    and the size of its instructions in bytes."""
    began = time.perf_counter()
    process = _start(root, cmd)
    reply = _exchange(process, INITIALIZE)
    elapsed = (time.perf_counter() - began) * 1000
    instructions = reply["result"]["instructions"]
    assert instructions, reply
    _stop(process)
    return elapsed, len(instructions.encode())


def one_run(
    root: Path,
    samples: int,
    runs: int,
    cmd: Sequence[str] | None,
    stages: Path | None = None,
) -> dict:
    """One measurement by the method on the corpus in ``root``."""
    timings = [startup(root, cmd) for _ in range(runs + 1)]
    process = _start(root, cmd, stages)
    _exchange(process, INITIALIZE)
    first, _ = call(process, 1, {"task": TASK})
    cached = [call(process, 2, {"task": TASK})[0] for _ in range(samples)]
    uncached = []
    result: dict = {}
    for index in range(samples):
        elapsed, result = call(process, 3, {"task": f"{TASK} w{index}"})
        uncached.append(elapsed)
    data = result["structuredContent"]["data"]
    _, level_1 = call(process, 4, {"task": TASK, "level": 1})
    _stop(process)
    return {
        "briefingBytes": timings[-1][1],
        "discardedStartupMs": round(timings[0][0], 2),
        "warmupCallMs": round(first, 2),
        "contextItems": len(data.get("items", ())),
        "level0ResultBytes": len(result["content"][0]["text"]),
        "level1ResultBytes": len(level_1["content"][0]["text"]),
        "startupMs": stats.summary([one[0] for one in timings[1:]]),
        "cachedMs": stats.summary(cached),
        "uncachedMs": stats.summary(uncached),
    }


def measure(
    seed: int = 1,
    samples: int = 200,
    runs: int = 10,
    upstreams: int = 0,
    repeat: int = 1,
    directory: Path | None = None,
    cmd: Sequence[str] | None = None,
    stages: Path | None = None,
) -> dict:
    with tempfile.TemporaryDirectory(
        prefix="pk-perf-stdio-", dir=directory
    ) as work:
        built = corpus.build(Path(work), seed, upstreams, cmd)
        root = Path(built["root"])
        host = stats.host(root)
        time.sleep(corpus.SETTLE)
        done = [
            one_run(root, samples, runs, cmd, stages) for _ in range(repeat)
        ]
    return {
        "host": host,
        "program": list(cmd) if cmd else "source tree",
        "seed": seed,
        "corpusDigest": built["corpusDigest"],
        "items": sum(corpus.COUNTS.values()),
        "upstreams": upstreams,
        "lock": built["lock"],
        "parameters": {
            "startupRuns": runs,
            "startupDiscarded": 1,
            "samples": samples,
            "warmupCalls": 1,
            "settleSeconds": corpus.SETTLE,
            "percentile": "nearest-rank",
            "repeat": repeat,
        },
        "runs": done,
        "overRuns": stats.over_runs(
            done, ("startupMs", "cachedMs", "uncachedMs")
        ),
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    given = corpus.options(
        args,
        {
            "--seed": int,
            "--samples": int,
            "--runs": int,
            "--upstreams": int,
            "--repeat": int,
            "--directory": Path,
            "--stages": Path,
            "--cmd": str,
        },
    )
    record = measure(
        given.get("--seed", 1),
        given.get("--samples", 200),
        given.get("--runs", 10),
        given.get("--upstreams", 0),
        given.get("--repeat", 1),
        given.get("--directory"),
        [given["--cmd"]] if "--cmd" in given else None,
        given.get("--stages"),
    )
    print(json.dumps(record, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
