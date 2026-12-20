"""Operator keys and codes of access-control@v1 and security@v1
(WP5-01; PK-ACC-011, PK-ACC-034, PK-SEC-017, -019, -020, -023)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from fakes.context import services
from processkit.core.config import effective
from processkit.core.config.operator import load_operator
from processkit.core.config.project import ProjectConfig, load_project
from processkit.core.kernel.redaction import Redactor

S = services()
HEAD = "schema-version = 1\n"
SPEC = Path(__file__).resolve().parents[3] / "docs" / "specs"
ACCESS = yaml.safe_load(
    (SPEC / "access-control/v1/interfaces.yaml").read_text("utf-8")
)
SECURITY = yaml.safe_load(
    (SPEC / "security/v1/interfaces.yaml").read_text("utf-8")
)


def operator(text: str):
    return load_operator(
        (HEAD + text).encode(), "/etc/op.toml", S.keys, S.schemas, S.catalog
    )


def project(text: str):
    return load_project((HEAD + text).encode(), S.keys, S.schemas, S.catalog)


def codes(found) -> list[tuple[str, str]]:
    return [(d.code, (d.evidence or {}).get("key", "")) for d in found]


@pytest.mark.req("PK-ACC-034")
def test_the_catalog_holds_every_owned_code_of_both_versions() -> None:
    known = set(S.catalog.codes())
    for document in (ACCESS, SECURITY):
        for entry in document["errors"]["owned"]:
            assert entry["code"] in known, entry["code"]
    data = S.catalog._codes
    for entry in ACCESS["errors"]["owned"]:
        if "category" not in entry:
            continue
        found = data[entry["code"]]
        assert found["category"] == entry["category"], entry["code"]
        assert found["nextAction"] == entry["next_action"], entry["code"]
        assert found["scope"] == entry["scope"], entry["code"]


_TYPES = {
    "string": "string",
    "boolean": "boolean",
    "integer": "integer",
    "list of strings": "string-list",
}


@pytest.mark.req("PK-ACC-034", "PK-SEC-020")
def test_every_operator_key_has_the_listed_type_default_ceiling() -> None:
    keys = S.keys.layer("operator")
    listed = ACCESS["operator_configuration"]["keys"]
    assert len(listed) == 18
    for entry in listed:
        found = keys[entry["key"]]
        declared = re.sub(r" \(.*", "", str(entry["type"]))
        declared = declared.split(",")[0]
        assert found["type"] == _TYPES[declared], entry["key"]
        default = entry["default"]
        if isinstance(default, str) and default.startswith("none"):
            default = None
        assert found["default"] == default, entry["key"]
        if "ceiling" in entry:
            assert found["maximum"] == entry["ceiling"]
            assert found["minimum"] == 1 and found["limit"] is True
    for entry in SECURITY["limits"]["transport"]:
        found = keys[entry["key"]]
        assert found["default"] == entry["default"]
        assert found["maximum"] == entry["ceiling"]
    assert keys["tls.private-key"]["credentialFile"] is True
    assert keys["transport.allowed-origins"]["default"] == []


@pytest.mark.req("PK-ACC-011", "PK-ACC-034", "PK-SEC-020", "PK-SEC-023")
@pytest.mark.parametrize(
    ("text", "key"),
    [
        ('[auth]\nauthenticators = ["local"]', "auth.authenticators"),
        ('[auth]\nauthenticators = ["oidc", "oidc"]', "auth.authenticators"),
        ('[auth]\nauthenticators = "oidc"', "auth.authenticators"),
        ('[auth]\nanonymous = "yes"', "auth.anonymous"),
        ('[tls]\ncertificate = "server.pem"', "tls.certificate"),
        ('[tls]\nprivate-key = "./server.key"', "tls.private-key"),
        ('[auth.x509]\nca-bundle = "ca.pem"', "auth.x509.ca-bundle"),
        (
            '[auth.x509]\nrevocation-list = "crl.pem"',
            "auth.x509.revocation-list",
        ),
        (
            '[auth.trusted-proxy]\nca-bundle = "ca.pem"',
            "auth.trusted-proxy.ca-bundle",
        ),
        ('[auth.oidc]\nissuer = "http://id.example"', "auth.oidc.issuer"),
        ('[auth.oidc]\nissuer = "id.example"', "auth.oidc.issuer"),
        (
            '[auth.oidc]\nissuer = "https://u:p@id.example"',
            "auth.oidc.issuer",
        ),
        (
            '[auth.oidc]\nissuer = "https://id.example/?x=1"',
            "auth.oidc.issuer",
        ),
        (
            '[auth.oidc]\naudience = "http://pk.example/mcp"',
            "auth.oidc.audience",
        ),
        (
            '[auth.oidc]\naudience = "https://pk.example/mcp#f"',
            "auth.oidc.audience",
        ),
        (
            "[auth.trusted-proxy]\nallowed-names = []",
            "auth.trusted-proxy.allowed-names",
        ),
        (
            '[auth.trusted-proxy]\nallowed-names = "proxy"',
            "auth.trusted-proxy.allowed-names",
        ),
        (
            '[auth.trusted-proxy]\nuser-header = "X Remote"',
            "auth.trusted-proxy.user-header",
        ),
        (
            '[auth.trusted-proxy]\ngroup-header = "X-Group:"',
            "auth.trusted-proxy.group-header",
        ),
        ("[access]\nimpersonators = [1]", "access.impersonators"),
        (
            "[limits]\nprincipal-requests-per-minute = 0",
            "limits.principal-requests-per-minute",
        ),
        (
            "[limits]\nprincipal-requests-per-minute = 60001",
            "limits.principal-requests-per-minute",
        ),
        (
            "[limits]\nprincipal-concurrent-requests = 257",
            "limits.principal-concurrent-requests",
        ),
        (
            "[limits]\nserver-requests-per-minute = 600001",
            "limits.server-requests-per-minute",
        ),
        ("[transport]\nmax-connections = 5000", "transport.max-connections"),
        ("[transport]\nmax-header-bytes = 0", "transport.max-header-bytes"),
        (
            "[transport]\nheader-timeout-seconds = 61",
            "transport.header-timeout-seconds",
        ),
        (
            "[transport]\nidle-timeout-seconds = 601",
            "transport.idle-timeout-seconds",
        ),
        ('[transport]\nallowed-origins = ["*"]', "transport.allowed-origins"),
        (
            '[transport]\nallowed-origins = ["null"]',
            "transport.allowed-origins",
        ),
        (
            '[transport]\nallowed-origins = ["https://ui.example/app"]',
            "transport.allowed-origins",
        ),
        (
            '[transport]\nallowed-origins = ["https://ui.example/"]',
            "transport.allowed-origins",
        ),
        (
            '[transport]\nallowed-origins = ["https://u@ui.example"]',
            "transport.allowed-origins",
        ),
        (
            '[transport]\nallowed-origins = ["https://ui.example?x=1"]',
            "transport.allowed-origins",
        ),
    ],
)
def test_invalid_operator_values(text: str, key: str) -> None:
    values, found = operator(text)
    assert codes(found) == [("cli.config-invalid-value", key)]
    assert key not in values
    assert found[0].category == "validation"


@pytest.mark.req("PK-ACC-034")
def test_the_example_of_the_interface_catalog_loads() -> None:
    example = ACCESS["operator_configuration"]["example"]
    values, found = load_operator(
        example.encode(), "/etc/op.toml", S.keys, S.schemas, S.catalog
    )
    assert found == []
    assert values["auth.authenticators"] == ["oidc", "x509"]
    assert values["auth.oidc.audience"] == "https://pk.example.com/mcp"
    values, found = operator(
        '[auth.trusted-proxy]\nallowed-names = ["proxy-p"]\n'
        'user-header = "X-User"\ngroup-header = "x-group"\n'
        '[auth.oidc]\nissuer = "https://127.0.0.1:8443/realms/a"\n'
        '[transport]\nallowed-origins = ["https://ui.example", '
        '"http://localhost:8080"]\n'
    )
    assert found == []
    assert values["auth.trusted-proxy.user-header"] == "X-User"


@pytest.mark.req("PK-ACC-011", "PK-SEC-019", "PK-SEC-017")
@pytest.mark.parametrize(
    ("text", "key", "code"),
    [
        (
            '[auth]\nauthenticators = ["oidc"]',
            "auth.authenticators",
            "cli.config-forbidden-key",
        ),
        (
            '[auth.oidc]\nissuer = "https://id.example"',
            "auth.oidc.issuer",
            "cli.config-forbidden-key",
        ),
        (
            '[tls]\ncertificate = "/etc/s.pem"',
            "tls.certificate",
            "cli.config-forbidden-key",
        ),
        (
            "[limits]\nprincipal-requests-per-minute = 1",
            "limits.principal-requests-per-minute",
            "cli.config-forbidden-key",
        ),
        (
            "[transport]\nmax-connections = 2",
            "transport.max-connections",
            "cli.config-forbidden-key",
        ),
        (
            "[mcp]\nmax-request-bytes = 10",
            "mcp.max-request-bytes",
            "cli.config-forbidden-key",
        ),
        (
            '[access]\nimpersonators = ["alice"]',
            "access.impersonators",
            "cli.config-unknown-key",
        ),
        (
            '[inheritance]\nimport-access-rules = ["company"]',
            "inheritance.import-access-rules",
            "cli.config-unknown-key",
        ),
    ],
)
def test_no_access_key_is_accepted_in_project_configuration(
    text: str, key: str, code: str
) -> None:
    """E-01 (PK-SEC-019 first) and N-01 (``access.*`` is unknown)."""
    _, found = project(text)
    assert (code, key) in codes(found)
    assert all(d.is_error for d in found)


@pytest.mark.req("PK-ACC-034")
def test_config_view_lists_every_key_with_its_source() -> None:
    values, found = operator(
        '[auth]\nauthenticators = ["x509"]\n'
        "[limits]\nprincipal-requests-per-minute = 5\n"
    )
    assert found == []
    report = effective.report(
        S.keys,
        ProjectConfig(),
        None,
        values,
        "/etc/op.toml",
        True,
        effective.Invocation(),
        [],
        Redactor(),
    )
    rows = {row["key"]: row for row in report["values"]}
    for entry in ACCESS["operator_configuration"]["keys"]:
        assert entry["key"] in rows
    assert rows["auth.authenticators"]["source"] == "operator"
    assert rows["limits.principal-requests-per-minute"]["value"] == 5
    assert rows["auth.anonymous"]["source"] == "default"
    assert rows["tls.private-key"]["value"] is None


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
def test_the_dependency_record_equals_the_declared_dependencies() -> None:
    import tomllib

    repo = Path(__file__).resolve().parents[3]
    project_table = tomllib.loads((repo / "pyproject.toml").read_text("utf-8"))[
        "project"
    ]
    text = (repo / "docs/dependencies.md").read_text("utf-8")

    def rows(heading: str) -> set[str]:
        section = text.split(heading, 1)[1].split("\n## ", 1)[0]
        return set(re.findall(r"^\| `([a-z0-9-]+)` \|", section, flags=re.M))

    def names(entries) -> set[str]:
        return {
            re.split(r"[<>=!~ ]", entry, maxsplit=1)[0] for entry in entries
        }

    assert rows("# Runtime dependencies") == names(
        project_table["dependencies"]
    )
    extra = project_table["optional-dependencies"]["server"]
    assert rows("## Optional extra `server`") == names(extra)
    assert names(extra) == {"cryptography", "h11", "pyjwt"}
