"""The stage timers: calls, inclusive and exclusive time."""

from __future__ import annotations

import sys
import threading
import time
import types

from tools.perf import stages


def _module() -> types.ModuleType:
    module = types.ModuleType("perf_stage_sample")

    def inner() -> None:
        time.sleep(0.02)

    def outer() -> int:
        time.sleep(0.01)
        module.inner()
        module.inner()
        return 7

    class Holder:
        def method(self, value: int) -> int:
            return value + 1

    module.inner = inner
    module.outer = outer
    module.Holder = Holder
    sys.modules[module.__name__] = module
    return module


def test_nested_stages_split_inclusive_and_exclusive_time() -> None:
    module = _module()
    try:
        timers = stages.Timers()
        missing = timers.install(
            (
                ("outer", module.__name__, "outer"),
                ("inner", module.__name__, "inner"),
                ("method", module.__name__, "Holder.method"),
                ("absent", module.__name__, "Holder.nothing"),
                ("no module", "perf_stage_none", "f"),
            )
        )
        assert missing == ["absent", "no module"]
        assert module.outer() == 7
        assert module.Holder().method(1) == 2
        thread = threading.Thread(target=module.inner)
        thread.start()
        thread.join()
        record = timers.record()
    finally:
        del sys.modules[module.__name__]
    assert record["outer"]["calls"] == 1
    assert record["inner"]["calls"] == 3
    assert record["method"]["calls"] == 1
    outer, inner = record["outer"], record["inner"]
    assert outer["inclusiveWallMs"] >= 50
    assert 10 <= outer["exclusiveWallMs"] < outer["inclusiveWallMs"] - 35
    assert inner["exclusiveWallMs"] == inner["inclusiveWallMs"]
    assert inner["inclusiveWallMs"] >= 60
    # Sleeping uses no CPU time of the thread.
    assert outer["inclusiveCpuMs"] < 20


def test_per_request_divides_and_sorts() -> None:
    record = {
        "a": {
            "calls": 20,
            "inclusiveWallMs": 40.0,
            "inclusiveCpuMs": 30.0,
            "exclusiveWallMs": 20.0,
            "exclusiveCpuMs": 10.0,
        },
        "b": {
            "calls": 10,
            "inclusiveWallMs": 80.0,
            "inclusiveCpuMs": 70.0,
            "exclusiveWallMs": 60.0,
            "exclusiveCpuMs": 50.0,
        },
    }
    rows = stages.per_request(record, 10)
    assert [row["stage"] for row in rows] == ["b", "a"]
    assert rows[0] == {
        "stage": "b",
        "callsPerRequest": 1.0,
        "exclusiveCpuMs": 5.0,
        "exclusiveWallMs": 6.0,
        "inclusiveWallMs": 8.0,
    }
    assert rows[1]["callsPerRequest"] == 2.0


def test_every_stage_names_a_function_of_the_package() -> None:
    timers = stages.Timers()
    wrapped = []
    try:
        for name, module, path in stages.STAGES:
            assert timers.install(((name, module, path),)) == [], name
            wrapped.append((module, path))
    finally:
        for module, path in wrapped:
            owner = sys.modules[module]
            *parents, last = path.split(".")
            for part in parents:
                owner = getattr(owner, part)
            setattr(owner, last, getattr(owner, last).__wrapped__)
