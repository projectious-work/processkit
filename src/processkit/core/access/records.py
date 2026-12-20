"""Access decision and impersonation records (PK-ACC-026, -027,
-042, -053; ``access-log-record.schema.json``; baseline N-16, N-33).

Records are operational log records. They hold identifiers only: no
token, no certificate, no header, no item content."""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from typing import Any

from processkit.core.kernel.logrecord import make_record
from processkit.core.kernel.redaction import Redactor
from processkit.core.ports import AccessSet, Principal

DECISION = "access.decision"
IMPERSONATION = "access.impersonation"
ALLOW = "allow"
DENY = "deny"
LEVEL = "info"
COMPONENT = "access"
Row = tuple[str, str, str, str]


def decision(
    *,
    time: str,
    correlation_id: str,
    redactor: Redactor,
    principal: Principal,
    verb: str,
    kind: str,
    namespace: str,
    name: str | None,
    outcome: str,
    binding: str | None,
    impersonator: Principal | None = None,
    operation: str | None = None,
) -> dict[str, Any]:
    """One ``access.decision`` record."""
    fields: dict[str, Any] = {
        "principal": principal.to_json(),
        "verb": verb,
        "kind": kind,
        "namespace": namespace,
        "name": name,
        "outcome": outcome,
        "binding": binding if outcome == ALLOW else None,
    }
    if impersonator is not None:
        fields["impersonator"] = impersonator.to_json()
    return make_record(
        time=time,
        level=LEVEL,
        event=DECISION,
        message=f"access {outcome}",
        correlation_id=correlation_id,
        redactor=redactor,
        component=COMPONENT,
        operation=operation,
        fields=fields,
    )


def impersonation(
    *,
    time: str,
    correlation_id: str,
    redactor: Redactor,
    principal: Principal,
    outcome: str,
    user: str,
    groups: Sequence[str],
) -> dict[str, Any]:
    """One ``access.impersonation`` record: who asked, for whom."""
    return make_record(
        time=time,
        level=LEVEL,
        event=IMPERSONATION,
        message=f"impersonation {outcome}",
        correlation_id=correlation_id,
        redactor=redactor,
        component=COMPONENT,
        operation="auth can-i",
        fields={
            "principal": principal.to_json(),
            "verb": "impersonate",
            "outcome": outcome,
            "impersonated": {"user": user, "groups": sorted(set(groups))},
        },
    )


class Recorder:
    """The decisions of one request: one row per item and verb, in
    the order decided. Thread-safe, because a request that timed out
    may still decide while its records are written."""

    def __init__(self, principal: Principal, access: AccessSet) -> None:
        self.principal = principal
        self._access = access
        self._lock = threading.Lock()
        self._rows: dict[Row, None] = {}
        self._written: set[Row] = set()

    def decide(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        """Note the decision for one row and return it."""
        row = (verb, kind, namespace, name)
        with self._lock:
            self._rows.setdefault(row, None)
        return self._access.may(*row)

    def drain(self) -> list[tuple[Row, str, str | None]]:
        """The rows decided since the last call, each once per
        request, with outcome and granting Binding."""
        with self._lock:
            fresh = [row for row in self._rows if row not in self._written]
            self._written.update(fresh)
        out = []
        for row in fresh:
            binding = self._access.binding(*row)
            allowed = self._access.may(*row)
            out.append((row, ALLOW if allowed else DENY, binding))
        return out

    def records(
        self,
        *,
        time: str,
        correlation_id: str,
        redactor: Redactor,
        operation: str | None = None,
    ) -> list[Mapping[str, Any]]:
        """Log records of the rows decided since the last call. Equal
        to one ``decision`` call per row; the parts that do not vary
        within a request are built and redacted once."""
        rows = self.drain()
        if not rows:
            return []
        first, outcome, binding = rows[0]
        template = decision(
            time=time,
            correlation_id=correlation_id,
            redactor=redactor,
            principal=self.principal,
            verb=first[0],
            kind=first[1],
            namespace=first[2],
            name=first[3],
            outcome=outcome,
            binding=binding,
            operation=operation,
        )
        seen: dict[str | None, str | None] = {None: None}

        def clean(value: str | None) -> str | None:
            if value not in seen:
                seen[value] = redactor.redact(value)  # type: ignore[arg-type]
            return seen[value]

        out: list[Mapping[str, Any]] = [template]
        for row, outcome, binding in rows[1:]:
            fields = dict(template["fields"])
            fields["verb"] = row[0]
            fields["kind"] = clean(row[1])
            fields["namespace"] = clean(row[2])
            fields["name"] = clean(row[3])
            fields["outcome"] = outcome
            fields["binding"] = clean(binding) if outcome == ALLOW else None
            record = dict(template)
            record["message"] = f"access {outcome}"
            record["fields"] = fields
            out.append(record)
        return out
