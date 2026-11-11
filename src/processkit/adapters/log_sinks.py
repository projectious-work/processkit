"""Log sinks: standard error (default) and an append-only file."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, TextIO


class StreamSink:
    """Writes one JSON line per record to a text stream."""

    def __init__(self, stream: TextIO) -> None:
        self._stream = stream

    def emit(self, record: Mapping[str, Any]) -> None:
        line = json.dumps(record, ensure_ascii=False, sort_keys=True)
        self._stream.write(line + "\n")
        self._stream.flush()


def open_file_sink(path: str) -> StreamSink:
    """Open ``path`` for appending; raises ``OSError`` when it cannot."""
    return StreamSink(open(path, "a", encoding="utf-8"))  # noqa: SIM115
