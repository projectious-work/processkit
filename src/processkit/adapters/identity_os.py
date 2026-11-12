"""Operating-system identity adapter (the ``local`` principal)."""

from __future__ import annotations

import os


class OsIdentity:
    def login_name(self) -> str:
        try:
            import pwd

            return pwd.getpwuid(os.geteuid()).pw_name
        except (ImportError, KeyError, OSError):
            return str(os.geteuid()) if hasattr(os, "geteuid") else "local"
