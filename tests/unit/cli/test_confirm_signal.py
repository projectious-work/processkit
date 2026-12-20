"""A signal that arrives after the prompt is shown ends the prompt
(PK-CLI-029; PK1-P7 verification round 1, F-04)."""

from __future__ import annotations

import io

import pytest

from processkit.cli.confirm import TerminalConfirmer
from processkit.cli.signals import SignalInterrupt
from processkit.core.ports import CONFIRMED, DECLINED

PLAN = {"operation": "format", "root": "/r", "changes": []}


class Blocking(io.StringIO):
    """A terminal whose read would wait for ever."""

    def readline(self, *args):  # noqa: ANN002
        raise AssertionError("the prompt waited for input")


def confirmer(stdin, stderr, signals) -> TerminalConfirmer:
    return TerminalConfirmer(
        stdin,
        io.StringIO(),
        stderr,
        interactive=True,
        text_mode=True,
        signals=signals,
    )


@pytest.mark.req("PK-CLI-029")
def test_a_signal_right_after_the_prompt_is_flushed_is_not_lost() -> None:
    signals = SignalInterrupt()

    class Terminal(io.StringIO):
        def flush(self) -> None:
            super().flush()
            if "Apply this plan?" in self.getvalue():
                signals._handle(15, None)

    stderr = Terminal()
    with pytest.raises(KeyboardInterrupt):
        confirmer(Blocking(), stderr, signals).confirm(PLAN)
    assert "Apply this plan? [y/N] " in stderr.getvalue()
    assert signals.pending == 15 and signals.raising is False


@pytest.mark.req("PK-CLI-029")
def test_a_signal_that_is_already_pending_ends_the_prompt_at_once() -> None:
    signals = SignalInterrupt()
    signals._handle(2, None)
    stderr = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        confirmer(Blocking(), stderr, signals).confirm(PLAN)
    assert "Apply this plan?" not in stderr.getvalue()
    assert signals.raising is False


def test_answers_are_read_as_before() -> None:
    for answer, expected in (
        ("y\n", CONFIRMED),
        ("n\n", DECLINED),
        ("", DECLINED),
    ):
        signals = SignalInterrupt()
        made = confirmer(io.StringIO(answer), io.StringIO(), signals)
        assert made.confirm(PLAN) == expected and signals.raising is False
