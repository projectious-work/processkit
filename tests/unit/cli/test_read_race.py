"""Reads against a racing writer (PK-STORE-013; PK1-P8 verification
round 2, V2-01).

A repository has a Standard ``a`` and a Document ``onboarding``.
Outside the repository lies a copy whose title is ``SECRET-OUTSIDE``.
The item file, its location directory, or the document file is
replaced by a link to that copy, or removed, before one file-system
call of ``processkit get`` and, optionally, put back a few calls later.
Whatever the moment, nothing of the outside copy reaches the output,
and the command ends with a diagnostic of the contract, never with
``cli.internal-error``.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import pytest

from fakes import repos
from fakes.context import services
from fakes.gitrepo import git
from fakes.mcpclient import environment
from fakes.swap import GONE, LINK, Swapper
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
MARK = "SECRET-OUTSIDE"
ALLOWED = (
    "storage.",
    "cli.io-error",
    "mcp-context-serving.item-not-found",
    "content-kinds.",
    "ontology.",
    "security.",
)
SOURCES = (
    '\n[[document-sources]]\npattern = "handbook/*.md"\n'
    'namespace = "root"\nlabels = { area = "x" }\nsummary = "S"\n'
    'triggers = ["T"]\n'
)


def run(*argv: str, cwd: Path) -> tuple[int, str, str]:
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
    return code, out.getvalue(), err.getvalue()


def project(root: Path) -> None:
    """A repository with the Standard ``a`` and one Document."""
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert run("init", "--governing", "--yes", "-o", "json", cwd=root)[0] == 0
    toml = root / "processkit.toml"
    toml.write_text(toml.read_text("utf-8") + SOURCES, encoding="utf-8")
    (root / "context/standards").mkdir(parents=True)
    (root / "context/standards/a.json").write_text(
        repos.dumps(repos.standard("a")), encoding="utf-8"
    )
    (root / "handbook").mkdir()
    (root / "handbook/onboarding.md").write_text(
        "# Onboarding\n\nWelcome.\n", encoding="utf-8"
    )
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "c")


def secret(outside: Path, target: str) -> None:
    """Put the outside copy in place: the same names, other content."""
    if target.endswith(".md"):
        outside.write_text(
            f"# {MARK} credentials\n\ntoken-123\n", encoding="utf-8"
        )
        return
    item = outside if target.endswith(".json") else outside / "a.json"
    document = repos.standard("a")
    document["spec"]["title"] = MARK
    item.write_text(repos.dumps(document), encoding="utf-8")


CASES = {
    "item": ("context/standards/a.json", ("get", "std", "a", "-o", "json")),
    "location": ("context/standards", ("get", "std", "a", "-o", "json")),
    "document": (
        "handbook/onboarding.md",
        ("get", "doc", "onboarding", "-o", "json"),
    ),
}


def sweep(
    monkeypatch,
    git_env: Path,
    case: str,
    mode: str,
    step: int,
    hold: int | None,
) -> Counter:
    target, argv = CASES[case]
    root = git_env / "work"
    project(root)
    outside = git_env / ("outside.md" if target.endswith(".md") else "outside")
    if target.endswith(".json"):
        outside = git_env / "outside.json"
    swapper = Swapper(monkeypatch, root, target, outside, mode)
    swapper.arm(None)
    code, out, _ = run(*argv, cwd=root)
    assert code == 0 and MARK not in out, out
    total = swapper.count
    assert total > 20
    seen: Counter = Counter()
    problems: list[str] = []
    for at in range(1, total + 1, step):
        swapper.arm(None)
        swapper.mirror()
        secret(outside, target)
        swapper.arm(at, hold)
        code, out, err = run(*argv, cwd=root)
        swapper.arm(None)
        swapper.restore()
        try:
            document = json.loads(out)
            ENVELOPE.validate(document)
            codes = sorted({d["code"] for d in document["diagnostics"]})
        except ValueError:
            codes = ["non-json"]
        where = f"{case} {mode} at call {at} of {total}, hold {hold}"
        wrong = {
            "outside content in the output": MARK in out + err,
            "internal error": code == 5 or "cli.internal-error" in codes,
            "traceback": "Traceback" in err,
            "a code outside the contract": not all(
                name.startswith(ALLOWED) for name in codes
            ),
        }
        problems += [
            f"{what}: {where}: {code} {codes}"
            for what, found in wrong.items()
            if found
        ]
        seen[(code, tuple(codes))] += 1
    assert problems == [], (len(problems), problems[:12], seen)
    return seen


@pytest.mark.req("PK-STORE-013", "PK-SEC-001", "PK-CLI-027")
@pytest.mark.parametrize(
    ("case", "mode", "step", "hold"),
    [
        ("item", LINK, 1, None),
        ("item", LINK, 1, 1),
        ("location", LINK, 1, 2),
        ("location", GONE, 3, None),
        ("document", LINK, 1, 1),
        ("document", GONE, 3, 2),
    ],
)
def test_v201_a_link_swapped_in_after_the_check_is_never_read(
    git_env: Path, monkeypatch, case: str, mode: str, step: int, hold
) -> None:
    assert sweep(monkeypatch, git_env, case, mode, step, hold)


@pytest.mark.slow
@pytest.mark.req("PK-STORE-013", "PK-SEC-001", "PK-CLI-027")
@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("mode", [LINK, GONE])
@pytest.mark.parametrize("hold", [None, 1, 2, 5])
def test_v201_a_swap_at_any_call_of_a_read(
    git_env: Path, monkeypatch, case: str, mode: str, hold
) -> None:
    """Every call, kept or put back one, two, or five calls later."""
    assert sweep(monkeypatch, git_env, case, mode, 1, hold)


def _swapper(target: Path, outside: Path, stop: threading.Event) -> None:
    """The pattern of the verifier's ``read_race.py``: replace the
    target by a link to the outside copy atomically, hold, put the
    real entry back, wait; holds and gaps up to 2 ms."""
    import random

    keep = target.with_name(target.name + ".keep")
    if target.is_dir():
        shutil.copytree(target, keep, symlinks=True)
    else:
        shutil.copy2(target, keep)
    link = target.with_name(target.name + ".lnk")
    staged = target.with_name(target.name + ".tmpreal")
    while not stop.is_set():
        try:
            if link.is_symlink():
                link.unlink()
            link.symlink_to(outside)
            if target.is_dir() and not target.is_symlink():
                old = target.with_name(target.name + ".old")
                target.rename(old)
                link.rename(target)
                shutil.rmtree(old)
            else:
                link.replace(target)
            time.sleep(random.uniform(0, 0.002))
            if keep.is_dir():
                if staged.exists():
                    shutil.rmtree(staged)
                shutil.copytree(keep, staged, symlinks=True)
                target.unlink()
                staged.rename(target)
            else:
                shutil.copy2(keep, staged)
                staged.replace(target)
            time.sleep(random.uniform(0, 0.002))
        except OSError:
            pass
    if target.is_symlink():
        target.unlink()
    if not target.exists():
        if keep.is_dir():
            shutil.copytree(keep, target, symlinks=True)
        else:
            shutil.copy2(keep, target)
    if keep.is_dir():
        shutil.rmtree(keep)
    else:
        keep.unlink()


@pytest.mark.slow
@pytest.mark.req("PK-STORE-013", "PK-SEC-001")
@pytest.mark.parametrize("case", sorted(CASES))
def test_v201_reads_raced_by_a_swapping_thread(
    git_env: Path, case: str
) -> None:
    """Real ``processkit`` processes while a thread swaps the target:
    no run prints anything of the outside copy."""
    target, argv = CASES[case]
    root = git_env / "work"
    project(root)
    outside = git_env / "outside"
    if target.endswith(".md"):
        outside = git_env / "outside.md"
    elif target.endswith(".json"):
        outside = git_env / "outside.json"
    else:
        outside.mkdir()
    secret(outside, target)
    command = [sys.executable, "-m", "processkit", *argv]
    seen: Counter = Counter()
    leaks = 0
    for _ in range(150):
        stop = threading.Event()
        thread = threading.Thread(
            target=_swapper, args=(root / target, outside, stop)
        )
        thread.start()
        try:
            done = subprocess.run(
                command,
                cwd=root,
                capture_output=True,
                text=True,
                env=environment(),
                timeout=60,
            )
        finally:
            stop.set()
            thread.join()
        leaks += MARK in done.stdout + done.stderr
        try:
            codes = sorted(
                {d["code"] for d in json.loads(done.stdout)["diagnostics"]}
            )
        except ValueError:
            codes = ["non-json"]
        seen[(done.returncode, tuple(codes))] += 1
    assert leaks == 0, seen
    assert all(code != 5 for code, _ in seen), seen
    assert not any("cli.internal-error" in codes for _, codes in seen), seen


@pytest.mark.req("PK-STORE-013")
def test_v201_every_repository_read_is_rooted(
    git_env: Path, monkeypatch
) -> None:
    """Structural: across the reading and writing commands, every read
    of a file or directory inside the repository goes through the walk
    from the root (``root=``). Inputs outside it (``apply -f``) do not."""
    from processkit.adapters.fs_local import LocalFileSystem

    company = git_env / "company"
    project(company)
    root = git_env / "work"
    project(root)
    toml = root / "processkit.toml"
    toml.write_text(
        toml.read_text("utf-8")
        + f'\n[[upstream]]\nname = "company"\nsource = "{company}"\n'
        'ref = "main"\n',
        encoding="utf-8",
    )
    git(root, "commit", "-q", "-am", "declare")
    unrooted: list[str] = []
    rooted: Counter = Counter()
    for name in ("read_bytes", "read_regular", "list_dir"):
        real = getattr(LocalFileSystem, name)

        def spy(self, path, *args, _real=real, _name=name, **kwargs):
            inside = path == str(root) or path.startswith(f"{root}/")
            if inside and kwargs.get("root") is None:
                unrooted.append(f"{_name} {path}")
            elif inside:
                rooted[_name] += 1
            return _real(self, path, *args, **kwargs)

        monkeypatch.setattr(LocalFileSystem, name, spy)
    drafts = git_env / "drafts"
    drafts.mkdir()
    (drafts / "b.json").write_text(
        repos.dumps(repos.standard("b")), encoding="utf-8"
    )
    for argv in (
        ("fetch", "-o", "json"),
        ("lock", "--yes", "-o", "json"),
        ("validate", "-o", "json"),
        ("get", "std", "a", "-o", "json"),
        ("get", "doc", "onboarding", "-o", "json"),
        ("get", "context", "-o", "json"),
        ("create", "std", "c", "--yes", "-o", "json"),
        ("apply", "-f", str(drafts), "--yes", "-o", "json"),
        ("format", "--dry-run", "-o", "json"),
    ):
        code, out, err = run(*argv, cwd=root)
        assert code in (0, 1), (argv, out, err)
    assert unrooted == []
    assert rooted["read_bytes"] > 50 and rooted["list_dir"] > 10, rooted


@pytest.mark.req("PK-STORE-013")
@pytest.mark.parametrize("name", ["processkit.toml", "processkit.lock"])
def test_v201_a_project_file_that_links_out_of_the_root(
    git_env: Path, name: str
) -> None:
    """The contract allows a link whose target is a regular file inside
    the root; ``processkit.toml`` and ``processkit.lock`` that link out
    of it are refused like any other file (they were read before)."""
    root = git_env / "work"
    project(root)
    if name == "processkit.lock":
        toml = root / "processkit.toml"
        toml.write_text(
            toml.read_text("utf-8")
            + '\n[[upstream]]\nname = "x"\nsource = "/srv/x"\nref = "main"\n',
            encoding="utf-8",
        )
        (root / name).write_text("{}\n", encoding="utf-8")
    outside = git_env / name
    (root / name).rename(outside)
    (root / name).symlink_to(outside)
    code, out, err = run("validate", "-o", "json", cwd=root)
    codes = [d["code"] for d in json.loads(out)["diagnostics"]]
    assert "storage.symlink-escape" in codes, codes
    assert code != 0 and "cli.internal-error" not in codes
    inside = root / "kept"
    inside.mkdir()
    (root / name).unlink()
    outside.rename(inside / name)
    (root / name).symlink_to(f"kept/{name}")
    code, out, err = run("validate", "-o", "json", cwd=root)
    codes = [d["code"] for d in json.loads(out)["diagnostics"]]
    assert "storage.symlink-escape" not in codes, codes
