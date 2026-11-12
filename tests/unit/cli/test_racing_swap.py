"""Writing commands against a racing writer, made deterministic
(PK-STORE-013, PK-CLI-027, PK-SEC-004; PK1-P8 verification round 1,
V1-01 and V1-06).

For ``create``, ``apply``, ``format``, ``migrate``, ``lock``, and
``fetch`` the real entry point runs once per file-system call of the
command; before that call a directory of the repository is replaced by
a link to a directory outside the repository, or disappears. Whatever
the moment: nothing is created behind the link, and the command ends
with a diagnostic of the contract, never with ``cli.internal-error``.
"""

from __future__ import annotations

import io
import json
import os
import shutil
from collections import Counter
from pathlib import Path

import pytest

from fakes import repos
from fakes.context import services
from fakes.corpora import GOLDEN
from fakes.gitrepo import git
from fakes.swap import GONE, LINK, Swapper, snapshot
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
# What a command may report when a directory changes under it: the
# storage and inheritance diagnostics of the non-racing cases, and the
# refusals of the write path.
ALLOWED = (
    "storage.",
    "inheritance.",
    "cli.plan-stale",
    "cli.io-error",
    "cli.upstream-not-fetched",
    "content-kinds.",
    "ontology.",
    "migration.",
)


def run(*argv: str, cwd: Path) -> tuple[int, dict, str]:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    document = json.loads(out.getvalue())
    ENVELOPE.validate(document)
    return code, document, err.getvalue()


def commit(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "c")


def governed(root: Path) -> None:
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert run("init", "--governing", "--yes", "-o", "json", cwd=root)[0] == 0
    assert (
        run("create", "standard", "example-rule", "-o", "json", cwd=root)[0]
        == 0
    )
    commit(root)


def make_create(root: Path, base: Path) -> list[str]:
    governed(root)
    return ["create", "standard", "new-rule", "--yes", "-o", "json"]


def make_apply(root: Path, base: Path) -> list[str]:
    governed(root)
    drafts = base / "drafts"
    drafts.mkdir()
    (drafts / "applied.json").write_text(
        repos.dumps(repos.standard("applied")), encoding="utf-8"
    )
    return ["apply", "-f", str(drafts), "--yes", "-o", "json"]


def make_format(root: Path, base: Path) -> list[str]:
    governed(root)
    path = root / "context/standards/example-rule.json"
    document = json.loads(path.read_text("utf-8"))
    path.write_text(json.dumps(document), encoding="utf-8")
    commit(root)
    return ["format", "--yes", "-o", "json"]


def make_migrate(root: Path, base: Path) -> list[str]:
    shutil.copytree(GOLDEN / "v0.8-flat" / "input", root)
    git(root, "init", "-q", "-b", "main")
    commit(root)
    return ["migrate", "--from", "v0", "--yes", "-o", "json"]


def upstream(root: Path, base: Path) -> None:
    company = base / "company"
    governed(company)
    governed(root)
    toml = root / "processkit.toml"
    toml.write_text(
        toml.read_text("utf-8")
        + f'\n[[upstream]]\nname = "company"\nsource = "{company}"\n'
        'ref = "main"\n',
        encoding="utf-8",
    )
    (root / "context/standards/example-rule.json").unlink()
    commit(root)


def make_fetch(root: Path, base: Path) -> list[str]:
    upstream(root, base)
    return ["fetch", "-o", "json"]


def make_lock(root: Path, base: Path) -> list[str]:
    upstream(root, base)
    assert run("fetch", "-o", "json", cwd=root)[0] == 0
    return ["lock", "--yes", "-o", "json"]


CASES = {
    "create": (make_create, "context"),
    "apply": (make_apply, "context"),
    "format": (make_format, "context"),
    "migrate": (make_migrate, "context"),
    "lock": (make_lock, ".processkit"),
    "lock-content": (make_lock, "context"),
    "fetch": (make_fetch, ".processkit"),
    "fetch-upstreams": (make_fetch, ".processkit/upstreams"),
}


def sweep(
    monkeypatch,
    git_env: Path,
    case: str,
    mode: str,
    step: int,
    hold: int | None = None,
) -> Counter:
    """Run the command of ``case`` with its ancestor changed before
    call 1, 1 + step, ..., and with ``hold`` put back that many calls
    later; return the outcomes that were seen."""
    make, ancestor = CASES[case]
    git_env.mkdir(exist_ok=True)
    root = git_env / "work"
    template = git_env / "template"
    argv = make(root, git_env)
    (root / ancestor).mkdir(parents=True, exist_ok=True)
    shutil.copytree(root, template, symlinks=True)
    outside = git_env / "outside"
    swapper = Swapper(monkeypatch, root, ancestor, outside, mode)
    swapper.arm(None)
    code, document, _ = run(*argv, cwd=root)
    assert code == 0 and document["outcome"] == "succeeded", document
    total = swapper.count
    assert total > 20
    seen: Counter = Counter()
    problems: list[str] = []
    for at in range(1, total + 1, step):
        swapper.arm(None)
        shutil.rmtree(root)
        shutil.copytree(template, root, symlinks=True)
        before = swapper.mirror()
        swapper.arm(at, hold)
        code, document, err = run(*argv, cwd=root)
        swapper.arm(None)
        codes = sorted({d["code"] for d in document["diagnostics"]})
        errors = [
            d for d in document["diagnostics"] if d["severity"] == "error"
        ]
        left = [
            str(path.relative_to(root))
            for path in root.rglob("git-*")
            if ".git" not in path.relative_to(root).parts
        ]
        wrong = {
            "something was created outside": snapshot(outside) != before,
            "internal error": code == 5 or "cli.internal-error" in codes,
            "traceback": "Traceback" in err,
            "a code outside the contract of the case": not all(
                name.startswith(ALLOWED) for name in codes
            ),
            "exit code and diagnostics disagree": (code == 0) == bool(errors),
            "a private directory was left": bool(left),
        }
        problems += [
            f"{what}: {case} {mode} at call {at} of {total}, hold {hold}: "
            f"{code} {codes}"
            for what, found in wrong.items()
            if found
        ]
        seen[(code, document["outcome"], tuple(codes))] += 1
        swapper.restore()
    assert problems == [], (len(problems), problems[:12], seen)
    return seen


@pytest.mark.req("PK-STORE-013", "PK-CLI-027", "PK-SEC-004")
@pytest.mark.parametrize(
    ("case", "mode", "step", "hold"),
    [
        # Every call of ``create``, the link put back one call later:
        # the internal error of the verification (FileNotFoundError
        # while the content directory was resolved).
        ("create", LINK, 1, 1),
        ("create", GONE, 5, None),
        ("apply", GONE, 11, 2),
        ("format", LINK, 11, None),
        # A source that is gone when the plan is built: the second
        # internal error (ValueError in the planner).
        ("migrate", GONE, 11, None),
        ("lock", LINK, 11, 1),
        ("lock-content", GONE, 11, None),
        ("fetch", LINK, 17, None),
        ("fetch", GONE, 17, 3),
        ("fetch-upstreams", LINK, 23, 1),
    ],
)
def test_v106_a_directory_that_changes_under_a_command(
    git_env: Path, monkeypatch, case: str, mode: str, step: int, hold
) -> None:
    assert sweep(monkeypatch, git_env, case, mode, step, hold)


@pytest.mark.slow
@pytest.mark.req("PK-STORE-013", "PK-CLI-027", "PK-SEC-004")
@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("mode", [LINK, GONE])
@pytest.mark.parametrize("hold", [None, 1])
def test_v106_a_directory_that_changes_at_any_call(
    git_env: Path, monkeypatch, case: str, mode: str, hold
) -> None:
    """Every single call, kept or put back one call later; ``migrate``
    every eleventh call and the two ``fetch`` cases every fifth, which
    bounds the run time."""
    step = {"migrate": 11, "fetch": 5, "fetch-upstreams": 5}.get(case, 1)
    assert sweep(monkeypatch, git_env, case, mode, step, hold)
