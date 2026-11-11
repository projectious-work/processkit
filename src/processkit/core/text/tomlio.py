"""Bounded TOML reader for configuration files (PK-SEC-021)."""

from __future__ import annotations

import re
import tomllib
from typing import Any

from processkit.core.text.encoding import TextError, limit_error

_POSITION = re.compile(r"\(at line (\d+), column (\d+)\)")


def parse_toml(data: bytes, max_bytes: int) -> dict[str, Any]:
    """Parse a configuration file read with ``limit = max_bytes``."""
    if len(data) > max_bytes:
        raise limit_error("configuration-file-bytes", max_bytes)
    evidence: dict[str, Any] = {"format": "toml"}
    try:
        return tomllib.loads(data.decode("utf-8"))
    except UnicodeDecodeError:
        pass
    except tomllib.TOMLDecodeError as error:
        match = _POSITION.search(str(error))
        if match:
            evidence["line"] = int(match.group(1))
            evidence["column"] = int(match.group(2))
    except (RecursionError, ValueError):
        pass
    raise TextError(
        "security.malformed-input", evidence=evidence, format="TOML"
    )
