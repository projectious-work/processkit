"""Commands owned by later roadmap phases (baseline N-12).

Their grammar is parsed in full; the handler reports the interim,
non-contract diagnostic ``cli.command-unavailable``.
"""

from __future__ import annotations

from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context


def later_phase_commands(ctx: Context) -> dict[str, str]:
    """Command -> the roadmap phase that delivers it."""
    return dict(ctx.services.release["laterPhaseCommands"])


def run(ctx: Context, command: str) -> OperationResult:
    phase = later_phase_commands(ctx)[command]
    made = ctx.catalog.make(
        "cli.command-unavailable", command=command, phase=phase
    )
    return result(ctx, command, diagnostics=[made])
