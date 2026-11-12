"""access-control@v1 J10 and security@v1 journey 7: start-up conditions
of the shared server, operator-only configuration, and the owner-only
TLS key file."""

from __future__ import annotations

import os
import socket

import helpers_access as ha
import helpers_mcp as hm
import helpers_part1 as h1
import pytest

TLS = "access.tls-not-configured"
NO_AUTH = "access.no-authenticator"
MISSING_KEY = "access.config-missing-key"
PERMISSIONS = "security.credential-file-permissions"
UNUSABLE = "access.file-unusable"
INVALID = "cli.config-invalid-value"
MATERIAL = (".pem", ".key", ".crt", ".csr", ".cer", ".p12", ".srl")


def material(*roots) -> set[str]:
    """Files that look like key or certificate material."""
    found = set()
    for root in roots:
        for path in root.rglob("*"):
            if path.is_file() and (path.suffix in MATERIAL or
                                   b"-----BEGIN" in path.read_bytes()):
                found.add(str(path))
    return found


def copy_key(pki, tmp_path, mode: int, name: str = "server.key"):
    path = tmp_path / name
    path.write_bytes(pki.server.key.read_bytes())
    path.chmod(mode)
    return path


@pytest.mark.req("PK-ACC-030", "PK-ACC-032", "PK-ACC-050",
                 "access-control/J10")
def test_refuses_to_start_without_tls_and_creates_no_material(
        cli, fx, home, pki, issuer):
    """J10 steps 1 and 7."""
    before = material(fx.repo, home)
    requests = len(issuer.requests)
    ha.refused(cli, fx.repo, None).has(TLS, 1)
    ha.refused(cli, fx.repo, {"schema-version": 1}).has(TLS, 1)
    half = ha.base_config(pki, issuer)
    del half["tls"]["private-key"]
    ha.refused(cli, fx.repo, half).has(TLS, 1)
    assert material(fx.repo, home) == before
    assert len(issuer.requests) == requests


@pytest.mark.req("PK-ACC-030", "PK-ACC-050", "access-control/J10")
@pytest.mark.parametrize("listed", [None, []], ids=["absent", "empty"])
def test_refuses_to_start_without_an_authenticator(cli, fx, pki, listed):
    """J10 step 2."""
    doc = ha.base_config(pki, authenticators=())
    del doc["auth"]
    if listed is not None:
        doc["auth"] = {"authenticators": listed}
    ha.refused(cli, fx.repo, doc).has(NO_AUTH, 1)


@pytest.mark.req("PK-ACC-034", "PK-ACC-050", "access-control/J10")
@pytest.mark.parametrize("chain,key", [
    (("oidc",), "auth.oidc.audience"),
    (("oidc",), "auth.oidc.issuer"),
    (("x509",), "auth.x509.ca-bundle"),
    (("trusted-proxy",), "auth.trusted-proxy.ca-bundle"),
    (("trusted-proxy",), "auth.trusted-proxy.allowed-names"),
    (("oidc", "x509"), "auth.x509.ca-bundle"),
])
def test_refuses_to_start_without_a_required_key(cli, fx, pki, issuer,
                                                 chain, key):
    """J10 step 3."""
    doc = ha.base_config(pki, issuer, authenticators=chain)
    table = doc
    *path, last = key.split(".")
    for part in path:
        table = table[part]
    del table[last]
    failure = ha.refused(cli, fx.repo, doc).has(MISSING_KEY, 1)
    assert key in failure.stderr


@pytest.mark.req("PK-SEC-016", "PK-SEC-029", "PK-ACC-034", "PK-ACC-050",
                 "access-control/J10", "security/J7")
@pytest.mark.parametrize("mode", [0o644, 0o640, 0o604, 0o620])
def test_refuses_a_tls_key_that_others_can_read_or_write(
        cli, fx, pki, config, tmp_path, mode):
    """J10 step 4; security journey 7 steps 1 and 2."""
    key = copy_key(pki, tmp_path, mode)
    config["tls"]["private-key"] = str(key)
    failure = ha.refused(cli, fx.repo, config).has(PERMISSIONS, 3)
    assert str(key) in failure.stderr
    assert f"{mode:04o}" in failure.stderr
    secret = key.read_text(encoding="ascii").splitlines()[1]
    ha.absent(failure.stderr, secret)


@pytest.mark.req("PK-SEC-016", "PK-SEC-029", "security/J7")
@pytest.mark.parametrize("mode", [0o600, 0o400, "link"])
def test_starts_with_an_owner_only_tls_key(cli, fx, pki, config,
                                           tmp_path, mode):
    """Security journey 7 steps 3 and 4: the bits are checked after
    symbolic links are followed; the directory is not checked."""
    tmp_path.chmod(0o755)
    if mode == "link":
        target = copy_key(pki, tmp_path, 0o600, "target.key")
        key = tmp_path / "server.key"
        os.symlink(target, key)
    else:
        key = copy_key(pki, tmp_path, mode)
    config["tls"]["private-key"] = str(key)
    with ha.serve(cli, fx.repo, config) as server:
        assert ha.exchange(server, "GET", "/healthz").status == 200


@pytest.mark.req("PK-ACC-032", "PK-ACC-050", "access-control/J10")
@pytest.mark.parametrize("key,problem", [
    ("tls.private-key", "not-pem"),
    ("tls.certificate", "not-pem"),
    ("tls.certificate", "missing"),
    ("auth.x509.ca-bundle", "not-pem"),
    ("auth.x509.ca-bundle", "missing"),
    ("auth.x509.revocation-list", "not-pem"),
    ("auth.x509.revocation-list", "missing"),
])
def test_refuses_an_unusable_configured_file(cli, fx, config, tmp_path,
                                             key, problem):
    """J10 step 5. (A missing key file is left out: the contract does
    not say whether the permission check or this check reports it.)"""
    path = tmp_path / "broken-file"
    if problem == "not-pem":
        path.write_text("this is not PEM\n", encoding="ascii")
        path.chmod(0o600)
    table = config
    *parts, last = key.split(".")
    for part in parts:
        table = table[part]
    table[last] = str(path)
    failure = ha.refused(cli, fx.repo, config).has(UNUSABLE, 3)
    assert key in failure.stderr
    assert str(path) in failure.stderr


@pytest.mark.req("PK-ACC-032", "PK-ACC-050")
def test_refuses_a_key_that_does_not_match_the_certificate(
        cli, fx, pki, config):
    other = pki.issue("/CN=another-server", ext="ext_server", rsa=True)
    config["tls"]["private-key"] = str(other.key)
    ha.refused(cli, fx.repo, config).has(UNUSABLE, 3)


@pytest.mark.req("PK-ACC-036", "PK-ACC-050", "access-control/J10")
def test_refuses_to_start_when_the_issuer_is_unreachable(cli, fx, config):
    """J10 step 6."""
    config["auth"]["oidc"]["issuer"] = (
        f"https://{ha.HOST}:{ha.free_port()}")
    ha.refused(cli, fx.repo, config).has("access.oidc-unavailable", 3)


@pytest.mark.req("PK-ACC-050")
def test_refuses_to_start_when_the_address_is_taken(cli, fx, config):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as taken:
        taken.bind((ha.HOST, 0))
        taken.listen(1)
        port = taken.getsockname()[1]
        ha.refused(cli, fx.repo, config, port=port).has(
            "access.listen-failed", 3)


@pytest.mark.req("PK-ACC-050")
@pytest.mark.parametrize("listen", ["127.0.0.1", "127.0.0.1:notaport",
                                    "127.0.0.1:99999"])
def test_invalid_listen_address_is_a_usage_error(cli, fx, config,
                                                 listen):
    ha.refused(cli, fx.repo, config, listen=listen).has(
        "cli.invalid-option-value", 2)


@pytest.mark.req("PK-ACC-050")
def test_first_failing_check_decides(cli, fx, pki, issuer, config,
                                     tmp_path):
    """The checks run in the listed order; only the first failure is
    reported."""
    nothing = ha.refused(cli, fx.repo, {"schema-version": 1})
    nothing.has(TLS, 1)
    assert NO_AUTH not in nothing.stderr

    no_key = ha.base_config(pki, issuer, authenticators=("oidc",))
    del no_key["auth"]["oidc"]["audience"]
    no_key["tls"]["private-key"] = str(copy_key(pki, tmp_path, 0o644))
    first = ha.refused(cli, fx.repo, no_key).has(MISSING_KEY, 1)
    assert PERMISSIONS not in first.stderr

    garbage = tmp_path / "garbage.key"
    garbage.write_text("this is not PEM\n", encoding="ascii")
    garbage.chmod(0o644)
    config["tls"]["private-key"] = str(garbage)
    config["auth"]["oidc"]["issuer"] = (
        f"https://{ha.HOST}:{ha.free_port()}")
    second = ha.refused(cli, fx.repo, config).has(PERMISSIONS, 3)
    assert UNUSABLE not in second.stderr
    garbage.chmod(0o600)
    third = ha.refused(cli, fx.repo, config).has(UNUSABLE, 3)
    assert "access.oidc-unavailable" not in third.stderr


@pytest.mark.req("PK-ACC-011", "PK-ACC-030", "PK-CONFIG-002",
                 "access-control/J10")
def test_repository_files_cannot_configure_authenticators(
        cli, fx, pki, issuer):
    """J10 step 8."""
    h1.append_toml(fx.repo, ha.toml({
        "auth": {"authenticators": ["oidc"],
                 "oidc": {"issuer": issuer.url, "audience": ha.AUDIENCE}},
        "tls": {"certificate": str(pki.server.cert)}}))
    doc = ha.base_config(pki, authenticators=())
    del doc["auth"]
    ha.refused(cli, fx.repo, doc).has("cli.config-forbidden-key", 1)


@pytest.mark.req("PK-ACC-034", "PK-SEC-020")
@pytest.mark.parametrize("change", [
    {"auth": {"authenticators": ["local"]}},
    {"auth": {"authenticators": ["oidc", "local"]}},
    {"auth": {"authenticators": ["oidc", "oidc"]}},
    {"auth": {"authenticators": ["ldap"]}},
    {"auth": {"authenticators": "oidc"}},
    {"auth": {"anonymous": "yes"}},
    {"tls": {"certificate": "relative/server.pem"}},
    {"auth": {"x509": {"ca-bundle": "ca.pem"}}},
    {"access": {"impersonators": "alice"}},
    {"limits": {"principal-requests-per-minute": 0}},
    {"limits": {"principal-requests-per-minute": 60001}},
    {"limits": {"principal-concurrent-requests": 257}},
    {"limits": {"server-requests-per-minute": 600001}},
    {"limits": {"server-requests-per-minute": "many"}},
], ids=lambda change: hm.jcs(change)[:60])
def test_invalid_operator_values_are_refused(cli, fx, config, change):
    ha.refused(cli, fx.repo, ha.merged(config, change)).has(INVALID, 1)


@pytest.mark.req("PK-ACC-031", "PK-ACC-033", "PK-ACC-052", "PK-ACC-055",
                 "PK-MCP-089", "access-control/J10")
def test_health_unknown_paths_and_revision(server, issuer, fx, git):
    """J10 step 9."""
    health = ha.exchange(server, "GET", "/healthz")
    assert health.status == 200
    assert health.json() == {"state": "healthy"}
    h1.assert_schema(health.json(), ha.SLUG, "health.schema.json")
    for doc in fx.docs.values():
        ha.absent(health.text, doc["metadata"]["name"])
    ha.check_headers(health)
    for method, target in (("GET", "/unknown"), ("GET", "/"),
                           ("GET", "/mcp/extra"), ("POST", "/healthz/x")):
        reply = ha.exchange(server, method, target, body=(
            b"{}" if method == "POST" else None))
        ha.rejection(reply, 404, ha.UNKNOWN_PATH)
    a = ha.alice(server, issuer)
    unknown = a.post(a.message("tools/list"), target="/unknown")
    ha.rejection(unknown, 404, ha.UNKNOWN_PATH)
    head = hm.head(git, fx.repo)
    for client in (a, ha.ci_bot(server)):
        for call in (client.ok("list", kind="Standard"),
                     client.ok("ontology")):
            assert call.doc["revision"]["commit"] == head
