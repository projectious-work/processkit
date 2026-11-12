"""Operational log records of the shared server (cli@v1 PK-OUT-008;
security@v1 PK-SEC-026; review F-23). Every record is built by the
record builder of the kernel and passes the redactor. No record holds
a header value other than a rejected Origin (truncated), a token, a
certificate, a URL query, or a request body."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from processkit.core.kernel.logrecord import enabled, make_record
from processkit.core.kernel.redaction import Redactor
from processkit.core.ports import Clock, LogSink

COMPONENT = "server"
MAX_ORIGIN = 256


class ServerLog:
    """Writes level-filtered records; a sink failure never fails a
    request (decision records take the audit path instead)."""

    def __init__(
        self, sink: LogSink | None, clock: Clock, redactor: Redactor, level: str
    ) -> None:
        self._sink = sink
        self._clock = clock
        self._redactor = redactor
        self._level = level

    def emit(
        self,
        level: str,
        event: str,
        message: str,
        correlation_id: str,
        fields: Mapping[str, Any] | None = None,
    ) -> None:
        if self._sink is None or not enabled(level, self._level):
            return
        record = make_record(
            time=self._clock.now_utc(),
            level=level,
            event=event,
            message=message,
            correlation_id=correlation_id,
            redactor=self._redactor,
            component=COMPONENT,
            fields=dict(fields) if fields else None,
        )
        try:
            self._sink.emit(record)
        except Exception:  # noqa: BLE001 - logging never ends a request
            pass
