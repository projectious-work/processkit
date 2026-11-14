"""Entry point: ``python -m processkit`` and the ``processkit`` script."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    """Run the processkit CLI and return its exit code.

    The SIGINT and SIGTERM handlers are installed before the CLI is
    imported, and they stay until the result is written: a signal
    during the imports is the outcome of the run (PK-CLI-029; PK1-P8
    verification round 3, V3-06). Then both signals are ignored:
    CPython puts back the default action of every signal with a Python
    handler while the interpreter shuts down, but not of an ignored
    one, so a signal after the result no longer ends the process by
    the signal. Only a signal during the start of the interpreter
    itself comes before the handlers (FU-03).
    """
    import signal

    from processkit.cli.signals import SignalInterrupt

    signals = SignalInterrupt()
    signals.install()
    try:
        from processkit.cli.main import main as run

        return run(argv, signals=signals)
    finally:
        for number in (signal.SIGINT, signal.SIGTERM):
            try:
                signal.signal(number, signal.SIG_IGN)
            except (ValueError, OSError):
                continue


if __name__ == "__main__":
    sys.exit(main())
