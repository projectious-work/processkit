"""Text output: a projection of the result, not a contract
(PK-CLI-002, PK-CLI-050)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from processkit.cli.render.yaml_out import to_yaml
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.result import OperationResult

_KEPT = "\n\t"


def plain(text: str) -> str:
    """Replace C0 and C1 control characters, except LF and TAB, by a
    visible escape, so that no control sequence reaches a terminal
    (PK-CLI-026, PK-SEC-001)."""
    if text.isprintable():
        return text
    return "".join(
        char
        if char in _KEPT or not (ord(char) < 0x20 or 0x7F <= ord(char) < 0xA0)
        else f"\\x{ord(char):02x}"
        for char in text
    )


def diagnostic(item: Diagnostic) -> str:
    """Severity, code, and message; the fix, if any, is the last line."""
    lines = [f"{item.severity}: {item.code}: {item.message}"]
    where = " ".join(part for part in (item.file, item.pointer) if part)
    if where:
        lines.append(f"  at: {where}")
    if item.constraint:
        lines.append(f"  constraint: {item.constraint}")
    if item.fix:
        lines.append(f"  fix: {item.fix}")
    return "\n".join(lines) + "\n"


def plan(plan: Mapping[str, Any]) -> str:
    """One line per plan entry: ``<action> <path>``."""
    lines = [f"Plan for {plan['operation']} in {plan['root']}:"]
    lines += [f"  {c['action']} {c['path']}" for c in plan["changes"]]
    if not plan["changes"]:
        lines.append("  no changes")
    return "\n".join(lines) + "\n"


def _table(rows: list[list[str]]) -> str:
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    return "".join(
        "  ".join(
            cell.ljust(w) for cell, w in zip(row, widths, strict=True)
        ).rstrip()
        + "\n"
        for row in rows
    )


def _listing(data: Mapping[str, Any], wide: bool) -> str:
    head = ["NAME", "NAMESPACE", "KIND", "VALID", "TITLE"]
    if wide:
        head += ["PATH", "DIGEST", "UNCOMMITTED", "ORIGIN"]
    rows = [head]
    for entry in data["items"]:
        status = entry["status"]
        row = [
            entry["ref"]["name"],
            entry["ref"]["namespace"],
            entry["ref"]["kind"],
            status["validation"]["outcome"],
            str(entry["item"].get("spec", {}).get("title", "")),
        ]
        if wide:
            row += [
                status["source"]["path"],
                status["digest"],
                str(status["uncommitted"]).lower(),
                status["provenance"]["origin"]["upstream"] or "-",
            ]
        rows.append(row)
    out = _table(rows)
    if data["nextCursor"]:
        out += f"next cursor: {data['nextCursor']}\n"
    return out


def _context(data: Mapping[str, Any]) -> str:
    """Entries with their match bases, then what was left out."""
    rows = [["NAME", "NAMESPACE", "KIND", "TRUST", "BASIS"]]
    for entry in data["items"]:
        ref = entry["ref"]
        basis = ", ".join(
            b["type"] + (f" {b['value']}" if "value" in b else "")
            for b in entry["basis"]
        )
        rows.append(
            [ref["name"], ref["namespace"], ref["kind"], entry["trust"], basis]
        )
    out = _table(rows)
    for left in data["excluded"]["items"]:
        ref = left["ref"]
        out += (
            f"excluded ({left['reason']}): "
            f"{ref['kind']}/{ref['namespace']}/{ref['name']}\n"
        )
    pinned = data["excluded"].get("pinned")
    if pinned:
        out += f"excluded by the pinned profiles: {pinned['count']}\n"
    return out


def _fetched(data: Mapping[str, Any]) -> str:
    """What ``fetch`` resolved and stored."""
    out = "".join(
        f"resolved {row['upstream']} {row['ref']} "
        f"{row['commit'] or '(not resolved)'}\n"
        for row in data["refs"]
    )
    out += "".join(
        f"{row['result']} {row['commit']} {row['source']} "
        f"(for {', '.join(row['for'])})\n"
        for row in data["commits"]
    )
    return out


def render(result: OperationResult, command: str, wide: bool) -> str:
    """Text of a result for standard output."""
    data = result.data
    out = ""
    if command == "version" and data:
        out = "".join(
            f"{key}: {', '.join(v) if isinstance(v, list) else v}\n"
            for key, v in data.items()
        )
        if not result.text.get("stamped", True):
            out += (
                "note: unstamped source tree; sourceCommit is a placeholder\n"
            )
    elif command == "get" and data:
        out = _listing(data, wide)
    elif command == "get context" and data:
        out = _context(data)
    elif command in ("lock", "migrate"):
        # The summary is shown with the plan, before the prompt.
        out = ""
    elif command == "fetch" and data:
        out = _fetched(data)
    elif command == "validate" and data and "items" in data:
        out = "".join(
            f"{row['status']['validation']['outcome']} "
            f"{row['ref']['kind']}/{row['ref']['namespace']}/{row['ref']['name']}\n"
            for row in data["items"]
        )
        out += f"outcome: {data['outcome']}\n"
    elif command == "api-resources" and data:
        kinds = result.text.get("kinds", {})
        rows = [["CONCEPT", "PLURAL", "SHORT", "CLASS", "SIDE"]]
        for entry in data["concepts"]:
            names = kinds.get(entry["name"], {})
            rows.append(
                [
                    entry["name"],
                    names.get("plural", ""),
                    names.get("short", ""),
                    entry["class"],
                    entry["side"],
                ]
            )
        out = _table(rows)
    elif command == "config view" and data:
        rows = [["KEY", "VALUE", "SOURCE", "ORIGIN"]]
        for row in data["values"]:
            rows.append(
                [
                    row["key"],
                    to_yaml(row["value"]).strip().replace("\n", " "),
                    row["source"],
                    row["origin"] or "",
                ]
            )
        out = _table(rows)
    elif command == "auth can-i" and data:
        granted = data["grantedBy"]
        out = data["decision"]
        if granted:
            out += (
                f" {granted['binding']} ({granted['role']}, "
                f"rule {granted['rule']})"
            )
        out += "\n"
    elif data is not None:
        out = to_yaml(data)
    if result.changes:
        out += "".join(f"{c['action']} {c['path']}\n" for c in result.changes)
    return out
