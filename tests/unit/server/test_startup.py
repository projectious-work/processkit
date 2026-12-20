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
CA = CaFacts(b"der-a", b"name-a", b"key-a", self_signed=True)
OTHER = CaFacts(b"der-b", b"name-b", b"key-b", self_signed=True)


def crl(tag: bytes) -> bytes:
    """A file with one ``X509 CRL`` block; the fake reader maps the
    whole content to list facts."""
    return b"-----BEGIN X509 CRL-----\n" + tag + b"\n-----END X509 CRL-----\n"


CRL = b"-----BEGIN X509 CRL-----\nAAAA\n-----END X509 CRL-----\n"
CERT = b"-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n"


class Reader:
    """Bundles and lists by file content."""

    table = {
        b"ca-a": (CA,),
        b"ca-b": (OTHER,),
        b"ca-ab": (CA, OTHER),
        b"ca-a-rekeyed": (CaFacts(b"der-c", b"name-a", b"key-c", True),),
        b"cert": (CaFacts(b"leaf", b"server", b"k"),),
    }
    lists = {
        crl(b"crlA"): (CrlFacts(b"name-a", NOW + 100),),
        crl(b"crlAB"): (
            CrlFacts(b"name-a", NOW + 100),
            CrlFacts(b"name-b", None),
        ),
        crl(b"stale"): (CrlFacts(b"name-a", NOW - 1),),
        crl(b"delta"): (
            CrlFacts(b"name-a", NOW + 100),
            CrlFacts(b"name-a", NOW + 100, delta=True),
        ),
        crl(b"deltaonly"): (CrlFacts(b"name-a", NOW + 100, delta=True),),
        crl(b"twice"): (
            CrlFacts(b"name-a", NOW + 100),
            CrlFacts(b"name-a", NOW + 200),
        ),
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
        "/etc/tls/crl-a.pem": crl(b"crlA"),
        "/etc/tls/crl-ab.pem": crl(b"crlAB"),
        "/etc/tls/stale.pem": crl(b"stale"),
        "/etc/tls/delta.pem": crl(b"delta"),
        "/etc/tls/only-delta.pem": crl(b"deltaonly"),
        "/etc/tls/twice.pem": crl(b"twice"),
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


def check(fs=None, chain=True, build=None, trusted=None, **changes):
    values = {**BASE, **changes}
    built: list = []

    def default(settings):
        built.append(settings)
        return "context"

    used = fs or files()

    def honest(context) -> int:
        """Counts the distinct certificates of the listed bundles."""
        settings = ServerSettings(**values)
        seen = set()
        for listed, path in (
            (settings.has("x509"), settings.x509_bundle),
            (settings.has("trusted-proxy"), settings.proxy_bundle),
        ):
            if listed and path:
                seen |= {fact.der for fact in Reader.table[used.files[path]]}
        return len(seen)

    found = startup.check(
        ServerSettings(**values),
        used,
        Reader(),
        build or default,
        NOW,
        chain,
        trusted or honest,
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


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("delta", "delta revocation list"),
        ("only-delta", "delta revocation list"),
        ("twice", "more than one revocation list for one CA"),
    ],
)
def test_w_03_a_list_that_would_not_be_applied_refuses_the_start(
    name, reason
) -> None:
    """Verification round 2, W-03 and W-03a: the TLS library applies
    one full list per CA. A file with a delta list or with two lists
    of one CA is refused, so no listed revocation is ignored."""
    refused, _ = check(revocation_list=f"/etc/tls/{name}.pem")
    assert (refused.code, refused.evidence["key"]) == (
        "access.file-unusable",
        "auth.x509.revocation-list",
    )
    assert reason in refused.facts["reason"]


@pytest.mark.req("PK-ACC-038", "PK-ACC-039")
def test_two_bundles() -> None:
    both = {
        "authenticators": ("trusted-proxy", "x509"),
        "proxy_names": ("p",),
    }
    same, _ = check(**both, proxy_bundle="/etc/tls/ca-a.pem")
    assert isinstance(same, startup.Prepared)
    # A shared CA is reported in both chain orders (V-08).
    assert [event for event, _ in same.warnings] == [
        "access.proxy-bundle-shared"
    ]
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


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-ACC-039")
def test_dr_01_a_revocation_list_file_holds_lists_only() -> None:
    """Delta review DR-01: the TLS library trusts every certificate
    of a file it loads, so a list file with anything else is refused
    before the context is built."""
    assert startup.only_revocation_lists(CRL)
    assert startup.only_revocation_lists(b"\n" + CRL + b"\n\n" + CRL)
    for bad in (
        CRL + CERT,
        CERT + CRL,
        CRL + b"-----BEGIN TRUSTED CERTIFICATE-----\nAA\n"
        b"-----END TRUSTED CERTIFICATE-----\n",
        CRL + b"-----BEGIN X509 CERTIFICATE-----\nAA\n",
        CRL + b"# a comment\n",
        b"text" + CRL,
        CRL.replace(b"AAAA", b"AA\n-----BEGIN CERTIFICATE-----\nAA"),
        CERT,
    ):
        assert not startup.only_revocation_lists(bad), bad

    class Both(Reader):
        def revocation_lists(self, pem):
            return self.lists[crl(b"crlA")]

    for content in (CRL + CERT, CERT + CRL, CRL + b"junk"):
        fs = files()
        fs.put("/etc/tls/mixed.pem", content)
        built: list = []

        def build(settings, built=built):
            built.append(settings)
            return "context"

        found = startup.check(
            ServerSettings(**BASE, revocation_list="/etc/tls/mixed.pem"),
            fs,
            Both(),
            build,
            NOW,
            True,
            lambda context: 1,
        )
        assert isinstance(found, startup.Failure)
        assert (found.code, found.evidence) == (
            "access.file-unusable",
            {"key": "auth.x509.revocation-list", "path": "/etc/tls/mixed.pem"},
        )
        assert found.facts["reason"] == startup.NOT_ONLY_LISTS
        assert built == []


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-ACC-039")
def test_dr_01_the_context_trusts_exactly_the_bundles() -> None:
    """Defence in depth: whatever a loader read, a context that
    trusts more or fewer certificates than the listed bundles hold
    refuses the start."""
    for count in (0, 2, 5):
        found, _ = check(trusted=lambda context, count=count: count)
        assert isinstance(found, startup.Failure), count
        assert found.code == "access.file-unusable"
        assert found.evidence["key"] == "auth.x509.ca-bundle"
        assert found.facts["reason"] == startup.ANCHORS
    listed, _ = check(
        revocation_list="/etc/tls/crl-a.pem", trusted=lambda context: 2
    )
    assert listed.evidence["key"] == "auth.x509.revocation-list"
    both = {
        "authenticators": ("trusted-proxy", "x509"),
        "proxy_names": ("p",),
        "proxy_bundle": "/etc/tls/ca-ab.pem",
    }
    assert isinstance(check(**both)[0], startup.Prepared)
    assert isinstance(
        check(**both, trusted=lambda context: 3)[0], startup.Failure
    )
    # Without a certificate authenticator nothing may be trusted.
    oidc = {
        "authenticators": ("oidc",),
        "oidc_issuer": "https://i",
        "oidc_audience": "https://a",
    }
    assert isinstance(check(**oidc)[0], startup.Prepared)
    assert check(**oidc, trusted=lambda context: 1)[0].code == (
        "access.file-unusable"
    )
