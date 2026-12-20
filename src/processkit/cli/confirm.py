"""Plan presentation and confirmation (PK-CLI-031 to PK-CLI-033)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, TextIO

from processkit.cli.render import text
from processkit.core.ports import CONFIRMED, DECLINED, REQUIRED


class TerminalConfirmer:
    """Prints plans and asks on standard error; reads standard input."""

    def __init__(
        self,
        stdin: TextIO,
        stdout: TextIO,
        stderr: TextIO,
        *,
        interactive: bool,
        text_mode: bool,
        signals: Any = None,
    ) -> None:
        self._stdin = stdin
        self._stdout = stdout
        self._stderr = stderr
        self._interactive = interactive
        self._text_mode = text_mode
        self._signals = signals
        self._shown_on_stderr = False

    def present(self, plan: Mapping[str, Any], dry_run: bool) -> None:
        if not self._text_mode:
            return
        if dry_run:
            self._stdout.write(text.plain(text.plan(plan)))
            self._stdout.flush()
        else:
            self._stderr.write(text.plain(text.plan(plan)))
            self._stderr.flush()
            self._shown_on_stderr = True

    def note(self, lines: Sequence[str], dry_run: bool = False) -> None:
        if not self._text_mode or not lines:
            return
        stream = self._stdout if dry_run else self._stderr
        stream.write(text.plain("".join(f"{line}\n" for line in lines)))
        stream.flush()

    def confirm(self, plan: Mapping[str, Any]) -> str:
        if not self._interactive:
            return REQUIRED
        # The signals raise from before the prompt is written until
        # the answer is read, so a signal that arrives at any time
        # after the prompt is shown ends the prompt (PK-CLI-029); one
        # that is already pending ends it at once.
        if self._signals is not None:
            self._signals.raising = True
        try:
            if self._signals is not None and self._signals.pending is not None:
                raise KeyboardInterrupt
            if not self._shown_on_stderr:
                self._stderr.write(text.plain(text.plan(plan)))
            self._stderr.write("Apply this plan? [y/N] ")
            self._stderr.flush()
            answer = self._stdin.readline()
        except (OSError, ValueError):
            answer = ""
        finally:
            if self._signals is not None:
                self._signals.raising = False
        if answer.strip().lower() in ("y", "yes"):
            return CONFIRMED
        return DECLINED
