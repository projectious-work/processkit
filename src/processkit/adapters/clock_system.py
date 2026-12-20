"""System clock adapter."""

from __future__ import annotations

import time
from datetime import UTC, datetime


class SystemClock:
    def now_utc(self) -> str:
        now = datetime.now(UTC)
        return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond:06d}Z"

    def now(self) -> float:
        return time.time()


class SystemTimer:
    def monotonic(self) -> float:
        return time.monotonic()
