"""The provenance marker and the v0 formats (PK-MIG-009;
``v0_sources.provenance_marker``, ``supported_releases``)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from processkit.core.migration.model import ARTIFACT, PROCESS, SKILL, V0Source
from processkit.core.text.encoding import TextError
from processkit.core.text.tomlio import parse_toml

MARKER = "context/.processkit-provenance.toml"
FIRST = (0, 8, 0)
LAST = (0, 28, 8)
_RELEASE = re.compile(r"v0\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
UNSUPPORTED = "migration.unsupported-v0-release"
API_V1 = "processkit.projectious.work/v1"
API_V2 = "processkit.projectious.work/v2"
ALLOWED_API = (API_V1, API_V2)
# ``v0_sources.supported_releases.formats``: evidence, not a switch.
FORMATS = (
    ("v0.8.0", API_V1, "flat", PROCESS),
    ("v0.10.0 to v0.24.0", API_V1, "nested", PROCESS),
    ("v0.25.0 to v0.28.8", API_V2, "nested", ARTIFACT),
)
MIXED = "mixed"


@dataclass(frozen=True)
class Marker:
    """``release`` is the value for ``data.source.v0Release``; ``code``
    is None when the migration may proceed; ``shown`` is the bounded
    value for the message."""

    release: str | None = None
    code: str | None = None
    shown: str = ""


def check(data: bytes | None, max_bytes: int) -> Marker:
    """Judge the marker file (None: absent or not tracked)."""
    if data is None:
        return Marker()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return Marker(code="storage.invalid-encoding")
    try:
        document = parse_toml(data, max_bytes)
    except TextError as error:
        return Marker(code=error.code)
    install = document.get("install")
    value = (
        install.get("processkit_version") if isinstance(install, dict) else None
    )
    if not isinstance(value, str):
        return Marker()
    match = _RELEASE.match(value)
    if match is None:
        return Marker(None, UNSUPPORTED, value)
    version = (0, int(match.group(1)), int(match.group(2)))
    if FIRST <= version <= LAST:
        return Marker(value)
    return Marker(value, UNSUPPORTED, value)


def detect(sources: Iterable[V0Source]) -> str | None:
    """The format of ``FORMATS`` that the sources fit, ``mixed``, or
    None without sources. Used for a debug record and tests only."""
    fits = set(range(len(FORMATS)))
    seen = False
    for source in sources:
        seen = True
        if source.kind == SKILL:
            block = source.front.get("metadata", {}).get("processkit", {})
            api = block.get("apiVersion")
            flat = source.directory.count("/") == 2
            fits &= {
                index
                for index, (_, wanted, layout, _) in enumerate(FORMATS)
                if wanted == api and (layout == "flat") == flat
            }
            continue
        api = source.front.get("apiVersion")
        fits &= {i for i, row in enumerate(FORMATS) if row[1] == api}
        if source.kind in (PROCESS, ARTIFACT):
            fits &= {
                i for i, row in enumerate(FORMATS) if row[3] == source.kind
            }
            if source.kind == PROCESS:
                prefixed = source.path.rsplit("/", 1)[-1].startswith("PROC-")
                fits &= {1} if prefixed else {0}
    if not seen:
        return None
    return FORMATS[min(fits)][0] if len(fits) == 1 else MIXED
