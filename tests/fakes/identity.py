"""Synthetic identity infrastructure for the shared-server tests
(PK-TEST-008): a certificate authority, client and server
certificates, revocation lists, an OIDC issuer with signing keys and
tokens, and an in-process HTTPS issuer. Nothing here reaches a real
network or uses ambient credentials; every listener binds 127.0.0.1.
"""

from __future__ import annotations

import datetime
import http.server
import ipaddress
import json
import os
import socket
import ssl
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

UTC = datetime.UTC
NOW = datetime.datetime.now(UTC).replace(microsecond=0)
DAY = datetime.timedelta(days=1)

CLIENT = ExtendedKeyUsageOID.CLIENT_AUTH
SERVER = ExtendedKeyUsageOID.SERVER_AUTH


def _pem_key(key: Any) -> bytes:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def name(*parts: tuple[str, str]) -> x509.Name:
    """A subject from (attribute, value) pairs: CN, O, OU."""
    oids = {
        "CN": NameOID.COMMON_NAME,
        "O": NameOID.ORGANIZATION_NAME,
        "OU": NameOID.ORGANIZATIONAL_UNIT_NAME,
    }
    return x509.Name([x509.NameAttribute(oids[k], v) for k, v in parts])


@dataclass(frozen=True)
class Issued:
    """One certificate with its key, both as PEM."""

    certificate: bytes
    key: bytes
    serial: int
    der: bytes

    def write(self, directory: Path, stem: str) -> tuple[str, str]:
        """Write ``stem.pem`` and ``stem.key`` (mode 0600)."""
        cert = directory / f"{stem}.pem"
        key = directory / f"{stem}.key"
        cert.write_bytes(self.certificate)
        key.write_bytes(self.key)
        os.chmod(key, 0o600)
        return str(cert), str(key)


class Authority:
    """A test certificate authority; ``parent`` makes an intermediate."""

    def __init__(self, common_name: str, parent: Authority | None = None):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.subject = name(("CN", common_name))
        issuer = parent.subject if parent else self.subject
        signer = parent.key if parent else self.key
        builder = (
            x509.CertificateBuilder()
            .subject_name(self.subject)
            .issuer_name(issuer)
            .public_key(self.key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(NOW - DAY)
            .not_valid_after(NOW + 30 * DAY)
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None), True
            )
            .add_extension(
                x509.KeyUsage(
                    digital_signature=True,
                    key_cert_sign=True,
                    crl_sign=True,
                    content_commitment=False,
                    key_encipherment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False,
                ),
                True,
            )
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(
                    self.key.public_key()
                ),
                False,
            )
        )
        self.certificate = builder.sign(signer, hashes.SHA256())
        self.pem = self.certificate.public_bytes(serialization.Encoding.PEM)

    @property
    def serial(self) -> int:
        """The serial number of this CA's own certificate (for the
        revocation list of its parent)."""
        return self.certificate.serial_number

    def chain(self, issued: Issued, *more: Authority) -> Issued:
        """``issued`` with this CA's certificate (and those of further
        intermediates) appended, as a client sends it."""
        extra = b"".join(ca.pem for ca in (self, *more))
        return Issued(
            issued.certificate + extra, issued.key, issued.serial, issued.der
        )

    def issue(
        self,
        subject: x509.Name,
        *,
        usages: tuple[Any, ...] | None = (CLIENT,),
        not_before: datetime.datetime | None = None,
        not_after: datetime.datetime | None = None,
        hosts: tuple[str, ...] = (),
    ) -> Issued:
        """Issue a leaf. ``usages=None`` leaves the extended key usage
        extension out."""
        key = ec.generate_private_key(ec.SECP256R1())
        builder = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(self.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(not_before or NOW - DAY)
            .not_valid_after(not_after or NOW + 7 * DAY)
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None), True
            )
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(
                    self.key.public_key()
                ),
                False,
            )
        )
        if usages is not None:
            builder = builder.add_extension(
                x509.ExtendedKeyUsage(list(usages)), False
            )
        if hosts:
            names: list[x509.GeneralName] = []
            for host in hosts:
                try:
                    names.append(x509.IPAddress(ipaddress.ip_address(host)))
                except ValueError:
                    names.append(x509.DNSName(host))
            builder = builder.add_extension(
                x509.SubjectAlternativeName(names), False
            )
        made = builder.sign(self.key, hashes.SHA256())
        return Issued(
            made.public_bytes(serialization.Encoding.PEM),
            _pem_key(key),
            made.serial_number,
            made.public_bytes(serialization.Encoding.DER),
        )

    def client(self, common_name: str, *organizations: str, **more) -> Issued:
        parts = [("CN", common_name), *(("O", o) for o in organizations)]
        return self.issue(name(*parts), **more)

    def server(self, *hosts: str) -> Issued:
        return self.issue(
            name(("CN", "processkit test server")),
            usages=(SERVER,),
            hosts=hosts or ("127.0.0.1", "localhost"),
        )

    def revocation_list(
        self,
        *revoked: Issued,
        next_update: datetime.datetime | None = None,
        last_update: datetime.datetime | None = None,
        delta: bool | None = None,
        issuer: x509.Name | None = None,
    ) -> bytes:
        """A list of this CA. ``delta`` makes it a delta list; its
        value is the criticality of the delta indicator. ``issuer``
        writes another encoding of this CA's name."""
        builder = (
            x509.CertificateRevocationListBuilder()
            .issuer_name(issuer or self.subject)
            .last_update(last_update or NOW - DAY)
            .next_update(next_update or NOW + 7 * DAY)
        )
        if delta is not None:
            builder = builder.add_extension(
                x509.CRLNumber(2), critical=False
            ).add_extension(x509.DeltaCRLIndicator(1), critical=delta)
        for issued in revoked:
            builder = builder.add_revoked_certificate(
                x509.RevokedCertificateBuilder()
                .serial_number(issued.serial)
                .revocation_date(NOW - DAY)
                .build()
            )
        made = builder.sign(self.key, hashes.SHA256())
        return made.public_bytes(serialization.Encoding.PEM)


@lru_cache(maxsize=1)
def authority() -> Authority:
    """The test CA shared by the tests of one process."""
    return Authority("processkit test CA")


@lru_cache(maxsize=1)
def other_authority() -> Authority:
    """A second CA that no server of the tests trusts by default."""
    return Authority("processkit other CA")


@lru_cache(maxsize=1)
def server_certificate() -> Issued:
    return authority().server()


# -- OIDC issuer ---------------------------------------------------------

RSA_ALGORITHMS = ("RS256", "RS384", "RS512", "PS256", "PS384", "PS512")
EC_ALGORITHMS = ("ES256", "ES384")
ALGORITHMS = RSA_ALGORITHMS + EC_ALGORITHMS


@lru_cache(maxsize=4)
def rsa_key(index: int = 0, bits: int = 2048) -> Any:
    return rsa.generate_private_key(public_exponent=65537, key_size=bits)


@lru_cache(maxsize=4)
def ec_key(curve: str = "P-256") -> Any:
    chosen = {"P-256": ec.SECP256R1(), "P-384": ec.SECP384R1()}[curve]
    return ec.generate_private_key(chosen)


def public_jwk(key: Any, kid: str | None, **more: Any) -> dict[str, Any]:
    """The public JWK of a private key."""
    public = key.public_key()
    if isinstance(key, rsa.RSAPrivateKey):
        made = jwt.algorithms.RSAAlgorithm.to_jwk(public, as_dict=True)
    else:
        made = jwt.algorithms.ECAlgorithm.to_jwk(public, as_dict=True)
    if kid is not None:
        made["kid"] = kid
    made.update(more)
    return made


def key_for(algorithm: str) -> tuple[str, Any]:
    """(key ID, private key) the test issuer signs ``algorithm`` with."""
    if algorithm in RSA_ALGORITHMS:
        return "rsa-1", rsa_key()
    if algorithm == "ES256":
        return "ec-256", ec_key("P-256")
    return "ec-384", ec_key("P-384")


def key_set() -> list[dict[str, Any]]:
    """The published keys of the test issuer."""
    return [
        public_jwk(rsa_key(), "rsa-1", use="sig"),
        public_jwk(ec_key("P-256"), "ec-256", use="sig"),
        public_jwk(ec_key("P-384"), "ec-384", use="sig"),
    ]


ISSUER = "https://id.test"
AUDIENCE = "https://pk.test/mcp"


def claims(
    sub: str | None = "alice",
    groups: Any = ("engineering@example.com",),
    *,
    now: float | None = None,
    issuer: str = ISSUER,
    audience: Any = AUDIENCE,
    **more: Any,
) -> dict[str, Any]:
    """Claims of a token valid for five minutes around ``now``."""
    at = int(NOW.timestamp() if now is None else now)
    made: dict[str, Any] = {
        "iss": issuer,
        "aud": audience,
        "exp": at + 300,
        "nbf": at - 5,
        "iat": at - 5,
    }
    if sub is not None:
        made["sub"] = sub
    if groups is not None:
        made["groups"] = list(groups) if isinstance(groups, tuple) else groups
    for key, value in more.items():
        if value is None:
            made.pop(key, None)
        else:
            made[key] = value
    return made


def token(
    payload: dict[str, Any] | None = None,
    algorithm: str = "RS256",
    *,
    key: Any = None,
    kid: str | None = "",
    headers: dict[str, Any] | None = None,
) -> str:
    """A signed token; ``kid=""`` takes the issuer's key ID for the
    algorithm, ``kid=None`` leaves the header parameter out."""
    default_kid, default_key = key_for(algorithm)
    head = dict(headers or {})
    if kid == "":
        head["kid"] = default_kid
    elif kid is not None:
        head["kid"] = kid
    return jwt.encode(
        claims() if payload is None else payload,
        key or default_key,
        algorithm=algorithm,
        headers=head,
    )


class _IssuerHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        issuer: HttpsIssuer = self.server.issuer  # type: ignore[attr-defined]
        issuer.requests.append((self.path, dict(self.headers.items())))
        status, headers, body = issuer.respond(self.path)
        if issuer.delay:
            issuer.release.wait(issuer.delay)
        try:
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass
        self.close_connection = True


class HttpsIssuer:
    """An OIDC issuer on 127.0.0.1 over TLS, in a thread. Members
    change what it answers; ``requests`` records every request."""

    def __init__(self, ca: Authority | None = None, path: str = "") -> None:
        self.ca = ca or authority()
        self.keys = key_set()
        self.requests: list[tuple[str, dict[str, str]]] = []
        self.delay = 0.0
        self.release = threading.Event()
        self.metadata: dict[str, Any] | None = None
        self.redirect: str | None = None
        self.jwks_redirect: str | None = None
        self.raw_jwks: bytes | None = None
        self.status = 200
        self.path = path
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        issued = self.ca.server()
        self._files = _material(issued)
        context.load_cert_chain(*self._files)
        self._server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _IssuerHandler
        )
        self._server.daemon_threads = True
        self._server.issuer = self  # type: ignore[attr-defined]
        self._server.socket = context.wrap_socket(
            self._server.socket, server_side=True
        )
        self.port = self._server.server_address[1]
        self.url = f"https://127.0.0.1:{self.port}{path}"
        self._thread = threading.Thread(
            target=lambda: self._server.serve_forever(0.05), daemon=True
        )
        self._thread.start()

    @property
    def jwks_uri(self) -> str:
        return f"https://127.0.0.1:{self.port}/keys"

    def respond(self, path: str) -> tuple[int, dict[str, str], bytes]:
        json_type = {"Content-Type": "application/json"}
        if path == f"{self.path}/.well-known/openid-configuration":
            if self.redirect:
                return 302, {"Location": self.redirect}, b""
            document = self.metadata or {
                "issuer": self.url,
                "jwks_uri": self.jwks_uri,
            }
            return self.status, json_type, json.dumps(document).encode()
        if path == "/keys":
            if self.jwks_redirect:
                return 302, {"Location": self.jwks_redirect}, b""
            body = self.raw_jwks
            if body is None:
                body = json.dumps({"keys": self.keys}).encode()
            return self.status, json_type, body
        return 404, {}, b""

    def close(self) -> None:
        self.release.set()
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(5)
        for path in self._files:
            try:
                os.unlink(path)
            except OSError:
                pass


def _material(issued: Issued) -> tuple[str, str]:
    import tempfile

    directory = Path(tempfile.mkdtemp(prefix="pk-issuer-"))
    return issued.write(directory, "issuer")


def free_port() -> int:
    """A TCP port on 127.0.0.1 that was free a moment ago."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]
