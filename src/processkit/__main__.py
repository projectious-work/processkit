"""Entry point: ``python -m processkit`` and the ``processkit`` script."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    """Run the processkit CLI and return its exit code.

    The SIGINT and SIGTERM handlers are installed before the CLI is
    imported, and they stay until the process ends: a signal during
    the imports is the outcome of the run, and one that arrives after
    the result was written changes nothing, instead of ending the
    process by the signal without a result (PK-CLI-029; PK1-P8
    verification round 3, V3-06). Only a signal during the start of
    the interpreter itself comes before them (FU-03).
    """
    from processkit.cli.signals import SignalInterrupt

    signals = SignalInterrupt()
    signals.install()
    from processkit.cli.main import main as run

    return run(argv, signals=signals)


if __name__ == "__main__":
    sys.exit(main())
