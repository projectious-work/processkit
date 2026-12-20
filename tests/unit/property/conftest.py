"""Hypothesis profile of the property suite (VER-044).

The profile is reproducible (``derandomize``), keeps no example
database, and bounds the run time of every example. Crashing inputs are
kept as explicit ``@example`` regressions in the test files, not in a
database. ``HYPOTHESIS_PROFILE=thorough`` runs a longer search.
"""

from __future__ import annotations

import os

from hypothesis import HealthCheck, settings

_COMMON = dict(
    derandomize=True,
    database=None,
    deadline=1000,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
settings.register_profile("ci", max_examples=150, **_COMMON)
settings.register_profile("thorough", max_examples=2000, **_COMMON)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))
