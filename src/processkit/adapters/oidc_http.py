"""The signing keys of the configured OIDC issuer (PK-ACC-036;
baseline E-03, N-09; review F-16, F-17).

The only outbound connections of the shared server (PK-SEC-005): the
discovery document ``<issuer>/.well-known/openid-configuration`` and
its ``jwks_uri``. Both are fetched over HTTPS with certificate and
host name verification, without redirects, without proxies, without
any header derived from a caller, within 10 seconds and 1 MiB each.
The keys live in memory only. The trust anchors are the default store
of the TLS library, which honours ``SSL_CERT_FILE`` and
``SSL_CERT_DIR`` (baseline E-03)."""

from __future__ import annotations

import http.client
import json
import socket
import ssl
import threading
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from processkit.core.ports import IssuerUnavailable, KeySet

DISCOVERY = "/.well-known/openid-configuration"
TIMEOUT_SECONDS = 10.0
MAX_BYTES = 1048576
REFRESH_SECONDS = 60.0
MAX_KEYS = 64
# Fixed words for ``access.oidc-unavailable``; never library text.
UNREACHABLE = "unreachable"
UNTRUSTED = "untrusted-certificate"
STATUS = "unexpected-status"
REDIRECT = "redirect"
TOO_LARGE = "response-too-large"
TIMEOUT = "timeout"
DOCUMENT = "invalid-document"
MISMATCH = "issuer-mismatch"
INSECURE = "insecure-url"
KEYS = "invalid-keys"


def default_context() -> ssl.SSLContext:
    """The client context: the platform trust store, host name check,
    TLS 1.2 or later, and the same verification flags on every
    supported Python version."""
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.verify_flags = ssl.VERIFY_X509_TRUSTED_FIRST
    return context


def _checked_url(url: Any) -> tuple[str, int, str]:
    """(host, port, request target) of an ``https`` URL without user
    information; raise ``IssuerUnavailable``."""
    if not isinstance(url, str):
        raise IssuerUnavailable(DOCUMENT)
    try:
        parts = urlsplit(url)
        port = parts.port or 443
    except ValueError:
        raise IssuerUnavailable(INSECURE) from None
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.fragment
    ):
        raise IssuerUnavailable(INSECURE)
    target = parts.path or "/"
    if parts.query:
        target += "?" + parts.query
    return parts.hostname, port, target


class HttpIssuerKeys:
    """The ``IssuerKeys`` port over ``http.client``. It has no opener,
    so there is no redirect, proxy, ``file``, ``ftp``, or ``data``
    handler to switch off."""

    def __init__(
        self,
        issuer: str,
        *,
        context: Callable[[], ssl.SSLContext] = default_context,
        timeout: float = TIMEOUT_SECONDS,
        max_bytes: int = MAX_BYTES,
        refresh_seconds: float = REFRESH_SECONDS,
        on_refresh_failure: Callable[[str], None] | None = None,
    ) -> None:
        self._issuer = issuer
        self._context = context
        self._timeout = timeout
        self._max_bytes = max_bytes
        self._refresh_seconds = refresh_seconds
        self._on_failure = on_refresh_failure
        self._keys = KeySet()
        self._lock = threading.Lock()
        self._last_attempt: float | None = None
        self.fetches = 0

    # -- transport ----------------------------------------------------
    def _get(self, url: str) -> bytes:
        """One response under one absolute deadline that covers the
        connection, the TLS handshake, the request, the status line,
        the headers, and the body (delta review DR-10). The exchange
        runs on a helper thread; at the deadline its socket is shut
        down and the fetch fails with ``timeout``."""
        host, port, target = _checked_url(url)
        connection = http.client.HTTPSConnection(
            host, port, timeout=self._timeout, context=self._context()
        )
        box: list[bytes | IssuerUnavailable] = []

        def exchange() -> None:
            try:
                box.append(self._exchange(connection, target))
            except IssuerUnavailable as failure:
                box.append(failure)
            except BaseException:  # noqa: BLE001 - one typed failure
                box.append(IssuerUnavailable(UNREACHABLE))

        worker = threading.Thread(target=exchange, daemon=True)
        worker.start()
        worker.join(self._timeout)
        if worker.is_alive():
            sock = connection.sock
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            worker.join(1.0)
            raise IssuerUnavailable(TIMEOUT)
        found = box[0] if box else IssuerUnavailable(UNREACHABLE)
        if isinstance(found, IssuerUnavailable):
            raise found
        return found

    def _exchange(
        self, connection: http.client.HTTPSConnection, target: str
    ) -> bytes:
        try:
            connection.request(
                "GET",
                target,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "processkit",
                    "Connection": "close",
                },
            )
            response = connection.getresponse()
            if 300 <= response.status < 400:
                raise IssuerUnavailable(REDIRECT)
            if response.status != 200:
                raise IssuerUnavailable(STATUS)
            chunks: list[bytes] = []
            size = 0
            while True:
                chunk = response.read1(65536)
                if not chunk:
                    break
                size += len(chunk)
                if size > self._max_bytes:
                    raise IssuerUnavailable(TOO_LARGE)
                chunks.append(chunk)
            return b"".join(chunks)
        except IssuerUnavailable:
            raise
        except ssl.SSLCertVerificationError:
            raise IssuerUnavailable(UNTRUSTED) from None
        except TimeoutError:
            raise IssuerUnavailable(TIMEOUT) from None
        except (OSError, http.client.HTTPException, ValueError):
            raise IssuerUnavailable(UNREACHABLE) from None
        finally:
            connection.close()

    @staticmethod
    def _json(data: bytes) -> Any:
        try:
            return json.loads(data.decode("utf-8"))
        except (ValueError, RecursionError):
            raise IssuerUnavailable(DOCUMENT) from None

    def _fetch(self) -> KeySet:
        self.fetches += 1
        document = self._json(self._get(self._issuer.rstrip("/") + DISCOVERY))
        if not isinstance(document, dict):
            raise IssuerUnavailable(DOCUMENT)
        if document.get("issuer") != self._issuer:
            raise IssuerUnavailable(MISMATCH)
        published = self._json(self._get(document.get("jwks_uri")))
        keys = published.get("keys") if isinstance(published, dict) else None
        if not isinstance(keys, list):
            raise IssuerUnavailable(KEYS)
        usable = tuple(key for key in keys if isinstance(key, dict))
        if not usable:
            raise IssuerUnavailable(KEYS)
        return KeySet(usable[:MAX_KEYS])

    # -- port ---------------------------------------------------------
    def load(self) -> KeySet:
        """Discovery and key fetch before the server listens."""
        keys = self._fetch()
        with self._lock:
            self._keys = keys
            self._last_attempt = time.monotonic()
        return keys

    def current(self) -> KeySet:
        return self._keys

    def refresh(self) -> KeySet:
        """Fetch again for an unknown key ID. At most one fetch per 60
        seconds and one at a time: a caller that finds a fetch running,
        or the last one too recent, gets the current keys at once. A
        failed fetch keeps the previous keys."""
        if not self._lock.acquire(blocking=False):
            return self._keys
        try:
            now = time.monotonic()
            last = self._last_attempt
            if last is not None and now - last < self._refresh_seconds:
                return self._keys
            self._last_attempt = now
            try:
                self._keys = self._fetch()
            except IssuerUnavailable as failure:
                if self._on_failure is not None:
                    self._on_failure(failure.reason)
            return self._keys
        finally:
            self._lock.release()
