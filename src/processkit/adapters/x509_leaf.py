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
from cryptography.x509.name import _ASN1Type
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from processkit.core.ports import CaFacts, CrlFacts, LeafFacts

# The library reports what it finds unusual in a certificate (a
# subject attribute outside its own length rules, a serial number
# that is not positive) as a warning with a source path. A warning
# decides nothing here: the certificate was verified by the TLS
# library, and the bounds of an identifier are those of the contract,
# applied by the authenticator. The warnings are discarded, so that
# no library text reaches the log (verification round 1, V-06; round
# 2, V-06a). The warning filters are process state: one leaf is read
# at a time.
_WARNINGS = threading.Lock()

_CRL = re.compile(
    rb"-----BEGIN X509 CRL-----.*?-----END X509 CRL-----", re.DOTALL
)


# The string types whose values OpenSSL compares in a canonical form
# (``ASN1_MASK_CANON`` of ``x_name.c``); a value of another type is
# compared with its type and bytes as they are.
_CANONICAL_TYPES = frozenset(
    {
        _ASN1Type.UTF8String,
        _ASN1Type.BMPString,
        _ASN1Type.UniversalString,
        _ASN1Type.PrintableString,
        _ASN1Type.T61String,
        _ASN1Type.IA5String,
        _ASN1Type.VisibleString,
    }
)
_ASCII_SPACE = b" \t\n\v\f\r"
_SPACE_RUN = re.compile(rb"[ \t\n\v\f\r]+")


def canonical_name(name: x509.Name) -> bytes:
    """A name in the form in which OpenSSL compares names when it
    looks up a CA or a revocation list (``X509_NAME_cmp``): each
    value of a string type as UTF-8, without leading and trailing
    ASCII white space, inner runs of it as one space, ASCII letters
    in lower case, whatever the string type; the attributes of one
    relative name as a set. Two names that are equal in this form
    are one CA's for the TLS library (verification round 3, X-01)."""
    parts = []
    for relative in name.rdns:
        entries = []
        for attribute in relative:
            value = attribute.value
            data = (
                value
                if isinstance(value, bytes)
                else value.encode("utf-8", "surrogatepass")
            )
            kind = attribute._type  # noqa: SLF001 - the ASN.1 string type
            if kind in _CANONICAL_TYPES:
                data = _SPACE_RUN.sub(b" ", data.strip(_ASCII_SPACE)).lower()
                tag = 0
            else:
                tag = int(getattr(kind, "value", 0))
            entries.append((attribute.oid.dotted_string, tag, data))
        parts.append(tuple(sorted(entries)))
    return repr(tuple(parts)).encode("ascii")


def _self_signed(certificate: x509.Certificate) -> bool:
    """Whether OpenSSL can take the certificate as a trust anchor
    without partial-chain verification: its issuer is its own subject
    (compared as OpenSSL compares names), and an authority key
    identifier, when both identifiers are present, names its own key
    (verification round 3, X-03)."""
    if canonical_name(certificate.issuer) != canonical_name(
        certificate.subject
    ):
        return False
    try:
        authority = certificate.extensions.get_extension_for_class(
            x509.AuthorityKeyIdentifier
        ).value.key_identifier
        subject = certificate.extensions.get_extension_for_class(
            x509.SubjectKeyIdentifier
        ).value.digest
    except x509.ExtensionNotFound:
        return True
    return authority is None or authority == subject


def _values(name: x509.Name, oid: x509.ObjectIdentifier) -> tuple[str, ...]:
    out = []
    for attribute in name.get_attributes_for_oid(oid):
        value = attribute.value
        out.append(value if isinstance(value, str) else value.hex())
    return tuple(out)


class CryptographyCertificates:
    """The ``CertificateReader`` port."""

    def leaf(self, der: bytes) -> LeafFacts | None:
        with _WARNINGS, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return self._leaf(der)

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
        try:
            return tuple(
                CaFacts(
                    der=certificate.public_bytes(serialization.Encoding.DER),
                    subject=canonical_name(certificate.subject),
                    key=certificate.public_key().public_bytes(
                        serialization.Encoding.DER,
                        serialization.PublicFormat.SubjectPublicKeyInfo,
                    ),
                    self_signed=_self_signed(certificate),
                )
                for certificate in certificates
            )
        except Exception:  # noqa: BLE001 - one typed failure
            raise ValueError("no certificate") from None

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
            try:
                made.extensions.get_extension_for_class(x509.DeltaCRLIndicator)
                delta = True
            except x509.ExtensionNotFound:
                delta = False
            except Exception:  # noqa: BLE001 - one typed failure
                raise ValueError("no revocation list") from None
            out.append(
                CrlFacts(
                    issuer=canonical_name(made.issuer),
                    next_update=update.timestamp() if update else None,
                    delta=delta,
                )
            )
        return tuple(out)
