"""Requests of the ``auth`` commands (PK-ACC-047, PK-ACC-048). The
adapter builds the request and passes ports; the operation decides."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from processkit.adapters.log_sinks import AuditSink
from processkit.core.kernel.result import OperationResult
from processkit.core.operations import auth
from processkit.core.operations.context import Context


def whoami(ctx: Context) -> OperationResult:
    return auth.whoami(ctx)


def can_i(
    ctx: Context,
    operands: Sequence[str],
    options: Mapping[str, Any],
    select: Callable[[], bool],
) -> OperationResult:
    """``auth can-i VERB TYPE [NAME] --as USER [--as-group G]... [-n N]``.
    Decision and impersonation records go to the log sink of the
    invocation whatever the log level is."""
    request = auth.CanIRequest(
        verb=operands[0],
        kind=operands[1],
        name=operands[2] if len(operands) > 2 else None,
        user=options["as_user"],
        groups=tuple(options.get("as_group", ())),
        namespace=options.get("namespace"),
    )
    return auth.can_i(ctx, request, AuditSink(ctx.sink), select)
