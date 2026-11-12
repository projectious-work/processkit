"""Classification of upstream Git sources and refs (inheritance@v1
PK-INH-033, PK-INH-035; security@v1 PK-SEC-015, PK-SEC-028).

Every source and ref passes these checks where it enters (the
configuration loader, the lock reader) and again in the Git adapter
before it becomes an argument of a process (plan review F-01).
"""

from __future__ import annotations

import re

PATH = "path"
FILE = "file"
HTTPS = "https"
SSH = "ssh"
SCP = "scp"
REDACTED = "[REDACTED]"
MAX_SOURCE_CHARS = 2048
MAX_REF_CHARS = 1024

_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_SCP = re.compile(r"([A-Za-z0-9._-]+)@([A-Za-z0-9.-]+):(.+)\Z", re.DOTALL)
_URL = re.compile(r"([A-Za-z][A-Za-z0-9+.-]*)://([^/?#]*)(.*)\Z", re.DOTALL)
_SECRET_PART = re.compile(
    r"([A-Za-z][A-Za-z0-9+.-]*://[^\s?#\"'<>]*)[?#][^\s\"'<>]*"
)
_REF_FORBIDDEN = set(" ~^:?*[\\")


class SourceError(ValueError):
    """A source that processkit does not accept. ``credential`` is true
    when the value carries a password or token; the value itself is
    never part of the error."""

    def __init__(self, reason: str, credential: bool = False) -> None:
        super().__init__(reason)
        self.reason = reason
        self.credential = credential


def _unsafe_text(value: str) -> bool:
    return (
        not value
        or value != value.strip(" ")
        or any(ord(char) < 0x20 or ord(char) == 0x7F for char in value)
    )


def classify_source(value: object) -> str:
    """Return the form of an accepted source, or raise ``SourceError``.

    Accepted: an absolute local path, ``file://``, ``https://``,
    ``ssh://``, and the SCP-like ``user@host:path``. A password or
    token in the user information, and any user information of an
    ``http`` or ``https`` URL, is a credential. A user, host, or path
    that Git could read as an option is rejected (baseline N-03, N-04,
    review F-14)."""
    if not isinstance(value, str):
        raise SourceError("it is not a string")
    if len(value) > MAX_SOURCE_CHARS:
        raise SourceError("it is too long")
    url = _URL.match(value)
    if url is not None:
        written, authority, rest = url.groups()
        # A scheme is case-insensitive (RFC 3986): a credential is a
        # credential in any letter case; only lowercase is accepted.
        scheme = written.lower()
        user, at, host = authority.rpartition("@")
        if at and (scheme in ("http", "https") or ":" in user):
            raise SourceError("it carries user information", True)
    if _unsafe_text(value):
        raise SourceError("it has a control character or outer space")
    if value.startswith("/"):
        return PATH
    if url is not None:
        if written not in (FILE, HTTPS, SSH):
            raise SourceError("its scheme is not accepted")
        name, colon, port = host.partition(":")
        if host.startswith("["):  # an IPv6 literal
            name, _, after = host.partition("]")
            colon, port = after[:1], after[1:]
        first = rest.lstrip("/").split("/")[0]
        if any(part.startswith("-") for part in (user, name, port, first)):
            raise SourceError("a component of the URL starts with -")
        if colon and not port.isdigit():
            raise SourceError("its port is not a number")
        if scheme != FILE and not host:
            raise SourceError("it has no host")
        if scheme == FILE and not rest.startswith("/"):
            raise SourceError("it has no absolute path")
        return scheme
    scp = _SCP.match(value)
    if scp is not None:
        if any(part.startswith("-") for part in scp.groups()):
            raise SourceError("its user, host, or path starts with -")
        return SCP
    raise SourceError("it is not an accepted source form")


def display(source: str) -> str:
    """The form of a source for results, logs, and messages: a query
    or a fragment of a URL may carry a token and is never shown."""
    return _SECRET_PART.sub(r"\1?" + REDACTED, source)


def source_problem(value: object) -> SourceError | None:
    """The reason a source is not accepted, or None."""
    try:
        classify_source(value)
    except SourceError as error:
        return error
    return None


def is_commit_id(ref: object) -> bool:
    """40 or 64 lowercase hexadecimal digits (PK-INH-035)."""
    return isinstance(ref, str) and _COMMIT.match(ref) is not None


def valid_ref_name(ref: object) -> bool:
    """Whether ``ref`` is a commit ID or a name that satisfies the
    reference-name rules of Git, so that it can never be read as an
    option or a revision expression (baseline N-04)."""
    if not isinstance(ref, str) or not ref or len(ref) > MAX_REF_CHARS:
        return False
    if is_commit_id(ref):
        return True
    if ref.startswith("-") or ref == "@" or "@{" in ref or ".." in ref:
        return False
    if ref.startswith("/") or ref.endswith(("/", ".")) or "//" in ref:
        return False
    if any(
        ord(char) < 0x20 or ord(char) == 0x7F or char in _REF_FORBIDDEN
        for char in ref
    ):
        return False
    return not any(
        part.startswith(".") or part.endswith(".lock")
        for part in ref.split("/")
    )
