"""Smoke measurement of PK-PERF-003 on this host: 50 concurrent
principals against one shared server over TLS on loopback, with the
corpus of ``tools/perf/corpus.py``. Not a gate; the measurement on
the reference host belongs to PK1-P8 (PK-PERF-004).

    uv run python tools/perf/server_smoke.py [--seed N] [--principals N]
        [--requests N]

Everything is synthetic and local: a test CA and an in-process issuer
from ``tests/fakes``. Prints one JSON document with host, seed,
corpus digest, and p50, p95, and maximum in milliseconds per call,
and the number of decision records per request.
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
for entry in (REPO, REPO / "tests"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from tools.perf import corpus  # noqa: E402

API = "processkit.projectious.work/v1"
ROLE = {
    "apiVersion": API,
    "kind": "Role",
    "metadata": {"name": "perf-reader"},
    "spec": {
        "responsibilities": ["Read the corpus."],
        "access": [
            {
                "kinds": [
                    "Standard",
                    "ProcessSpecification",
                    "Skill",
                    "MCPServer",
                    "DecisionRecord",
                ],
                "verbs": ["get", "list"],
            }
        ],
    },
}


def _binding(index: int) -> dict:
    return {
        "apiVersion": API,
        "kind": "Binding",
        "metadata": {"name": f"perf-{index:02d}"},
        "spec": {
            "relation": "grants-role",
            "subject": {"principal": "Group", "name": f"team-{index % 5}"},
            "target": "Role/perf-reader",
            "scope": "Container/root",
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


def _summary(samples: list[float]) -> dict[str, float]:
    ordered = sorted(samples)
    return {
        "p50": round(statistics.median(ordered) * 1000, 2),
        "p95": round(ordered[int(len(ordered) * 0.95) - 1] * 1000, 2),
        "max": round(ordered[-1] * 1000, 2),
        "samples": len(ordered),
    }


def measure(seed: int = 1, principals: int = 50, requests: int = 20) -> dict:
    from fakes import identity
    from fakes.httpclient import request, rpc
    from fakes.server import (
        Caller,
        Material,
        ServerProcess,
        operator_file,
    )

    with tempfile.TemporaryDirectory(prefix="pk-perf-") as directory:
        base = Path(directory)
        root = base / "repo"
        root.mkdir()
        found = corpus.write(root, seed)
        rules = root / "context" / "ontology"
        (rules / "roles").mkdir(parents=True, exist_ok=True)
        (rules / "bindings").mkdir(parents=True, exist_ok=True)
        (rules / "roles" / "perf-reader.json").write_text(json.dumps(ROLE))
        for index in range(5):
            made = _binding(index)
            path = rules / "bindings" / f"{made['metadata']['name']}.json"
            path.write_text(json.dumps(made))
        _git(root, "init", "-q", "-b", "main")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "corpus")
        issuer = identity.HttpsIssuer()
        material = Material(base / "tls")
        values = material.values("oidc")
        values.update(
            {
                "auth.oidc.issuer": issuer.url,
                "auth.oidc.audience": "https://pk.test/mcp",
                "limits.principal-requests-per-minute": 60000,
                "limits.server-requests-per-minute": 600000,
                "limits.principal-concurrent-requests": 64,
            }
        )
        config = operator_file(base / "operator.toml", values)
        server = ServerProcess(
            root, config, env={"SSL_CERT_FILE": material.bundle}
        )
        timings: dict[str, list[float]] = {
            "initialize": [],
            "get_context": [],
            "list": [],
        }
        guard = threading.Lock()
        failures: list[str] = []
        try:
            server.wait_ready(60)

            def work(index: int) -> None:
                claims = identity.claims(
                    f"user-{index}",
                    (f"team-{index % 5}",),
                    now=time.time(),
                    issuer=issuer.url,
                )
                caller = Caller(server.port, token=identity.token(claims))
                client = caller.connect()
                calls = (
                    ("initialize", rpc("initialize", {})),
                    (
                        "get_context",
                        rpc(
                            "tools/call",
                            {
                                "name": "get_context",
                                "arguments": {"task": "release a change"},
                            },
                        ),
                    ),
                    (
                        "list",
                        rpc(
                            "tools/call",
                            {
                                "name": "list",
                                "arguments": {"kind": "Standard"},
                            },
                        ),
                    ),
                )
                for _ in range(requests):
                    for name, body in calls:
                        started = time.perf_counter()
                        client.send(
                            request("POST", "/mcp", body, caller.headers)
                        )
                        reply = client.read()
                        elapsed = time.perf_counter() - started
                        if reply is None or reply.status != 200:
                            failures.append(name)
                            return
                        with guard:
                            timings[name].append(elapsed)
                client.close()

            threads = [
                threading.Thread(target=work, args=(index,))
                for index in range(principals)
            ]
            started = time.perf_counter()
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            wall = time.perf_counter() - started
            decisions = len(server.records("access.decision"))
        finally:
            code = server.stop()
            issuer.close()
    total = sum(len(samples) for samples in timings.values())
    return {
        "host": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cpus": os.cpu_count(),
        },
        "seed": seed,
        "corpus": found,
        "principals": principals,
        "requestsPerPrincipal": requests * 3,
        "wallSeconds": round(wall, 2),
        "requestsPerSecond": round(total / wall, 1) if wall else None,
        "failures": len(failures),
        "exitCode": code,
        "decisionRecordsPerRequest": round(decisions / total, 1)
        if total
        else None,
        "milliseconds": {
            name: _summary(samples)
            for name, samples in timings.items()
            if samples
        },
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    options = {"--seed": 1, "--principals": 50, "--requests": 20}
    for index, token in enumerate(args):
        if token in options and index + 1 < len(args):
            options[token] = int(args[index + 1])
    result = measure(
        options["--seed"], options["--principals"], options["--requests"]
    )
    print(json.dumps(result, indent=2))
    return 0 if not result["failures"] else 1


if __name__ == "__main__":
    sys.exit(main())
