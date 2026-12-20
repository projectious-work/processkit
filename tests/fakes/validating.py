"""Shared helpers: validate an in-memory repository."""

from __future__ import annotations

from fakes import MemoryFS, repos
from fakes.context import make_context
from processkit.core.operations.repository import open_snapshot
from processkit.core.repository.itemset import Snapshot


def snapshot(fs: MemoryFS, patterns=()) -> Snapshot:
    ctx = make_context(fs)
    if patterns:
        from dataclasses import replace

        ctx.settings = replace(ctx.settings, redaction_patterns=tuple(patterns))
    opened = open_snapshot(ctx)
    assert opened.snapshot is not None, opened.diagnostics
    return opened.snapshot


def found(fs: MemoryFS, patterns=()) -> list[tuple[str, str, str]]:
    """(code, file name, pointer) of every diagnostic, sorted."""
    out = []
    for item in snapshot(fs, patterns).items:
        for d in item.diagnostics:
            out.append((d.code, d.file.rsplit("/", 1)[-1], d.pointer or ""))
    return sorted(out)


def codes(fs: MemoryFS, patterns=()) -> list[str]:
    return [code for code, _, _ in found(fs, patterns)]


def one(doc: dict, *others: dict, **kwargs) -> MemoryFS:
    return repos.repo(doc, *others, **kwargs)
