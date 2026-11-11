"""System clock adapter."""

from __future__ import annotations

from datetime import UTC, datetime


class SystemClock:
    def now_utc(self) -> str:
        now = datetime.now(UTC)
        return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond:06d}Z"
