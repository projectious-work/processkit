"""Smoke measurement of PK-PERF-001 and PK-PERF-002 on this host
(``performance.method`` without upstreams). Not a gate; the release
measurement on the reference host belongs to PK1-P8.

    uv run python tools/perf/mcp_smoke.py [--seed N] [--samples N]

Prints one JSON document with host, seed, corpus digest, sample
counts, and p50, p95, and maximum in milliseconds.
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.perf import corpus  # noqa: E402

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


def _git(root: Path, *args: str) -> None:
    env = dict(
        os.environ,
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="perf",
        GIT_AUTHOR_EMAIL="perf@example.invalid",
        GIT_COMMITTER_NAME="perf",
        GIT_COMMITTER_EMAIL="perf@example.invalid",
    )
    subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, env=env
    )


def _start(root: Path) -> subprocess.Popen:
    env = dict(os.environ, PYTHONPATH=str(REPO / "src"))
    for name in list(env):
        if name.startswith("PROCESSKIT_"):
            del env[name]
    return subprocess.Popen(
        [sys.executable, "-m", "processkit", "mcp", "serve", "--stdio"],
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


def _call(
    process: subprocess.Popen, serial: int, task: str
) -> tuple[float, int]:
    message = {
        "jsonrpc": "2.0",
        "id": serial,
        "method": "tools/call",
        "params": {"name": "get_context", "arguments": {"task": task}},
    }
    began = time.perf_counter()
    reply = _exchange(process, message)
    elapsed = (time.perf_counter() - began) * 1000
    assert reply["result"]["isError"] is False, reply
    return elapsed, len(reply["result"]["content"][0]["text"])


def _summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    return {
        "samples": len(ordered),
        "p50": round(statistics.median(ordered), 2),
        "p95": round(p95, 2),
        "maximum": round(ordered[-1], 2),
    }


def measure(seed: int = 1, samples: int = 200, runs: int = 10) -> dict:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "repo"
        root.mkdir()
        _git(root, "init", "-q", "-b", "main")
        corpus_digest = corpus.write(root, seed)
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "corpus")
        startup = []
        for _ in range(runs + 1):
            began = time.perf_counter()
            process = _start(root)
            reply = _exchange(process, INITIALIZE)
            startup.append((time.perf_counter() - began) * 1000)
            briefing = len(reply["result"]["instructions"].encode())
            _stop(process)
        process = _start(root)
        _exchange(process, INITIALIZE)
        _call(process, 1, "release ticket")
        cached = [
            _call(process, 2, "release ticket")[0] for _ in range(samples)
        ]
        uncached = []
        size = 0
        for index in range(samples):
            elapsed, size = _call(process, 3, f"release ticket w{index}")
            uncached.append(elapsed)
        level_1 = _exchange(
            process,
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "get_context",
                    "arguments": {"task": "release ticket", "level": 1},
                },
            },
        )
        _stop(process)
    return {
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "cpus": os.cpu_count(),
        },
        "seed": seed,
        "corpusDigest": "sha256:" + corpus_digest,
        "items": sum(corpus.COUNTS.values()),
        "upstreams": 0,
        "briefingBytes": briefing,
        "level0ResultBytes": size,
        "level1ResultBytes": len(level_1["result"]["content"][0]["text"]),
        "startupMs": _summary(startup[1:]),
        "cachedMs": _summary(cached),
        "uncachedMs": _summary(uncached),
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 1
    samples = (
        int(args[args.index("--samples") + 1]) if "--samples" in args else 200
    )
    print(json.dumps(measure(seed, samples), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
