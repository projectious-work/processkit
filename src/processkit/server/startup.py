"""The ordered start-up checks of ``mcp serve --http`` (PK-ACC-030,
-032, -050; ``interfaces.yaml`` ``startup_checks``; baseline N-04 to
N-06, N-26; review F-09, F-18, F-28). Pure over the ports: checks 1
to 5 are here; the issuer fetch and the bind follow in ``serve``.

The first failing check is reported and nothing listens."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from processkit.core.ports import (
    CaFacts,
    CertificateReader,
    FileSystem,
)
from processkit.server import credfile
from processkit.server.settings import OIDC, PROXY, X509, ServerSettings

MAX_FILE_BYTES = 8 * 1024 * 1024
TLS_NOT_CONFIGURED = "access.tls-not-configured"
NO_AUTHENTICATOR = "access.no-authenticator"
MISSING_KEY = "access.config-missing-key"
FILE_UNUSABLE = "access.file-unusable"
PERMISSIONS = credfile.CODE
STALE_LIST = "access.revocation-list-stale"
_CRL_BLOCK = re.compile(
    rb"-----BEGIN X509 CRL-----[A-Za-z0-9+/=\s]*-----END X509 CRL-----"
)
NOT_ONLY_LISTS = "it holds something other than revocation lists"
ANCHORS = "the trusted certificates are not exactly those of the CA bundles"
NO_ROOT = (
    "it holds no self-signed CA certificate; a bundle needs the root CA, "
    "an intermediate CA alone anchors no chain"
)
CA_BUNDLES = ("auth.x509.ca-bundle", "auth.trusted-proxy.ca-bundle")


def only_revocation_lists(data: bytes) -> bool:
    """Whether a file holds ``X509 CRL`` PEM blocks and nothing else.
    The TLS library loads every certificate of a file it is given as
    a trust anchor, so a revocation-list file must not carry one
    (delta review DR-01)."""
    return not _CRL_BLOCK.sub(b"", data).strip()


SHARED_CA = "access.proxy-bundle-shared"


@dataclass(frozen=True)
class Failure:
    """The first failing check: a catalog code with its message facts
    and its evidence."""

    code: str
    facts: dict[str, Any] = field(default_factory=dict)
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Prepared:
    """What the checks leave for the listener: the TLS context, the
    DER sets of the listed bundles, and warnings for the log."""

    settings: ServerSettings
    context: Any
    x509: frozenset[bytes]
    proxy: frozenset[bytes]
    warnings: tuple[tuple[str, str], ...] = ()


class Unusable(Exception):
    """Raised by the context builder for a file it cannot use."""

    def __init__(self, key: str, path: str, reason: str) -> None:
        super().__init__(key)
        self.key = key
        self.path = path
        self.reason = reason


def _unusable(key: str, path: str, reason: str) -> Failure:
    return Failure(
        FILE_UNUSABLE,
        {"key": key, "path": path, "reason": reason},
        {"key": key, "path": path},
    )


def missing_keys(settings: ServerSettings) -> list[str]:
    """Required keys of the listed authenticators that are not set,
    in the order of ``operator_configuration.keys``."""
    wanted = []
    if settings.has(OIDC):
        wanted += [
            ("auth.oidc.issuer", settings.oidc_issuer),
            ("auth.oidc.audience", settings.oidc_audience),
        ]
    if settings.has(X509):
        wanted.append(("auth.x509.ca-bundle", settings.x509_bundle))
    if settings.has(PROXY):
        wanted += [
            ("auth.trusted-proxy.ca-bundle", settings.proxy_bundle),
            ("auth.trusted-proxy.allowed-names", settings.proxy_names),
        ]
    return [key for key, value in wanted if not value]


def check(
    settings: ServerSettings,
    fs: FileSystem,
    reader: CertificateReader,
    build_context: Callable[[ServerSettings], Any],
    now: float,
    has_verified_chain: bool,
    trusted: Callable[[Any], int],
) -> Failure | Prepared:
    """Checks 1 to 5. ``build_context`` loads the TLS material (it
    raises ``Unusable``); ``trusted`` counts the certificates the
    built context trusts for client certificates; ``now`` is only
    compared with the next update of a revocation list, for a
    warning."""
    # 1. TLS material is configured.
    if not settings.certificate or not settings.private_key:
        return Failure(TLS_NOT_CONFIGURED)
    # 2. At least one authenticator other than ``local``.
    if not settings.authenticators:
        return Failure(NO_AUTHENTICATOR)
    # 3. Required keys of each listed authenticator.
    missing = missing_keys(settings)
    if missing:
        return Failure(MISSING_KEY, {"key": missing[0]}, {"key": missing[0]})
    # 4. The private key is owner-only, after links are followed. A
    # missing file is not a permission failure (review F-18).
    try:
        key_path = fs.real_path(settings.private_key)
        stat = fs.stat(key_path)
    except OSError:
        key_path, stat = settings.private_key, None
    mode = credfile.refused(stat)
    if mode is not None:
        return Failure(
            PERMISSIONS,
            {"path": settings.private_key, "mode": mode},
            {"path": settings.private_key, "mode": mode},
        )
    # 5. Every configured file is readable and usable.
    files: list[tuple[str, str, str]] = [
        ("tls.certificate", settings.certificate, "bundle"),
        ("tls.private-key", settings.private_key, "key"),
    ]
    if settings.has(X509):
        files.append(
            ("auth.x509.ca-bundle", settings.x509_bundle or "", "bundle")
        )
    if settings.revocation_list:
        files.append(
            ("auth.x509.revocation-list", settings.revocation_list, "lists")
        )
    if settings.has(PROXY):
        files.append(
            (
                "auth.trusted-proxy.ca-bundle",
                settings.proxy_bundle or "",
                "bundle",
            )
        )
    parsed: dict[str, Any] = {}
    for key, path, kind in files:
        try:
            data = fs.read_bytes(path, MAX_FILE_BYTES)
        except OSError:
            return _unusable(key, path, "it cannot be read")
        if len(data) > MAX_FILE_BYTES:
            return _unusable(key, path, "it is too large")
        if kind == "lists" and not only_revocation_lists(data):
            return _unusable(key, path, NOT_ONLY_LISTS)
        try:
            if kind == "bundle":
                parsed[key] = reader.bundle(data)
            elif kind == "lists":
                parsed[key] = reader.revocation_lists(data)
            elif not data.strip():
                raise ValueError("empty")
        except ValueError:
            wanted = "revocation list" if kind == "lists" else "certificate"
            return _unusable(key, path, f"it holds no PEM {wanted}")
        if key in CA_BUNDLES and not any(
            fact.self_signed for fact in parsed[key]
        ):
            # Without partial-chain verification only a self-signed
            # certificate anchors a chain: a bundle of intermediates
            # would refuse every client (verification round 3, X-03).
            return _unusable(key, path, NO_ROOT)
    # The key is loaded from the resolved path that was checked.
    resolved = replace(settings, private_key=key_path)
    try:
        context = build_context(resolved)
    except Unusable as failure:
        return _unusable(
            failure.key,
            settings.private_key
            if failure.key == "tls.private-key"
            else failure.path,
            "it is not usable with the other TLS material",
        )
    x509: tuple[CaFacts, ...] = parsed.get("auth.x509.ca-bundle", ())
    proxy: tuple[CaFacts, ...] = parsed.get("auth.trusted-proxy.ca-bundle", ())
    proxy_path = settings.proxy_bundle or ""
    # One subject name with different keys in the two bundles makes
    # "chains to" ambiguous (baseline N-06).
    keys = {fact.subject: fact.key for fact in x509}
    for fact in proxy:
        if keys.get(fact.subject, fact.key) != fact.key:
            return _unusable(
                "auth.trusted-proxy.ca-bundle",
                proxy_path,
                "a CA name has different keys in the two bundles",
            )
    x509_set = frozenset(fact.der for fact in x509)
    proxy_set = frozenset(fact.der for fact in proxy)
    # Defence in depth (delta review DR-01): trust anchors come from
    # the two bundles only. Whatever file the TLS library read, the
    # context must trust exactly the certificates that were parsed
    # from the listed bundles, else nothing listens.
    if trusted(context) != len(x509_set | proxy_set):
        culprit = (
            ("auth.x509.revocation-list", settings.revocation_list)
            if settings.revocation_list
            else ("auth.x509.ca-bundle", settings.x509_bundle)
            if settings.has(X509)
            else ("auth.trusted-proxy.ca-bundle", settings.proxy_bundle)
        )
        return _unusable(culprit[0], culprit[1] or "", ANCHORS)
    both = settings.has(X509) and settings.has(PROXY)
    if both and x509_set != proxy_set and not has_verified_chain:
        # No private API of the TLS module (provisional default R-03).
        return _unusable(
            "auth.trusted-proxy.ca-bundle",
            proxy_path,
            "different bundles for x509 and trusted-proxy need Python "
            "3.13 or later",
        )
    warnings: list[tuple[str, str]] = []
    lists = parsed.get("auth.x509.revocation-list")
    if lists is not None:
        # The TLS library applies one full list per issuer: with a
        # delta list, or with two lists of one issuer, a certificate
        # that one of them revokes could pass. Such a file is refused,
        # so that every list of the file is one that is applied
        # (verification round 2, W-03 and W-03a).
        if any(made.delta for made in lists):
            return _unusable(
                "auth.x509.revocation-list",
                settings.revocation_list or "",
                "it holds a delta revocation list; give one full list "
                "for each CA",
            )
        issuers = {made.issuer for made in lists}
        if len(issuers) != len(lists):
            return _unusable(
                "auth.x509.revocation-list",
                settings.revocation_list or "",
                "it holds more than one revocation list for one CA; "
                "give one full list for each CA",
            )
        for fact in (*x509, *proxy):
            # A CA without a list would make every one of its
            # certificates fail the handshake (review F-09).
            if fact.subject not in issuers:
                return _unusable(
                    "auth.x509.revocation-list",
                    settings.revocation_list or "",
                    "it has no revocation list for a CA of a bundle",
                )
        if any(
            made.next_update is not None and made.next_update < now
            for made in lists
        ):
            warnings.append(
                (
                    STALE_LIST,
                    "a revocation list is past its next update; client "
                    "certificates of its CA are refused",
                )
            )
    if both and x509_set & proxy_set:
        # One CA in both bundles: the chain of PK-ACC-035 accepts a
        # proxy's certificate as its own x509 identity, first when
        # x509 precedes trusted-proxy (review F-28), and otherwise
        # when the proxy's identity headers are missing or invalid
        # (verification round 1, V-08: open owner decision). A log
        # record only; no decision depends on it.
        warnings.append(
            (
                SHARED_CA,
                "a CA is in both bundles: a certificate of a configured "
                "proxy is also accepted by x509; use separate CAs",
            )
        )
    return Prepared(resolved, context, x509_set, proxy_set, tuple(warnings))
