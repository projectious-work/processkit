"""Reading certificates, CA bundles, and revocation lists with
``cryptography`` (PK-ACC-014, PK-ACC-038; baseline N-03, N-06; review
F-02, F-09).

Nothing is verified here: chain, validity, purpose, and revocation
are checked by OpenSSL in the TLS handshake. This adapter only reads
facts of material that was verified or that the operator supplied."""

from __future__ import annotations

import re
import threading
import warnings

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from processkit.core.ports import CaFacts, CrlFacts, LeafFacts

# The library reports a subject attribute outside its length rules
# as a warning with a source path. The warning is caught here, so
# that the leaf is refused as unreadable and nothing is printed
# (verification round 1, V-06). The warning filters are process
# state: one leaf is read at a time.
_WARNINGS = threading.Lock()

_CRL = re.compile(
    rb"-----BEGIN X509 CRL-----.*?-----END X509 CRL-----", re.DOTALL
)


def _values(name: x509.Name, oid: x509.ObjectIdentifier) -> tuple[str, ...]:
    out = []
    for attribute in name.get_attributes_for_oid(oid):
        value = attribute.value
        out.append(value if isinstance(value, str) else value.hex())
    return tuple(out)


class CryptographyCertificates:
    """The ``CertificateReader`` port."""

    def leaf(self, der: bytes) -> LeafFacts | None:
        with _WARNINGS, warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            facts = self._leaf(der)
        if any(made.filename == __file__ for made in caught):
            return None
        return facts

    @staticmethod
    def _leaf(der: bytes) -> LeafFacts | None:
        try:
            certificate = x509.load_der_x509_certificate(der)
            try:
                usage = certificate.extensions.get_extension_for_class(
                    x509.ExtendedKeyUsage
                ).value
                client = ExtendedKeyUsageOID.CLIENT_AUTH in usage
            except x509.ExtensionNotFound:
                # No extended key usage at all is refused (N-03).
                client = False
            subject = certificate.subject
            return LeafFacts(
                common_names=_values(subject, NameOID.COMMON_NAME),
                organizations=_values(subject, NameOID.ORGANIZATION_NAME),
                client_auth=client,
                not_before=certificate.not_valid_before_utc.timestamp(),
                not_after=certificate.not_valid_after_utc.timestamp(),
            )
        except Exception:  # noqa: BLE001 - an unreadable leaf is none
            return None

    def bundle(self, pem: bytes) -> tuple[CaFacts, ...]:
        try:
            certificates = x509.load_pem_x509_certificates(pem)
        except Exception:  # noqa: BLE001 - one typed failure
            raise ValueError("no certificate") from None
        if not certificates:
            raise ValueError("no certificate")
        return tuple(
            CaFacts(
                der=certificate.public_bytes(serialization.Encoding.DER),
                subject=certificate.subject.public_bytes(),
                key=certificate.public_key().public_bytes(
                    serialization.Encoding.DER,
                    serialization.PublicFormat.SubjectPublicKeyInfo,
                ),
            )
            for certificate in certificates
        )

    def revocation_lists(self, pem: bytes) -> tuple[CrlFacts, ...]:
        blocks = _CRL.findall(pem)
        if not blocks:
            raise ValueError("no revocation list")
        out = []
        for block in blocks:
            try:
                made = x509.load_pem_x509_crl(block)
            except Exception:  # noqa: BLE001 - one typed failure
                raise ValueError("no revocation list") from None
            update = made.next_update_utc
            out.append(
                CrlFacts(
                    issuer=made.issuer.public_bytes(),
                    next_update=update.timestamp() if update else None,
                )
            )
        return tuple(out)
