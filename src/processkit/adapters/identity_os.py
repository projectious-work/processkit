"""Operating-system identity adapter (the ``local`` principal)."""

from __future__ import annotations

import os


class OsIdentity:
    def login_name(self) -> str:
        try:
            import pwd

            return pwd.getpwuid(os.getuid()).pw_name
        except (ImportError, KeyError, OSError):
            return str(os.getuid()) if hasattr(os, "getuid") else "local"
