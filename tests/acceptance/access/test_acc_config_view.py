"""access-control@v1 PK-ACC-034 and security@v1 limits: the operator
keys of the shared server, their defaults, and their sources in
``processkit config view -o json``."""

from __future__ import annotations

import helpers_access as ha
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

# interfaces.yaml operator_configuration (and security@v1 limits
# transport): every key that has a default.
DEFAULTS = {
    "auth.authenticators": [],
    "auth.anonymous": False,
    "auth.oidc.user-claim": "sub",
    "auth.oidc.groups-claim": "groups",
    "auth.trusted-proxy.user-header": "X-Remote-User",
    "auth.trusted-proxy.group-header": "X-Remote-Group",
    "access.impersonators": [],
    "limits.principal-requests-per-minute": 600,
    "limits.principal-concurrent-requests": 8,
    "limits.server-requests-per-minute": 6000,
    "transport.allowed-origins": [],
    "transport.max-header-bytes": 16384,
    "transport.header-timeout-seconds": 10,
    "transport.idle-timeout-seconds": 60,
    "transport.max-connections": 256,
}


def values(result) -> dict[str, dict]:
    env = h2.envelope(result, rc=0)
    h1.assert_schema(env["data"], "cli", "config-report.schema.json")
    keys = [v["key"] for v in env["data"]["values"]]
    assert keys == sorted(set(keys)), keys
    return {v["key"]: v for v in env["data"]["values"]}


@pytest.mark.req("PK-ACC-034", "PK-ACC-012", "PK-SEC-020", "PK-SEC-023")
def test_operator_keys_have_their_defaults(cli, fx):
    found = values(cli("config", "view", "-o", "json", cwd=fx.repo))
    for key, default in DEFAULTS.items():
        assert key in found, key
        assert found[key]["value"] == default, found[key]
        assert found[key]["source"] == "default", found[key]
        assert found[key]["origin"] is None


@pytest.mark.req("PK-ACC-034", "PK-ACC-011")
def test_operator_file_is_the_source_of_set_keys(cli, fx, pki, issuer,
                                                 home):
    doc = ha.merged(
        ha.base_config(pki, issuer,
                       authenticators=("trusted-proxy", "oidc", "x509")),
        {"auth": {"anonymous": True,
                  "oidc": {"user-claim": "email"},
                  "x509": {"revocation-list": str(pki.crl())}},
         "access": {"impersonators": ["alice"]},
         "limits": {"principal-requests-per-minute": 5,
                    "principal-concurrent-requests": 2,
                    "server-requests-per-minute": 8}})
    path = ha.write_config(home, doc)
    found = values(cli("config", "view", "-o", "json", "--config",
                       str(path), cwd=fx.repo))

    def flat(prefix: str, table: dict):
        for key, value in table.items():
            if isinstance(value, dict):
                yield from flat(f"{prefix}{key}.", value)
            else:
                yield f"{prefix}{key}", value

    for key, value in flat("", doc):
        if key == "schema-version":
            continue
        assert key in found, key
        assert found[key]["source"] == "operator", found[key]
        assert found[key]["origin"] == str(path), found[key]
        if not found[key]["redacted"]:
            assert found[key]["value"] == value, found[key]
    assert found["auth.oidc.groups-claim"]["source"] == "default"
    key_text = pki.server.key.read_text(encoding="ascii")
    ha.absent(h2.envelope(
        cli("config", "view", "-o", "json", "--config", str(path),
            cwd=fx.repo))["data"].__repr__(),
        key_text.splitlines()[1])
