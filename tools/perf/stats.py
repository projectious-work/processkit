"""Shared parts of the performance tools: percentiles, the summary
of one sample set, the spread over repeated runs, and the host facts
that ``performance.method`` (``evidence``) names."""

from __future__ import annotations

import math
import os
import platform
import ssl
import statistics
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


def percentile(samples: Sequence[float], percent: float) -> float:
    """The nearest-rank percentile: the smallest sample that at least
    ``percent`` per cent of the samples do not exceed. The method of
    the specification names "p95" and no interpolation rule; this is
    the choice of the tools."""
    if not samples:
        raise ValueError("no samples")
    ordered = sorted(samples)
    rank = max(1, math.ceil(len(ordered) * percent / 100))
    return ordered[rank - 1]


def summary(samples: Sequence[float]) -> dict[str, float]:
    """Sample count, p50, p95, and maximum of one sample set, in the
    unit of the samples, rounded to 0.01."""
    return {
        "samples": len(samples),
        "p50": round(statistics.median(samples), 2),
        "p95": round(percentile(samples, 95), 2),
        "maximum": round(max(samples), 2),
    }


def spread(values: Sequence[float]) -> dict[str, float]:
    """Median, minimum, and maximum over repeated runs."""
    return {
        "median": round(statistics.median(values), 2),
        "minimum": round(min(values), 2),
        "maximum": round(max(values), 2),
    }


def over_runs(
    runs: Sequence[Mapping[str, Any]], metrics: Sequence[str]
) -> dict[str, dict[str, dict[str, float]]]:
    """For each metric (a key of every run that holds a ``summary``),
    the spread of p50, p95, and maximum over the runs."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    for metric in metrics:
        found = [run[metric] for run in runs if run.get(metric)]
        if not found:
            continue
        out[metric] = {
            name: spread([one[name] for one in found])
            for name in ("p50", "p95", "maximum")
        }
    return out


def _first_line(*command: str) -> str | None:
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, timeout=20, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = done.stdout.strip().splitlines()
    return lines[0] if lines else None


def _cpu_model() -> str | None:
    found = _first_line("lscpu")
    if found is None:
        return None
    done = subprocess.run(
        ["lscpu"], capture_output=True, text=True, timeout=20, check=False
    )
    wanted = ("Model name", "Vendor ID", "Architecture")
    parts = []
    for line in done.stdout.splitlines():
        name, _, value = line.partition(":")
        if name.strip() in wanted and value.strip() not in ("", "-"):
            parts.append(f"{name.strip()}: {value.strip()}")
    return "; ".join(parts) or None


def _memory_mib() -> int | None:
    try:
        text = Path("/proc/meminfo").read_text("ascii")
    except OSError:
        return None
    for line in text.splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1]) // 1024
    return None


def filesystem(path: Path) -> str | None:
    """Type and device of the filesystem that holds ``path``."""
    return _first_line("stat", "-f", "-c", "%T", str(path))


def host(directory: Path) -> dict[str, Any]:
    """Host, operating system, Python, OpenSSL, Git, and the
    filesystem of the directory the measurement works in."""
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "cpu": _cpu_model(),
        "memoryMiB": _memory_mib(),
        "python": platform.python_version(),
        "pythonImplementation": platform.python_implementation(),
        "openssl": ssl.OPENSSL_VERSION,
        "git": _first_line("git", "--version"),
        "filesystem": filesystem(directory),
        "directory": str(directory),
        "loadAverage": [round(value, 2) for value in os.getloadavg()],
    }
