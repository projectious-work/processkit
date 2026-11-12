"""Discovery and key fetch against an in-process HTTPS issuer
(WP5-09; PK-ACC-036, PK-ACC-016, PK-SEC-005; baseline E-03, N-09;
review F-16). Everything binds 127.0.0.1."""

from __future__ import annotations

import json
import ssl
import threading
import time

import pytest

from fakes import identity
from processkit.adapters import oidc_http
from processkit.adapters.oidc_http import HttpIssuerKeys
from processkit.core.ports import IssuerUnavailable, KeySet


def trusting(ca=None):
    def make() -> ssl.SSLContext:
        context = oidc_http.default_context()
        context.load_verify_locations(
            cadata=(ca or identity.authority()).pem.decode()
        )
        return context

    return make


@pytest.fixture()
def issuer():
    made = identity.HttpsIssuer()
    yield made
    made.close()


def keys_of(issuer, **options) -> HttpIssuerKeys:
    options.setdefault("context", trusting())
    return HttpIssuerKeys(issuer.url, **options)


def reason(made: HttpIssuerKeys) -> str:
    with pytest.raises(IssuerUnavailable) as caught:
        made.load()
    assert caught.value.__cause__ is None
    return caught.value.reason


@pytest.mark.req("PK-ACC-036", "PK-ACC-016", "PK-SEC-005")
def test_discovery_and_key_fetch(issuer) -> None:
    made = keys_of(issuer)
    assert made.current() == KeySet()
    loaded = made.load()
    assert [key["kid"] for key in loaded.keys] == ["rsa-1", "ec-256", "ec-384"]
    assert made.current() is loaded
    assert [path for path, _ in issuer.requests] == [
        "/.well-known/openid-configuration",
        "/keys",
    ]
    # Outbound requests carry nothing of a caller: fixed headers only.
    for _, headers in issuer.requests:
        names = {name.lower() for name in headers}
        assert names <= {
            "host",
            "accept",
            "accept-encoding",
            "user-agent",
            "connection",
        }
        assert "authorization" not in names and "cookie" not in names


@pytest.mark.req("PK-ACC-036")
def test_an_issuer_with_a_path(issuer) -> None:
    other = identity.HttpsIssuer(path="/realms/a")
    try:
        made = keys_of(other)
        assert made.load().keys
        assert other.requests[0][0] == (
            "/realms/a/.well-known/openid-configuration"
        )
    finally:
        other.close()


@pytest.mark.req("PK-ACC-036", "PK-ACC-050")
def test_failures_before_the_server_listens(issuer) -> None:
    port = identity.free_port()
    dead = HttpIssuerKeys(f"https://127.0.0.1:{port}", context=trusting())
    assert reason(dead) == "unreachable"
    assert reason(HttpIssuerKeys(issuer.url)) == "untrusted-certificate"
    stranger = trusting(identity.other_authority())
    assert reason(keys_of(issuer, context=stranger)) == "untrusted-certificate"
    issuer.status = 500
    assert reason(keys_of(issuer)) == "unexpected-status"
    issuer.status = 200
    issuer.redirect = issuer.url + "/elsewhere"
    assert reason(keys_of(issuer)) == "redirect"
    issuer.redirect = None
    issuer.jwks_redirect = issuer.jwks_uri + "2"
    assert reason(keys_of(issuer)) == "redirect"
    issuer.jwks_redirect = None
    for document, expected in (
        (
            {"issuer": "https://other.test", "jwks_uri": issuer.jwks_uri},
            "issuer-mismatch",
        ),
        (
            {"issuer": issuer.url + "/", "jwks_uri": issuer.jwks_uri},
            "issuer-mismatch",
        ),
        ({"jwks_uri": issuer.jwks_uri}, "issuer-mismatch"),
        (
            {
                "issuer": issuer.url,
                "jwks_uri": f"http://127.0.0.1:{issuer.port}/keys",
            },
            "insecure-url",
        ),
        (
            {"issuer": issuer.url, "jwks_uri": "file:///etc/passwd"},
            "insecure-url",
        ),
        (
            {"issuer": issuer.url, "jwks_uri": "ftp://127.0.0.1/keys"},
            "insecure-url",
        ),
        (
            {"issuer": issuer.url, "jwks_uri": "data:application/json,{}"},
            "insecure-url",
        ),
        (
            {
                "issuer": issuer.url,
                "jwks_uri": f"https://u:p@127.0.0.1:{issuer.port}/keys",
            },
            "insecure-url",
        ),
        ({"issuer": issuer.url, "jwks_uri": "/keys"}, "insecure-url"),
        ({"issuer": issuer.url}, "invalid-document"),
        ({"issuer": issuer.url, "jwks_uri": 5}, "invalid-document"),
        (["a", "list"], "invalid-document"),
    ):
        issuer.metadata = document
        assert reason(keys_of(issuer)) == expected, document
    issuer.metadata = None
    for raw, expected in (
        (b"not json", "invalid-document"),
        (b"[" * 100000, "invalid-document"),
        (b'{"keys": {}}', "invalid-keys"),
        (b'{"keys": []}', "invalid-keys"),
        (b'{"keys": ["x", 5]}', "invalid-keys"),
        (b"[]", "invalid-keys"),
        (b'{"keys": [' + b'"' + b"x" * 1100000 + b'"]}', "response-too-large"),
    ):
        issuer.raw_jwks = raw
        assert reason(keys_of(issuer)) == expected, raw[:20]
    issuer.raw_jwks = None
    issuer.delay = 5.0
    started = time.monotonic()
    assert reason(keys_of(issuer, timeout=0.5)) == "timeout"
    assert time.monotonic() - started < 3
    issuer.release.set()
    http_only = HttpIssuerKeys("http://127.0.0.1:1", context=trusting())
    assert reason(http_only) == "insecure-url"


@pytest.mark.req("PK-ACC-036")
def test_the_key_set_is_bounded(issuer) -> None:
    issuer.keys = [dict(issuer.keys[0], kid=f"k{n}") for n in range(200)]
    assert len(keys_of(issuer).load().keys) == 64


@pytest.mark.req("PK-ACC-036")
def test_refresh_once_per_interval_and_single_flight(issuer) -> None:
    failures: list[str] = []
    made = keys_of(
        issuer, refresh_seconds=0.4, on_refresh_failure=failures.append
    )
    first = made.load()
    assert made.fetches == 1
    # Too soon after the load: no fetch, the current keys.
    assert made.refresh() is first and made.fetches == 1
    time.sleep(0.45)
    issuer.keys = [dict(issuer.keys[0], kid="rotated")]
    second = made.refresh()
    assert [key["kid"] for key in second.keys] == ["rotated"]
    assert made.fetches == 2
    assert made.refresh() is second and made.fetches == 2
    # A failed refresh keeps the previous keys and reports a reason.
    time.sleep(0.45)
    issuer.status = 503
    assert made.refresh() is second
    assert failures == ["unexpected-status"] and made.fetches == 3
    # ... and counts as an attempt: the next one waits again.
    issuer.status = 200
    assert made.refresh() is second and made.fetches == 3
    time.sleep(0.45)
    issuer.delay = 0.6
    results = []

    def refresh() -> None:
        results.append(made.refresh())

    threads = [threading.Thread(target=refresh) for _ in range(8)]
    started = time.monotonic()
    for thread in threads:
        thread.start()
    time.sleep(0.2)
    # Requests that find a fetch running get the current keys at once.
    assert results.count(second) >= 7
    assert time.monotonic() - started < 0.6
    issuer.release.set()
    for thread in threads:
        thread.join(5)
    assert made.fetches == 4


@pytest.mark.req("PK-ACC-036", "PK-SEC-005")
def test_proxy_variables_are_ignored_and_the_trust_store_is_the_default(
    issuer, monkeypatch, tmp_path
) -> None:
    """Baseline E-03: ``SSL_CERT_FILE`` names the trust anchors; no
    proxy variable redirects the connection."""
    bundle = tmp_path / "ca.pem"
    bundle.write_bytes(identity.authority().pem)
    for name in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "HTTP_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.setenv("SSL_CERT_FILE", str(bundle))
    made = HttpIssuerKeys(issuer.url)
    assert [key["kid"] for key in made.load().keys][0] == "rsa-1"
    context = oidc_http.default_context()
    assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
    assert context.minimum_version == ssl.TLSVersion.TLSv1_2
    assert context.verify_flags == ssl.VERIFY_X509_TRUSTED_FIRST
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "absent.pem"))
    with pytest.raises(IssuerUnavailable):
        HttpIssuerKeys(issuer.url).load()
    assert json.dumps(issuer.keys)


@pytest.mark.req("PK-ACC-036", "PK-ACC-050")
def test_dr_10_one_absolute_deadline_also_for_dripped_headers() -> None:
    """Delta review DR-10: an issuer that sends its status line and
    then one header byte at a time cannot hold the fetch beyond the
    deadline, although every single read succeeds in time."""
    import socket

    issued = identity.authority().server()
    files = identity._material(issued)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(*files)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(4)
    port = listener.getsockname()[1]
    stop = threading.Event()

    def drip() -> None:
        while not stop.is_set():
            try:
                raw, _ = listener.accept()
            except OSError:
                return
            try:
                conn = context.wrap_socket(raw, server_side=True)
                conn.recv(4096)
                conn.sendall(b"HTTP/1.1 200 OK\r\nX-Slow: ")
                while not stop.is_set():
                    conn.sendall(b"a")
                    time.sleep(0.05)
            except OSError:
                pass

    thread = threading.Thread(target=drip, daemon=True)
    thread.start()
    try:
        made = HttpIssuerKeys(
            f"https://127.0.0.1:{port}", context=trusting(), timeout=0.6
        )
        started = time.monotonic()
        assert reason(made) == "timeout"
        assert time.monotonic() - started < 2.5
        # The same bound holds for a peer that never answers at all.
        silent = socket.socket()
        silent.bind(("127.0.0.1", 0))
        silent.listen(1)
        quiet = HttpIssuerKeys(
            f"https://127.0.0.1:{silent.getsockname()[1]}",
            context=trusting(),
            timeout=0.5,
        )
        started = time.monotonic()
        assert reason(quiet) == "timeout"
        assert time.monotonic() - started < 2.5
        silent.close()
    finally:
        stop.set()
        try:
            listener.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        listener.close()
        thread.join(3)
