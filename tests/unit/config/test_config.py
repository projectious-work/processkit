"""Configuration layers (WP-08)."""

from __future__ import annotations

import jsonschema
import pytest

from fakes.context import services
from processkit.core.config import effective
from processkit.core.config.operator import load_operator
from processkit.core.config.project import ProjectConfig, load_project
from processkit.core.kernel.redaction import Redactor

S = services()
HEAD = "schema-version = 1\n"


def project(text: str):
    return load_project(text.encode(), S.keys, S.schemas, S.catalog)


def operator(text: str):
    return load_operator(
        text.encode(), "/etc/op.toml", S.keys, S.schemas, S.catalog
    )


def codes(diagnostics) -> list[tuple[str, str]]:
    return [(d.code, d.evidence.get("key", "")) for d in diagnostics]


@pytest.mark.req("PK-CONFIG-001", "PK-CONFIG-005")
def test_project_unknown_key_and_version() -> None:
    config, found = project(HEAD + 'colour = "red"\n[content]\nfoo = 1\n')
    assert codes(found) == [
        ("cli.config-unknown-key", "colour"),
        ("cli.config-unknown-key", "content.foo"),
    ]
    assert all(d.category == "validation" for d in found)
    for text in ("", "schema-version = 2\n", 'schema-version = "1"\n'):
        _, found = project(text)
        assert [d.code for d in found] == ["cli.config-version-unsupported"]
    _, found = project("schema-version = 1\n[content\n")
    assert [d.code for d in found] == ["security.malformed-input"]


@pytest.mark.req("PK-CONFIG-002", "PK-SEC-019")
@pytest.mark.parametrize(
    ("text", "key", "code"),
    [
        ('listen = "0.0.0.0:8443"', "listen", "cli.config-forbidden-key"),
        (
            '[auth]\nauthenticators = ["oidc"]',
            "auth.authenticators",
            "cli.config-forbidden-key",
        ),
        (
            "[limits]\nfile-bytes = 100",
            "limits.file-bytes",
            "cli.config-forbidden-key",
        ),
        (
            "[transport]\nmax-connections = 1",
            "transport.max-connections",
            "cli.config-forbidden-key",
        ),
        (
            "[mcp]\nlist-max-items = 5",
            "mcp.list-max-items",
            "cli.config-forbidden-key",
        ),
        (
            "[mcp]\ngroup-profiles = []",
            "mcp.group-profiles",
            "cli.config-unknown-key",
        ),
        (
            '[server]\ncommand = "sh"',
            "server.command",
            "cli.config-forbidden-key",
        ),
        (
            '[logging]\nlevel = "debug"',
            "logging.level",
            "cli.config-forbidden-key",
        ),
        (
            '[inheritance]\nimport-access-rules = ["x"]',
            "inheritance.import-access-rules",
            "cli.config-unknown-key",
        ),
    ],
)
def test_project_forbidden_keys(text: str, key: str, code: str) -> None:
    _, found = project(HEAD + text + "\n")
    assert codes(found) == [(code, key)]


@pytest.mark.req("PK-STORE-042")
@pytest.mark.parametrize(
    "value",
    ['""', '"/abs"', '"a/../b"', '"."', '"./"', '".git/x"', '".processkit"'],
)
def test_invalid_content_directory(value: str) -> None:
    _, found = project(HEAD + f"[content]\ndirectory = {value}\n")
    assert [d.code for d in found] == ["storage.invalid-content-directory"]
    assert found[0].category == "usage"


@pytest.mark.req("PK-CONFIG-001", "PK-DOC-003")
def test_frozen_project_shapes_are_accepted() -> None:
    config, found = project(
        HEAD
        + 'profiles = ["cli", "service"]\n'
        + '[content]\ndirectory = "gov/content/"\n'
        + "[briefing]\nbudget-bytes = 8192\n"
        + '[downstream]\nrestricted = ["Standard/secret"]\n'
        + '[[document-sources]]\npattern = "handbook/*.md"\n'
        + 'namespace = "root"\nlabels = { area = "handbook" }\n'
        + 'triggers = ["Onboarding"]\n'
        + '[[upstream]]\nname = "company"\n'
        + 'source = "https://git.example/gov.git"\nref = "main"\n'
        + '[[winner]]\nitem = "Standard/x"\nupstream = "company"\n'
    )
    assert found == []
    assert config.content_directory == "gov/content"
    assert config.profiles == ("cli", "service")
    assert config.document_sources[0].pattern == "handbook/*.md"
    assert config.document_sources[0].triggers == ("Onboarding",)
    assert config.upstreams[0]["name"] == "company"


@pytest.mark.req("PK-CONFIG-001")
def test_invalid_project_values() -> None:
    _, found = project(
        HEAD + 'profiles = ["Bad"]\n[briefing]\nbudget-bytes = 1\n'
    )
    assert {d.code for d in found} == {"cli.config-invalid-value"}
    _, found = project(HEAD + '[[document-sources]]\npattern = "a.txt"\n')
    assert {d.code for d in found} == {"cli.config-invalid-value"}


@pytest.mark.req("PK-SEC-028")
def test_upstream_user_information_is_forbidden_and_not_echoed() -> None:
    _, found = project(
        HEAD
        + '[[upstream]]\nname = "c"\nref = "main"\n'
        + 'source = "https://user:token@git.example/repo.git"\n'
    )
    assert [d.code for d in found] == ["cli.config-forbidden-key"]
    assert "token" not in str(found[0].to_json())


@pytest.mark.req("PK-SEC-020", "PK-SEC-017")
def test_operator_limits_are_range_checked_never_clamped() -> None:
    for text in (
        "[limits]\nfile-bytes = 0",
        "[limits]\nfile-bytes = 16777217",
        "[transport]\nmax-connections = 0",
        "[mcp]\nlist-max-items = 1001",
        "[limits]\nprincipal-requests-per-minute = 60001",
        "[limits]\nnesting-depth = true",
    ):
        values, found = operator(HEAD + text + "\n")
        assert [d.code for d in found] == ["cli.config-invalid-value"], text
        assert values == {}
    values, found = operator(HEAD + "[limits]\nfile-bytes = 4194304\n")
    assert found == [] and values == {"limits.file-bytes": 4194304}
    made = effective.settings(S.keys, values, effective.Invocation())
    assert made.limits.file_bytes == 4194304 and made.limits.nesting_depth == 64


@pytest.mark.req("PK-CONFIG-001", "PK-CONFIG-005", "PK-OUT-009")
def test_operator_keys() -> None:
    values, found = operator(
        HEAD
        + '[logging]\nlevel = "info"\n[redaction]\npatterns = ["s-[0-9]+"]\n'
        + '[auth]\nauthenticators = ["oidc"]\n'
        + '[auth.oidc]\nissuer = "https://id.example.com"\n'
        + '[tls]\ncertificate = "/etc/tls.pem"\n'
    )
    assert found == []
    assert values["auth.oidc.issuer"] == "https://id.example.com"
    for text, code in (
        ("nope = 1", "cli.config-unknown-key"),
        ('[logging]\nlevel = "loud"', "cli.config-invalid-value"),
        ('[logging]\nsink = "file"', "cli.config-invalid-value"),
        (
            '[logging]\nsink = "file"\nfile = "relative.log"',
            "cli.config-invalid-value",
        ),
        ('[redaction]\npatterns = ["("]', "cli.config-invalid-value"),
        ('[transport]\nallowed-origins = ["*"]', "cli.config-invalid-value"),
        ('[auth]\nauthenticators = ["local"]', "cli.config-invalid-value"),
        ('[tls]\ncertificate = "rel.pem"', "cli.config-invalid-value"),
    ):
        _, found = operator(HEAD + text + "\n")
        assert code in [d.code for d in found], text
    _, found = operator("[logging]\n")
    assert [d.code for d in found] == ["cli.config-version-unsupported"]
    _, found = operator("schema-version = 1\n[lim")
    assert [d.code for d in found] == ["security.malformed-input"]


@pytest.mark.req("PK-CONFIG-003", "PK-CONFIG-006", "PK-CONFIG-007")
def test_report_lists_every_key_once_with_sources() -> None:
    config, _ = project(HEAD + 'profiles = ["cli"]\n')
    values, _ = operator(
        HEAD
        + '[logging]\nlevel = "info"\n[redaction]\npatterns = ["corp-[0-9]+"]\n'
        + '[auth.oidc]\nissuer = "https://corp-0042.example"\n'
    )
    redactor = Redactor(values["redaction.patterns"])
    invocation = effective.Invocation(
        log_level_flag="error", log_level_env="debug"
    )
    data = effective.report(
        S.keys,
        config,
        "/repo/processkit.toml",
        values,
        "/etc/op.toml",
        True,
        invocation,
        [],
        redactor,
    )
    schema = S.schemas.validator(
        "https://schemas.projectious.work/processkit/v1/cli/"
        "config-report.schema.json"
    )
    schema.validate(data)
    keys = [row["key"] for row in data["values"]]
    assert keys == sorted(S.keys.keys) and len(set(keys)) == len(keys)
    rows = {row["key"]: row for row in data["values"]}
    assert rows["logging.level"]["value"] == "error"
    assert rows["logging.level"]["source"] == "flag"
    assert rows["logging.level"]["overridden"] == [
        {"source": "operator", "origin": "/etc/op.toml"},
        {"source": "environment", "origin": "PROCESSKIT_LOG_LEVEL"},
    ]
    assert rows["profiles"] == {
        "key": "profiles",
        "value": ["cli"],
        "source": "project",
        "origin": "/repo/processkit.toml",
        "redacted": False,
    }
    assert rows["limits.file-bytes"]["source"] == "default"
    assert rows["limits.file-bytes"]["value"] == 1048576
    assert rows["auth.oidc.issuer"]["value"] == "[REDACTED]"
    assert rows["auth.oidc.issuer"]["redacted"] is True
    assert "corp-0042" not in str(data)
    env_only = effective.report(
        S.keys,
        ProjectConfig(),
        None,
        {},
        None,
        False,
        effective.Invocation(log_level_env="debug"),
        [],
        Redactor(),
    )
    jsonschema.Draft202012Validator.check_schema({})
    row = {r["key"]: r for r in env_only["values"]}["logging.level"]
    assert (row["value"], row["source"]) == ("debug", "environment")
    assert env_only["files"] == [
        {"layer": "operator", "path": None, "loaded": False}
    ]


@pytest.mark.req("PK-CONFIG-007")
def test_report_lists_rejected_settings() -> None:
    config, found = project(HEAD + "[limits]\nfile-bytes = 100\n")
    data = effective.report(
        S.keys,
        config,
        "/repo/processkit.toml",
        {},
        None,
        False,
        effective.Invocation(),
        found,
        Redactor(),
    )
    assert data["rejected"] == [
        {
            "key": "limits.file-bytes",
            "source": "project",
            "origin": "/repo/processkit.toml",
            "code": "cli.config-forbidden-key",
        }
    ]
