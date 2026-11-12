"""More real-process journeys of the shared server (WP5-12, WP5-14):
start-up refusals (acc/J10, sec/J7), the trusted proxy (acc/J4),
anonymous access (acc/J5), decision records (acc/J16), and limits
(acc/J11, mcp/J11, sec/J9)."""

from __future__ import annotations

import datetime
import json
import os
import socket
import time
from pathlib import Path

import pytest

from fakes import access as fixture
from fakes import identity
from fakes.access import grant, rule
from fakes.context import services
from fakes.httpclient import Client, request, rpc, wait_until
from fakes.server import Caller, commit

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
RECORD = S.schemas.validator(B + "access-control/access-log-record.schema.json")
RPC_ERROR = S.schemas.validator(B + "mcp-context-serving/rpc-error.schema.json")
LIST = rpc("tools/call", {"name": "list", "arguments": {"kind": "Standard"}})
ALL = ["eng-secret", "eng-std", "fin-std"]


@pytest.fixture(scope="module")
def root(world):
    return world.repository(name="modes")


def refusal(world, root, values, *arguments, **options):
    """Start a server that must refuse: (exit code, codes, server)."""
    server = world.start(root, values, *arguments, **options)
    code = server.wait_exit()
    assert server.stdout == b""
    assert not server.listening()
    return code, server.diagnostics(), server


@pytest.mark.req(
    "PK-ACC-030", "PK-ACC-032", "PK-ACC-034", "PK-ACC-050", "PK-ACC-011"
)
def test_journey_10_start_up_conditions(world, root, tmp_path) -> None:
    before = {p for p in root.rglob("*") if ".git/" not in p.as_posix()}
    common = world.values("oidc", "x509")
    without_tls = {k: v for k, v in common.items() if not k.startswith("tls.")}
    # 1 and 7: no TLS keys at all.
    assert refusal(world, root, without_tls)[:2] == (
        1,
        ["access.tls-not-configured"],
    )
    assert refusal(world, root, None)[:2] == (1, ["access.tls-not-configured"])
    only_cert = {k: v for k, v in common.items() if k != "tls.private-key"}
    assert refusal(world, root, only_cert)[1] == ["access.tls-not-configured"]
    # 2: no authenticator.
    no_auth = {k: v for k, v in common.items() if k != "auth.authenticators"}
    assert refusal(world, root, no_auth)[:2] == (1, ["access.no-authenticator"])
    # 3: a required key of a listed authenticator is missing; the
    # first in the order of the key table is reported.
    oidc = world.values("oidc")
    no_audience = {k: v for k, v in oidc.items() if k != "auth.oidc.audience"}
    code, codes, server = refusal(world, root, no_audience)
    assert (code, codes) == (1, ["access.config-missing-key"])
    assert "auth.oidc.audience" in server.stderr()
    bare = world.material.values("oidc", "x509", "trusted-proxy")
    for key in ("auth.x509.ca-bundle", "auth.trusted-proxy.ca-bundle"):
        del bare[key]
    code, codes, server = refusal(world, root, bare)
    assert codes == ["access.config-missing-key"]
    assert "auth.oidc.issuer" in server.stderr()
    # 5: the key is not a PEM key; other unusable files.
    junk = world.material.write("junk.key", b"not a key\n")
    os.chmod(junk, 0o600)
    code, codes, server = refusal(
        world, root, {**common, "tls.private-key": junk}
    )
    assert (code, codes) == (3, ["access.file-unusable"])
    assert "tls.private-key" in server.stderr()
    for key in ("tls.certificate", "auth.x509.ca-bundle"):
        code, codes, server = refusal(world, root, {**common, key: junk})
        assert (code, codes) == (3, ["access.file-unusable"]), key
        assert key in server.stderr()
    gone = str(tmp_path / "absent.key")
    assert refusal(world, root, {**common, "tls.private-key": gone})[:2] == (
        3,
        ["access.file-unusable"],
    )
    # A revocation list without a list for the CA of a bundle, also
    # with only ``trusted-proxy`` listed (review F-09).
    foreign = world.material.write(
        "foreign-crl.pem", identity.other_authority().revocation_list()
    )
    for names in (("oidc", "x509"), ("trusted-proxy",)):
        values = world.values(*names)
        values["auth.x509.revocation-list"] = foreign
        if "trusted-proxy" in names:
            values["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
        code, codes, server = refusal(world, root, values)
        assert (code, codes) == (3, ["access.file-unusable"]), names
        assert "auth.x509.revocation-list" in server.stderr()
    # A revocation-list file that also holds a CA certificate would
    # make that CA a trust anchor: refused (delta review DR-01).
    extra = identity.other_authority()
    mixed = world.material.write(
        "mixed-crl.pem",
        world.ca.revocation_list() + extra.revocation_list() + extra.pem,
    )
    for names in (("oidc", "x509"), ("trusted-proxy",)):
        values = world.values(*names)
        values["auth.x509.revocation-list"] = mixed
        if "trusted-proxy" in names:
            values["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
        code, codes, server = refusal(world, root, values)
        assert (code, codes) == (3, ["access.file-unusable"]), names
        assert "auth.x509.revocation-list" in server.stderr()
        assert "other than revocation lists" in server.stderr()
    # A delta list, or two lists of one CA: the TLS library applies
    # one full list per CA, so a certificate that only the other list
    # revokes would pass. Refused (verification round 2, W-03, W-03a).
    victim = world.ca.client("ci-bot", "ops")
    base = world.ca.revocation_list(victim)
    hour = datetime.timedelta(hours=1)
    files = {
        "delta-after-base": base
        + world.ca.revocation_list(last_update=identity.NOW, delta=True),
        "delta-before-base": world.ca.revocation_list(
            last_update=identity.NOW, delta=False
        )
        + base,
        "delta-revokes": world.ca.revocation_list()
        + world.ca.revocation_list(victim, delta=True),
        "delta-alone": world.ca.revocation_list(victim, delta=True),
        "two-full-same-time": world.ca.revocation_list()
        + world.ca.revocation_list(victim),
        "two-full-newer-clean": base
        + world.ca.revocation_list(last_update=identity.NOW - hour),
    }
    for label, content in files.items():
        values = world.values("oidc", "x509")
        values["auth.x509.revocation-list"] = world.material.write(
            f"{label}.pem", content
        )
        code, codes, server = refusal(world, root, values)
        assert (code, codes) == (3, ["access.file-unusable"]), label
        text = server.stderr()
        assert "auth.x509.revocation-list" in text, label
        wanted = "delta" if "delta" in label else "more than one"
        assert wanted in text, label
    # 6: the issuer cannot be reached.
    dead = {
        **common,
        "auth.oidc.issuer": f"https://127.0.0.1:{identity.free_port()}",
    }
    code, codes, server = refusal(world, root, dead)
    assert (code, codes) == (3, ["access.oidc-unavailable"])
    # An issuer whose certificate the trust store does not know.
    code, codes, _ = refusal(
        world, root, common, env={"SSL_CERT_FILE": str(tmp_path / "none.pem")}
    )
    assert (code, codes) == (3, ["access.oidc-unavailable"])
    # 7 of the list: the address is in use.
    taken = socket.socket()
    taken.bind(("127.0.0.1", 0))
    taken.listen(1)
    try:
        server = world.start(root, common, port=taken.getsockname()[1])
        assert server.wait_exit() == 3
        assert server.diagnostics() == ["access.listen-failed"]
    finally:
        taken.close()
    # Invocation errors come first.
    for address in ("127.0.0.1", "127.0.0.1:0", "127.0.0.1:99999", ":8443"):
        server = world.start(root, None)
        server.wait_exit()
        bad = world.start(root, None)
        bad.process.kill()
        bad.wait_exit()
        import subprocess
        import sys

        from fakes.server import environment

        done = subprocess.run(
            [
                sys.executable,
                "-m",
                "processkit",
                "mcp",
                "serve",
                "--http",
                "--listen",
                address,
            ],
            cwd=root,
            env=environment(),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert done.returncode == 2 and done.stdout == ""
        assert "cli.invalid-option-value" in done.stderr
        break
    # Operator values outside the contract (sec/J6 step 7, sec/J9
    # step 5).
    for key, value in (
        ("transport.allowed-origins", ["*"]),
        ("transport.max-connections", 5000),
        ("auth.authenticators", ["local"]),
    ):
        code, codes, _ = refusal(world, root, {**common, key: value})
        assert (code, codes) == (1, ["cli.config-invalid-value"]), key
    # Nothing was created: no CA, no certificate, no request, no file.
    after = {p for p in root.rglob("*") if ".git/" not in p.as_posix()}
    assert after == before


@pytest.mark.req("PK-SEC-016", "PK-SEC-029", "PK-ACC-034")
def test_security_journey_7_owner_only_key(world, root, tmp_path) -> None:
    key = tmp_path / "server.key"
    key.write_bytes(Path(world.material.key).read_bytes())
    values = {**world.values("x509"), "tls.private-key": str(key)}
    for mode in (0o644, 0o640, 0o604):
        os.chmod(key, mode)
        code, codes, server = refusal(world, root, values)
        assert (code, codes) == (3, ["security.credential-file-permissions"])
        text = server.stderr()
        assert str(key) in text and format(mode, "04o") in text
        assert "PRIVATE KEY" not in text
        assert f"chmod 600 {key}" in text
    link = tmp_path / "link.key"
    link.symlink_to(key)
    for mode, path in ((0o600, key), (0o400, key), (0o600, link)):
        os.chmod(key, mode)
        server = world.serve(root, {**values, "tls.private-key": str(path)})
        assert server.stop() == 0
    os.chmod(key, 0o644)
    code, codes, _ = refusal(
        world, root, {**values, "tls.private-key": str(link)}
    )
    assert codes == ["security.credential-file-permissions"]


@pytest.mark.req("PK-ACC-011", "PK-SEC-019", "PK-ACC-034")
def test_journey_10_step_8_and_journey_11_project_keys(world) -> None:
    """Project configuration cannot configure the server (interim
    reading E-01: a limit key is ``cli.config-forbidden-key``)."""
    for index, tail in enumerate(
        (
            '\n[auth]\nauthenticators = ["oidc"]\n\n[tls]\ncertificate = '
            '"/x.pem"\n\n[auth.oidc]\nissuer = "https://id.test"\n',
            "\n[limits]\nprincipal-requests-per-minute = 1\n",
            "\n[mcp]\nmax-request-bytes = 1\n",
        )
    ):
        other = world.repository(name=f"project-keys-{index}")
        toml = other / "processkit.toml"
        toml.write_text(toml.read_text() + tail)
        commit(other)
        tls_only = {
            k: v
            for k, v in world.values("x509").items()
            if k.startswith("tls.")
        }
        code, codes, _ = refusal(world, other, tls_only)
        assert code == 1 and set(codes) == {"cli.config-forbidden-key"}, tail


@pytest.mark.req("PK-SEC-011")
def test_without_the_extra_the_server_names_it(world, root, tmp_path) -> None:
    shadow = tmp_path / "shadow"
    shadow.mkdir()
    (shadow / "h11.py").write_text("raise ImportError('not installed')\n")
    from fakes.server import SRC

    env = {"PYTHONPATH": f"{shadow}{os.pathsep}{SRC}"}
    code, codes, server = refusal(world, root, world.values("x509"), env=env)
    assert (code, codes) == (3, ["cli.server-extra-missing"])
    assert "processkit[server]" in server.stderr() and "h11" in server.stderr()


@pytest.mark.req(
    "PK-ACC-012", "PK-ACC-015", "PK-ACC-035", "PK-ACC-039", "PK-TEST-006"
)
def test_journey_4_spoofed_proxy_headers(world, root) -> None:
    values = world.values("trusted-proxy", "oidc")
    values["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
    server = world.serve(root, values, "--log-level", "info")
    spoof = {"X-Remote-User": "ci-bot", "X-Remote-Group": "ops"}
    proxy = world.ca.client("proxy-p")
    through = world.with_certificate(server, proxy, headers=spoof)
    # 1: through the proxy.
    assert through.names("list", kind="Standard") == ALL
    assert server.records("access.decision")[-1]["fields"]["principal"] == {
        "user": "ci-bot",
        "groups": ["ops"],
        "authenticator": "trusted-proxy",
    }
    # 2 and 3: directly, and with another certificate of the same CA.
    direct = Caller(server.port, headers=spoof)
    other = world.with_certificate(
        server, world.ca.client("other"), headers=spoof
    )
    for caller in (direct, other):
        reply = caller.post(LIST)
        assert reply.status == 401 and reply.code == "access.unauthenticated"
    reasons = [
        r["fields"]["reason"] for r in server.records("access.unauthenticated")
    ]
    assert reasons == ["untrusted-proxy-header"] * 2
    # Mixed case, repeated, and empty identity headers on a
    # connection that is no proxy (review F-08).
    raw = Client(server.port)
    raw.send(
        b"POST /mcp HTTP/1.1\r\nHost: pk.test\r\nContent-Type: application/json"
        b"\r\nx-REMOTE-user: ci-bot\r\nX-Remote-User: root\r\nX-REMOTE-GROUP:"
        b"\r\nContent-Length: " + str(len(LIST)).encode() + b"\r\n\r\n" + LIST
    )
    assert raw.read().status == 401
    # 4: the same headers plus A's token: A, never ci-bot.
    with_token = Caller(server.port, token=world.token(), headers=spoof)
    assert with_token.names("list", kind="Standard") == ["eng-std"]
    assert (
        server.records("access.decision")[-1]["fields"]["principal"]["user"]
        == "alice"
    )
    # 5: through the proxy without the user header.
    silent = world.with_certificate(server, proxy)
    assert silent.post(LIST).status == 401
    assert server.records("access.unauthenticated")[-1]["fields"]["reason"] == (
        "missing-user"
    )
    # A revoked proxy certificate fails the handshake with only
    # ``trusted-proxy`` listed (review F-09).
    assert server.stop() == 0
    crl = world.material.write("proxy-crl.pem", world.ca.revocation_list(proxy))
    only = world.values("trusted-proxy")
    only["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
    only["auth.x509.revocation-list"] = crl
    strict = world.serve(root, only)
    try:
        reply = world.with_certificate(strict, proxy, headers=spoof).post(LIST)
    except OSError:
        reply = None
    assert reply is None
    assert wait_until(lambda: strict.records("access.certificate-rejected"))
    assert strict.records("access.certificate-rejected")[0]["fields"] == {
        "reason": "revoked"
    }
    fresh = world.ca.client("proxy-p")
    assert (
        world.with_certificate(strict, fresh, headers=spoof).names(
            "list", kind="Standard"
        )
        == ALL
    )
    assert strict.stop() == 0


@pytest.mark.req("PK-ACC-039", "PK-ACC-038", "PK-ACC-015", "PK-ACC-035")
@pytest.mark.parametrize(
    "order", [("x509", "trusted-proxy"), ("trusted-proxy", "x509")]
)
def test_v_08_one_ca_in_both_bundles(world, root, order) -> None:
    """Verification round 1, V-08 (open owner decision): the chain of
    PK-ACC-035 decides. A proxy certificate without valid identity
    headers is accepted by ``x509`` as its own subject. The server
    warns at start in both chain orders."""
    values = world.values(*order, "oidc")
    values["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
    server = world.serve(root, values)
    assert server.records("access.proxy-bundle-shared")

    def principal() -> dict:
        return server.records("access.decision")[-1]["fields"]["principal"]

    own = {"user": "proxy-p", "groups": ["ops"], "authenticator": "x509"}
    spoof = {"X-Remote-User": "ci-bot", "X-Remote-Group": "ops"}
    proxy = world.ca.client("proxy-p", "ops")
    through = world.with_certificate(server, proxy, headers=spoof)
    assert through.names("list", kind="Standard") == ALL
    asserted = {
        "user": "ci-bot",
        "groups": ["ops"],
        "authenticator": "trusted-proxy",
    }
    assert principal() == (own if order[0] == "x509" else asserted)
    for headers in (
        {},
        {"X-Remote-User": ""},
        {"X-Remote-User": "u" * 300},
        {"X-Remote-Group": "ops"},
    ):
        caller = world.with_certificate(server, proxy, headers=headers)
        assert caller.post(LIST).status == 200, headers
        assert principal() == own, headers
    # Another certificate of the shared CA is an x509 client.
    plain = world.with_certificate(
        server, world.ca.client("ci-bot", "ops"), headers=spoof
    )
    assert plain.names("list", kind="Standard") == ALL
    assert principal()["authenticator"] == "x509"
    assert server.stop() == 0


@pytest.mark.req("PK-ACC-012", "PK-ACC-037", "PK-ACC-016")
def test_v_09_system_names_and_v_06_log_hygiene(world, root) -> None:
    """V-09 (open owner decision): a credential may assert a name
    with the prefix ``system:``; the principal keeps the authenticator
    that accepted it. V-06: the log carries JSON records only, also
    for a certificate whose subject breaks the library's length
    rules."""
    from cryptography import x509 as crypto
    from cryptography.x509.oid import NameOID

    values = world.values("trusted-proxy", "oidc", "x509")
    values["auth.trusted-proxy.allowed-names"] = ["proxy-p"]
    values["auth.anonymous"] = True
    server = world.serve(root, values, "--log-level", "debug")

    def principal() -> dict:
        return server.records("access.decision")[-1]["fields"]["principal"]

    token = world.token("system:anonymous", ("system:unauthenticated",))
    assert Caller(server.port, token=token).post(LIST).status == 200
    assert principal() == {
        "user": "system:anonymous",
        "groups": ["system:unauthenticated"],
        "authenticator": "oidc",
    }
    named = world.ca.client("system:anonymous", "ops")
    assert world.with_certificate(server, named).post(LIST).status == 200
    assert principal()["authenticator"] == "x509"
    assert principal()["user"] == "system:anonymous"
    # The anonymous principal comes from the server.
    nobody = Caller(server.port)
    assert nobody.post(LIST).status == 200
    assert principal() == {
        "user": "system:anonymous",
        "groups": ["system:unauthenticated"],
        "authenticator": "anonymous",
    }

    # V-06 and V-06a: subjects outside the library's own length
    # rules. The contract's bounds decide (1 to 256 characters): a
    # 65- or 100-character CN is that user, an empty or 300-character
    # CN is rejected with HTTP 401, and a three-letter country
    # decides nothing.
    def named(*parts):
        return world.ca.issue(
            crypto.Name(
                [
                    crypto.NameAttribute(oid, value, _validate=False)
                    for oid, value in parts
                ]
            )
        )

    for length in (65, 100):
        odd = named(
            (NameOID.COMMON_NAME, "u" * length),
            (NameOID.ORGANIZATION_NAME, "ops"),
        )
        assert world.with_certificate(server, odd).post(LIST).status == 200
        assert principal() == {
            "user": "u" * length,
            "groups": ["ops"],
            "authenticator": "x509",
        }
    country = named(
        (NameOID.COUNTRY_NAME, "USA"),
        (NameOID.COMMON_NAME, "ci-bot"),
        (NameOID.ORGANIZATION_NAME, "ops"),
    )
    assert world.with_certificate(server, country).post(LIST).status == 200
    assert principal()["user"] == "ci-bot"
    before = len(server.records("access.unauthenticated"))
    for length in (0, 300):
        odd = named(
            (NameOID.COMMON_NAME, "u" * length),
            (NameOID.ORGANIZATION_NAME, "ops"),
        )
        reply = world.with_certificate(server, odd).post(LIST)
        assert reply.status == 401, length
        assert reply.code == "access.unauthenticated"
    rejected = server.records("access.unauthenticated")[before:]
    assert [r["fields"]["reason"] for r in rejected] == ["invalid-token"] * 2
    assert not server.records("access.certificate-rejected")
    assert server.stop() == 0
    lines = [line for line in server.stderr().splitlines() if line.strip()]
    assert lines and all(line.startswith("{") for line in lines)
    for line in lines:
        json.loads(line)
    text = server.stderr()
    for word in ("Warning", "warn(", ".py", "Attribute", "site-packages"):
        assert word not in text, word


@pytest.mark.req(
    "PK-ACC-012",
    "PK-ACC-020",
    "PK-ACC-035",
    "PK-ACC-037",
    "PK-ACC-026",
    "PK-ACC-053",
    "PK-TEST-006",
)
def test_journey_5_anonymous_and_journey_16_records(world) -> None:
    root = world.repository(
        fixture.access_role("public", rule(names=["eng-std"])),
        grant(
            "anonymous-reads",
            ("Group", "system:unauthenticated"),
            "public",
            "company",
        ),
        name="anonymous",
    )
    # 1: anonymous access is off unless configured.
    off = world.serve(root, world.values("oidc"))
    assert Caller(off.port).post(LIST).status == 401
    assert off.stop() == 0
    values = world.values("oidc")
    values["auth.anonymous"] = True
    server = world.serve(root, values, "--log-level", "error")
    # 2: only the granted item.
    nobody = Caller(server.port)
    assert nobody.names("list", kind="Standard") == ["eng-std"]
    records = server.records("access.decision")
    assert records[-1]["fields"]["principal"] == {
        "user": "system:anonymous",
        "groups": ["system:unauthenticated"],
        "authenticator": "anonymous",
    }
    # 3: an invalid token is never served as anonymous.
    expired = Caller(server.port, token=world.token(exp=int(time.time()) - 120))
    assert expired.post(LIST).status == 401
    assert Caller(server.port, token="junk").post(LIST).status == 401
    # J16, at log level ``error``: decision records all the same.
    a = world.alice(server)
    count = len(server.records())
    a.tool("get", kind="Standard", namespace="engineering", name="eng-std")
    first = server.records()[count:]
    allowed = [r for r in first if r["fields"]["name"] == "eng-std"]
    assert len(allowed) == 1
    assert allowed[0]["fields"]["outcome"] == "allow"
    assert (
        allowed[0]["fields"]["binding"] == "Binding/engineering-reads-standards"
    )
    count = len(server.records())
    a.tool("get", kind="Standard", namespace="engineering", name="nope")
    second = server.records()[count:]
    assert [
        (r["fields"]["name"], r["fields"]["outcome"], r["fields"]["binding"])
        for r in second
    ] == [("nope", "deny", None)]
    count = len(server.records())
    a.tool("list", kind="Standard")
    third = server.records()[count:]
    assert sorted(
        (r["fields"]["name"], r["fields"]["outcome"]) for r in third
    ) == [
        ("eng-secret", "deny"),
        ("eng-std", "allow"),
        ("fin-std", "deny"),
    ]
    assert len({r["correlationId"] for r in third}) == 1
    everything = server.records()
    assert {r["event"] for r in everything} == {"access.decision"}
    for record in everything:
        RECORD.validate(record)
    assert "eyJ" not in server.stderr()
    assert server.stop() == 0


@pytest.mark.req("PK-ACC-033", "PK-ACC-051", "PK-TEST-006")
def test_journey_11_rate_limits(world, root) -> None:
    values = world.values("oidc", "x509")
    values["limits.principal-requests-per-minute"] = 5
    values["limits.server-requests-per-minute"] = 8
    server = world.serve(root, values)
    a, b = world.alice(server), world.ci_bot(server)
    statuses = [a.post(LIST) for _ in range(7)]
    assert [r.status for r in statuses] == [200] * 5 + [429] * 2
    for reply in statuses[5:]:
        assert reply.code == "access.principal-limit"
        assert int(reply.headers["retry-after"]) >= 1
        assert b"eng-std" not in reply.body
    # Rejected and unauthenticated requests count against no limit.
    assert Caller(server.port).post(LIST).status == 401
    assert a.post(b"[]").status == 429
    assert [b.post(LIST).status for _ in range(2)] == [200, 200]
    assert b.post(LIST).status == 200
    over = b.post(LIST)
    assert over.status == 429 and over.code == "access.server-limit"
    assert int(over.headers["retry-after"]) >= 1
    # The health endpoint is not counted and still answers.
    client = Client(server.port)
    for _ in range(12):
        client.send(request("GET", "/healthz"))
        assert client.read().status == 200
    records = server.records("access.principal-limit")
    assert len(records) == 3 and records[0]["level"] == "warning"
    assert records[0]["fields"]["principal"]["user"] == "alice"
    assert records[0]["fields"]["status"] == 429
    assert server.records("access.server-limit")[0]["fields"]["principal"] == {
        "user": "ci-bot",
        "groups": ["ops"],
        "authenticator": "x509",
    }
    assert server.stop() == 0


def slow_post(caller: Caller, size: int = 400):
    """Send the head and a part of the body, and return the client
    once the server holds the request: a request that raced with
    another one of the test and was turned away is sent again."""
    for _ in range(20):
        client = caller.connect()
        head = request(
            "POST",
            "/mcp",
            None,
            {
                **caller.headers,
                "Content-Type": "application/json",
                "Content-Length": str(size),
            },
        )
        client.send(head + b" " * 10)
        if not client.closed(0.4) and not client.buffer:
            client.sock.settimeout(10)
            return client
        client.close()
    raise AssertionError("the server never held the slow request")


def until(caller: Caller, status: int, seconds: float = 5.0):
    """The first reply with ``status`` among repeated requests."""
    end = time.monotonic() + seconds
    while True:
        reply = caller.post(LIST)
        if reply is not None and reply.status == status:
            return reply
        assert time.monotonic() < end, (status, reply)
        time.sleep(0.02)


@pytest.mark.req(
    "PK-ACC-051", "PK-MCP-040", "PK-MCP-041", "PK-MCP-071", "PK-MCP-081"
)
def test_journey_11_concurrency_and_mcp_journey_11(world, root) -> None:
    """Interim reading E-02: a slow request body holds a slot and
    reaches the time limit."""
    values = world.values("oidc", "x509")
    values["limits.principal-concurrent-requests"] = 1
    values["mcp.max-request-bytes"] = 4096
    values["mcp.max-concurrent-requests"] = 2
    values["mcp.request-timeout-seconds"] = 6
    server = world.serve(root, values)
    a, b = world.alice(server), world.ci_bot(server)
    carol = Caller(server.port, token=world.token("carol", ()))
    # Two concurrent slow requests of A: the second is rejected.
    slow = slow_post(a)
    second = until(a, 429)
    assert second.code == "access.principal-limit"
    assert second.headers["retry-after"] == "1"
    # B is not affected; with A and B in progress the server is at
    # ``mcp.max-concurrent-requests``: the third gets 503.
    other = slow_post(b)
    third = until(carol, 503)
    assert third.headers["retry-after"] == "1"
    RPC_ERROR.validate(third.json)
    assert third.json["error"]["code"] == -32000
    assert third.code == "mcp-context-serving.concurrency-limit"
    assert len(third.body) <= 8192
    # The slow requests end at the time limit with -32001, HTTP 200.
    for client in (slow, other):
        reply = client.read()
        assert reply.status == 200
        RPC_ERROR.validate(reply.json)
        assert reply.json["error"]["code"] == -32001
        assert reply.code == "mcp-context-serving.request-timeout"
        assert reply.json["id"] is None
    # The slots are free again and the server keeps serving.
    assert wait_until(lambda: a.post(LIST).status == 200)
    assert carol.post(LIST).status == 200
    # An oversized request: 413 before and during the body.
    big = rpc("tools/call", {"name": "list", "arguments": {"kind": "S" * 5000}})
    for headers in ({}, {"Transfer-Encoding": "chunked"}):
        if headers:
            body = hex(len(big))[2:].encode() + b"\r\n" + big + b"\r\n0\r\n\r\n"
            client = a.connect()
            client.send(
                request(
                    "POST",
                    "/mcp",
                    None,
                    {
                        **a.headers,
                        "Content-Type": "application/json",
                        **headers,
                    },
                )
                + body
            )
            reply = client.read()
        else:
            reply = a.post(big)
        assert reply.status == 413
        RPC_ERROR.validate(reply.json)
        assert reply.json["error"]["code"] == -32600
        assert reply.code == "mcp-context-serving.request-too-large"
    unknown = a.call("tools/call", {"name": "nope"})
    assert unknown.json["error"]["code"] == -32602
    assert a.names("list", kind="Standard") == ["eng-std"]
    assert server.stop() == 0


@pytest.mark.req("PK-SEC-020", "PK-SEC-025", "PK-SEC-026")
def test_security_journey_9_transport_limits(world, root) -> None:
    values = world.values("oidc")
    values.update(
        {
            "transport.max-header-bytes": 4096,
            "transport.header-timeout-seconds": 1,
            "transport.idle-timeout-seconds": 2,
            "transport.max-connections": 2,
        }
    )
    server = world.serve(root, values)
    big = Client(server.port)
    big.send(request("GET", "/healthz", None, {"X-Pad": "a" * 5000}))
    reply = big.read()
    assert reply.status == 431 and reply.code == "security.header-too-large"
    half = Client(server.port)
    half.send(b"POST /mcp HTTP/1.1\r\nHost: pk")
    assert half.read() is None
    assert wait_until(lambda: server.records("security.header-timeout"))
    # Two open connections fill the limit until their header timeout
    # (one second) closes them. On a loaded machine the third
    # connection can come after that, so the step is tried again.
    for _ in range(10):
        first, second = Client(server.port), Client(server.port)
        time.sleep(0.2)
        third = Client(server.port)
        third.send(request("GET", "/healthz"))
        limited = third.read()
        if limited is not None and limited.status == 503:
            break
        for used in (first, second, third):
            used.close()
        assert wait_until(lambda: _health(server.port) == 200)
    assert limited.status == 503
    assert limited.code == "security.connection-limit"
    assert limited.headers["retry-after"] == "1"
    assert third.closed()
    first.close()
    second.close()
    assert wait_until(lambda: _health(server.port) == 200)
    kept = Client(server.port)
    kept.send(request("GET", "/healthz"))
    assert kept.read().status == 200
    count = len(server.records())
    assert kept.closed(5)
    assert len(server.records()) == count
    for code in ("security.header-too-large", "security.connection-limit"):
        record = server.records(code)[0]
        assert record["level"] == "warning" and "status" in record["fields"]
    assert server.stop() == 0


def _health(port: int) -> int | None:
    try:
        client = Client(port, timeout=2)
        client.send(request("GET", "/healthz"))
        reply = client.read()
        client.close()
        return reply.status if reply else None
    except OSError:
        return None


@pytest.mark.req("PK-MCP-051", "PK-MCP-054", "PK-MCP-057", "PK-MCP-077")
def test_mcp_journey_8_pins_on_the_shared_server(world) -> None:
    from fakes import repos

    docs = [
        *repos.governed_docs(),
        fixture.access_role("all", rule(fixture.KINDS)),
        fixture.access_role(
            "not-release", rule(names=["always-on", "doc-style"])
        ),
        grant("c-reads", ("Group", "release-eng"), "all", "root"),
        grant("w-reads", ("Group", "writers"), "all", "root"),
        grant("d-reads", ("User", "d"), "not-release", "root"),
    ]
    from fakes.server import write_repository

    root = write_repository(
        world.directory / "governed", *docs, toml=repos.GOVERNED_TOML
    )
    values = world.values("oidc")

    def caller(server, user, *groups):
        return Caller(server.port, token=world.token(user, groups))

    # Step 4: ``--profile service``; D never receives release-rules.
    pinned = world.serve(root, values, "--profile", "service")
    d = caller(pinned, "d")
    listed = d.tool("list", kind="Standard")
    assert [r["ref"]["name"] for r in listed["data"]["items"]] == ["always-on"]
    assert listed["data"]["excluded"]["pinned"]["count"] == 1
    assert "release-rules" not in json.dumps(listed)
    assert "Pinned profiles: service" in d.briefing()
    assert pinned.stop() == 0
    # Step 5: group defaults; C within service, E within both.
    tail = (
        '\n[[mcp.group-profiles]]\ngroup = "release-eng"\nprofiles = '
        '["service"]\n\n[[mcp.group-profiles]]\ngroup = "writers"\n'
        'profiles = ["documentation"]\n'
    )
    config = world.config(values, tail)
    from fakes.server import ServerProcess

    def start(*arguments):
        server = ServerProcess(
            root,
            config,
            *arguments,
            env={"SSL_CERT_FILE": world.material.bundle},
        )
        world.servers.append(server)
        return server.wait_ready()

    grouped = start()
    c = caller(grouped, "c", "release-eng")
    e = caller(grouped, "e", "release-eng", "writers")
    c_names = set(c.names("list", kind="Standard"))
    assert c_names == {"always-on", "release-rules"}
    assert set(e.names("list", kind="Standard")) == c_names | {"doc-style"}
    assert "doc-style" not in c.briefing() and "doc-style" in e.briefing()
    assert grouped.stop() == 0
    # Step 6: ``--profile`` wins over the group defaults.
    forced = start("--profile", "documentation")
    c = caller(forced, "c", "release-eng")
    assert set(c.names("list", kind="Standard")) == {"always-on", "doc-style"}
    assert forced.stop() == 0
    # Unknown profile names refuse the start.
    server = world.start(root, values, "--profile", "marketing")
    assert server.wait_exit() == 2
    assert server.diagnostics() == ["mcp-context-serving.unknown-profile"]
    bad = world.config(values, tail.replace('"documentation"', '"marketing"'))
    refused = ServerProcess(
        root, bad, env={"SSL_CERT_FILE": world.material.bundle}
    )
    world.servers.append(refused)
    assert refused.wait_exit() == 1
    assert refused.diagnostics() == ["cli.config-invalid-value"]
    assert "mcp.group-profiles" in refused.stderr()
