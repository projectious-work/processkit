"""The ``x509`` authenticator (PK-ACC-014, PK-ACC-038). The TLS layer
verified chain, validity, purpose, and revocation in the handshake;
this module only maps the subject to a principal."""

from __future__ import annotations

from processkit.server.auth import principal as principals
from processkit.server.auth.chain import (
    INVALID_TOKEN,
    MISSING_USER,
    Accepted,
    Outcome,
    Rejected,
    RequestFacts,
)
from processkit.server.settings import X509


def authenticator():
    """Accept a verified certificate that chains to the x509 bundle:
    its only subject CN is the user, every subject O a group."""

    def run(facts: RequestFacts, request_time: float) -> Outcome:
        peer = facts.peer
        if peer is None or not peer.in_x509_bundle or facts.proxied:
            # A configured proxy's certificate is never an x509
            # identity (verification round 1, V-08).
            return None
        if not peer.not_before <= request_time <= peer.not_after:
            # The listener closes such a connection (review F-02);
            # this is the second line of defence.
            return Rejected(INVALID_TOKEN)
        if len(peer.common_names) != 1:
            return Rejected(MISSING_USER)
        try:
            made = principals.make(
                X509, peer.common_names[0], peer.organizations
            )
        except principals.InvalidIdentifier:
            return Rejected(INVALID_TOKEN)
        return Accepted(made)

    return run
