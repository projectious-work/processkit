"""access-control@v1 J12: credentials stay private. processkit stores no
identities, forwards no credential, and redacts bearer material from
every output."""

from __future__ import annotations

import http.client

import helpers_access as ha
import helpers_mcp as hm
import helpers_part1 as h1
import pytest

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}
SUB = "user-7f3a-private-subject"
GROUP = "group-91bc-private-membership"


def parts(token: str) -> list[str]:
    """The token and its payload and signature segments."""
    head, payload, signature = token.split(".")
    return [token, payload, signature] if signature else [token, payload]


@pytest.mark.req("PK-ACC-010", "PK-ACC-016", "PK-SEC-027", "PK-SEC-015",
                 "access-control/J12")
def test_no_credential_in_any_output_and_none_forwarded(
        cli, git, fx, pki, config, issuer, home):
    fx.add(ha.role("private-reader", ha.rule(["Standard"])),
           ha.grant("private-reads", ha.user(SUB), "private-reader",
                    "engineering"))
    git.commit_all(fx.repo, "grant for the private subject")
    config["auth"]["x509"]["revocation-list"] = str(
        pki.crl(pki.issue("/CN=revoked-r/O=ops")))
    config["logging"] = {"level": "debug"}
    tokens = [
        issuer.token(SUB, [GROUP, ha.ENG_GROUP]),
        issuer.token(SUB, [GROUP], exp=-120),
        issuer.token(SUB, [GROUP], nbf=120),
        issuer.token(SUB, [GROUP], aud="https://other.test/mcp"),
        issuer.token(SUB, [GROUP], iss="https://other-issuer.test"),
        issuer.token(SUB, [GROUP], tamper=True),
        issuer.token(SUB, [GROUP], alg="HS256"),
        issuer.token(None, [GROUP]),
        issuer.token(SUB, 7),
    ]
    certs = [
        pki.client("ci-bot", "ops", "release"),
        ha.pki("untrusted").client("ci-bot", "ops"),
        pki.issue("/CN=expired/O=ops", start=-3, end=-1),
        pki.issue("/CN=revoked-r/O=ops"),
        pki.issue("/CN=one/CN=two/O=ops"),
    ]
    before = h1.repo_files(fx.repo)
    outputs: list[str] = []
    with ha.serve(cli, fx.repo, config) as server:
        valid = ha.Mcp(server, token=tokens[0])
        assert valid.listed() == ["eng-secret", "eng-std"]
        outputs.append(valid.instructions)
        for call in (valid.call("list", kind="Standard"),
                     valid.call("get", kind="Standard", name="nope",
                                namespace="engineering"),
                     valid.call("list", kind="Standard", cursor="!!")):
            outputs.append(hm.jcs(call.response))
        outputs.append(hm.jcs(valid.request(
            "tools/call", {"name": "no_such_tool", "arguments": {}})))
        outputs.append(hm.jcs(valid.result("tools/list")))
        outputs.append(hm.jcs(valid.result("resources/list")))
        for token in tokens[1:]:
            reply = ha.Mcp(server, token=token).post(LIST)
            ha.unauthenticated(reply)
            outputs.append(reply.text + repr(reply.headers))
        in_url = ha.Mcp(server).post(
            LIST, target=f"/mcp?access_token={tokens[0]}")
        ha.rejection(in_url, 400, "security.credential-in-url")
        outputs.append(in_url.text + repr(in_url.headers))
        for cert in certs:
            try:
                reply = ha.Mcp(server, cert=cert).post(LIST)
                outputs.append(reply.text + repr(reply.headers))
            except (OSError, http.client.HTTPException):
                pass  # the handshake failed, as J3 expects
        server.wait_records(0, ha.UNAUTHENTICATED, 8)
        server.stop()
        outputs += [server.stderr, server.stdout]
        every = list(issuer.requests)

    secrets: list[str] = []
    for token in tokens:
        secrets += parts(token)
    for cert in certs:
        secrets += [cert.body()[:64], cert.body()[-64:]]
    for text in outputs:
        ha.absent(text, *secrets)
        ha.absent(text, "Bearer ey", "-----BEGIN")

    # Outbound connections: discovery and keys only, without a caller's
    # token or certificate.
    assert every, "the issuer was never asked for its keys"
    for request in every:
        assert request["method"] == "GET", request
        assert request["path"] in (
            "/.well-known/openid-configuration", "/jwks"), request
        names = [k.lower() for k, _ in request["headers"]]
        assert "authorization" not in names, request
        ha.absent(repr(request), *secrets)
        ha.absent(repr(request), SUB, GROUP)

    # Nothing about users or groups is stored in the working copy, its
    # cache, or the home directory.
    assert h1.repo_files(fx.repo) == before
    assert h1.porcelain(git, fx.repo) == []
    stored = b""
    for root in (fx.repo / ".processkit", home):
        if root.exists():
            for path in root.rglob("*"):
                if path.is_file() and "operator-" not in path.name:
                    stored += path.read_bytes()
    text = stored.decode("utf-8", "replace")
    ha.absent(text, GROUP, *secrets)


@pytest.mark.req("PK-SEC-015", "PK-ACC-016")
def test_discovery_responses_carry_no_credential(server, issuer, pki):
    token = issuer.token("alice", [ha.ENG_GROUP])
    client = ha.Mcp(server, token=token)
    key = pki.server.key.read_text(encoding="ascii").splitlines()[1]
    init = client.initialize()
    texts = [hm.jcs(init), hm.jcs(client.result("tools/list")),
             hm.jcs(client.result("resources/list"))]
    if "prompts" in init["capabilities"]:
        texts.append(hm.jcs(client.result("prompts/list")))
    for text in texts:
        ha.absent(text, *parts(token), key, "-----BEGIN")
    names = [t["name"] for t in client.result("tools/list")["tools"]]
    assert names == hm.TOOLS
