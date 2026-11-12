"""The ordered start-up checks, pure over fakes (WP5-12; PK-ACC-030,
-050; baseline N-06, N-26; review F-09, F-18, F-28; provisional
default R-03)."""

from __future__ import annotations

import pytest

from fakes import MemoryFS
from processkit.core.ports import CaFacts, CrlFacts
from processkit.server import startup
from processkit.server.settings import ServerSettings

NOW = 1794355200.0
CA = CaFacts(b"der-a", b"name-a", b"key-a")
OTHER = CaFacts(b"der-b", b"name-b", b"key-b")


class Reader:
    """Bundles and lists by file content."""

    table = {
        b"ca-a": (CA,),
        b"ca-b": (OTHER,),
        b"ca-ab": (CA, OTHER),
        b"ca-a-rekeyed": (CaFacts(b"der-c", b"name-a", b"key-c"),),
        b"cert": (CaFacts(b"leaf", b"server", b"k"),),
    }
    lists = {
        b"crl-a": (CrlFacts(b"name-a", NOW + 100),),
        b"crl-ab": (CrlFacts(b"name-a", NOW + 100), CrlFacts(b"name-b", None)),
        b"crl-stale": (CrlFacts(b"name-a", NOW - 1),),
    }

    def leaf(self, der):
        return None

    def bundle(self, pem):
        if pem not in self.table:
            raise ValueError("no certificate")
        return self.table[pem]

    def revocation_lists(self, pem):
        if pem not in self.lists:
            raise ValueError("no list")
        return self.lists[pem]


def files() -> MemoryFS:
    fs = MemoryFS("/")
    for path, data in {
        "/etc/tls/server.pem": b"cert",
        "/etc/tls/server.key": b"key",
        "/etc/tls/ca-a.pem": b"ca-a",
        "/etc/tls/ca-b.pem": b"ca-b",
        "/etc/tls/ca-ab.pem": b"ca-ab",
        "/etc/tls/rekeyed.pem": b"ca-a-rekeyed",
        "/etc/tls/crl-a.pem": b"crl-a",
        "/etc/tls/crl-ab.pem": b"crl-ab",
        "/etc/tls/stale.pem": b"crl-stale",
        "/etc/tls/junk": b"junk",
        "/etc/tls/empty.key": b"  \n",
    }.items():
        fs.put(path, data)
    fs.modes["/etc/tls/server.key"] = 0o100600
    fs.modes["/etc/tls/empty.key"] = 0o100600
    return fs


BASE = {
    "certificate": "/etc/tls/server.pem",
    "private_key": "/etc/tls/server.key",
    "authenticators": ("x509",),
    "x509_bundle": "/etc/tls/ca-a.pem",
}


def check(fs=None, chain=True, build=None, **changes):
    values = {**BASE, **changes}
    built: list = []

    def default(settings):
        built.append(settings)
        return "context"

    found = startup.check(
        ServerSettings(**values),
        fs or files(),
        Reader(),
        build or default,
        NOW,
        chain,
    )
    return found, built


def failure(**changes) -> tuple[str, dict]:
    found, built = check(**changes)
    assert isinstance(found, startup.Failure), found
    return found.code, found.evidence


@pytest.mark.req("PK-ACC-030", "PK-ACC-050")
def test_each_check_alone() -> None:
    found, built = check()
    assert isinstance(found, startup.Prepared)
    assert found.context == "context" and found.warnings == ()
    assert found.x509 == frozenset({b"der-a"}) and found.proxy == frozenset()
    assert built[0].private_key == "/etc/tls/server.key"
    assert failure(certificate=None) == ("access.tls-not-configured", {})
    assert failure(private_key=None) == ("access.tls-not-configured", {})
    assert failure(authenticators=()) == ("access.no-authenticator", {})
    assert failure(x509_bundle=None) == (
        "access.config-missing-key",
        {"key": "auth.x509.ca-bundle"},
    )
    assert failure(authenticators=("oidc",)) == (
        "access.config-missing-key",
        {"key": "auth.oidc.issuer"},
    )
    assert failure(authenticators=("oidc",), oidc_issuer="https://i") == (
        "access.config-missing-key",
        {"key": "auth.oidc.audience"},
    )
    proxy = {"authenticators": ("trusted-proxy",)}
    assert failure(**proxy) == (
        "access.config-missing-key",
        {"key": "auth.trusted-proxy.ca-bundle"},
    )
    assert failure(**proxy, proxy_bundle="/etc/tls/ca-a.pem") == (
        "access.config-missing-key",
        {"key": "auth.trusted-proxy.allowed-names"},
    )
    # The first missing key in the order of the key table.
    assert failure(
        authenticators=("trusted-proxy", "x509", "oidc"), x509_bundle=None
    )[1] == {"key": "auth.oidc.issuer"}


@pytest.mark.req("PK-SEC-029", "PK-ACC-050")
def test_check_4_permissions_and_check_5_files() -> None:
    for mode in (0o644, 0o640, 0o602):
        fs = files()
        fs.modes["/etc/tls/server.key"] = 0o100000 | mode
        found, built = check(fs)
        assert found.code == "security.credential-file-permissions"
        assert found.evidence == {
            "path": "/etc/tls/server.key",
            "mode": format(mode, "04o"),
        }
        assert built == []
    # A link is followed; the key is loaded from the resolved path.
    fs = files()
    fs.link("/etc/tls/link.key", "/etc/tls/server.key")
    found, built = check(fs, private_key="/etc/tls/link.key")
    assert isinstance(found, startup.Prepared)
    assert built[0].private_key == "/etc/tls/server.key"
    fs.modes["/etc/tls/server.key"] = 0o100644
    assert check(fs, private_key="/etc/tls/link.key")[0].code == (
        "security.credential-file-permissions"
    )
    # A missing key is check 5, not check 4 (review F-18).
    assert failure(private_key="/etc/tls/absent.key") == (
        "access.file-unusable",
        {"key": "tls.private-key", "path": "/etc/tls/absent.key"},
    )
    assert failure(private_key="/etc/tls/empty.key")[1]["key"] == (
        "tls.private-key"
    )
    assert failure(certificate="/etc/tls/junk")[1] == {
        "key": "tls.certificate",
        "path": "/etc/tls/junk",
    }
    assert failure(x509_bundle="/etc/tls/junk")[1]["key"] == (
        "auth.x509.ca-bundle"
    )
    assert failure(revocation_list="/etc/tls/junk")[1]["key"] == (
        "auth.x509.revocation-list"
    )
    assert (
        failure(
            authenticators=("trusted-proxy",),
            proxy_bundle="/etc/tls/absent",
            proxy_names=("p",),
        )[1]["key"]
        == "auth.trusted-proxy.ca-bundle"
    )

    def mismatch(settings):
        raise startup.Unusable("tls.private-key", settings.private_key, "x")

    found, _ = check(build=mismatch)
    assert (found.code, found.evidence["key"]) == (
        "access.file-unusable",
        "tls.private-key",
    )
    # Files of an authenticator that is not listed are not read
    # (baseline N-05), the revocation list always is (review F-09).
    found, _ = check(
        authenticators=("oidc",),
        oidc_issuer="https://i",
        oidc_audience="https://a",
        x509_bundle="/etc/tls/junk",
        proxy_bundle="/etc/tls/junk",
    )
    assert isinstance(found, startup.Prepared)
    assert (
        failure(
            authenticators=("oidc",),
            oidc_issuer="https://i",
            oidc_audience="https://a",
            revocation_list="/etc/tls/junk",
        )[1]["key"]
        == "auth.x509.revocation-list"
    )


@pytest.mark.req("PK-ACC-050")
def test_the_order_with_two_failures() -> None:
    fs = files()
    fs.modes["/etc/tls/server.key"] = 0o100644
    both = {"x509_bundle": "/etc/tls/junk"}
    assert check(fs, **both)[0].code == "security.credential-file-permissions"
    assert check(fs, **both, authenticators=())[0].code == (
        "access.no-authenticator"
    )
    assert check(fs, **both, authenticators=(), certificate=None)[0].code == (
        "access.tls-not-configured"
    )
    assert check(fs, x509_bundle=None)[0].code == "access.config-missing-key"


@pytest.mark.req("PK-ACC-038", "PK-ACC-014")
def test_revocation_list_must_cover_every_ca() -> None:
    """Review F-09."""
    found, _ = check(revocation_list="/etc/tls/crl-a.pem")
    assert isinstance(found, startup.Prepared) and found.warnings == ()
    assert failure(
        x509_bundle="/etc/tls/ca-ab.pem", revocation_list="/etc/tls/crl-a.pem"
    ) == (
        "access.file-unusable",
        {"key": "auth.x509.revocation-list", "path": "/etc/tls/crl-a.pem"},
    )
    proxy = {
        "authenticators": ("trusted-proxy",),
        "proxy_bundle": "/etc/tls/ca-b.pem",
        "proxy_names": ("p",),
    }
    assert failure(**proxy, revocation_list="/etc/tls/crl-a.pem")[1]["key"] == (
        "auth.x509.revocation-list"
    )
    found, _ = check(**proxy, revocation_list="/etc/tls/crl-ab.pem")
    assert isinstance(found, startup.Prepared)
    stale, _ = check(revocation_list="/etc/tls/stale.pem")
    assert [event for event, _ in stale.warnings] == [
        "access.revocation-list-stale"
    ]


@pytest.mark.req("PK-ACC-038", "PK-ACC-039")
def test_two_bundles() -> None:
    both = {
        "authenticators": ("trusted-proxy", "x509"),
        "proxy_names": ("p",),
    }
    same, _ = check(**both, proxy_bundle="/etc/tls/ca-a.pem")
    assert isinstance(same, startup.Prepared) and same.warnings == ()
    assert same.x509 == same.proxy == frozenset({b"der-a"})
    # ``x509`` before ``trusted-proxy`` with a shared CA: a warning
    # (review F-28).
    first, _ = check(
        authenticators=("x509", "trusted-proxy"),
        proxy_names=("p",),
        proxy_bundle="/etc/tls/ca-ab.pem",
    )
    assert [event for event, _ in first.warnings] == [
        "access.proxy-bundle-shared"
    ]
    different, _ = check(**both, proxy_bundle="/etc/tls/ca-b.pem")
    assert isinstance(different, startup.Prepared)
    # Without the public chain API (Python 3.12) different bundles
    # are refused; equal bundles and single authenticators work.
    refused, _ = check(chain=False, **both, proxy_bundle="/etc/tls/ca-b.pem")
    assert (refused.code, refused.evidence["key"]) == (
        "access.file-unusable",
        "auth.trusted-proxy.ca-bundle",
    )
    assert "3.13" in refused.facts["reason"]
    assert isinstance(
        check(chain=False, **both, proxy_bundle="/etc/tls/ca-a.pem")[0],
        startup.Prepared,
    )
    assert isinstance(check(chain=False)[0], startup.Prepared)
    # One CA name with different keys in the two bundles (N-06).
    ambiguous, _ = check(**both, proxy_bundle="/etc/tls/rekeyed.pem")
    assert (ambiguous.code, ambiguous.evidence["key"]) == (
        "access.file-unusable",
        "auth.trusted-proxy.ca-bundle",
    )
