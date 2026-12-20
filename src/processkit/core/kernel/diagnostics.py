"""The diagnostic model (invariants I-01, I-02, I-03)."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from processkit.core.kernel.redaction import Redactor

MAX_BYTES = 4096
_FACT_CHARS = 200
_EVIDENCE_CHARS = 256
_INPUT_CHARS = 8192
CATEGORIES = (
    "cancelled",
    "internal",
    "usage",
    "environment",
    "refused",
    "validation",
)


@dataclass(frozen=True)
class Diagnostic:
    """One diagnostic in the shape of ``diagnostic.schema.json``."""

    code: str
    severity: str
    category: str
    scope: str
    message: str
    file: str | None = None
    pointer: str | None = None
    constraint: str | None = None
    evidence: Mapping[str, Any] | None = None
    fix: str | None = None
    next_action: str | None = None

    @property
    def is_error(self) -> bool:
        return self.severity == "error"

    def to_json(self) -> dict[str, Any]:
        """Return the JSON object with exactly the schema's members."""
        out: dict[str, Any] = {
            "code": self.code,
            "severity": self.severity,
            "category": self.category,
            "scope": self.scope,
            "message": self.message,
        }
        if self.file is not None:
            out["file"] = self.file
        if self.pointer is not None:
            out["pointer"] = self.pointer
        if self.constraint is not None:
            out["constraint"] = self.constraint
        if self.evidence:
            out["evidence"] = dict(self.evidence)
        if self.fix is not None:
            out["fix"] = self.fix
        if self.next_action is not None:
            out["nextAction"] = self.next_action
        return out

    def sort_key(self) -> tuple[str, str, str, str]:
        """Order of repository and item diagnostics (I-03)."""
        return (self.file or "", self.pointer or "", self.code, self.message)

    def with_file(self, file: str) -> Diagnostic:
        return replace(self, file=file)


class _Facts(dict):
    def __missing__(self, key: str) -> str:
        return "?"


class DiagnosticCatalog:
    """Creates diagnostics from the release catalog; the only factory."""

    def __init__(
        self, codes: Mapping[str, Mapping[str, Any]], redactor: Redactor
    ) -> None:
        self._codes = codes
        self.redactor = redactor

    def with_redactor(self, redactor: Redactor) -> DiagnosticCatalog:
        return DiagnosticCatalog(self._codes, redactor)

    def codes(self) -> list[str]:
        return sorted(self._codes)

    def make(
        self,
        code: str,
        *,
        file: str | None = None,
        pointer: str | None = None,
        constraint: str | None = None,
        evidence: Mapping[str, Any] | None = None,
        severity: str | None = None,
        category: str | None = None,
        variant: str | None = None,
        **facts: Any,
    ) -> Diagnostic:
        """Create a bounded, redacted diagnostic for a catalog code.

        ``variant`` names another wording of the same code for a case
        the general text describes badly: its ``message`` and ``fix``
        replace those of the code and nothing else differs (texts are
        no contract, cli@v1 ``diagnostic.text_form``).
        """
        entry = self._codes[code]
        if variant is not None:
            entry = {**entry, **entry["variants"][variant]}
        redact = self.redactor.redact
        shown = _Facts(
            (key, _clip(redact(_clip(str(value), _INPUT_CHARS)), _FACT_CHARS))
            for key, value in facts.items()
        )
        chosen = category or entry["category"]
        if chosen == "by-origin":
            chosen = "validation"
        fix = entry.get("fix")
        diagnostic = Diagnostic(
            code=code,
            severity=severity or entry["severity"],
            category=chosen,
            scope=entry["scope"],
            message=entry["message"].format_map(shown),
            file=redact(_clip(file, _INPUT_CHARS)) if file else None,
            pointer=pointer,
            constraint=constraint,
            evidence=_bounded_evidence(self.redactor, evidence),
            fix=fix.format_map(shown) if fix else None,
            next_action=entry.get("nextAction"),
        )
        return _bound(diagnostic)


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _bounded_evidence(
    redactor: Redactor, evidence: Mapping[str, Any] | None
) -> dict[str, Any] | None:
    if not evidence:
        return None
    out: dict[str, Any] = {}
    for key, value in evidence.items():
        if isinstance(value, str):
            value = _clip(redactor.redact(_clip(value, _INPUT_CHARS)), 256)
        elif not isinstance(value, int | bool | type(None)):
            text = json.dumps(value, ensure_ascii=False, default=str)
            if len(text) > _INPUT_CHARS:
                continue
            value = redactor.redact_value(value)
        out[str(key)[:_EVIDENCE_CHARS]] = value
    return out


def _size(diagnostic: Diagnostic) -> int:
    text = json.dumps(diagnostic.to_json(), ensure_ascii=False)
    return len(text.encode("utf-8"))


def _bound(diagnostic: Diagnostic) -> Diagnostic:
    """Enforce the serialized size of at most 4096 bytes (PK-SEC-022)."""
    if _size(diagnostic) <= MAX_BYTES:
        return diagnostic
    kept = {
        key: value
        for key, value in (diagnostic.evidence or {}).items()
        if isinstance(value, int | bool)
    }
    diagnostic = replace(
        diagnostic,
        evidence=kept or None,
        file=_clip(diagnostic.file, 1024) if diagnostic.file else None,
        pointer=_clip(diagnostic.pointer, 512) if diagnostic.pointer else None,
        constraint=(
            _clip(diagnostic.constraint, 512) if diagnostic.constraint else None
        ),
    )
    message = diagnostic.message
    while _size(diagnostic) > MAX_BYTES and len(message) > 16:
        message = _clip(message, max(16, len(message) // 2))
        diagnostic = replace(diagnostic, message=message)
    return diagnostic


def ordered(
    invocation: Iterable[Diagnostic], repository: Iterable[Diagnostic]
) -> tuple[Diagnostic, ...]:
    """Invocation diagnostics as raised, then the others sorted (I-03)."""
    unique: dict[str, Diagnostic] = {}
    for item in repository:
        key = json.dumps(item.to_json(), sort_keys=True, default=str)
        unique.setdefault(key, item)
    rest = sorted(unique.values(), key=Diagnostic.sort_key)
    return (*invocation, *rest)
