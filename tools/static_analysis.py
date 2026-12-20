"""Static security analysis for every pull request (SSC-026).

Runs ``bandit`` over the package source with the same classification as
the release build (``tools.release.gates.static_analysis_result``):
high severity fails, medium severity passes only for a finding reviewed
in ``tools/release/static-analysis-review.json``, low severity is
counted. The analyzer comes from the hash-pinned release tool closure,
so a pull request and the release use one version.

Usage (from the repository root)::

    uv run --no-project --with-requirements \\
        tools/release/tools-requirements.txt \\
        python -m tools.static_analysis

Paste the printed summary into the pull request.
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404: runs the pinned analyzer, no shell
import sys
from pathlib import Path

from tools.release import gates

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src"
REVIEW = ROOT / "tools" / "release" / "static-analysis-review.json"


def main() -> int:
    bandit = shutil.which("bandit")
    if bandit is None:
        print(
            "static-analysis: FAIL bandit is not installed; run through "
            "`uv run --no-project --with-requirements "
            "tools/release/tools-requirements.txt`",
            file=sys.stderr,
        )
        return 2
    version = subprocess.run(  # nosec B603: fixed argument list
        [bandit, "--version"], capture_output=True, text=True, check=False
    ).stdout.splitlines()[:1]
    done = subprocess.run(  # nosec B603: fixed argument list
        [bandit, "--quiet", "--recursive", "processkit", "--format", "json"],
        cwd=SOURCE,
        capture_output=True,
        text=True,
        check=False,
    )
    review = json.loads(REVIEW.read_text("utf-8"))
    result = gates.static_analysis_result(done.stdout, review)
    evidence = result.evidence or {}
    reviewed = ", ".join(evidence.get("reviewedMedium", [])) or "none"
    print(
        f"static-analysis: {result.outcome} "
        f"({' '.join(version) or 'bandit'}; "
        f"{evidence.get('linesOfCode')} lines; "
        f"high {evidence.get('high')}, medium {evidence.get('medium')} "
        f"(reviewed: {reviewed}), "
        f"low {evidence.get('low')})"
    )
    for problem in result.problems:
        print(f"  {problem}")
    return 0 if result.outcome == gates.PASS else 1


if __name__ == "__main__":
    sys.exit(main())
