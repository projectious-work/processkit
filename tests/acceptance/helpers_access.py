"""Helpers for the PK1-P5 acceptance tests (access-control@v1, the
shared-server part of security@v1, and the requirements earlier phases
handed over because they need the shared server or a second principal).

Black-box only: nothing here imports ``processkit`` or an MCP SDK. All
identity infrastructure is local and synthetic:

- a certificate authority, server and client certificates, and revocation
  lists made with the ``openssl`` program in a temporary directory;
- an OpenID Connect issuer (discovery document and JWKS over HTTPS on
  127.0.0.1) that runs in the test process, with tokens signed here;
- the shared server ``processkit mcp serve --http`` as a child process
  bound to 127.0.0.1 on a free port;
- a plain HTTPS client (``http.client``/``ssl``) that speaks MCP over the
  stateless Streamable HTTP transport.

Interim readings (owner decision pending): content locations are flat,
Containers, Roles, and Bindings are written as files, and repositories
are arranged with ``processkit init --governing --yes`` plus file writes
and Git commits.

The server process trusts the test issuer's TLS certificate through
``SSL_CERT_FILE``: the contract has no operator key for the issuer's
certificate authority (reported as a possible contract defect).
"""

from __future__ import annotations

import atexit
import base64
import copy
import datetime
import functools
import hashlib
import hmac
import http.client
import http.server
import json
import os
import pwd
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2

SLUG = "access-control"
HOST = "127.0.0.1"
AUDIENCE = "https://pk.test/mcp"
METADATA_PATH = "/.well-known/oauth-protected-resource/mcp"
METADATA_URL = "https://pk.test" + METADATA_PATH
ENG_GROUP = "engineering@example.com"
FAR_FUTURE = "2099-12-31T23:59:59Z"

UNAUTHENTICATED = "access.unauthenticated"
PRINCIPAL_LIMIT = "access.principal-limit"
SERVER_LIMIT = "access.server-limit"
UNKNOWN_PATH = "access.unknown-path"
CERT_REJECTED = "access.certificate-rejected"
REASONS = ["no-credential", "invalid-token", "expired", "not-yet-valid",
           "wrong-audience", "wrong-issuer", "bad-signature",
           "rejected-algorithm", "missing-user", "untrusted-proxy-header"]
SECURITY_HEADERS = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "strict-transport-security": "max-age=31536000",
}


def login() -> str:
    """Login name of the effective operating-system user (PK-ACC-037)."""
    return pwd.getpwuid(os.geteuid()).pw_name


def stamp(offset: float = 0.0) -> str:
    """RFC 3339 UTC timestamp ``offset`` seconds from now."""
    moment = datetime.datetime.now(datetime.timezone.utc)
    moment += datetime.timedelta(seconds=offset)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def listening(port: int) -> bool:
    """Whether something accepts TCP connections on 127.0.0.1:port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex((HOST, port)) == 0


def _openssl(*args: str, cwd: Path | None = None,
             stdin: bytes | None = None) -> bytes:
    proc = subprocess.run(
        ["openssl", *args], cwd=None if cwd is None else str(cwd),
        input=stdin, capture_output=True, check=False)
    assert proc.returncode == 0, (args, proc.stderr.decode()[-600:])
    return proc.stdout


def _scratch(prefix: str) -> Path:
    path = Path(tempfile.mkdtemp(prefix=prefix))
    atexit.register(shutil.rmtree, path, ignore_errors=True)
    return path


# --------------------------------------------------------------------------
# Certificate authority (openssl)
# --------------------------------------------------------------------------

_CNF = """\
[ req ]
distinguished_name = dn
prompt = no
[ dn ]
[ ca ]
default_ca = test_ca
[ test_ca ]
dir = {dir}
database = $dir/index.txt
new_certs_dir = $dir/newcerts
serial = $dir/serial
crlnumber = $dir/crlnumber
default_md = sha256
default_days = 30
default_crl_days = 30
policy = policy_any
unique_subject = no
preserve = yes
copy_extensions = none
[ policy_any ]
commonName = optional
organizationName = optional
[ ext_ca ]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
[ ext_client ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = clientAuth
[ ext_server ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = IP:127.0.0.1,DNS:localhost
[ ext_no_client_usage ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature
extendedKeyUsage = serverAuth
"""


@dataclass(frozen=True)
class Cert:
    """A certificate and its private key, as PEM files."""

    cert: Path
    key: Path

    def body(self) -> str:
        """The base64 body of the certificate, as one line."""
        lines = self.cert.read_text(encoding="ascii").splitlines()
        return "".join(line for line in lines if "-----" not in line)

    def subject(self) -> str:
        out = _openssl("x509", "-in", str(self.cert), "-noout",
                       "-subject", "-nameopt", "RFC2253")
        return out.decode().strip().removeprefix("subject=")


class Pki:
    """One synthetic certificate authority."""

    def __init__(self, name: str) -> None:
        self.dir = _scratch(f"pk-acc-pki-{name}-")
        self.cnf = self.dir / "openssl.cnf"
        self.cnf.write_text(_CNF.format(dir=self.dir), encoding="ascii")
        (self.dir / "newcerts").mkdir()
        (self.dir / "index.txt").write_text("", encoding="ascii")
        (self.dir / "serial").write_text("1000\n", encoding="ascii")
        (self.dir / "crlnumber").write_text("1000\n", encoding="ascii")
        self.ca_key = self.dir / "ca.key"
        self.ca_cert = self.dir / "ca.pem"
        _openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes",
                 "-keyout", str(self.ca_key), "-out", str(self.ca_cert),
                 "-subj", f"/CN=Synthetic test CA {name}", "-days", "30",
                 "-config", str(self.cnf), "-extensions", "ext_ca")
        self._cache: dict[tuple, Cert] = {}
        self._revoked: set[Path] = set()
        self._lock = threading.Lock()
        self._count = 0

    def issue(self, subject: str, *, ext: str = "ext_client",
              start: int | None = None, end: int | None = None,
              rsa: bool = False) -> Cert:
        """A leaf certificate; ``start`` and ``end`` are day offsets."""
        key = (subject, ext, start, end, rsa)
        with self._lock:
            if key not in self._cache:
                self._cache[key] = self._issue(subject, ext, start, end,
                                               rsa)
            return self._cache[key]

    def _issue(self, subject, ext, start, end, rsa) -> Cert:
        self._count += 1
        base = self.dir / f"leaf-{self._count}"
        key, csr, cert = (base.with_suffix(s)
                          for s in (".key", ".csr", ".pem"))
        algorithm = (["rsa:2048"] if rsa else
                     ["ec", "-pkeyopt", "ec_paramgen_curve:P-256"])
        _openssl("req", "-new", "-newkey", *algorithm, "-nodes",
                 "-keyout", str(key), "-out", str(csr), "-subj", subject,
                 "-config", str(self.cnf))
        dates: list[str] = []
        if start is not None or end is not None:
            now = datetime.datetime.now(datetime.timezone.utc)
            for flag, days in (("-startdate", start or 0),
                               ("-enddate", end or 30)):
                moment = now + datetime.timedelta(days=days)
                dates += [flag, moment.strftime("%Y%m%d%H%M%SZ")]
        _openssl("ca", "-batch", "-notext", "-config", str(self.cnf),
                 "-cert", str(self.ca_cert), "-keyfile", str(self.ca_key),
                 "-in", str(csr), "-out", str(cert), "-extensions", ext,
                 *dates)
        key.chmod(0o600)
        return Cert(cert, key)

    @functools.cached_property
    def server(self) -> Cert:
        """The TLS certificate of the shared server and of the issuer."""
        return self.issue("/CN=pk-test-server", ext="ext_server",
                          rsa=True)

    def client(self, cn: str, *orgs: str) -> Cert:
        """A valid client certificate with subject CN and O values."""
        subject = f"/CN={cn}" + "".join(f"/O={o}" for o in orgs)
        return self.issue(subject)

    def crl(self, *revoked: Cert) -> Path:
        """A PEM revocation list that lists ``revoked`` (and every
        certificate revoked earlier in the session)."""
        with self._lock:
            for cert in revoked:
                if cert.cert in self._revoked:
                    continue
                self._revoked.add(cert.cert)
                _openssl("ca", "-config", str(self.cnf), "-revoke",
                         str(cert.cert), "-cert", str(self.ca_cert),
                         "-keyfile", str(self.ca_key))
            self._count += 1
            path = self.dir / f"crl-{self._count}.pem"
            _openssl("ca", "-config", str(self.cnf), "-gencrl", "-out",
                     str(path), "-cert", str(self.ca_cert), "-keyfile",
                     str(self.ca_key))
            return path

    def client_context(self, cert: Cert | None = None) -> ssl.SSLContext:
        context = ssl.create_default_context(cafile=str(self.ca_cert))
        if cert is not None:
            context.load_cert_chain(str(cert.cert), str(cert.key))
        return context


@functools.lru_cache(maxsize=None)
def pki(name: str = "trusted") -> Pki:
    """A certificate authority shared by the whole test session."""
    return Pki(name)


# --------------------------------------------------------------------------
# JSON Web Tokens and the test issuer
# --------------------------------------------------------------------------

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@functools.lru_cache(maxsize=None)
def signing_keys() -> dict[str, Path]:
    """The issuer's RSA and EC signing keys (one pair per session)."""
    base = _scratch("pk-acc-jwt-")
    rsa, ec = base / "rsa.pem", base / "ec.pem"
    _openssl("genpkey", "-algorithm", "RSA", "-pkeyopt",
             "rsa_keygen_bits:2048", "-out", str(rsa))
    _openssl("genpkey", "-algorithm", "EC", "-pkeyopt",
             "ec_paramgen_curve:P-256", "-out", str(ec))
    other = base / "other-rsa.pem"
    _openssl("genpkey", "-algorithm", "RSA", "-pkeyopt",
             "rsa_keygen_bits:2048", "-out", str(other))
    for name, key in (("rsa", rsa), ("ec", ec), ("other", other)):
        pub = base / f"{name}.pub.pem"
        _openssl("pkey", "-in", str(key), "-pubout", "-out", str(pub))
    return {"rsa": rsa, "ec": ec, "other": other,
            "rsa.pub": base / "rsa.pub.pem", "ec.pub": base / "ec.pub.pem"}


def _der_to_raw(der: bytes, size: int = 32) -> bytes:
    """An ASN.1 ECDSA signature as the fixed-width r||s of JWS."""
    assert der[0] == 0x30, der[:4]
    index = 2 if der[1] < 0x80 else 2 + (der[1] & 0x7F)
    parts = []
    for _ in range(2):
        assert der[index] == 0x02
        length = der[index + 1]
        value = der[index + 2:index + 2 + length]
        parts.append(int.from_bytes(value, "big").to_bytes(size, "big"))
        index += 2 + length
    return b"".join(parts)


def raw_to_der(raw: bytes) -> bytes:
    """The inverse of ``_der_to_raw`` (to verify with openssl)."""
    half = len(raw) // 2
    body = b""
    for part in (raw[:half], raw[half:]):
        value = part.lstrip(b"\0") or b"\0"
        if value[0] & 0x80:
            value = b"\0" + value
        body += bytes([0x02, len(value)]) + value
    return bytes([0x30, len(body)]) + body


_DIGESTS = {"256": "-sha256", "384": "-sha384", "512": "-sha512"}


def sign(alg: str, data: bytes) -> bytes:
    """A JWS signature of ``data`` with the session keys."""
    keys = signing_keys()
    if alg == "none":
        return b""
    if alg.startswith("HS"):
        # The classic confusion attack: the RSA public key as the secret.
        secret = keys["rsa.pub"].read_bytes()
        return hmac.new(secret, data, hashlib.sha256).digest()
    digest = _DIGESTS[alg[2:]]
    if alg.startswith("RS"):
        return _openssl("dgst", digest, "-sign", str(keys["rsa"]),
                        stdin=data)
    if alg.startswith("PS"):
        return _openssl(
            "dgst", digest, "-sigopt", "rsa_padding_mode:pss", "-sigopt",
            "rsa_pss_saltlen:digest", "-sign", str(keys["rsa"]),
            stdin=data)
    if alg == "ES256":
        der = _openssl("dgst", digest, "-sign", str(keys["ec"]),
                       stdin=data)
        return _der_to_raw(der)
    raise ValueError(alg)


def jwks() -> dict:
    """The issuer's JSON Web Key Set."""
    keys = signing_keys()
    modulus = _openssl("rsa", "-in", str(keys["rsa"]), "-noout",
                       "-modulus").decode().strip().split("=")[1]
    point = _openssl("pkey", "-in", str(keys["ec"]), "-pubout",
                     "-outform", "DER")[-65:]
    assert point[0] == 4
    return {"keys": [
        {"kty": "RSA", "kid": "rsa-1", "use": "sig",
         "n": b64url(bytes.fromhex(modulus)), "e": "AQAB"},
        {"kty": "EC", "kid": "ec-1", "use": "sig", "crv": "P-256",
         "x": b64url(point[1:33]), "y": b64url(point[33:])},
    ]}


def encode_token(header: dict, claims: dict, *,
                 tamper: bool = False) -> str:
    """A compact JWS of ``claims``, signed as ``header`` says."""
    parts = [b64url(json.dumps(part, separators=(",", ":")).encode())
             for part in (header, claims)]
    data = ".".join(parts).encode("ascii")
    signature = sign(header["alg"], data)
    if tamper:
        signature = bytes([signature[0] ^ 0x01]) + signature[1:]
    return ".".join([*parts, b64url(signature)])


class _IssuerHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:  # silence
        pass

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        issuer: Issuer = self.server.issuer  # type: ignore[attr-defined]
        issuer.requests.append({
            "method": "GET", "path": self.path,
            "headers": [(k, v) for k, v in self.headers.items()]})
        if self.path == "/.well-known/openid-configuration":
            body = issuer.discovery()
        elif self.path == "/jwks":
            body = jwks()
        else:
            self.send_error(404)
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        issuer: Issuer = self.server.issuer  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length") or 0)
        issuer.requests.append({
            "method": "POST", "path": self.path,
            "headers": [(k, v) for k, v in self.headers.items()],
            "body": self.rfile.read(length)})
        self.send_error(404)


class Issuer:
    """A synthetic OpenID Connect issuer on https://127.0.0.1:PORT.

    It serves only the discovery document and the key set and records
    every request it receives (journey J12).
    """

    def __init__(self, authority: Pki) -> None:
        self.pki = authority
        self.requests: list[dict] = []
        self._httpd = http.server.ThreadingHTTPServer(
            (HOST, 0), _IssuerHandler)
        self._httpd.daemon_threads = True
        self._httpd.issuer = self  # type: ignore[attr-defined]
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(authority.server.cert),
                                str(authority.server.key))
        self._httpd.socket = context.wrap_socket(
            self._httpd.socket, server_side=True)
        self.port = self._httpd.server_address[1]
        self.url = f"https://{HOST}:{self.port}"
        self._thread = threading.Thread(
            target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def discovery(self) -> dict:
        return {
            "issuer": self.url,
            "jwks_uri": self.url + "/jwks",
            "authorization_endpoint": self.url + "/authorize",
            "token_endpoint": self.url + "/token",
            "response_types_supported": ["code"],
            "subject_types_supported": ["public"],
            "id_token_signing_alg_values_supported": [
                "RS256", "PS256", "ES256"],
        }

    def claims(self, sub: str | None = "alice", groups: Any = None, *,
               aud: Any = AUDIENCE, iss: str | None = None,
               exp: float = 300, nbf: float | None = None,
               extra: dict | None = None) -> dict:
        now = int(time.time())
        doc: dict[str, Any] = {
            "iss": self.url if iss is None else iss, "aud": aud,
            "iat": now, "exp": now + int(exp)}
        if sub is not None:
            doc["sub"] = sub
        if groups is not None:
            doc["groups"] = groups
        if nbf is not None:
            doc["nbf"] = now + int(nbf)
        if extra:
            doc.update(extra)
        return doc

    def token(self, sub: str | None = "alice", groups: Any = None, *,
              alg: str = "RS256", tamper: bool = False,
              **claims: Any) -> str:
        """A token of this issuer; see ``claims`` for the options."""
        header = {"alg": alg, "typ": "JWT"}
        if alg != "none":
            header["kid"] = "ec-1" if alg.startswith("ES") else "rsa-1"
        return encode_token(header, self.claims(sub, groups, **claims),
                            tamper=tamper)

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(5)


# --------------------------------------------------------------------------
# Operator configuration (TOML)
# --------------------------------------------------------------------------

def _toml_value(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (str, Path)):
        return json.dumps(str(value))
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_toml_value(v) for v in value) + "]"
    raise TypeError(type(value))


def _is_rows(value: Any) -> bool:
    return (isinstance(value, list) and bool(value)
            and all(isinstance(v, dict) for v in value))


def toml(doc: dict) -> str:
    """``doc`` as TOML: tables for objects, arrays of tables for lists
    of objects."""
    lines: list[str] = []

    def table(prefix: str, body: dict) -> None:
        for key, value in body.items():
            if not isinstance(value, dict) and not _is_rows(value):
                lines.append(f"{key} = {_toml_value(value)}")
        for key, value in body.items():
            name = f"{prefix}{key}"
            if _is_rows(value):
                for row in value:
                    lines.append(f"\n[[{name}]]")
                    table(name + ".", row)
            elif isinstance(value, dict):
                lines.append(f"\n[{name}]")
                table(name + ".", value)

    table("", doc)
    return "\n".join(lines) + "\n"


def base_config(authority: Pki, issuer: Issuer | None = None,
                authenticators=("oidc", "x509")) -> dict:
    """The common server configuration of the journeys, as a dict."""
    doc: dict[str, Any] = {
        "schema-version": 1,
        "tls": {"certificate": str(authority.server.cert),
                "private-key": str(authority.server.key)},
        "auth": {"authenticators": list(authenticators)},
    }
    if "oidc" in authenticators:
        assert issuer is not None
        doc["auth"]["oidc"] = {"issuer": issuer.url, "audience": AUDIENCE}
    if "x509" in authenticators:
        doc["auth"]["x509"] = {"ca-bundle": str(authority.ca_cert)}
    if "trusted-proxy" in authenticators:
        doc["auth"]["trusted-proxy"] = {
            "ca-bundle": str(authority.ca_cert),
            "allowed-names": ["proxy-p"]}
    return doc


def merged(doc: dict, extra: dict) -> dict:
    """``doc`` with ``extra`` merged in, table by table."""
    out = copy.deepcopy(doc)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merged(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


_CONFIG_COUNT = [0]


def write_config(home: Path, doc: dict | str) -> Path:
    """An operator configuration file outside every repository."""
    _CONFIG_COUNT[0] += 1
    path = home / f"operator-{_CONFIG_COUNT[0]}.toml"
    text = doc if isinstance(doc, str) else toml(doc)
    path.write_text(text, encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# HTTP over TLS
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Reply:
    """One HTTP response."""

    status: int
    headers: tuple[tuple[str, str], ...]
    body: bytes

    def all(self, name: str) -> list[str]:
        return [v for k, v in self.headers if k.lower() == name.lower()]

    def header(self, name: str) -> str | None:
        found = self.all(name)
        return found[0] if found else None

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", "replace")

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


def connect(server, cert: Cert | None = None,
            timeout: float = 30) -> http.client.HTTPSConnection:
    return http.client.HTTPSConnection(
        HOST, server.port, timeout=timeout,
        context=server.pki.client_context(cert))


def exchange(server, method: str, target: str, *, headers=(),
         body: bytes | None = None, cert: Cert | None = None,
         timeout: float = 30, conn=None) -> Reply:
    """One HTTPS request to the server; a new connection unless ``conn``
    is given. ``headers`` is a sequence of pairs and may repeat names."""
    own = conn is None
    if own:
        conn = connect(server, cert, timeout)
    try:
        conn.putrequest(method, target, skip_accept_encoding=True)
        for name, value in headers:
            conn.putheader(name, value)
        if body is not None:
            conn.putheader("Content-Length", str(len(body)))
        conn.endheaders(body)
        response = conn.getresponse()
        data = response.read()
        return Reply(response.status, tuple(response.getheaders()), data)
    finally:
        if own:
            conn.close()


def raw_tls(server, cert: Cert | None = None,
            timeout: float = 30) -> ssl.SSLSocket:
    """A TLS connection to the server with the handshake done."""
    sock = socket.create_connection((HOST, server.port), timeout=timeout)
    return server.pki.client_context(cert).wrap_socket(
        sock, server_hostname=HOST)


def read_until_close(sock, timeout: float) -> tuple[bytes, bool]:
    """Bytes received until the peer closes; ``(data, closed)``."""
    sock.settimeout(timeout)
    data = b""
    try:
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                return data, True
            data += chunk
    except (ssl.SSLEOFError, ConnectionError):
        return data, True
    except (TimeoutError, socket.timeout):
        return data, False


def parse_raw(data: bytes) -> Reply:
    """A complete raw HTTP/1.1 response as a ``Reply``."""
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode("iso-8859-1").split("\r\n")
    status = int(lines[0].split(" ")[1])
    headers = tuple(
        (k.strip(), v.strip())
        for k, v in (line.split(":", 1) for line in lines[1:] if line))
    return Reply(status, headers, body)


def tls_failure(server, cert: Cert) -> str | None:
    """Why a connection with ``cert`` got no HTTP response, or None when
    the server answered (PK-ACC-038: the handshake must fail)."""
    try:
        exchange(server, "GET", "/healthz", cert=cert, timeout=15)
    except (ssl.SSLError, ConnectionError, http.client.HTTPException,
            OSError) as exc:
        return repr(exc)
    return None


def check_headers(reply: Reply) -> None:
    """security@v1 PK-SEC-026 ``response_headers``."""
    for name, value in SECURITY_HEADERS.items():
        assert reply.all(name) == [value], (name, reply.headers)
    names = [k.lower() for k, _ in reply.headers]
    assert not [n for n in names
                if n.startswith("access-control-allow-")], names
    assert "mcp-session-id" not in names


def rejection(reply: Reply, status: int, code: str) -> dict:
    """The reply rejects with ``status`` and ``code``; the body has the
    rejection schema of the owning specification."""
    assert reply.status == status, (reply.status, reply.text[:400])
    kind = reply.header("Content-Type") or ""
    assert kind.split(";")[0].strip() == "application/json", kind
    doc = reply.json()
    if code.startswith("security."):
        h1.assert_schema(doc, "security", "http-rejection.schema.json")
    else:
        h1.assert_schema(doc, SLUG, "access-rejection.schema.json")
    assert doc["error"]["data"]["code"] == code, doc
    check_headers(reply)
    return doc


def unauthenticated(reply: Reply) -> dict:
    return rejection(reply, 401, UNAUTHENTICATED)


# --------------------------------------------------------------------------
# The shared server process
# --------------------------------------------------------------------------

class SharedServer:
    """``processkit mcp serve --http --listen 127.0.0.1:PORT`` as a child
    process, with its standard error captured in a file."""

    def __init__(self, cli, repo: Path, config: Path | None,
                 *options: str, authority: Pki | None = None,
                 env: dict[str, str] | None = None,
                 port: int | None = None,
                 listen: str | None = None) -> None:
        self.pki = authority or pki()
        self.port = port or free_port()
        self.repo = repo
        harness = h2._harness(cli)
        self._dir = Path(tempfile.mkdtemp(prefix="pk-acc-server-"))
        self._out = open(self._dir / "stdout", "wb")
        self._err = open(self._dir / "stderr", "wb")
        variables = {"SSL_CERT_FILE": str(self.pki.ca_cert)}
        variables.update(env or {})
        args = ["mcp", "serve", "--http", "--listen",
                listen or f"{HOST}:{self.port}"]
        if config is not None:
            args += ["--config", str(config)]
        self.args = [*args, *options]
        self.proc = subprocess.Popen(
            [*harness["_base_command"](), *self.args], cwd=str(repo),
            stdin=subprocess.DEVNULL, stdout=self._out, stderr=self._err,
            env=harness["clean_env"](cli.home, variables))
        self.closed = False

    # -- output ------------------------------------------------------------

    @property
    def stderr(self) -> str:
        return (self._dir / "stderr").read_text("utf-8", "replace")

    @property
    def stdout(self) -> str:
        return (self._dir / "stdout").read_text("utf-8", "replace")

    def records(self) -> list[dict]:
        """Operational log records written so far."""
        return h2.log_records(self.stderr)

    def mark(self) -> int:
        return len(self.records())

    def since(self, mark: int, event: str | None = None) -> list[dict]:
        found = self.records()[mark:]
        if event is not None:
            found = [r for r in found if r["event"] == event]
        return found

    def wait_records(self, mark: int, event: str, count: int = 1, *,
                     where: Callable[[dict], bool] | None = None,
                     timeout: float = 10) -> list[dict]:
        """At least ``count`` records of ``event`` after ``mark``; waits
        a little longer so that surplus records are seen too."""
        def found() -> list[dict]:
            return [r for r in self.since(mark, event)
                    if where is None or where(r)]

        deadline = time.monotonic() + timeout
        while len(found()) < count and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.3)
        records = found()
        assert len(records) >= count, (
            f"{len(records)} of {count} {event} records; log tail: "
            f"{self.stderr[-1200:]}")
        return records

    # -- life cycle --------------------------------------------------------

    def wait_ready(self, timeout: float = 45) -> "SharedServer":
        """Poll ``GET /healthz`` until the server answers (journey J1)."""
        deadline = time.monotonic() + timeout
        while True:
            code = self.proc.poll()
            assert code is None, (
                f"the shared server exited with {code}: {self.args}\n"
                f"{self.stderr[-2000:]}")
            try:
                exchange(self, "GET", "/healthz", timeout=5)
                return self
            except (OSError, http.client.HTTPException):
                pass
            assert time.monotonic() < deadline, (
                f"no answer on /healthz within {timeout} s\n"
                f"{self.stderr[-2000:]}")
            time.sleep(0.1)

    def wait_exit(self, timeout: float = 30) -> int | None:
        try:
            return self.proc.wait(timeout)
        except subprocess.TimeoutExpired:
            return None

    def stop(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(10)
        self._out.close()
        self._err.close()

    def cleanup(self) -> None:
        self.stop()
        shutil.rmtree(self._dir, ignore_errors=True)

    def __enter__(self) -> "SharedServer":
        return self

    def __exit__(self, *exc) -> None:
        self.cleanup()


def serve(cli, repo: Path, config: dict | Path, *options: str,
          authority: Pki | None = None,
          env: dict[str, str] | None = None) -> SharedServer:
    """A started shared server that answers ``/healthz`` (use as a
    context manager)."""
    if isinstance(config, dict):
        config = write_config(cli.home, config)
    server = SharedServer(cli, repo, config, *options,
                          authority=authority, env=env)
    try:
        return server.wait_ready()
    except BaseException:
        server.cleanup()
        raise


@dataclass(frozen=True)
class Refusal:
    """A shared server that did not start."""

    returncode: int
    stderr: str
    stdout: str
    port: int

    def has(self, code: str, rc: int) -> "Refusal":
        assert self.returncode == rc, (self.returncode, self.stderr)
        assert code in self.stderr, self.stderr
        assert self.stdout.strip() == "", self.stdout
        return self


HIGH_LIMITS = {"limits": {"principal-requests-per-minute": 60000,
                          "server-requests-per-minute": 600000}}


def refused(cli, repo: Path, config: dict | Path | None, *options: str,
            authority: Pki | None = None,
            env: dict[str, str] | None = None,
            port: int | None = None, listen: str | None = None,
            timeout: float = 30) -> Refusal:
    """Start the shared server and expect it to exit without listening
    (PK-ACC-050)."""
    if isinstance(config, dict):
        config = write_config(cli.home, config)
    server = SharedServer(cli, repo, config, *options,
                          authority=authority, env=env, port=port,
                          listen=listen)
    try:
        code = server.wait_exit(timeout)
        assert code is not None, (
            f"the shared server kept running: {server.args}\n"
            f"{server.stderr[-1500:]}")
        if port is None:
            assert not listening(server.port)
        return Refusal(code, server.stderr, server.stdout, server.port)
    finally:
        server.cleanup()


# --------------------------------------------------------------------------
# MCP over stateless Streamable HTTP
# --------------------------------------------------------------------------

def decode_rpc(reply: Reply, request_id: Any = None) -> dict:
    """The JSON-RPC message of an HTTP reply: a JSON body, or the
    message with ``request_id`` in an event stream."""
    kind = (reply.header("Content-Type") or "").split(";")[0].strip()
    if kind == "text/event-stream":
        messages = []
        for event in reply.text.replace("\r\n", "\n").split("\n\n"):
            data = [line[5:].lstrip(" ") for line in event.split("\n")
                    if line.startswith("data:")]
            if data:
                messages.append(json.loads("\n".join(data)))
        found = [m for m in messages
                 if "method" not in m and m.get("id") == request_id]
        assert found, (request_id, messages)
        return found[0]
    assert kind == "application/json", (kind, reply.text[:300])
    return reply.json()


class Mcp:
    """An MCP client of the shared server for one principal.

    The transport is stateless (security@v1 PK-SEC-024): every request
    is one HTTPS POST that carries the credential, and no request needs
    an earlier one. The method names follow ``helpers_mcp.Server`` so
    that its checks apply.
    """

    def __init__(self, server, *, token: str | None = None,
                 cert: Cert | None = None, headers=(),
                 version: str = hm.PROTOCOLS[-1],
                 keep_alive: bool = False) -> None:
        self.server = server
        self.token = token
        self.cert = cert
        self.headers = list(headers)
        self.version = version
        self.init: dict | None = None
        self._next_id = 0
        self._conn = connect(server, cert) if keep_alive else None

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()

    def new_id(self) -> int:
        self._next_id += 1
        return self._next_id

    def post(self, message: Any, *, headers=(), target: str = "/mcp",
             raw: bytes | None = None) -> Reply:
        """One POST; returns the HTTP reply unchecked."""
        body = raw if raw is not None else json.dumps(
            message, ensure_ascii=False,
            separators=(",", ":")).encode("utf-8")
        head = [("Content-Type", "application/json"),
                ("Accept", "application/json, text/event-stream")]
        method = message.get("method") if isinstance(message, dict) \
            else None
        if method != "initialize":
            head.append(("MCP-Protocol-Version", self.version))
        if self.token is not None:
            head.append(("Authorization", f"Bearer {self.token}"))
        head += self.headers
        head += list(headers)
        if self._conn is None:
            return exchange(self.server, "POST", target, headers=head,
                            body=body, cert=self.cert)
        try:
            return exchange(self.server, "POST", target, headers=head,
                            body=body, conn=self._conn)
        except (OSError, http.client.HTTPException):
            # The server closed the kept-alive connection: reconnect.
            self._conn.close()
            self._conn = connect(self.server, self.cert)
            return exchange(self.server, "POST", target, headers=head,
                            body=body, conn=self._conn)

    def message(self, method: str, params: dict | None = None,
                request_id: Any = None) -> dict:
        doc = {"jsonrpc": "2.0",
               "id": self.new_id() if request_id is None else request_id,
               "method": method}
        if params is not None:
            doc["params"] = params
        return doc

    def request(self, method: str, params: dict | None = None, *,
                request_id: Any = None) -> dict:
        """One request; HTTP 200 and the JSON-RPC response."""
        message = self.message(method, params, request_id)
        reply = self.post(message)
        assert reply.status == 200, (reply.status, reply.text[:600])
        response = decode_rpc(reply, message["id"])
        assert response.get("jsonrpc") == "2.0", response
        assert response.get("id") == message["id"], response
        return response

    def result(self, method: str, params: dict | None = None,
               **kwargs) -> dict:
        response = self.request(method, params, **kwargs)
        assert "error" not in response, response
        return response["result"]

    def initialize(self) -> dict:
        self.init = self.result("initialize", {
            "protocolVersion": self.version, "capabilities": {},
            "clientInfo": {"name": "acceptance-client", "version": "0"}})
        return self.init

    @property
    def instructions(self) -> str:
        """The level-0 briefing of a fresh connection."""
        if self.init is None:
            self.initialize()
        return self.init["instructions"]

    def call(self, tool: str, **arguments) -> hm.ToolCall:
        response = self.request(
            "tools/call", {"name": tool, "arguments": arguments})
        return hm.ToolCall(tool, arguments, response)

    def tool(self, tool: str, **arguments) -> hm.ToolCall:
        return hm.check_call(self.call(tool, **arguments))

    def ok(self, tool: str, **arguments) -> hm.ToolCall:
        call = self.tool(tool, **arguments)
        assert not call.is_error, call.diagnostics
        assert call.data is not None
        return call

    def fail(self, tool: str, code: str, **arguments) -> dict:
        call = self.tool(tool, **arguments)
        assert call.is_error is True, call.doc
        found = call.diag(code)
        assert found["severity"] == "error", found
        assert call.data is None, call.data
        return found

    def resources(self) -> list[dict]:
        found: list[dict] = []
        cursor = None
        for _ in range(200):
            params = {} if cursor is None else {"cursor": cursor}
            page = self.result("resources/list", params)
            found.extend(page["resources"])
            cursor = page.get("nextCursor")
            if not cursor:
                return found
        raise AssertionError("resources/list does not end")

    def read_resource(self, uri: str) -> dict:
        contents = self.result("resources/read", {"uri": uri})["contents"]
        assert len(contents) == 1, contents
        assert contents[0]["uri"] == uri
        return contents[0]

    def health(self) -> dict:
        report = json.loads(self.read_resource("processkit:health")["text"])
        h1.assert_schema(report, hm.SLUG, "health-report.schema.json")
        return report

    # -- shortcuts ---------------------------------------------------------

    def listed(self, kind: str = "Standard", **arguments) -> list[str]:
        """Names of every page of ``list``."""
        names: list[str] = []
        for page in hm.all_pages(self, kind=kind, **arguments):
            names += hm.names(page.data["items"])
        return names

    def context(self, **arguments) -> list[str]:
        return hm.names(self.ok("get_context", **arguments).data["items"])

    def get(self, name: str, namespace: str, kind: str = "Standard",
            **arguments) -> hm.ToolCall:
        return self.call("get", kind=kind, name=name, namespace=namespace,
                         **arguments)

    def has(self, name: str, namespace: str,
            kind: str = "Standard") -> bool:
        """Whether ``get`` serves the item (else it must be the
        not-found result)."""
        call = hm.check_call(self.get(name, namespace, kind))
        if not call.is_error:
            assert call.data["metadata"]["name"] == name
            return True
        assert call.codes == [hm.NOT_FOUND], call.codes
        assert call.data is None
        return False


ITEM_URI = "processkit://"
HEALTH_URI = "processkit:health"


def item_uris(resources: list[dict]) -> list[str]:
    """The item resources of a ``resources/list`` result, in order.

    Interim reading (PK1-P3 IL3-06, pending mcp-context-serving@v2):
    ``processkit:health`` is an entry of the list for every caller that
    may read it, at an unspecified position. Every entry that is not an
    item resource must be that one, at most once.
    """
    uris = [r["uri"] for r in resources]
    other = [u for u in uris if not u.startswith(ITEM_URI)]
    assert other in ([], [HEALTH_URI]), other
    return [u for u in uris if u.startswith(ITEM_URI)]


def not_found_twin(forbidden: hm.ToolCall, missing: hm.ToolCall,
                   forbidden_name: str, missing_name: str) -> None:
    """A forbidden ``get`` equals a missing one byte for byte apart from
    the requested name (PK-ACC-023, journey J6)."""
    for call in (forbidden, missing):
        hm.check_call(call)
        assert call.is_error and call.codes == [hm.NOT_FOUND], call.doc
        assert call.data is None
    assert forbidden.raw.replace(forbidden_name, "<NAME>") == \
        missing.raw.replace(missing_name, "<NAME>")


def absent(text: str, *markers: str) -> None:
    """None of ``markers`` occurs in ``text``."""
    found = [m for m in markers if m in text]
    assert not found, f"leaked {found} in: {text[:600]}"


def stripped(data: dict) -> dict:
    """Tool data without the cache key (compare across generations)."""
    return {k: v for k, v in data.items() if k != "cacheKey"}


# --------------------------------------------------------------------------
# Access content
# --------------------------------------------------------------------------

def rule(kinds, verbs=("get", "list"), *, names=None,
         selector: str | None = None) -> dict:
    doc: dict[str, Any] = {"kinds": list(kinds), "verbs": list(verbs)}
    if names is not None:
        doc["names"] = list(names)
    if selector is not None:
        doc["selector"] = selector
    return doc


def role(name: str, *rules: dict) -> dict:
    """A Role with access rules (schemas/role.schema.json)."""
    return {
        "apiVersion": h1.API, "kind": "Role",
        "metadata": {"name": name},
        "spec": {"responsibilities": [f"Acts as {name}."],
                 "access": list(rules)},
    }


def user(name: str) -> dict:
    return {"principal": "User", "name": name}


def group(name: str) -> dict:
    return {"principal": "Group", "name": name}


def grant(name: str, subject: Any, role_name: str,
          scope: str | None = "root", *, until: str | None = None,
          start: str | None = None) -> dict:
    """A ``grants-role`` Binding (schemas/binding.schema.json)."""
    doc = {
        "apiVersion": h1.API, "kind": "Binding",
        "metadata": {"name": name},
        "spec": {"relation": "grants-role", "subject": subject,
                 "target": f"Role/{role_name}"},
    }
    if scope is not None:
        doc["spec"]["scope"] = f"Container/{scope}"
    validity = {}
    if start is not None:
        validity["from"] = start
    if until is not None:
        validity["until"] = until
    if validity:
        doc["spec"]["validity"] = validity
    return doc


ALL_KINDS = ["Standard", "ProcessSpecification", "Skill", "MCPServer",
             "DecisionRecord", "Document"]
THREE_KINDS = ["Standard", "ProcessSpecification", "Skill"]


def std(name: str, namespace: str | None = None,
        sensitivity: str | None = None, *, refs=(), always_on=True,
        area: str = "delivery", **spec) -> dict:
    """A complete, valid Standard of the access fixtures.

    It is always-on by default, so that ``get_context()`` without
    arguments selects it (mcp-context-serving@v1 matching.bases) and its
    rules join the briefing.
    """
    labels = {"area": area}
    if sensitivity is not None:
        labels["sensitivity"] = sensitivity
    doc = hm.standard(name, profiles=["*"],
                      triggers=[name.replace("-", " ") + " topic"],
                      labels=labels, **spec)
    if always_on:
        doc["spec"]["alwaysOn"] = True
    if namespace is not None:
        doc["metadata"]["namespace"] = namespace
    doc["spec"]["references"] = [
        {"title": f"Reference {i}", "ref": ref}
        for i, ref in enumerate(refs)]
    return doc


def markers(doc: dict) -> list[str]:
    """Strings that identify an item: its name, title, rule text,
    summary, and (when it is not the common one) its area label."""
    name = doc["metadata"]["name"]
    found = [name, doc["spec"]["title"], f"RULE-TEXT-{name}",
             doc["spec"]["summary"]]
    area = doc["metadata"]["labels"]["area"]
    if area != "delivery":
        found.append(area)
    return found


def remove_item(repo: Path, doc: dict) -> None:
    h1.item_path(repo, doc).unlink()


STANDARDS_READER = role("standards-reader", rule(
    THREE_KINDS, selector="sensitivity notin (confidential)"))
OPS_READER = role("ops-reader", rule(THREE_KINDS))


@dataclass
class Fixture:
    """The common fixture of the access-control journeys."""

    repo: Path
    docs: dict[str, dict] = field(default_factory=dict)

    def __getitem__(self, name: str) -> dict:
        return self.docs[name]

    def add(self, *items: dict) -> None:
        hi.write(self.repo, *items)
        for item in items:
            self.docs[item["metadata"]["name"]] = item

    def remove(self, *names: str) -> None:
        for name in names:
            remove_item(self.repo, self.docs.pop(name))

    def standards(self, *names: str) -> list[dict]:
        return [self.docs[name] for name in names]


def common_items() -> list[dict]:
    return [
        h1.container("company"),
        h1.container("engineering", parent="company"),
        h1.container("finance", parent="company"),
        std("eng-std", "engineering", "internal",
            refs=["Standard/finance/fin-std"]),
        std("eng-secret", "engineering", "confidential"),
        std("fin-std", "finance", area="ledger"),
        STANDARDS_READER,
        grant("engineering-reads-standards", group(ENG_GROUP),
              "standards-reader", "engineering", until=FAR_FUTURE),
        OPS_READER,
        grant("ops-reads-all", group("ops"), "ops-reader", "company"),
    ]


def common(cli, git, repo: Path, *extra: dict, items=None,
           commit: bool = True) -> Fixture:
    """The common fixture (journeys.md), committed; ``items`` replaces
    its items."""
    h2.init_repo(cli, git, repo, commit=False)
    fixture = Fixture(repo)
    fixture.add(*(common_items() if items is None else items), *extra)
    if commit:
        git.commit_all(repo, "common access fixture")
    return fixture


ALL_STANDARDS = ["eng-secret", "eng-std", "fin-std"]


# --------------------------------------------------------------------------
# Principals
# --------------------------------------------------------------------------

def alice(server, issuer: Issuer, **kwargs) -> Mcp:
    """Principal A: OIDC ``alice`` in ``engineering@example.com``."""
    return Mcp(server, token=issuer.token("alice", [ENG_GROUP]), **kwargs)


def ci_bot(server, **kwargs) -> Mcp:
    """Principal B: x509 ``CN=ci-bot, O=ops``."""
    return Mcp(server, cert=server.pki.client("ci-bot", "ops"), **kwargs)


def oidc(server, issuer: Issuer, sub: str, *groups: str, **kwargs) -> Mcp:
    return Mcp(server, token=issuer.token(sub, list(groups)), **kwargs)


# --------------------------------------------------------------------------
# Log records
# --------------------------------------------------------------------------

def access_record(record: dict) -> dict:
    """An access decision or impersonation record, schema-valid."""
    h1.assert_schema(record, SLUG, "access-log-record.schema.json")
    return record


def decisions(records: list[dict], **fields: Any) -> list[dict]:
    """``access.decision`` records whose fields equal ``fields``."""
    return [access_record(r) for r in records
            if r["event"] == "access.decision"
            and all(r["fields"].get(k) == v for k, v in fields.items())]


def log_record(record: dict, level: str | None = None) -> dict:
    """A cli@v1 operational log record."""
    h1.assert_schema(record, "cli", "log-record.schema.json")
    if level is not None:
        assert record["level"] == level, record
    return record
