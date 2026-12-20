"""Kernel: diagnostics, exit codes, redaction, JCS, log records."""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import jsonschema
import pytest

from processkit.core.kernel import jcs
from processkit.core.kernel.diagnostics import (
    CATEGORIES,
    Diagnostic,
    DiagnosticCatalog,
    ordered,
)
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.logrecord import enabled, make_record
from processkit.core.kernel.redaction import Redactor
from processkit.core.kernel.result import exit_code, outcome

REPO = Path(__file__).resolve().parents[3]
SCHEMAS = REPO / "docs" / "specs" / "cli" / "v1" / "schemas"
CODES = json.loads(
    (REPO / "ontology" / "source" / "diagnostics.json").read_text("utf-8")
)["codes"]
PEM_CERT = (
    "-----BEGIN CERTIFICATE-----\nMIIBszCCAVmgAwIB\n-----END CERTIFICATE-----"
)
PEM_KEY = (
    "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBg\n-----END PRIVATE KEY-----"
)


def catalog(patterns=()) -> DiagnosticCatalog:
    return DiagnosticCatalog(CODES, Redactor(patterns))


def diag(category: str, severity: str = "error") -> Diagnostic:
    return Diagnostic("cli.x", severity, category, "invocation", "m")


EXPECTED = {
    "cancelled": 130,
    "internal": 5,
    "usage": 2,
    "environment": 3,
    "refused": 4,
    "validation": 1,
}


@pytest.mark.req("PK-CLI-027", "PK-CLI-028")
def test_exit_code_for_each_category_and_pair() -> None:
    assert exit_code([]) == 0
    for category in CATEGORIES:
        assert exit_code([diag(category)]) == EXPECTED[category]
    for first, second in itertools.combinations(CATEGORIES, 2):
        both = [diag(second), diag(first)]
        assert exit_code(both) == EXPECTED[first]
    assert exit_code([diag("cancelled")], signal=15) == 143
    assert exit_code([diag("cancelled")], signal=2) == 130


@pytest.mark.req("PK-CLI-028")
def test_warnings_never_change_the_exit_code() -> None:
    assert exit_code([diag("usage", "warning"), diag("internal", "info")]) == 0
    assert exit_code([diag("usage", "warning"), diag("validation")]) == 1


@pytest.mark.req("PK-OUT-006")
def test_outcome_table() -> None:
    assert outcome(0, False) == "succeeded"
    assert outcome(4, False) == "refused"
    assert outcome(130, True) == "cancelled"
    assert outcome(143, False) == "cancelled"
    assert outcome(3, True) == "partial"
    assert outcome(5, True) == "partial"
    assert outcome(3, False) == "failed"
    assert outcome(1, True) == "failed"
    assert outcome(2, False) == "failed"


@pytest.mark.req("PK-OUT-007")
def test_every_catalog_code_gives_a_schema_valid_diagnostic() -> None:
    schema = json.loads((SCHEMAS / "diagnostic.schema.json").read_text("utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    made = catalog()
    for code in made.codes():
        item = made.make(code, file="a/b.json", pointer="/spec")
        validator.validate(item.to_json())
        assert item.message.count("\n") == 0


@pytest.mark.req("PK-OUT-007")
def test_unknown_code_is_a_programming_error() -> None:
    with pytest.raises(KeyError):
        catalog().make("cli.no-such-code")


@pytest.mark.req("PK-SEC-022")
def test_diagnostic_is_bounded_for_a_huge_fact() -> None:
    huge = "x" * (1 << 20)
    item = catalog().make(
        "cli.io-error",
        path=huge,
        reason=huge,
        file=huge,
        evidence={"text": huge, "line": 3},
    )
    size = len(json.dumps(item.to_json(), ensure_ascii=False).encode())
    assert size <= 4096
    assert "x" * 1100 not in json.dumps(item.to_json())


@pytest.mark.req("PK-SEC-022")
def test_limit_diagnostic_carries_facts_not_content() -> None:
    item = catalog().make(
        "security.limit-exceeded",
        file="context/standards/big.json",
        limit="limits.file-bytes",
        maximum=1048576,
        evidence={"limit": "limits.file-bytes", "maximum": 1048576},
    )
    assert item.evidence == {"limit": "limits.file-bytes", "maximum": 1048576}
    assert item.category == "validation"


@pytest.mark.req("PK-OUT-004", "PK-OUT-009")
def test_redaction_in_message_evidence_and_fix() -> None:
    made = catalog(["corp-secret-[0-9]+", "("])
    assert made.redactor.invalid == [1]
    secrets = [
        "Bearer abcdefghijklmnopqrstuvwxyz",
        PEM_CERT,
        PEM_KEY,
        "corp-secret-0042",
    ]
    for secret in secrets:
        item = made.make(
            "cli.io-error",
            path=secret,
            reason="r",
            evidence={"value": secret, "nested": [secret]},
        )
        text = json.dumps(item.to_json())
        assert "[REDACTED]" in text
        assert "abcdefghijklmnop" not in text
        assert "MIIB" not in text and "MIIE" not in text
        assert "0042" not in text
    url = made.redactor.redact("https://user:token@git.example/repo.git")
    assert url == "https://[REDACTED]@git.example/repo.git"


@pytest.mark.req("PK-STORE-055", "PK-CLI-036")
def test_category_override_for_path_codes() -> None:
    made = catalog()
    assert (
        made.make("storage.path-traversal", path="x").category == "validation"
    )
    usage = made.make("storage.path-traversal", path="x", category="usage")
    assert usage.category == "usage"
    warning = made.make(
        "storage.target-not-committed", path="a", severity="warning"
    )
    assert warning.severity == "warning" and not warning.is_error


@pytest.mark.req("PK-OUT-007")
def test_order_of_diagnostics() -> None:
    made = catalog()
    first = made.make("cli.root-normalized", directory="c", root="r")
    b = made.make("storage.invalid-encoding", file="b.json")
    a2 = made.make(
        "ontology.unknown-field", file="a.json", pointer="/z", field="z"
    )
    a1 = made.make(
        "ontology.unknown-field", file="a.json", pointer="/a", field="a"
    )
    assert ordered([first], [b, a2, a1, a1]) == (first, a1, a2, b)


@pytest.mark.req("PK-CLI-040")
def test_jcs_vectors() -> None:
    assert jcs.canonical_bytes({"b": 1, "a": [True, None, "é/\n"]}) == (
        '{"a":[true,null,"é/\\n"],"b":1}'.encode()
    )
    assert jcs.canonical_bytes({"\u20ac": 1, "\r": 2, "1": 3}) == (
        '{"\\r":2,"1":3,"\u20ac":1}'.encode()
    )
    assert jcs.canonical_bytes([]) == b"[]"
    assert jcs.canonical_bytes(-7) == b"-7"
    with pytest.raises(TypeError):
        jcs.canonical_bytes(object())
    with pytest.raises(TypeError):
        jcs.canonical_bytes({1: 2})


@pytest.mark.req("PK-CLI-012")
def test_digest_form() -> None:
    assert sha256_digest(b"") == (
        "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


@pytest.mark.req("PK-OUT-008")
def test_log_record_is_schema_valid_and_redacted() -> None:
    schema = json.loads((SCHEMAS / "log-record.schema.json").read_text("utf-8"))
    record = make_record(
        time="2026-11-11T00:00:00.000000Z",
        level="warning",
        event="cli.unknown-environment-variable",
        message="Bearer abcdefghijklmnopqrstuvwxyz",
        correlation_id="c1",
        redactor=Redactor(),
        fields={"token": "Bearer abcdefghijklmnopqrstuvwxyz"},
    )
    jsonschema.Draft202012Validator(schema).validate(record)
    assert "abcdefghij" not in json.dumps(record)
    assert enabled("warning", "warning") and not enabled("debug", "warning")
    assert enabled("error", "debug")


@pytest.mark.req("PK-OUT-007")
def test_a_variant_changes_only_the_message_and_the_fix() -> None:
    """PK1-P8: another wording of one code; codes, categories,
    severities, scopes, and next actions have one value per code."""
    seen = 0
    for code, entry in CODES.items():
        for name, variant in entry.get("variants", {}).items():
            seen += 1
            assert set(variant) <= {"message", "fix"}, (code, name)
            assert variant, (code, name)
            plain = catalog().make(code, file="f", path="p").to_json()
            other = (
                catalog().make(code, file="f", path="p", variant=name).to_json()
            )
            assert (other["message"], other.get("fix")) != (
                plain["message"],
                plain.get("fix"),
            )
            assert set(other) == set(plain), (code, name)
            for key in set(plain) - {"message", "fix"}:
                assert other[key] == plain[key], (code, name, key)
    assert seen >= 4
    with pytest.raises(KeyError):
        catalog().make("cli.plan-stale", variant="missing")
