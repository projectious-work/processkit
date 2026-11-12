"""Operator configuration (PK-CONFIG-004; PK-SEC-017, -020)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from processkit.core.config.keys import KeyCatalog
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.schemas import ID_BASE, SchemaStore
from processkit.core.text.encoding import TextError
from processkit.core.text.tomlio import parse_toml

_ORIGIN = re.compile(r"https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?\Z")
# An https URL without user information, query, or fragment: the form
# of an issuer and of a protected resource identifier (PK-ACC-036).
_HTTPS = re.compile(
    r"https://(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::[0-9]{1,5})?"
    r"(?:/[A-Za-z0-9._~!$&'()*+,;=:@%/-]*)?\Z"
)
# An HTTP field name (RFC 9110 token).
_HEADER = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,64}\Z")
_GROUP_PROFILES = (
    ID_BASE + "mcp-context-serving/operator-config.schema.json"
    "#/properties/mcp/properties/group-profiles"
)


def _flatten(prefix: str, value: Any, known: set[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, item in value.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(item, dict) and name not in known:
            out.update(_flatten(name, item, known))
        else:
            out[name] = item
    return out


def _problem(entry: Mapping[str, Any], value: Any) -> str | None:
    kind = entry["type"]
    if kind == "integer":
        if type(value) is not int:
            return "it is not an integer"
        if "minimum" in entry and not (
            entry["minimum"] <= value <= entry["maximum"]
        ):
            return f"it is outside {entry['minimum']} to {entry['maximum']}"
    elif kind == "boolean":
        if type(value) is not bool:
            return "it is not a boolean"
    elif kind == "string":
        if not isinstance(value, str) or not value:
            return "it is not a non-empty string"
        if "values" in entry and value not in entry["values"]:
            return "it is not one of " + ", ".join(entry["values"])
        if entry.get("absolutePath") and (
            not value.startswith("/") or "\0" in value
        ):
            return "it is not an absolute path"
        if entry.get("httpsUrl") and not _HTTPS.match(value):
            return "it is not an https URL"
        if entry.get("headerName") and not _HEADER.match(value):
            return "it is not an HTTP header name"
        if "maxLength" in entry and len(value) > entry["maxLength"]:
            return f"it is longer than {entry['maxLength']} characters"
    elif kind == "string-list":
        if not isinstance(value, list) or not all(
            isinstance(item, str) and item for item in value
        ):
            return "it is not a list of strings"
        if len(value) < entry.get("minItems", 0):
            return "it has no entry"
        if "itemValues" in entry and set(value) - set(entry["itemValues"]):
            return "it contains a value that is not allowed"
        if entry.get("unique") and len(set(value)) != len(value):
            return "it contains a duplicate"
        if entry.get("origins") and not all(
            _ORIGIN.match(item) for item in value
        ):
            return "it contains a value that is not an origin"
    return None


def load_operator(
    data: bytes,
    path: str,
    keys: KeyCatalog,
    schemas: SchemaStore,
    catalog: DiagnosticCatalog,
) -> tuple[dict[str, Any], list[Diagnostic]]:
    """Parse the operator file; return its valid values by dotted key."""
    diagnostics: list[Diagnostic] = []

    def report(code: str, key: str, **facts: Any) -> None:
        diagnostics.append(
            catalog.make(
                code, file=path, evidence={"key": key}, key=key, **facts
            )
        )

    try:
        document = parse_toml(data, keys.max_bytes)
    except TextError as error:
        made = catalog.make(
            error.code, file=path, evidence=error.evidence, **error.facts
        )
        return {}, [made]
    version = document.pop("schema-version", None)
    if type(version) is not int or version != keys.data["schemaVersion"]:
        return {}, [
            catalog.make("cli.config-version-unsupported", file=path, path=path)
        ]
    known = keys.layer("operator")
    values: dict[str, Any] = {}
    for key, value in sorted(_flatten("", document, set(known)).items()):
        entry = known.get(key)
        if entry is None:
            report("cli.config-unknown-key", key)
            continue
        if entry["type"] == "table-list":
            validator = schemas.validator(_GROUP_PROFILES)
            reason = (
                "it does not match the documented shape"
                if any(validator.iter_errors(value))
                else None
            )
        else:
            reason = _problem(entry, value)
        if key == "redaction.patterns" and reason is None:
            for pattern in value:
                try:
                    re.compile(pattern)
                except re.error:
                    reason = "it contains an invalid regular expression"
        if reason:
            report("cli.config-invalid-value", key, reason=reason)
        else:
            values[key] = value
    if values.get("logging.sink") == "file" and "logging.file" not in values:
        report(
            "cli.config-invalid-value",
            "logging.file",
            reason="logging.sink is file and logging.file is not set",
        )
    return values, diagnostics
