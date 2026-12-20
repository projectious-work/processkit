"""TLS, client certificates, and credential files on loopback
(WP5-10; PK-ACC-014, -030, -032, -038; PK-SEC-016, -029; baseline
N-03 to N-06, N-27; review F-02, F-09, F-17)."""

from __future__ import annotations

import os
import socket
import ssl
import threading
import time
from pathlib import Path

import pytest

from fakes import identity
from fakes.identity import DAY, NOW, name
from processkit.adapters.x509_leaf import CryptographyCertificates
from processkit.core.ports import FILE, LINK, FileStat
from processkit.server import credfile, tls
from processkit.server.settings import ServerSettings

READER = CryptographyCertificates()
CA = identity.authority()
OTHER = identity.other_authority()


def material(tmp_path: Path, **more) -> ServerSettings:
    cert, key = identity.server_certificate().write(tmp_path, "server")
    bundle = tmp_path / "ca.pem"
    bundle.write_bytes(CA.pem)
    values = {
        "certificate": cert,
        "private_key": key,
        "authenticators": ("x509",),
        "x509_bundle": str(bundle),
    }
    values.update(more)
    return ServerSettings(**values)


def membership(settings: ServerSettings) -> tls.Membership:
    def ders(path):
        if not path:
            return frozenset()
        return frozenset(
            fact.der for fact in READER.bundle(Path(path).read_bytes())
        )

    return tls.Membership(
        x509=ders(settings.x509_bundle)
        if settings.has("x509")
        else frozenset(),
        proxy=ders(settings.proxy_bundle)
        if settings.has("trusted-proxy")
        else frozenset(),
        x509_listed=settings.has("x509"),
        proxy_listed=settings.has("trusted-proxy"),
    )


class Loopback:
    """Accepts connections one after another through ``tls.accept``
    and answers ``ok`` on each usable one."""

    def __init__(self, settings: ServerSettings, timeout: float = 3.0) -> None:
        self.context = tls.build_context(settings)
        self.membership = membership(settings)
        self.timeout = timeout
        self.results: list = []
        self.reasons: list[str] = []
        self.causes: list[str | None] = []
        self.listener = socket.socket()
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(8)
        self.port = self.listener.getsockname()[1]
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        while True:
            try:
                raw, _ = self.listener.accept()
            except OSError:
                return
            found = tls.accept(
                raw,
                self.context,
                time.monotonic() + self.timeout,
                READER,
                self.membership,
                self._rejected,
            )
            self.results.append(found)
            if isinstance(found, tls.TlsConnection):
                try:
                    found.recv(time.monotonic() + self.timeout)
                    found.send(b"ok", time.monotonic() + self.timeout)
                except (tls.Closed, tls.Deadline):
                    pass
                found.close()

    def _rejected(self, reason: str, cause: str | None = None) -> None:
        self.reasons.append(reason)
        self.causes.append(cause)

    def close(self) -> None:
        try:
            self.listener.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.listener.close()
        self.thread.join(5)

    def wait(self, count: int) -> None:
        end = time.monotonic() + 5
        while len(self.results) < count and time.monotonic() < end:
            time.sleep(0.01)
        assert len(self.results) >= count


def client_context(issued=None, tmp_path=None, **options) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cadata=CA.pem.decode())
    if issued is not None:
        cert, key = issued.write(tmp_path, f"client-{issued.serial}")
        context.load_cert_chain(cert, key)
    for key, value in options.items():
        setattr(context, key, value)
    return context


def talk(port: int, context: ssl.SSLContext, session=None):
    """Connect, send a byte, and read: (reply or None, socket)."""
    raw = socket.create_connection(("127.0.0.1", port), timeout=5)
    try:
        sock = context.wrap_socket(
            raw, server_hostname="127.0.0.1", session=session
        )
    except (ssl.SSLError, OSError):
        raw.close()
        return None, None
    try:
        sock.sendall(b"x")
        reply = sock.recv(16)
    except (ssl.SSLError, OSError):
        reply = b""
    return (reply or None), sock


@pytest.fixture()
def server(tmp_path):
    made: list[Loopback] = []

    def start(**more) -> Loopback:
        loop = Loopback(material(tmp_path, **more))
        made.append(loop)
        return loop

    yield start
    for loop in made:
        loop.close()


@pytest.mark.req("PK-ACC-038", "PK-ACC-014")
def test_a_certificate_is_requested_but_not_required(server, tmp_path) -> None:
    loop = server()
    reply, sock = talk(loop.port, client_context())
    assert reply == b"ok"
    assert sock.version() == "TLSv1.3"
    assert sock.selected_alpn_protocol() is None
    loop.wait(1)
    assert loop.results[0].peer is None
    valid = CA.client("ci-bot", "ops", "release")
    reply, _ = talk(loop.port, client_context(valid, tmp_path))
    assert reply == b"ok"
    loop.wait(2)
    peer = loop.results[1].peer
    assert peer.common_names == ("ci-bot",)
    assert peer.organizations == ("ops", "release")
    assert (peer.in_x509_bundle, peer.in_proxy_bundle) == (True, False)
    assert peer.not_before < time.time() < peer.not_after
    assert loop.reasons == []


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-TEST-006")
def test_rejected_certificates_fail_the_handshake(server, tmp_path) -> None:
    revoked = CA.client("revoked-bot", "ops")
    crl = tmp_path / "crl.pem"
    crl.write_bytes(CA.revocation_list(revoked))
    loop = server(revocation_list=str(crl))
    cases = [
        (OTHER.client("ci-bot", "ops"), "untrusted"),
        (
            CA.client("old", not_before=NOW - 9 * DAY, not_after=NOW - DAY),
            "expired",
        ),
        (
            CA.client("new", not_before=NOW + DAY, not_after=NOW + 9 * DAY),
            "not-yet-valid",
        ),
        (CA.client("web", usages=(identity.SERVER,)), "usage"),
        (CA.client("bare", usages=None), "usage"),
        (revoked, "revoked"),
    ]
    for index, (issued, reason) in enumerate(cases):
        reply, _ = talk(loop.port, client_context(issued, tmp_path))
        # No HTTP response and no application data at all.
        assert reply is None, reason
        loop.wait(index + 1)
        found = loop.results[index]
        assert isinstance(found, tls.Refused) and found.reason == reason
    assert loop.reasons == [reason for _, reason in cases]
    # A valid certificate still works with the list in place.
    reply, _ = talk(
        loop.port, client_context(CA.client("ci-bot", "ops"), tmp_path)
    )
    assert reply == b"ok"


@pytest.mark.req("PK-ACC-038")
def test_a_list_without_the_issuer_fails_closed(server, tmp_path) -> None:
    """Baseline N-04: a certificate whose issuer has no list in the
    file is refused with reason ``untrusted``."""
    crl = tmp_path / "other.pem"
    crl.write_bytes(OTHER.revocation_list())
    loop = server(revocation_list=str(crl))
    reply, _ = talk(loop.port, client_context(CA.client("ci-bot"), tmp_path))
    assert reply is None
    loop.wait(1)
    assert loop.results[0].reason == "untrusted"
    stale = tmp_path / "stale.pem"
    stale.write_bytes(CA.revocation_list(next_update=NOW - DAY))
    old = server(revocation_list=str(stale))
    reply, _ = talk(old.port, client_context(CA.client("ci-bot"), tmp_path))
    assert reply is None
    old.wait(1)
    assert old.results[0].reason == "untrusted"


@pytest.mark.req("PK-ACC-038")
def test_two_common_names_reach_the_authenticator(server, tmp_path) -> None:
    loop = server()
    double = CA.issue(name(("CN", "a"), ("CN", "b"), ("O", "ops")))
    reply, _ = talk(loop.port, client_context(double, tmp_path))
    assert reply == b"ok"
    loop.wait(1)
    assert loop.results[0].peer.common_names == ("a", "b")


@pytest.mark.req("PK-ACC-038", "PK-ACC-039")
def test_bundle_membership(server, tmp_path) -> None:
    proxy_only = server(
        authenticators=("trusted-proxy",),
        proxy_bundle=str(tmp_path / "ca.pem"),
        proxy_names=("proxy-p",),
    )
    talk(proxy_only.port, client_context(CA.client("proxy-p"), tmp_path))
    proxy_only.wait(1)
    peer = proxy_only.results[0].peer
    assert (peer.in_x509_bundle, peer.in_proxy_bundle) == (False, True)
    same = server(
        authenticators=("x509", "trusted-proxy"),
        proxy_bundle=str(tmp_path / "ca.pem"),
        proxy_names=("proxy-p",),
    )
    assert not same.membership.needs_chain
    talk(same.port, client_context(CA.client("proxy-p"), tmp_path))
    same.wait(1)
    peer = same.results[0].peer
    assert (peer.in_x509_bundle, peer.in_proxy_bundle) == (True, True)
    # With neither listed no certificate is requested: a client that
    # has one configured connects and is no certificate principal
    # (delta review DR-09).
    none = server(authenticators=("oidc",))
    assert none.context.verify_mode == ssl.CERT_NONE
    reply, _ = talk(none.port, client_context(CA.client("ci-bot"), tmp_path))
    assert reply == b"ok"
    stranger = OTHER.client("anyone")
    assert talk(none.port, client_context(stranger, tmp_path))[0] == b"ok"
    none.wait(2)
    assert [found.peer for found in none.results] == [None, None]
    assert none.reasons == []


@pytest.mark.req("PK-ACC-038", "PK-ACC-039")
@pytest.mark.skipif(
    not tls.HAS_VERIFIED_CHAIN, reason="needs Python 3.13 (R-03)"
)
def test_different_bundles_are_told_apart_by_the_anchor(
    server, tmp_path
) -> None:
    other = tmp_path / "proxy-ca.pem"
    other.write_bytes(OTHER.pem)
    loop = server(
        authenticators=("x509", "trusted-proxy"),
        proxy_bundle=str(other),
        proxy_names=("proxy-p",),
    )
    assert loop.membership.needs_chain
    talk(loop.port, client_context(CA.client("ci-bot"), tmp_path))
    talk(loop.port, client_context(OTHER.client("proxy-p"), tmp_path))
    loop.wait(2)
    first, second = (found.peer for found in loop.results[:2])
    assert (first.in_x509_bundle, first.in_proxy_bundle) == (True, False)
    assert (second.in_x509_bundle, second.in_proxy_bundle) == (False, True)


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_an_intermediate_sent_by_the_client(server, tmp_path) -> None:
    loop = server()
    middle = identity.Authority("processkit intermediate", parent=CA)
    leaf = middle.client("ci-bot", "ops")
    chain = identity.Issued(
        leaf.certificate + middle.pem, leaf.key, leaf.serial, leaf.der
    )
    reply, _ = talk(loop.port, client_context(chain, tmp_path))
    assert reply == b"ok"
    loop.wait(1)
    assert loop.results[0].peer.common_names == ("ci-bot",)
    # Without the intermediate the chain cannot be built.
    reply, _ = talk(loop.port, client_context(leaf, tmp_path))
    assert reply is None
    loop.wait(2)
    assert loop.results[1].reason == "untrusted"


@pytest.mark.req("PK-ACC-030", "PK-SEC-014")
def test_no_resumption_no_tickets_no_old_versions(server, tmp_path) -> None:
    """Review F-02 and F-17: every connection is a full handshake
    with verification."""
    loop = server()
    context = loop.context
    assert context.options & ssl.OP_NO_TICKET
    assert context.options & ssl.OP_NO_RENEGOTIATION
    assert context.options & ssl.OP_NO_COMPRESSION
    assert context.num_tickets == 0
    assert context.minimum_version == ssl.TLSVersion.TLSv1_3
    assert context.verify_mode == ssl.CERT_OPTIONAL
    assert context.verify_flags == ssl.VERIFY_X509_TRUSTED_FIRST
    listed = server(revocation_list=_crl(tmp_path)).context
    assert listed.verify_flags == (
        ssl.VERIFY_X509_TRUSTED_FIRST | ssl.VERIFY_CRL_CHECK_CHAIN
    )
    valid = CA.client("ci-bot", "ops")
    client = client_context(valid, tmp_path)
    reply, first = talk(loop.port, client)
    assert reply == b"ok" and first.version() == "TLSv1.3"
    reply, second = talk(loop.port, client, session=first.session)
    assert reply == b"ok"
    assert second.session_reused is False
    loop.wait(2)
    assert all(found.peer.common_names == ("ci-bot",) for found in loop.results)
    # TLS 1.2 could resume a session by its ID without verifying the
    # certificate again, so it is not offered; TLS 1.1 neither.
    for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_1):
        old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        old.load_verify_locations(cadata=CA.pem.decode())
        try:
            old.minimum_version = version
            old.maximum_version = version
            old.set_ciphers("DEFAULT:@SECLEVEL=0")
        except (ValueError, ssl.SSLError):
            continue
        count = len(loop.results)
        assert talk(loop.port, old) == (None, None)
        loop.wait(count + 1)
        assert loop.results[count] == tls.Refused()
    client = client_context(valid, tmp_path)
    client.set_alpn_protocols(["h2", "http/1.1"])
    _, sock = talk(loop.port, client)
    assert sock.selected_alpn_protocol() == "http/1.1"


def _crl(tmp_path: Path) -> str:
    path = tmp_path / "empty-crl.pem"
    path.write_bytes(CA.revocation_list())
    return str(path)


@pytest.mark.req("PK-ACC-030", "PK-SEC-025")
def test_plain_http_and_silence_get_no_answer(tmp_path) -> None:
    loop = Loopback(material(tmp_path), timeout=0.4)
    try:
        raw = socket.create_connection(("127.0.0.1", loop.port), timeout=5)
        raw.sendall(b"GET /healthz HTTP/1.1\r\nHost: x\r\n\r\n")
        data = b""
        try:
            data = raw.recv(4096)
        except OSError:
            pass
        assert b"HTTP/" not in data
        loop.wait(1)
        assert loop.results[0] == tls.Refused()
        # A peer that sends nothing, and one that drips bytes, are
        # dropped at the absolute deadline.
        silent = socket.create_connection(("127.0.0.1", loop.port), timeout=5)
        started = time.monotonic()
        assert silent.recv(16) == b""
        assert 0.3 < time.monotonic() - started < 2
        slow = socket.create_connection(("127.0.0.1", loop.port), timeout=5)
        started = time.monotonic()
        try:
            for _ in range(20):
                slow.sendall(b"\x16")
                time.sleep(0.1)
                if time.monotonic() - started > 1.5:
                    break
        except OSError:
            pass
        loop.wait(3)
        assert time.monotonic() - started < 2.5
        assert loop.reasons == []
    finally:
        loop.close()


@pytest.mark.req("PK-ACC-032", "PK-ACC-050")
def test_unusable_material(tmp_path) -> None:
    good = material(tmp_path)
    assert tls.build_context(good)

    def failure(**changes) -> tls.TlsSetupError:
        settings = material(tmp_path, **changes)
        with pytest.raises(tls.TlsSetupError) as caught:
            tls.build_context(settings)
        assert caught.value.__cause__ is None
        return caught.value

    other = CA.client("someone").write(tmp_path, "mismatch")[1]
    assert failure(private_key=other).key == "tls.private-key"
    text = tmp_path / "not-a-key.pem"
    text.write_text("this is not a PEM key\n")
    assert failure(private_key=str(text)).key == "tls.private-key"
    assert (
        failure(private_key=str(tmp_path / "absent")).key == "tls.private-key"
    )
    assert failure(certificate=str(text)).key == "tls.private-key"
    assert failure(x509_bundle=str(text)).key == "auth.x509.ca-bundle"
    assert (
        failure(x509_bundle=str(tmp_path / "gone")).key == "auth.x509.ca-bundle"
    )
    assert (
        failure(authenticators=("trusted-proxy",), proxy_bundle=str(text)).key
        == "auth.trusted-proxy.ca-bundle"
    )
    assert failure(revocation_list=str(text)).key == "auth.x509.revocation-list"
    # An encrypted key gives a failure, never a prompt (review F-17).
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    locked = tmp_path / "locked.key"
    locked.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(b"secret"),
        )
    )
    assert failure(private_key=str(locked)).key == "tls.private-key"
    # Unlisted authenticators' bundles are not loaded (baseline N-05).
    assert tls.build_context(
        material(tmp_path, authenticators=("oidc",), x509_bundle=str(text))
    )


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_the_certificate_reader() -> None:
    valid = CA.client("ci-bot", "ops", "release")
    facts = READER.leaf(valid.der)
    assert facts.common_names == ("ci-bot",)
    assert facts.organizations == ("ops", "release")
    assert facts.client_auth is True
    assert facts.not_after - facts.not_before == 8 * 86400
    assert READER.leaf(CA.client("x", usages=None).der).client_auth is False
    assert (
        READER.leaf(CA.client("x", usages=(identity.SERVER,)).der).client_auth
        is False
    )
    assert READER.leaf(b"not a certificate") is None
    bundle = READER.bundle(CA.pem + OTHER.pem)
    assert len(bundle) == 2 and bundle[0].subject != bundle[1].subject
    assert bundle[0].key != bundle[1].key
    for bad in (b"", b"text", valid.key):
        with pytest.raises(ValueError):
            READER.bundle(bad)
    lists = READER.revocation_lists(
        CA.revocation_list(valid) + OTHER.revocation_list()
    )
    assert [made.issuer for made in lists] == [
        bundle[0].subject,
        bundle[1].subject,
    ]
    assert lists[0].next_update > time.time()
    for bad in (
        b"",
        CA.pem,
        b"-----BEGIN X509 CRL-----\nAAAA\n-----END X509 CRL-----",
    ):
        with pytest.raises(ValueError):
            READER.revocation_lists(bad)


@pytest.mark.req("PK-SEC-016", "PK-SEC-029")
@pytest.mark.parametrize(
    ("mode", "refused"),
    [
        (0o600, None),
        (0o400, None),
        (0o700, None),
        (0o640, "0640"),
        (0o644, "0644"),
        (0o604, "0604"),
        (0o620, "0620"),
        (0o602, "0602"),
        (0o666, "0666"),
        (0o611, None),
    ],
)
def test_the_credential_file_rule(mode: int, refused) -> None:
    stat = FileStat(FILE, 100, 0o100000 | mode, 1)
    assert credfile.refused(stat) == refused
    assert credfile.mode_text(stat) == format(mode, "04o")


@pytest.mark.req("PK-SEC-029")
def test_the_rule_follows_links_and_ignores_the_directory(tmp_path) -> None:
    from processkit.adapters.fs_local import LocalFileSystem

    fs = LocalFileSystem()
    key = tmp_path / "server.key"
    key.write_text("k")
    link = tmp_path / "link.key"
    link.symlink_to(key)
    os.chmod(tmp_path, 0o755)
    for mode, refused in ((0o600, None), (0o644, "0644"), (0o640, "0640")):
        os.chmod(key, mode)
        for path in (key, link):
            assert credfile.refused(fs.stat(str(path))) == refused
    # The link itself (mode 0777) is never what is judged.
    assert fs.lstat(str(link)).kind == LINK
    assert credfile.refused(None) is None
    assert credfile.refused(fs.stat(str(tmp_path))) is None


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-ACC-039")
def test_dr_01_a_ca_in_the_revocation_file_never_authenticates(
    server, tmp_path
) -> None:
    """Delta review DR-01. The TLS library trusts a certificate that
    sits in the revocation-list file; the start-up checks refuse such
    a file, and the count of trusted certificates catches any loader
    that adds an anchor."""
    from fakes import MemoryFS
    from processkit.adapters.fs_local import LocalFileSystem
    from processkit.server import startup

    clean = tmp_path / "clean-crl.pem"
    clean.write_bytes(CA.revocation_list())
    mixed = tmp_path / "mixed-crl.pem"
    mixed.write_bytes(
        CA.revocation_list() + OTHER.revocation_list() + OTHER.pem
    )
    good = tls.build_context(material(tmp_path, revocation_list=str(clean)))
    assert tls.trusted_certificates(good) == 1
    assert tls.trusted_certificates(tls.build_context(material(tmp_path))) == 1
    oidc_only = material(tmp_path, authenticators=("oidc",))
    assert tls.trusted_certificates(tls.build_context(oidc_only)) == 0
    # The hazard itself: the library would trust the extra CA.
    poisoned = tls.build_context(material(tmp_path, revocation_list=str(mixed)))
    assert tls.trusted_certificates(poisoned) == 2

    def check(settings, **more):
        def build(given):
            try:
                return tls.build_context(given)
            except tls.TlsSetupError as failure:
                raise startup.Unusable(
                    failure.key, failure.path, failure.reason
                ) from None

        return startup.check(
            settings,
            more.get("fs") or LocalFileSystem(),
            READER,
            build,
            time.time(),
            tls.HAS_VERIFIED_CHAIN,
            tls.trusted_certificates,
        )

    for names in (("x509",), ("trusted-proxy",)):
        settings = material(
            tmp_path,
            authenticators=names,
            revocation_list=str(mixed),
            proxy_bundle=str(tmp_path / "ca.pem"),
            proxy_names=("proxy-p",),
        )
        refused = check(settings)
        assert isinstance(refused, startup.Failure)
        assert refused.code == "access.file-unusable"
        assert refused.evidence["key"] == "auth.x509.revocation-list"
        assert refused.facts["reason"] == startup.NOT_ONLY_LISTS
    accepted = check(material(tmp_path, revocation_list=str(clean)))
    assert isinstance(accepted, startup.Prepared)
    # A file that changes between the check and the load (the checks
    # read the clean bytes, the library the mixed file) is caught by
    # the count of trusted certificates.
    stale_view = MemoryFS("/")
    real = LocalFileSystem()
    settings = material(tmp_path, revocation_list=str(mixed))
    for path in (
        settings.certificate,
        settings.private_key,
        settings.x509_bundle,
    ):
        stale_view.put(path, real.read_bytes(path, 1 << 20))
    stale_view.modes[settings.private_key] = 0o100600
    stale_view.put(str(mixed), clean.read_bytes())
    raced = check(settings, fs=stale_view)
    assert isinstance(raced, startup.Failure)
    assert raced.facts["reason"] == startup.ANCHORS
    assert raced.evidence["key"] == "auth.x509.revocation-list"
    # The same for a bundle the library reads differently.
    bundle_view = MemoryFS("/")
    two = tmp_path / "two.pem"
    two.write_bytes(CA.pem + OTHER.pem)
    settings = material(tmp_path, x509_bundle=str(two))
    for path in (settings.certificate, settings.private_key):
        bundle_view.put(path, real.read_bytes(path, 1 << 20))
    bundle_view.modes[settings.private_key] = 0o100600
    bundle_view.put(str(two), CA.pem)
    raced = check(settings, fs=bundle_view)
    assert isinstance(raced, startup.Failure)
    assert raced.evidence["key"] == "auth.x509.ca-bundle"


def _lists(tmp_path: Path, label: str, *lists: bytes) -> str:
    path = tmp_path / f"{label}.crl.pem"
    path.write_bytes(b"".join(lists))
    return str(path)


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-SEC-012")
@pytest.mark.parametrize("authenticator", ["x509", "trusted-proxy"])
def test_v_01_revocation_covers_every_certificate_of_the_chain(
    server, tmp_path, authenticator
) -> None:
    """Verification round 1, V-01 (permanent negative test): the
    bundle holds the root; the root issues an intermediate, which
    issues the leaf; the client sends leaf plus intermediate. A leaf
    below a revoked intermediate fails the handshake with reason
    ``revoked``, for the x509 bundle and for the proxy bundle."""
    middle = identity.Authority("processkit issuing CA", parent=CA)
    leaf = middle.chain(middle.client("proxy-p", "ops"))
    more = {
        "authenticators": (authenticator,),
        "proxy_bundle": str(tmp_path / "ca.pem"),
        "proxy_names": ("proxy-p",),
    }
    # Root list revokes the intermediate; the intermediate has its
    # own, empty list.
    revoked = _lists(
        tmp_path,
        f"revoked-{authenticator}",
        CA.revocation_list(middle),
        middle.revocation_list(),
    )
    loop = server(revocation_list=revoked, **more)
    reply, _ = talk(loop.port, client_context(leaf, tmp_path))
    assert reply is None
    loop.wait(1)
    assert loop.results[0] == tls.Refused("revoked")
    assert (loop.reasons, loop.causes) == (["revoked"], [None])
    # A certificate issued by the root itself still works there.
    direct = CA.client("proxy-p", "ops")
    assert talk(loop.port, client_context(direct, tmp_path))[0] == b"ok"
    # With both lists and nothing revoked the chain is accepted.
    clean = _lists(
        tmp_path,
        f"clean-{authenticator}",
        CA.revocation_list(),
        middle.revocation_list(),
    )
    fine = server(revocation_list=clean, **more)
    assert talk(fine.port, client_context(leaf, tmp_path))[0] == b"ok"
    fine.wait(1)
    assert fine.results[0].peer.common_names == ("proxy-p",)
    # The leaf itself revoked by the intermediate.
    gone = middle.client("proxy-p", "ops")
    leaf_revoked = _lists(
        tmp_path,
        f"leaf-{authenticator}",
        CA.revocation_list(),
        middle.revocation_list(gone),
    )
    strict = server(revocation_list=leaf_revoked, **more)
    assert (
        talk(strict.port, client_context(middle.chain(gone), tmp_path))[0]
        is None
    )
    strict.wait(1)
    assert strict.results[0] == tls.Refused("revoked")


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_v_07_an_issuing_ca_without_a_list_fails_closed_with_a_cause(
    server, tmp_path
) -> None:
    """Each issuing CA needs a current list, intermediates included:
    a leaf below an intermediate that has none is refused, and the
    record tells the operator why."""
    middle = identity.Authority("processkit issuing CA", parent=CA)
    leaf = middle.chain(middle.client("ci-bot", "ops"))
    only_root = _lists(tmp_path, "only-root", CA.revocation_list())
    loop = server(revocation_list=only_root)
    assert talk(loop.port, client_context(leaf, tmp_path))[0] is None
    loop.wait(1)
    assert loop.results[0] == tls.Refused("untrusted")
    assert loop.causes == ["revocation-list-missing"]
    # An expired list of the intermediate fails closed as well.
    stale = _lists(
        tmp_path,
        "stale-middle",
        CA.revocation_list(),
        middle.revocation_list(next_update=NOW - DAY),
    )
    old = server(revocation_list=stale)
    assert talk(old.port, client_context(leaf, tmp_path))[0] is None
    old.wait(1)
    assert old.results[0] == tls.Refused("untrusted")
    assert old.causes == ["revocation-list-expired"]
    # Without a revocation list nothing is checked (default).
    assert talk(server().port, client_context(leaf, tmp_path))[0] == b"ok"


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-SEC-012")
def test_v_01_two_levels_of_intermediates(server, tmp_path) -> None:
    first = identity.Authority("processkit policy CA", parent=CA)
    second = identity.Authority("processkit issuing CA 2", parent=first)
    leaf = second.chain(second.client("ci-bot", "ops"), first)
    every = (
        CA.revocation_list(),
        first.revocation_list(),
        second.revocation_list(),
    )
    fine = server(revocation_list=_lists(tmp_path, "two-clean", *every))
    assert talk(fine.port, client_context(leaf, tmp_path))[0] == b"ok"
    cases = {
        "top": (CA.revocation_list(first), every[1], every[2]),
        "middle": (every[0], first.revocation_list(second), every[2]),
    }
    for label, lists in cases.items():
        loop = server(revocation_list=_lists(tmp_path, f"two-{label}", *lists))
        assert talk(loop.port, client_context(leaf, tmp_path))[0] is None
        loop.wait(1)
        assert loop.results[0] == tls.Refused("revoked"), label
    missing = server(
        revocation_list=_lists(tmp_path, "two-missing", every[0], every[2])
    )
    assert talk(missing.port, client_context(leaf, tmp_path))[0] is None
    missing.wait(1)
    assert missing.results[0] == tls.Refused("untrusted")
    assert missing.causes == ["revocation-list-missing"]


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_w_03a_one_full_list_per_ca_revokes_at_every_level(
    server, tmp_path
) -> None:
    """Verification round 2, W-03a, the positive case: root,
    two intermediates, leaf; one full list for each CA. A revoked
    leaf and an intermediate revoked by the root's list fail the
    handshake with reason ``revoked``; nothing revoked is served."""
    first = identity.Authority("processkit policy CA 3", parent=CA)
    second = identity.Authority("processkit issuing CA 3", parent=first)
    leaf = second.chain(second.client("ci-bot", "ops"), first)
    other = second.chain(second.client("build-bot", "ops"), first)
    cases = {
        "leaf": (
            CA.revocation_list(),
            first.revocation_list(),
            second.revocation_list(leaf),
        ),
        "intermediate": (
            CA.revocation_list(first),
            first.revocation_list(),
            second.revocation_list(),
        ),
    }
    for label, lists in cases.items():
        loop = server(revocation_list=_lists(tmp_path, f"w3-{label}", *lists))
        assert talk(loop.port, client_context(leaf, tmp_path))[0] is None
        loop.wait(1)
        assert loop.results[0] == tls.Refused("revoked"), label
        assert loop.reasons == ["revoked"], label
    served = server(
        revocation_list=_lists(tmp_path, "w3-leaf-2", *cases["leaf"])
    )
    assert talk(served.port, client_context(other, tmp_path))[0] == b"ok"


@pytest.mark.req("PK-ACC-016", "PK-SEC-022")
def test_v_06_no_library_warning_decides_or_is_printed(
    server, tmp_path, recwarn
) -> None:
    """Verification round 1, V-06, and round 2, V-06a: a certificate
    that makes the library warn (a subject attribute outside the
    library's length rules, a serial number that is not positive) is
    read like any other. The bounds of an identifier are the
    contract's (1 to 256 characters), applied by the authenticator;
    no warning text or source path is produced."""
    from cryptography import x509 as crypto
    from cryptography.x509.oid import NameOID

    def named(*parts) -> identity.Issued:
        return CA.issue(
            crypto.Name(
                [
                    crypto.NameAttribute(oid, value, _validate=False)
                    for oid, value in parts
                ]
            )
        )

    recwarn.clear()
    for length in (0, 1, 64, 65, 100, 256, 300):
        odd = named(
            (NameOID.COMMON_NAME, "u" * length),
            (NameOID.ORGANIZATION_NAME, "ops"),
        )
        facts = READER.leaf(odd.der)
        assert facts is not None, length
        assert facts.common_names == ("u" * length,)
        assert facts.organizations == ("ops",)
    country = named(
        (NameOID.COUNTRY_NAME, "USA"), (NameOID.COMMON_NAME, "ci-bot")
    )
    assert READER.leaf(country.der).common_names == ("ci-bot",)
    # A negative serial number (the bytes of a certificate, changed:
    # the reader verifies nothing).
    plain = CA.client("ci-bot", "ops")
    width = (plain.serial.bit_length() + 8) // 8
    encoded = plain.serial.to_bytes(width, "big")
    at = plain.der.index(encoded)
    first = 0x80 if encoded[0] == 0 else encoded[0] | 0x80
    negative = plain.der[:at] + bytes([first]) + plain.der[at + 1 :]
    assert READER.leaf(negative).common_names == ("ci-bot",)
    # Over TLS: a 100-character CN and a three-letter country pass
    # the handshake like any trusted certificate.
    loop = server()
    long_name = named(
        (NameOID.COMMON_NAME, "u" * 100), (NameOID.ORGANIZATION_NAME, "ops")
    )
    for issued in (long_name, country):
        assert talk(loop.port, client_context(issued, tmp_path))[0] == b"ok"
    assert loop.causes == []
    # The test's own subjects warn when they are built; nothing comes
    # from the reader or the server.
    assert not [
        made
        for made in recwarn.list
        if "processkit" in made.filename and "/tests/" not in made.filename
    ]


def _start_checks(settings: ServerSettings):
    """The start-up checks over the real file system, reader, and TLS
    library."""
    from processkit.adapters.fs_local import LocalFileSystem
    from processkit.server import startup

    def build(given):
        try:
            return tls.build_context(given)
        except tls.TlsSetupError as failure:
            raise startup.Unusable(
                failure.key, failure.path, failure.reason
            ) from None

    return startup.check(
        settings,
        LocalFileSystem(),
        READER,
        build,
        time.time(),
        tls.HAS_VERIFIED_CHAIN,
        tls.trusted_certificates,
    )


def _variant(subject, style: str):
    """Another encoding of ``subject`` that OpenSSL takes for the same
    name: in upper case, as PrintableString, or with extra spaces."""
    from cryptography import x509 as crypto
    from cryptography.x509.name import _ASN1Type

    out = []
    for attribute in subject:
        value = attribute.value
        if style == "upper":
            out.append(crypto.NameAttribute(attribute.oid, value.upper()))
        elif style == "printable":
            out.append(
                crypto.NameAttribute(
                    attribute.oid, value, _type=_ASN1Type.PrintableString
                )
            )
        else:
            out.append(
                crypto.NameAttribute(
                    attribute.oid, "  " + value.replace(" ", "   ") + " "
                )
            )
    return crypto.Name(out)


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_x_01_names_compare_as_the_tls_library_compares_them() -> None:
    """Verification round 3, X-01: case, string type, and white space
    do not distinguish two names for OpenSSL, nor for the reader."""
    from processkit.adapters.x509_leaf import canonical_name

    subject = CA.subject
    for style in ("upper", "printable", "spaces"):
        other = _variant(subject, style)
        assert other.public_bytes() != subject.public_bytes(), style
        assert canonical_name(other) == canonical_name(subject), style
    assert canonical_name(OTHER.subject) != canonical_name(subject)
    assert canonical_name(name(("CN", "a b"))) != canonical_name(
        name(("CN", "ab"))
    )
    # The facts the start-up checks compare.
    lists = READER.revocation_lists(
        CA.revocation_list(issuer=_variant(subject, "upper"))
    )
    assert lists[0].issuer == READER.bundle(CA.pem)[0].subject


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-SEC-012")
@pytest.mark.parametrize("style", ["upper", "printable"])
@pytest.mark.parametrize("level", ["root", "intermediate"])
@pytest.mark.parametrize("revoking_first", [False, True])
def test_x_01_a_second_list_of_one_ca_in_another_encoding_is_refused(
    tmp_path, style, level, revoking_first
) -> None:
    """Verification round 3, X-01 (permanent negative test): beside
    the exact list of a CA, a second list of the same CA whose issuer
    name differs only in case or string type. OpenSSL applies one of
    the two, so a revocation in the other one could be ignored; the
    file is refused at start, in either order, at the root and at an
    intermediate."""
    from processkit.server import startup

    middle = identity.Authority("processkit issuing CA x1", parent=CA)
    leaf = middle.client("ci-bot", "ops")
    if level == "root":
        owner, revoked = CA, middle
        rest = (middle.revocation_list(),)
    else:
        owner, revoked = middle, leaf
        rest = (CA.revocation_list(),)
    exact = owner.revocation_list()
    other = owner.revocation_list(
        revoked, issuer=_variant(owner.subject, style)
    )
    pair = (other, exact) if revoking_first else (exact, other)
    path = _lists(tmp_path, f"x1-{level}-{style}", *rest, *pair)
    found = _start_checks(material(tmp_path, revocation_list=path))
    assert isinstance(found, startup.Failure), found
    assert found.code == "access.file-unusable"
    assert found.evidence == {
        "key": "auth.x509.revocation-list",
        "path": path,
    }
    assert "more than one revocation list for one CA" in (found.facts["reason"])


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-SEC-012")
@pytest.mark.parametrize("level", ["root", "intermediate"])
def test_x_01_a_single_list_in_another_encoding_is_applied(
    server, tmp_path, level
) -> None:
    """The reading behind X-01, held against the TLS library: a single
    list whose issuer name is the CA's in upper case is the CA's list,
    for the start-up checks and for OpenSSL, which revokes with it."""
    from processkit.server import startup

    middle = identity.Authority("processkit issuing CA x1b", parent=CA)
    gone = middle.client("ci-bot", "ops")
    if level == "root":
        lists = (
            CA.revocation_list(middle, issuer=_variant(CA.subject, "upper")),
            middle.revocation_list(),
        )
    else:
        lists = (
            CA.revocation_list(),
            middle.revocation_list(
                gone, issuer=_variant(middle.subject, "upper")
            ),
        )
    path = _lists(tmp_path, f"x1b-{level}", *lists)
    assert isinstance(
        _start_checks(material(tmp_path, revocation_list=path)),
        startup.Prepared,
    )
    loop = server(revocation_list=path)
    assert talk(loop.port, client_context(middle.chain(gone), tmp_path))[0] is (
        None
    )
    loop.wait(1)
    assert loop.results[0] == tls.Refused("revoked")


@pytest.mark.req("PK-ACC-038", "PK-ACC-050")
@pytest.mark.parametrize("authenticator", ["x509", "trusted-proxy"])
def test_x_03_a_bundle_without_a_root_refuses_the_start(
    tmp_path, authenticator
) -> None:
    """Verification round 3, X-03: without partial-chain verification
    only a self-signed certificate anchors a chain. A bundle that
    holds only an intermediate CA would refuse every client; the start
    is refused with ``access.file-unusable``, naming the bundle. A
    bundle with the root beside the intermediate starts."""
    from processkit.server import startup

    middle = identity.Authority("processkit clients CA x3", parent=CA)
    key = {
        "x509": "auth.x509.ca-bundle",
        "trusted-proxy": "auth.trusted-proxy.ca-bundle",
    }[authenticator]
    only = tmp_path / "intermediate.pem"
    only.write_bytes(middle.pem)
    both = tmp_path / "root-and-intermediate.pem"
    both.write_bytes(CA.pem + middle.pem)

    def settings(bundle: Path) -> ServerSettings:
        if authenticator == "x509":
            return material(tmp_path, x509_bundle=str(bundle))
        return material(
            tmp_path,
            authenticators=("trusted-proxy",),
            proxy_bundle=str(bundle),
            proxy_names=("proxy-p",),
        )

    found = _start_checks(settings(only))
    assert isinstance(found, startup.Failure), found
    assert found.code == "access.file-unusable"
    assert found.evidence == {"key": key, "path": str(only)}
    assert found.facts["reason"] == startup.NO_ROOT
    assert READER.bundle(middle.pem)[0].self_signed is False
    assert READER.bundle(CA.pem)[0].self_signed is True
    assert isinstance(_start_checks(settings(both)), startup.Prepared)
