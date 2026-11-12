"""access-control@v1 J3: the ``x509`` authenticator rejects untrusted,
expired, not-yet-valid, wrongly used, and revoked client certificates in
the TLS handshake (PK-TEST-006)."""

from __future__ import annotations

import helpers_access as ha
import pytest

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}


def revoked_cert(pki):
    return pki.issue("/CN=revoked-r/O=ops")


@pytest.fixture
def x509_server(cli, fx, pki, config):
    config["auth"]["x509"]["revocation-list"] = str(
        pki.crl(revoked_cert(pki)))
    with ha.serve(cli, fx.repo, config) as found:
        yield found


def bad_cert(pki, reason):
    if reason == "untrusted":
        return ha.pki("untrusted").client("ci-bot", "ops")
    if reason == "expired":
        return pki.issue("/CN=expired/O=ops", start=-3, end=-1)
    if reason == "not-yet-valid":
        return pki.issue("/CN=early/O=ops", start=1, end=3)
    if reason == "usage":
        return pki.issue("/CN=no-usage/O=ops", ext="ext_no_client_usage")
    return revoked_cert(pki)


@pytest.mark.req("PK-ACC-012", "PK-ACC-014", "PK-ACC-038", "PK-TEST-006",
                 "access-control/J3")
@pytest.mark.parametrize("reason", ["untrusted", "expired",
                                    "not-yet-valid", "usage", "revoked"])
def test_invalid_client_certificate_fails_the_handshake(
        x509_server, pki, reason):
    cert = bad_cert(pki, reason)
    mark = x509_server.mark()
    failure = ha.tls_failure(x509_server, cert)
    assert failure is not None, "the server sent an HTTP response"
    records = x509_server.wait_records(mark, ha.CERT_REJECTED)
    assert len(records) == 1, records
    ha.log_record(records[0], "warning")
    assert records[0]["fields"]["reason"] == reason, records[0]
    ha.absent(x509_server.stderr, cert.body()[:60], cert.body()[-60:])
    assert not x509_server.since(mark, "access.decision")
    # The server keeps serving other clients.
    assert ha.ci_bot(x509_server).listed() == ha.ALL_STANDARDS


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "access-control/J3")
@pytest.mark.parametrize("subject", ["/CN=one/CN=two/O=ops", "/O=ops"],
                         ids=["two-cn", "no-cn"])
def test_certificate_without_exactly_one_cn_gets_401(x509_server, pki,
                                                     subject):
    cert = pki.issue(subject)
    ha.unauthenticated(ha.Mcp(x509_server, cert=cert).post(LIST))


@pytest.mark.req("PK-ACC-012", "PK-ACC-014", "PK-ACC-038", "PK-ACC-037",
                 "PK-ACC-026", "access-control/J3")
def test_valid_certificate_defines_user_and_groups(x509_server, pki):
    client = ha.Mcp(x509_server,
                    cert=pki.client("ci-bot", "ops", "release"))
    mark = x509_server.mark()
    assert client.listed() == ha.ALL_STANDARDS
    records = x509_server.wait_records(mark, "access.decision", 3)
    for record in records:
        assert ha.access_record(record)["fields"]["principal"] == {
            "user": "ci-bot", "groups": ["ops", "release"],
            "authenticator": "x509"}


@pytest.mark.req("PK-ACC-020", "PK-ACC-018", "PK-ACC-012", "PK-TEST-006")
def test_authenticated_principal_without_binding_reads_nothing(
        x509_server, pki):
    """Deny by default: a trusted certificate without any Binding."""
    nobody = ha.Mcp(x509_server, cert=pki.client("nobody", "strangers"))
    listed = nobody.ok("list", kind="Standard")
    assert listed.data["items"] == []
    assert listed.data["nextCursor"] is None
    assert nobody.context() == []
    assert not nobody.has("eng-std", "engineering")
    assert ha.item_uris(nobody.resources()) == []
    ha.unauthenticated(ha.Mcp(x509_server).post(LIST))
