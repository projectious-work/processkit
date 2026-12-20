"""The ``--listen ADDRESS`` option (``interfaces.yaml``
``commands``; baseline N-25): ``HOST:PORT`` with an IPv6 host in
brackets, for example ``[::1]:8443``. Port 0 is not accepted, because
the operator must know the address."""

from __future__ import annotations

import re
from dataclasses import dataclass

_HOST = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,252}[A-Za-z0-9])?\Z")
_IPV6 = re.compile(r"[0-9A-Fa-f:.]{2,45}(?:%[A-Za-z0-9._-]{1,16})?\Z")
_PORT = re.compile(r"[0-9]{1,5}\Z")


@dataclass(frozen=True)
class Address:
    host: str
    port: int

    def __str__(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"{host}:{self.port}"


def parse(text: object) -> Address | None:
    """The address, or None when the value is not ``HOST:PORT``."""
    if not isinstance(text, str) or len(text) > 300:
        return None
    if text.startswith("["):
        host, mark, rest = text[1:].partition("]")
        if not mark or not rest.startswith(":") or not _IPV6.match(host):
            return None
        if ":" not in host:
            return None
        port = rest[1:]
    else:
        host, mark, port = text.rpartition(":")
        if not mark or not _HOST.match(host) or ".." in host:
            return None
    if not _PORT.match(port) or not 1 <= int(port) <= 65535:
        return None
    return Address(host, int(port))
