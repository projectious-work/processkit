"""Parts of the shared-server measurement that need no server: the
access rules of distinct access sets, the request, and the summary."""

from __future__ import annotations

import json
from types import SimpleNamespace

from tools.perf import corpus, server_smoke


def test_every_identity_gets_an_access_set_of_its_own() -> None:
    files = server_smoke.access_rules(100)
    assert len(files) == 200
    windows = set()
    for index in range(100):
        role = json.loads(
            files[f"context/ontology/roles/perf-reader-{index:03d}.json"]
        )
        binding = json.loads(
            files[f"context/ontology/bindings/perf-{index:03d}.json"]
        )
        assert binding["spec"]["subject"] == {
            "principal": "User",
            "name": f"user-{index}",
        }
        assert binding["spec"]["target"] == f"Role/{role['metadata']['name']}"
        whole, narrowed = role["spec"]["access"]
        assert "names" not in whole
        assert narrowed["kinds"] == ["Standard"]
        names = narrowed["names"]
        assert len(names) == server_smoke.WINDOW == len(set(names))
        assert f"standard-{index:03d}" in names
        windows.add(tuple(names))
    assert len(windows) == 100
    assert corpus.COUNTS["Standard"] > server_smoke.WINDOW


def test_the_request_is_one_get_context_call() -> None:
    message = json.loads(server_smoke.body("release ticket"))
    assert message["method"] == "tools/call"
    assert message["params"] == {
        "name": "get_context",
        "arguments": {"task": "release ticket"},
    }


def test_only_a_tool_result_without_error_succeeded() -> None:
    def reply(status: int, body: bytes) -> SimpleNamespace:
        return SimpleNamespace(status=status, body=body)

    good = b'{"result": {"isError": false, "content": []}}'
    assert server_smoke.succeeded(reply(200, good))
    assert not server_smoke.succeeded(None)
    assert not server_smoke.succeeded(reply(429, good))
    assert not server_smoke.succeeded(reply(200, b'{"error": {}}'))
    assert not server_smoke.succeeded(
        reply(200, b'{"result": {"isError": true}}')
    )


def test_the_summary_separates_the_classes_and_counts_failures() -> None:
    cached, uncached = server_smoke.CACHED, server_smoke.UNCACHED
    done = {
        "wall": 10.0,
        "principals": [
            {
                "connectMs": 5.0,
                "first": [100.0],
                "samples": [
                    (cached, 0.0, 10.0, True, 200),
                    (uncached, 1.0, 30.0, True, 200),
                    (cached, 6.0, 12.0, True, 200),
                ],
            },
            {
                "connectMs": 7.0,
                "first": [-1.0],
                "samples": [
                    (cached, 0.5, 14.0, True, 200),
                    (uncached, 7.0, 500.0, False, 429),
                ],
            },
        ],
    }
    found = server_smoke.summarize(done, 10.0)
    assert found["requests"] == 5
    assert found["failures"] == 1
    assert found["failedFirstCalls"] == 1
    assert found["failureStatuses"] == {"429": 1}
    assert found["firstFailureSecond"] == 7.0
    assert found["requestsPerSecond"] == 0.5
    assert found["cachedMs"] == {
        "samples": 3,
        "p50": 12.0,
        "p95": 14.0,
        "maximum": 14.0,
    }
    assert found["uncachedMs"]["samples"] == 1
    assert found["firstCallMs"]["samples"] == 1
    assert found["secondHalfMs"]["samples"] == 1
