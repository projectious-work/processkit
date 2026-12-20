"""Log sinks: standard error (default) and an append-only file, a
lock for the request threads of a server, and the audit sink."""

from __future__ import annotations

import json
import threading
from collections.abc import Mapping, Sequence
from typing import Any, TextIO


def _line(record: Mapping[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"


class StreamSink:
    """Writes one JSON line per record to a text stream."""

    def __init__(self, stream: TextIO) -> None:
        self._stream = stream

    def emit(self, record: Mapping[str, Any]) -> None:
        self._stream.write(_line(record))
        self._stream.flush()

    def emit_all(self, records: Sequence[Mapping[str, Any]]) -> None:
        """Write several records with one write and one flush."""
        self._stream.write("".join(_line(record) for record in records))
        self._stream.flush()


def open_file_sink(path: str) -> StreamSink:
    """Open ``path`` for appending; raises ``OSError`` when it cannot."""
    return StreamSink(open(path, "a", encoding="utf-8"))  # noqa: SIM115


class LockedSink:
    """One log record at a time from the threads of a server."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self._closed = False

    def emit(self, record: Mapping[str, Any]) -> None:
        with self._lock:
            if not self._closed:
                self._inner.emit(record)

    def emit_all(self, records: Sequence[Mapping[str, Any]]) -> None:
        with self._lock:
            if self._closed:
                raise OSError("the log sink is closed")
            many = getattr(self._inner, "emit_all", None)
            if many is not None:
                many(records)
            else:
                for record in records:
                    self._inner.emit(record)

    def close(self) -> None:
        """Drop later records; an emit in progress ends first."""
        with self._lock:
            self._closed = True


class AuditSink:
    """The ``AuditLog`` port over a log sink: every record of one
    request in one write, whatever the configured log level is. A
    failure is raised as ``OSError`` so that the request fails closed
    (PK-ACC-026, PK-ACC-053; baseline N-24)."""

    def __init__(self, sink: Any) -> None:
        self._sink = sink

    def write(self, records: Sequence[Mapping[str, Any]]) -> None:
        if not records:
            return
        try:
            many = getattr(self._sink, "emit_all", None)
            if many is not None:
                many(records)
            else:
                for record in records:
                    self._sink.emit(record)
        except OSError:
            raise
        except Exception as error:  # noqa: BLE001 - never lose a failure
            raise OSError("the audit record could not be written") from error
