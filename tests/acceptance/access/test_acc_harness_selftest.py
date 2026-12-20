"""Self-tests of the PK1-P5 harness against throwaway fake servers.

They need no processkit: they show that the synthetic certificates,
revocation list, tokens, issuer, process manager, and MCP client behave
as the negative cases of the other files assume (PK-TEST-008: synthetic
data, temporary infrastructure, no ambient credentials).
"""

from __future__ import annotations

import json
import ssl
import subprocess
import sys
import tomllib

import helpers_access as ha
import helpers_part1 as h1
import pytest

FAKE = r'''
import http.server, json, ssl, sys, tomllib
args = sys.argv[1:]
host, port = args[args.index("--listen") + 1].rsplit(":", 1)
if "--config" not in args:
    sys.stderr.write("error: access.tls-not-configured\n")
    sys.exit(1)
cfg = tomllib.load(open(args[args.index("--config") + 1], "rb"))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, status, doc, kind="application/json"):
        data = doc if isinstance(doc, bytes) else json.dumps(doc).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for h in self.headers.get_all("X-Remote-Group") or []:
            self.send_header("X-Seen-Group", h)
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        self.send(200, {"state": "healthy"})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        peer = self.connection.getpeercert()
        sys.stderr.write(json.dumps({"time": "2026-01-01T00:00:00Z",
            "level": "info", "event": "fake.request", "message": "m",
            "correlationId": "c"}) + "\n")
        sys.stderr.flush()
        result = {"jsonrpc": "2.0", "id": body["id"], "result": {
            "method": body["method"], "peer": bool(peer),
            "auth": self.headers.get("Authorization"),
            "version": self.headers.get("MCP-Protocol-Version")}}
        if body["method"] == "stream":
            note = {"jsonrpc": "2.0", "method": "notifications/x"}
            text = "".join("event: message\ndata: %s\n\n" % json.dumps(m)
                           for m in (note, result))
            self.send(200, text.encode(), "text/event-stream")
        else:
            self.send(200, result)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(cfg["tls"]["certificate"], cfg["tls"]["private-key"])
ctx.verify_mode = ssl.CERT_OPTIONAL
ctx.load_verify_locations(cfg["auth"]["x509"]["ca-bundle"])
crl = cfg["auth"]["x509"].get("revocation-list")
if crl:
    ctx.load_verify_locations(crl)
    ctx.verify_flags |= ssl.VERIFY_CRL_CHECK_LEAF
httpd = http.server.ThreadingHTTPServer((host, int(port)), H)
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
httpd.serve_forever()
'''


@pytest.fixture
def fake(cli, tmp_path, pki, monkeypatch):
    """A fake shared server run through the real process manager."""
    script = tmp_path / "fake_server.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("PROCESSKIT_TEST_CMD",
                       f"{sys.executable} {script} --")
    revoked = pki.issue("/CN=revoked-selftest/O=ops")
    doc = ha.base_config(pki, None, authenticators=("x509",))
    doc["auth"]["x509"]["revocation-list"] = str(pki.crl(revoked))
    with ha.serve(cli, tmp_path, doc) as server:
        yield server


@pytest.mark.req("PK-TEST-008")
def test_selftest_process_manager_and_client(fake, pki):
    reply = ha.exchange(fake, "GET", "/healthz")
    assert reply.status == 200 and reply.json() == {"state": "healthy"}
    client = ha.Mcp(fake, token="tok", cert=pki.client("ci-bot", "ops"))
    mark = fake.mark()
    plain = client.result("plain")
    assert plain == {"method": "plain", "peer": True,
                     "auth": "Bearer tok", "version": client.version}
    assert client.result("stream")["method"] == "stream"
    assert ha.Mcp(fake).result("initialize", {})["version"] is None
    assert len(fake.wait_records(mark, "fake.request", 3)) == 3
    twice = ha.exchange(fake, "GET", "/healthz", headers=[
        ("X-Remote-Group", "a,b"), ("X-Remote-Group", "c")])
    assert twice.all("X-Seen-Group") == ["a,b", "c"]
    sock = ha.raw_tls(fake)
    sock.sendall(b"GET /healthz HTTP/1.1\r\nHost: x\r\n"
                 b"Connection: close\r\n\r\n")
    data, closed = ha.read_until_close(sock, 10)
    assert closed and ha.parse_raw(data).json() == {"state": "healthy"}
    fake.stop()
    assert fake.proc.returncode is not None
    assert not ha.listening(fake.port)


@pytest.mark.req("PK-TEST-008")
def test_selftest_refusal_is_observed(cli, tmp_path, monkeypatch):
    script = tmp_path / "fake_server.py"
    script.write_text(FAKE, encoding="utf-8")
    monkeypatch.setenv("PROCESSKIT_TEST_CMD",
                       f"{sys.executable} {script} --")
    ha.refused(cli, tmp_path, None).has("access.tls-not-configured", 1)


@pytest.mark.req("PK-TEST-008", "PK-TEST-006")
def test_selftest_negative_certificates_fail_a_standard_handshake(fake,
                                                                  pki):
    other = ha.pki("untrusted")
    assert ha.tls_failure(fake, pki.client("ci-bot", "ops")) is None
    cases = {
        "untrusted": other.client("ci-bot", "ops"),
        "expired": pki.issue("/CN=expired/O=ops", start=-3, end=-1),
        "not-yet-valid": pki.issue("/CN=early/O=ops", start=1, end=3),
        "usage": pki.issue("/CN=no-usage/O=ops",
                           ext="ext_no_client_usage"),
        "revoked": pki.issue("/CN=revoked-selftest/O=ops"),
    }
    for reason, cert in cases.items():
        assert ha.tls_failure(fake, cert) is not None, reason
    two = pki.issue("/CN=one/CN=two/O=ops")
    assert two.subject().count("CN=") == 2
    assert ha.tls_failure(fake, two) is None
    multi = pki.client("ci-bot", "ops", "release").subject()
    assert multi.count("O=") == 2 and "CN=ci-bot" in multi


def _verify(alg: str, token: str, tmp_path) -> bool:
    keys = ha.signing_keys()
    head, body, signature = token.split(".")
    raw = ha.b64url_decode(signature)
    options = []
    key = keys["rsa.pub"]
    if alg == "ES256":
        raw, key = ha.raw_to_der(raw), keys["ec.pub"]
    if alg == "PS256":
        options = ["-sigopt", "rsa_padding_mode:pss"]
    sig = tmp_path / "sig"
    sig.write_bytes(raw)
    proc = subprocess.run(
        ["openssl", "dgst", "-sha256", *options, "-verify", str(key),
         "-signature", str(sig)], input=f"{head}.{body}".encode(),
        capture_output=True, check=False)
    return proc.returncode == 0


@pytest.mark.req("PK-TEST-008", "PK-TEST-006")
def test_selftest_issuer_and_tokens(issuer, pki, tmp_path):
    context = ssl.create_default_context(cafile=str(pki.ca_cert))
    import urllib.request
    with urllib.request.urlopen(
            issuer.url + "/.well-known/openid-configuration",
            context=context) as response:
        discovery = json.load(response)
    assert discovery["issuer"] == issuer.url
    with urllib.request.urlopen(discovery["jwks_uri"],
                                context=context) as response:
        keys = {k["kid"]: k for k in json.load(response)["keys"]}
    assert set(keys) == {"rsa-1", "ec-1"}
    assert len(ha.b64url_decode(keys["rsa-1"]["n"])) == 256
    assert [r["path"] for r in issuer.requests] == [
        "/.well-known/openid-configuration", "/jwks"]
    for alg in ("RS256", "PS256", "ES256"):
        token = issuer.token("alice", [ha.ENG_GROUP], alg=alg)
        assert _verify(alg, token, tmp_path), alg
        bad = issuer.token("alice", alg=alg, tamper=True)
        assert not _verify(alg, bad, tmp_path), alg
    claims = json.loads(ha.b64url_decode(
        issuer.token("alice", "g", exp=-120, nbf=90).split(".")[1]))
    assert claims["iss"] == issuer.url and claims["aud"] == ha.AUDIENCE
    assert claims["exp"] < claims["iat"] < claims["nbf"]
    assert claims["groups"] == "g"
    assert "sub" not in json.loads(ha.b64url_decode(
        issuer.token(None).split(".")[1]))
    assert issuer.token(alg="none").endswith(".")
    assert len(issuer.token(alg="HS256").split(".")[2]) == 43


@pytest.mark.req("PK-TEST-008")
def test_selftest_configuration_and_schemas(pki, issuer):
    doc = ha.merged(ha.base_config(pki, issuer), {
        "auth": {"anonymous": True},
        "mcp": {"group-profiles": [
            {"group": "release-eng", "profiles": ["service"]},
            {"group": "writers", "profiles": ["documentation"]}]},
        "limits": {"principal-requests-per-minute": 5}})
    assert tomllib.loads(ha.toml(doc)) == doc
    principal = {"user": "alice", "groups": [], "authenticator": "oidc"}
    base = {"time": "2026-01-01T00:00:00Z", "level": "info",
            "message": "m", "correlationId": "c"}
    decision = {**base, "event": "access.decision", "fields": {
        "principal": principal, "verb": "get", "kind": "Standard",
        "namespace": "engineering", "name": "eng-std",
        "outcome": "allow", "binding": "Binding/b"}}
    assert ha.decisions([decision], name="eng-std") == [decision]
    del decision["fields"]["binding"]
    assert h1.schema_errors(decision, ha.SLUG,
                            "access-log-record.schema.json")
    body = {"jsonrpc": "2.0", "id": None, "error": {
        "code": -32600, "message": "No.",
        "data": {"code": "access.unauthenticated"}}}
    reply = ha.Reply(401, (
        ("Content-Type", "application/json"),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        ("Strict-Transport-Security", "max-age=31536000")),
        json.dumps(body).encode())
    assert ha.unauthenticated(reply) == body
    with pytest.raises(AssertionError):
        ha.rejection(reply, 401, "access.unknown-path")
    grant = ha.grant("b", ha.user("alice"), "r", "company",
                     until=ha.stamp(60))
    assert not h1.schema_errors(grant["spec"]["validity"], ha.SLUG,
                                "binding.schema.json", "/$defs/validity")
    assert ha.login()
