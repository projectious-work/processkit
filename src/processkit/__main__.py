"""Entry point: ``python -m processkit`` and the ``processkit`` script."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    """Run the processkit CLI and return its exit code."""
    from processkit.cli.main import main as run

    return run(argv)


if __name__ == "__main__":
    sys.exit(main())
