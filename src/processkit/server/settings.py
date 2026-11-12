"""The operator settings of the shared server as one frozen value
(PK-ACC-034). No module of the server reads the raw mapping."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

OIDC = "oidc"
X509 = "x509"
PROXY = "trusted-proxy"


@dataclass(frozen=True)
class ServerSettings:
    certificate: str | None = None
    private_key: str | None = None
    authenticators: tuple[str, ...] = ()
    anonymous: bool = False
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_user_claim: str = "sub"
    oidc_groups_claim: str = "groups"
    x509_bundle: str | None = None
    revocation_list: str | None = None
    proxy_bundle: str | None = None
    proxy_names: tuple[str, ...] = ()
    proxy_user_header: str = "X-Remote-User"
    proxy_group_header: str = "X-Remote-Group"
    principal_rate: int = 600
    principal_concurrent: int = 8
    server_rate: int = 6000
    max_header_bytes: int = 16384
    header_timeout: int = 10
    idle_timeout: int = 60
    max_connections: int = 256
    allowed_origins: tuple[str, ...] = ()
    max_request_bytes: int = 2097152
    max_concurrent: int = 64
    request_timeout: int = 30
    group_profiles: tuple[tuple[str, tuple[str, ...]], ...] = ()
    imports: tuple[str, ...] = ()

    def has(self, authenticator: str) -> bool:
        return authenticator in self.authenticators


def from_operator(
    operator: Mapping[str, Any], default: Callable[[str], Any]
) -> ServerSettings:
    """Build the settings from the validated operator values and the
    defaults of the key catalog."""

    def value(key: str) -> Any:
        return operator.get(key, default(key))

    def many(key: str) -> tuple[str, ...]:
        return tuple(value(key) or ())

    groups = tuple(
        (entry["group"], tuple(entry["profiles"]))
        for entry in value("mcp.group-profiles") or ()
    )
    return ServerSettings(
        certificate=value("tls.certificate"),
        private_key=value("tls.private-key"),
        authenticators=many("auth.authenticators"),
        anonymous=bool(value("auth.anonymous")),
        oidc_issuer=value("auth.oidc.issuer"),
        oidc_audience=value("auth.oidc.audience"),
        oidc_user_claim=value("auth.oidc.user-claim"),
        oidc_groups_claim=value("auth.oidc.groups-claim"),
        x509_bundle=value("auth.x509.ca-bundle"),
        revocation_list=value("auth.x509.revocation-list"),
        proxy_bundle=value("auth.trusted-proxy.ca-bundle"),
        proxy_names=many("auth.trusted-proxy.allowed-names"),
        proxy_user_header=value("auth.trusted-proxy.user-header"),
        proxy_group_header=value("auth.trusted-proxy.group-header"),
        principal_rate=value("limits.principal-requests-per-minute"),
        principal_concurrent=value("limits.principal-concurrent-requests"),
        server_rate=value("limits.server-requests-per-minute"),
        max_header_bytes=value("transport.max-header-bytes"),
        header_timeout=value("transport.header-timeout-seconds"),
        idle_timeout=value("transport.idle-timeout-seconds"),
        max_connections=value("transport.max-connections"),
        allowed_origins=many("transport.allowed-origins"),
        max_request_bytes=value("mcp.max-request-bytes"),
        max_concurrent=value("mcp.max-concurrent-requests"),
        request_timeout=value("mcp.request-timeout-seconds"),
        group_profiles=groups,
        imports=many("inheritance.import-access-rules"),
    )
