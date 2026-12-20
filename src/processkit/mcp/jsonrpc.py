"""JSON-RPC 2.0 messages and error objects (pure; PK-MCP-081).

The envelope is bounded by ``mcp.max-request-bytes`` (checked by the
framing) and by a guard on nesting depth and member counts; string
sizes inside it are not limited, so a draft of the ``validate`` tool
reaches the bounded draft reader unchanged (amendment F-01)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.core.text.encoding import TextError
from processkit.core.text.jsonio import parse_json

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
CONCURRENCY_LIMIT = -32000
REQUEST_TIMEOUT = -32001
MAX_ERROR_BYTES = 8192
MAX_MESSAGE_CHARS = 200

REQUEST = "request"
NOTIFICATION = "notification"
RESPONSE = "response"


@dataclass(frozen=True)
class Message:
    """One parsed message; ``id`` is None for a notification."""

    kind: str
    method: str = ""
    params: Any = None
    id: str | int | None = None


class Rejection(Exception):
    """A message the server does not execute: one JSON-RPC error with
    exactly one diagnostic."""

    def __init__(
        self, code: int, diagnostic: Diagnostic, id: str | int | None = None
    ) -> None:
        super().__init__(diagnostic.code)
        self.code = code
        self.diagnostic = diagnostic
        self.id = id


def guard(limits: Limits, max_request_bytes: int) -> Limits:
    """Parser limits of the envelope: depth and member counts only."""
    return Limits(
        file_bytes=max_request_bytes,
        nesting_depth=limits.nesting_depth,
        collection_items=limits.collection_items,
        string_bytes=max(max_request_bytes, 1) * 4,
    )


def _usable_id(value: Any) -> str | int | None:
    if isinstance(value, str) or type(value) is int:
        return value
    return None


def parse(raw: bytes, catalog: DiagnosticCatalog, limits: Limits) -> Message:
    """Parse one message or raise ``Rejection``; never echoes input."""

    def malformed(code: int, id: str | int | None = None) -> Rejection:
        made = catalog.make(
            "security.malformed-input",
            evidence={"format": "json"},
            format="JSON-RPC 2.0",
        )
        return Rejection(code, made, id)

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise malformed(PARSE_ERROR) from None
    try:
        value = parse_json(text, limits)
    except TextError as error:
        if error.code == "security.limit-exceeded":
            made = catalog.make(
                error.code, evidence=error.evidence, **error.facts
            )
            raise Rejection(INVALID_REQUEST, made) from None
        raise malformed(PARSE_ERROR) from None
    if not isinstance(value, dict):
        raise malformed(INVALID_REQUEST)
    identifier = _usable_id(value.get("id"))
    if value.get("jsonrpc") != "2.0":
        raise malformed(INVALID_REQUEST, identifier)
    method = value.get("method")
    if method is None and ("result" in value or "error" in value):
        return Message(RESPONSE, id=identifier)
    if not isinstance(method, str):
        raise malformed(INVALID_REQUEST, identifier)
    if "id" not in value:
        return Message(NOTIFICATION, method, value.get("params"))
    if identifier is None:
        raise malformed(INVALID_REQUEST)
    return Message(REQUEST, method, value.get("params"), identifier)


def result_response(identifier: str | int, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": identifier, "result": result}


def error_response(
    identifier: str | int | None, code: int, diagnostic: Diagnostic
) -> dict[str, Any]:
    """The object of ``rpc-error.schema.json``: at most 8192 bytes."""
    message = diagnostic.message
    if len(message) > MAX_MESSAGE_CHARS:
        message = message[: MAX_MESSAGE_CHARS - 1] + "…"
    data = diagnostic.to_json()
    response = {
        "jsonrpc": "2.0",
        "id": identifier,
        "error": {"code": code, "message": message, "data": data},
    }
    if len(encode(response)) > MAX_ERROR_BYTES:
        for member in ("evidence", "fix", "file", "pointer", "constraint"):
            data.pop(member, None)
        data["message"] = message
        if isinstance(identifier, str):
            response["id"] = None
    return response


class Reply(bytes):
    """An encoded error response that also tells its JSON-RPC code
    and its diagnostic code, so that the shared server can choose the
    HTTP status without parsing its own output (baseline N-12). It is
    a ``bytes`` value: the stdio transport writes it unchanged."""

    rpc_code: int | None = None
    diagnostic: str | None = None


def error_reply(
    identifier: str | int | None, code: int, diagnostic: Diagnostic
) -> Reply:
    made = Reply(encode(error_response(identifier, code, diagnostic)))
    made.rpc_code = code
    made.diagnostic = diagnostic.code
    return made


def encode(message: dict[str, Any]) -> bytes:
    """One line of UTF-8 JSON without a line break."""
    return json.dumps(
        message, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
