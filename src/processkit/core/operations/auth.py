"""``processkit auth whoami`` and ``processkit auth can-i``
(PK-ACC-027, -042, -047, -048; baseline N-23; review F-06, N-33).

Both commands write nothing but log records. ``can-i`` evaluates the
Roles and Bindings of the selected working copy with the same
evaluator as the shared server, without network access."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from processkit.core.access import evaluate, model, records, sources
from processkit.core.inheritance import access_import
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.references import ROOT, is_name
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import AuditLog, Principal

WHOAMI = "auth whoami"
CAN_I = "auth can-i"
IMPERSONATORS = "access.impersonators"
MAX_IDENTIFIER = 256


@dataclass(frozen=True)
class CanIRequest:
    verb: str
    kind: str
    name: str | None
    user: str
    groups: tuple[str, ...] = ()
    namespace: str | None = None


def whoami(ctx: Context) -> OperationResult:
    """The principal of the invocation: the ``local`` principal. Needs
    no repository and writes no record."""
    return result(ctx, WHOAMI, data=ctx.principal.to_json())


def _identifier(value: str) -> bool:
    if not 1 <= len(value) <= MAX_IDENTIFIER:
        return False
    return not any(
        unicodedata.category(char) in ("Cc", "Cs", "Cn") for char in value
    )


def can_i(
    ctx: Context,
    request: CanIRequest,
    audit: AuditLog,
    select: Callable[[], bool],
) -> OperationResult:
    """Explain one access decision for an impersonated principal.

    Order (baseline N-23): the verb; the impersonate privilege, which
    writes the ``access.impersonation`` record; the repository
    (``select`` chooses and loads it), TYPE, and ``-n``; then the
    decision and its ``access.decision`` record. Both decisions are a
    success. A record that cannot be written raises: the command then
    fails closed (baseline N-24)."""
    catalog = ctx.catalog

    def fail(*made) -> OperationResult:
        return result(ctx, CAN_I, diagnostics=made)

    if request.verb not in model.VERBS:
        return fail(catalog.make("access.unknown-verb", verb=request.verb))
    groups = tuple(sorted(set(request.groups)))
    for option, value in (
        ("--as", request.user),
        *(("--as-group", group) for group in groups),
    ):
        if not _identifier(value):
            return fail(
                catalog.make(
                    "cli.invalid-option-value", option=option, value=value
                )
            )
    invoking = ctx.principal
    allowed = invoking.user in ctx.settings.operator.get(IMPERSONATORS, ())
    audit.write(
        [
            records.impersonation(
                time=ctx.clock.now_utc(),
                correlation_id=ctx.correlation_id,
                redactor=catalog.redactor,
                principal=invoking,
                outcome=records.ALLOW if allowed else records.DENY,
                user=request.user,
                groups=groups,
            )
        ]
    )
    if not allowed:
        return fail(
            catalog.make("access.impersonation-denied", user=invoking.user)
        )
    # One clock reading: the request time of the invocation.
    request_time = ctx.clock.now()
    if not select():
        return result(ctx, CAN_I)
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, CAN_I, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    info = snapshot.kinds.resolve(request.kind)
    if info is None:
        made = catalog.make("content-kinds.unknown-kind", kind=request.kind)
        return result(ctx, CAN_I, diagnostics=[made], snapshot=snapshot)
    namespace = request.namespace or ROOT
    items = snapshot.served()
    base = model.build(items)
    if not is_name(namespace) or not base.known(namespace):
        made = catalog.make("access.unknown-namespace", namespace=namespace)
        return result(ctx, CAN_I, diagnostics=[made], snapshot=snapshot)
    # The principal of the decision is the impersonated one; the only
    # authenticator of a CLI invocation is ``local`` (review F-06).
    impersonated = Principal(request.user, groups, "local")
    imports = sources.importable(
        ctx.settings.operator.get(access_import.KEY, ()), snapshot.upstreams
    )
    grants = evaluate.grants_of(base, impersonated, request_time, imports)
    if request.name is None:
        found = evaluate.decide_kind(
            grants, base, request.verb, info.kind, namespace
        )
    else:
        item = snapshot.find(info.kind, namespace, request.name)
        found = (
            evaluate.DENY
            if item is None
            else evaluate.decide(grants, base, request.verb, item)
        )
    audit.write(
        [
            records.decision(
                time=ctx.clock.now_utc(),
                correlation_id=ctx.correlation_id,
                redactor=catalog.redactor,
                principal=impersonated,
                verb=request.verb,
                kind=info.kind,
                namespace=namespace,
                name=request.name,
                outcome=found.outcome,
                binding=found.binding,
                impersonator=invoking,
                operation=CAN_I,
            )
        ]
    )
    granted = None
    if found.allowed:
        granted = {
            "binding": found.binding,
            "role": found.role,
            "rule": found.rule,
        }
    data = {
        "decision": found.outcome,
        "principal": {"user": request.user, "groups": list(groups)},
        "request": {
            "verb": request.verb,
            "kind": info.kind,
            "namespace": namespace,
            "name": request.name,
        },
        "grantedBy": granted,
    }
    return result(ctx, CAN_I, data=data, snapshot=snapshot)
