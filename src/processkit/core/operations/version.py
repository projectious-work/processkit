"""``processkit version`` (PK-OUT-005, PK-OUT-010)."""

from __future__ import annotations

from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context

FIELDS = (
    "release",
    "sourceCommit",
    "ontologyVersion",
    "contentApiVersions",
    "mcpProtocolVersions",
    "mcpToolContractVersion",
    "resultContractVersion",
    "lockFormatVersion",
)


def version_data(ctx: Context) -> dict[str, object]:
    """The fields of ``version.schema.json``."""
    release = dict(ctx.services.release)
    release.setdefault("sourceCommit", release["unstampedSourceCommit"])
    return {name: release[name] for name in FIELDS}


def run(ctx: Context) -> OperationResult:
    data = version_data(ctx)
    stamped = (
        data["sourceCommit"] != ctx.services.release["unstampedSourceCommit"]
    )
    return result(ctx, "version", data=data, text={"stamped": stamped})
