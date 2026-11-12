"""Fixtures of the PK1-P5 acceptance tests: the synthetic certificate
authority, the test OpenID Connect issuer, and the common fixture."""

from __future__ import annotations

import helpers_access as ha
import pytest


@pytest.fixture(scope="session")
def pki() -> ha.Pki:
    """The certificate authority the shared server trusts."""
    return ha.pki()


@pytest.fixture
def issuer(pki):
    """A running test issuer (discovery and keys over local HTTPS)."""
    found = ha.Issuer(pki)
    yield found
    found.close()


@pytest.fixture
def fx(cli, git, repo) -> ha.Fixture:
    """The common fixture of the access-control journeys."""
    return ha.common(cli, git, repo)


@pytest.fixture
def config(pki, issuer) -> dict:
    """The common server configuration (oidc, then x509)."""
    return ha.base_config(pki, issuer)


@pytest.fixture
def server(cli, fx, config):
    """The shared server of the journeys, serving the common fixture."""
    with ha.serve(cli, fx.repo, config) as found:
        yield found
