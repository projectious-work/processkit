"""TLS of the shared server (PK-ACC-030, -032, -038; baseline N-03 to
N-06, N-27; review F-02, F-09, F-13, F-17).

Chain building, signatures, validity, purpose, and revocation are
checked by OpenSSL inside the handshake; nothing of that is written
here. This module builds the server context from the operator's
files, runs the handshake under an absolute deadline, maps a
verification failure to a reason, and gives the layers above plain
values: ``PeerFacts`` and a connection with deadline-bound reads and
writes. Every accepted socket is wrapped before a byte is read; there
is no plain-HTTP path (invariant I-44)."""

from __future__ import annotations

import select
import socket
import ssl
import time
from collections.abc import Callable
from dataclasses import dataclass

from processkit.core.ports import CertificateReader
from processkit.server.auth.principal import PeerFacts
from processkit.server.settings import PROXY, X509, ServerSettings

UNTRUSTED = "untrusted"
EXPIRED = "expired"
NOT_YET_VALID = "not-yet-valid"
USAGE = "usage"
REVOKED = "revoked"
# OpenSSL verification codes with a reason of their own; every other
# code is ``untrusted`` and always fails (baseline N-04).
REASONS = {10: EXPIRED, 9: NOT_YET_VALID, 26: USAGE, 23: REVOKED}
# Why a certificate is ``untrusted`` when the operator can act on it
# (verification round 1, V-07): the cause goes to the log record next
# to the reason, never to the client.
NO_LIST = "revocation-list-missing"
STALE_LIST = "revocation-list-expired"
SUBJECT = "subject-not-readable"
CAUSES = {3: NO_LIST, 12: STALE_LIST, 11: STALE_LIST}
LINGER_SECONDS = 1.0
LINGER_BYTES = 65536
CHUNK = 65536
HAS_VERIFIED_CHAIN = hasattr(ssl.SSLSocket, "get_verified_chain")


class TlsSetupError(Exception):
    """A configured file cannot be used; ``key`` is the operator key,
    ``reason`` a fixed word, never text of the TLS library."""

    def __init__(self, key: str, path: str, reason: str) -> None:
        super().__init__(key)
        self.key = key
        self.path = path
        self.reason = reason


class Deadline(Exception):
    """An absolute deadline passed while reading or writing."""


class Closed(Exception):
    """The connection ended or failed."""


def _no_password() -> str:
    # An encrypted key must not prompt on the terminal (review F-17).
    raise ValueError("the private key is encrypted")


def build_context(settings: ServerSettings) -> ssl.SSLContext:
    """The server context: TLS 1.3, the operator's chain and key, a
    client certificate requested but not required, the bundle of each
    listed authenticator as trust anchors, the revocation list with a
    check of every presented leaf, HTTP/1.1 only, no session tickets,
    no renegotiation, no compression.

    TLS 1.2 is not offered: its session-ID resumption skips the
    verification of the client certificate and the standard library
    has no public way to switch the server's session cache off. With
    TLS 1.3 and no tickets every connection is a full handshake with
    verification (review F-02)."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.options |= (
        ssl.OP_NO_TICKET | ssl.OP_NO_RENEGOTIATION | ssl.OP_NO_COMPRESSION
    )
    context.num_tickets = 0
    context.set_alpn_protocols(["http/1.1"])
    certificate = settings.certificate or ""
    key = settings.private_key or ""
    try:
        context.load_cert_chain(certificate, key, password=_no_password)
    except (ssl.SSLError, OSError, ValueError):
        raise TlsSetupError("tls.private-key", key, "unusable") from None
    # A certificate is requested only when a certificate
    # authenticator is listed; otherwise none is an authentication
    # input and none is asked for (delta review DR-09).
    wanted = settings.has(X509) or settings.has(PROXY)
    context.verify_mode = ssl.CERT_OPTIONAL if wanted else ssl.CERT_NONE
    flags = ssl.VERIFY_X509_TRUSTED_FIRST
    bundles = []
    if settings.has(X509):
        bundles.append(("auth.x509.ca-bundle", settings.x509_bundle or ""))
    if settings.has(PROXY):
        bundles.append(
            ("auth.trusted-proxy.ca-bundle", settings.proxy_bundle or "")
        )
    for name, path in bundles:
        try:
            context.load_verify_locations(cafile=path)
        except (ssl.SSLError, OSError, ValueError):
            raise TlsSetupError(name, path, "unusable") from None
    if settings.revocation_list:
        # Applies to every presented certificate (review F-09). The
        # library would also trust a certificate found in this file:
        # start-up refuses a file that holds anything but lists and
        # counts the trusted certificates afterwards (DR-01).
        try:
            context.load_verify_locations(cafile=settings.revocation_list)
        except (ssl.SSLError, OSError, ValueError):
            raise TlsSetupError(
                "auth.x509.revocation-list",
                settings.revocation_list,
                "unusable",
            ) from None
        # Every certificate of the verified chain is checked, not the
        # leaf alone: a certificate below a revoked intermediate CA
        # fails, and so does one whose issuing CA has no list in the
        # file (verification round 1, V-01).
        flags |= ssl.VERIFY_CRL_CHECK_CHAIN
    # Set as a whole, so that every Python version verifies alike.
    context.verify_flags = flags
    return context


def trusted_certificates(context: ssl.SSLContext) -> int:
    """How many certificates the context trusts for the verification
    of client certificates. Start-up compares it with the CA bundles:
    no other file may add a trust anchor (delta review DR-01)."""
    return int(context.cert_store_stats()["x509"])


@dataclass(frozen=True)
class Membership:
    """Which configured bundle a verified certificate chains to
    (baseline N-06). ``x509`` and ``proxy`` hold the DER form of the
    certificates of each listed bundle. When both authenticators are
    listed with different bundles, the trust anchor of the verified
    chain decides; that needs ``get_verified_chain`` (Python 3.13)."""

    x509: frozenset[bytes] = frozenset()
    proxy: frozenset[bytes] = frozenset()
    x509_listed: bool = False
    proxy_listed: bool = False

    @property
    def needs_chain(self) -> bool:
        return (
            self.x509_listed and self.proxy_listed and self.x509 != self.proxy
        )

    def of(self, connection: ssl.SSLSocket) -> tuple[bool, bool]:
        if not self.needs_chain:
            return self.x509_listed, self.proxy_listed
        chain = connection.get_verified_chain()  # type: ignore[attr-defined]
        anchor = bytes(chain[-1]) if chain else b""
        return anchor in self.x509, anchor in self.proxy


@dataclass(frozen=True)
class Refused:
    """The handshake did not give a usable connection. ``reason`` is
    set exactly when a client certificate was rejected."""

    reason: str | None = None


class TlsConnection:
    """One accepted connection after the handshake. Reads and writes
    take an absolute deadline of ``time.monotonic``."""

    def __init__(self, sock: ssl.SSLSocket, peer: PeerFacts | None) -> None:
        self._sock = sock
        self.peer = peer
        self._closed = False

    def _wait(self, write: bool, deadline: float) -> None:
        left = deadline - time.monotonic()
        if left <= 0:
            raise Deadline
        try:
            if write:
                ready = select.select([], [self._sock], [], left)[1]
            else:
                ready = select.select([self._sock], [], [], left)[0]
        except (OSError, ValueError):
            raise Closed from None
        if not ready:
            raise Deadline

    def recv(self, deadline: float) -> bytes:
        """Some bytes, or ``b""`` at the end of the stream."""
        while True:
            try:
                return self._sock.recv(CHUNK)
            except ssl.SSLWantReadError:
                self._wait(False, deadline)
            except ssl.SSLWantWriteError:
                self._wait(True, deadline)
            except ssl.SSLZeroReturnError:
                return b""
            except (OSError, ValueError):
                raise Closed from None

    def send(self, data: bytes, deadline: float) -> None:
        view = memoryview(data)
        while view:
            try:
                sent = self._sock.send(view)
                view = view[sent:]
            except ssl.SSLWantWriteError:
                self._wait(True, deadline)
            except ssl.SSLWantReadError:
                self._wait(False, deadline)
            except (OSError, ValueError):
                raise Closed from None

    def interrupt(self) -> None:
        """Wake a thread that waits on this connection (shutdown)."""
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except (OSError, ValueError):
            pass

    def close(self, linger: bool = False) -> None:
        """Close. With ``linger`` the write side closes first and
        unread input is drained for at most one second and 64 KiB, so
        that a response written before unread request bytes is not
        destroyed by a reset (review F-13)."""
        if self._closed:
            return
        self._closed = True
        sock = self._sock
        try:
            if linger:
                try:
                    sock.unwrap()
                except (ssl.SSLError, OSError, ValueError):
                    pass
                try:
                    sock.shutdown(socket.SHUT_WR)
                except (OSError, ValueError):
                    pass
                end = time.monotonic() + LINGER_SECONDS
                drained = 0
                while drained < LINGER_BYTES:
                    left = end - time.monotonic()
                    if left <= 0:
                        break
                    try:
                        if not select.select([sock], [], [], left)[0]:
                            break
                        data = sock.recv(CHUNK)
                    except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                        continue
                    except (OSError, ValueError):
                        break
                    if not data:
                        break
                    drained += len(data)
        finally:
            try:
                sock.close()
            except OSError:
                pass


def _handshake(sock: ssl.SSLSocket, deadline: float) -> None:
    while True:
        try:
            sock.do_handshake()
            return
        except ssl.SSLWantReadError:
            wanted: tuple[list, list] = ([sock], [])
        except ssl.SSLWantWriteError:
            wanted = ([], [sock])
        left = deadline - time.monotonic()
        if left <= 0:
            raise Deadline
        readable, writable, _ = select.select(wanted[0], wanted[1], [], left)
        if not readable and not writable:
            raise Deadline


def accept(
    raw: socket.socket,
    context: ssl.SSLContext,
    deadline: float,
    reader: CertificateReader,
    membership: Membership,
    rejected: Callable[[str, str | None], None],
) -> TlsConnection | Refused:
    """Wrap an accepted socket and run the handshake until
    ``deadline``. A rejected client certificate calls ``rejected``
    with its reason; no HTTP response is ever sent for it."""
    try:
        raw.setblocking(False)
        sock = context.wrap_socket(
            raw, server_side=True, do_handshake_on_connect=False
        )
    except (ssl.SSLError, OSError, ValueError):
        _discard(raw)
        return Refused()
    try:
        _handshake(sock, deadline)
    except ssl.SSLCertVerificationError as failure:
        reason = REASONS.get(failure.verify_code, UNTRUSTED)
        rejected(reason, CAUSES.get(failure.verify_code))
        _discard(sock)
        return Refused(reason)
    except (ssl.SSLError, OSError, ValueError, Deadline):
        # Not TLS, an unsupported version, a reset, or too slow.
        _discard(sock)
        return Refused()
    try:
        der = sock.getpeercert(binary_form=True)
    except (ssl.SSLError, OSError, ValueError):
        der = None
    if not der:
        return TlsConnection(sock, None)
    facts = reader.leaf(der)
    if facts is None:
        # Also a subject that breaks the length rules of the
        # certificate library: no library text reaches the log (V-06).
        rejected(UNTRUSTED, SUBJECT)
        _discard(sock)
        return Refused(UNTRUSTED)
    if not facts.client_auth:
        # OpenSSL accepts a leaf without any extended key usage; the
        # contract does not (baseline N-03).
        rejected(USAGE, None)
        _discard(sock)
        return Refused(USAGE)
    try:
        in_x509, in_proxy = membership.of(sock)
    except Exception:  # noqa: BLE001 - no membership, no identity
        rejected(UNTRUSTED, None)
        _discard(sock)
        return Refused(UNTRUSTED)
    peer = PeerFacts(
        common_names=facts.common_names,
        organizations=facts.organizations,
        in_x509_bundle=in_x509,
        in_proxy_bundle=in_proxy,
        not_before=facts.not_before,
        not_after=facts.not_after,
    )
    return TlsConnection(sock, peer)


def _discard(sock: socket.socket) -> None:
    try:
        sock.close()
    except OSError:
        pass
