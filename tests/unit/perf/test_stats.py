"""Percentiles and summaries of the performance tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.perf import stats


def test_the_percentile_is_nearest_rank() -> None:
    samples = [float(value) for value in range(1, 201)]
    assert stats.percentile(samples, 95) == 190.0
    assert stats.percentile(samples, 50) == 100.0
    assert stats.percentile(samples, 100) == 200.0
    assert stats.percentile([5.0], 95) == 5.0
    assert stats.percentile([3.0, 1.0, 2.0], 95) == 3.0
    assert stats.percentile([3.0, 1.0, 2.0], 1) == 1.0
    with pytest.raises(ValueError):
        stats.percentile([], 95)


def test_summary_names_what_the_method_asks_for() -> None:
    found = stats.summary([4.0, 1.0, 3.0, 2.0])
    assert found == {"samples": 4, "p50": 2.5, "p95": 4.0, "maximum": 4.0}


def test_spread_and_over_runs() -> None:
    assert stats.spread([3.0, 1.0, 2.0]) == {
        "median": 2.0,
        "minimum": 1.0,
        "maximum": 3.0,
    }
    runs = [
        {"cachedMs": {"p50": 1.0, "p95": 2.0, "maximum": 9.0}},
        {"cachedMs": {"p50": 3.0, "p95": 4.0, "maximum": 5.0}},
        {"cachedMs": {"p50": 2.0, "p95": 6.0, "maximum": 7.0}},
    ]
    found = stats.over_runs(runs, ("cachedMs", "uncachedMs"))
    assert set(found) == {"cachedMs"}
    assert found["cachedMs"]["p95"] == {
        "median": 4.0,
        "minimum": 2.0,
        "maximum": 6.0,
    }


def test_host_names_the_evidence_of_the_method(tmp_path: Path) -> None:
    found = stats.host(tmp_path)
    for key in ("platform", "machine", "cpus", "python", "openssl"):
        assert found[key]
    assert {"git", "filesystem", "memoryMiB", "loadAverage"} <= set(found)
    assert found["directory"] == str(tmp_path)
