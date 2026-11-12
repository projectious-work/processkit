"""What a non-local principal never sees of the findings of the
resolution (PK-ACC-023 ``filtering.surfaces``; delta review DR-02):
findings that name an item, and findings about the operator's
configuration. Used for served and for blocked states alike."""

from __future__ import annotations

from collections.abc import Iterable

from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog

ROOT_FILES = (FILE_NAME, LOCK_NAME)
# Findings about the operator's configuration: for the operator (the
# start of the server and its log), never for a remote caller.
OPERATOR_FINDINGS = frozenset({"inheritance.import-unknown-upstream"})


def names_item(made: Diagnostic) -> bool:
    """Whether a finding of the resolution must stay away from a
    non-local principal: it names an item (by scope, by an ``item``
    member of its evidence, or by a file other than the two root
    files), or it concerns the operator configuration."""
    if made.scope == "item" or "item" in (made.evidence or {}):
        return True
    if made.code in OPERATOR_FINDINGS:
        return True
    return made.file is not None and made.file not in ROOT_FILES


def blocked_for_remote(
    found: Iterable[Diagnostic], catalog: DiagnosticCatalog
) -> list[Diagnostic]:
    """The diagnostics of a blocked state as a non-local principal
    gets them. A blocked state always tells why it is blocked: when
    every finding had to go, the code of the first error stays,
    without file, evidence, or facts."""
    given = list(found)
    kept = [made for made in given if not names_item(made)]
    if kept or not given:
        return kept
    errors = [made for made in given if made.is_error] or given
    first = errors[0]
    if first.code in OPERATOR_FINDINGS:
        return []
    return [
        catalog.make(
            first.code, severity=first.severity, category=first.category
        )
    ]
