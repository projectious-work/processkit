"""Real ``processkit fetch`` processes against a racing writer and
against real signals (PK-STORE-013, PK-INH-036; PK1-P8 verification
round 1, V1-01 and V1-07)."""

from __future__ import annotations

import io
import json
import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from collections import Counter
from pathlib import Path

import pytest

from fakes.context import services
from fakes.gitrepo import git
from fakes.mcpclient import environment
from fakes.swap import snapshot
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")


def run(*argv: str, cwd: Path) -> int:
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        return main(
            list(argv),
            stdin=io.StringIO(""),
            stdout=io.StringIO(),
            stderr=io.StringIO(),
            environ={},
        )
    finally:
        os.chdir(previous)


def governed(root: Path) -> None:
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert run("init", "--governing", "--yes", cwd=root) == 0
    assert run("create", "standard", "example-rule", cwd=root) == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "c")


def upstream(root: Path, base: Path) -> None:
    """A repository that declares one upstream, not fetched yet."""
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
    git(root, "commit", "-q", "-am", "declare")


SWAPPER = """
import os, random, sys, time
ancestor, away, outside, stop = sys.argv[1:5]
hold, gap = float(sys.argv[5]), float(sys.argv[6])
while not os.path.exists(stop):
    try:
        os.rename(ancestor, away)
        os.symlink(outside, ancestor)
        time.sleep(random.uniform(0, hold))
        os.unlink(ancestor)
        os.rename(away, ancestor)
    except OSError:
        pass
    time.sleep(random.uniform(0, gap))
"""


@pytest.mark.slow
@pytest.mark.req("PK-STORE-013", "PK-CLI-027")
@pytest.mark.parametrize("ancestor", [".processkit", ".processkit/upstreams"])
def test_v101_fetch_raced_by_a_swapping_process(
    git_env: Path, ancestor: str
) -> None:
    """The race of the verification (``repro/race.py``): a process
    swaps the ancestor with a link to a mirror outside the repository
    while real ``processkit fetch`` processes run. No run creates
    anything in the mirror, none ends with an internal error, and no
    run leaves a private directory."""
    root = git_env / "work"
    upstream(root, git_env)
    command = [sys.executable, "-m", "processkit", "fetch", "-o", "json"]
    environ = environment()
    first = subprocess.run(command, cwd=root, capture_output=True, env=environ)
    assert first.returncode == 0, first.stderr
    target = root / ancestor
    away = root / (ancestor.replace("/", "_") + ".real-x")
    outside = git_env / "outside"
    stop = git_env / "stop"
    cache = root / ".processkit/upstreams/v1"
    seen: Counter = Counter()
    escapes = []
    left: list[str] = []
    for number in range(60):
        for name in ("blobs", "sources"):
            shutil.rmtree(cache / name, ignore_errors=True)
        shutil.rmtree(outside, ignore_errors=True)
        shutil.copytree(target, outside, symlinks=True)
        before = snapshot(outside)
        stop.unlink(missing_ok=True)
        swapper = subprocess.Popen(
            [
                sys.executable,
                "-c",
                textwrap.dedent(SWAPPER),
                *(str(path) for path in (target, away, outside, stop)),
                "0.003",
                "0.03",
            ]
        )
        time.sleep(0.01 * (number % 5))
        done = subprocess.run(
            command, cwd=root, capture_output=True, env=environ
        )
        stop.write_text("stop\n", encoding="utf-8")
        swapper.wait(timeout=30)
        left += [
            str(path.relative_to(root))
            for path in root.rglob("git-*")
            if ".git" not in path.relative_to(root).parts
        ]
        if target.is_symlink():
            target.unlink()
        if away.exists():
            # While the real directory was away, fetch may have made
            # a new one in its place, inside the repository.
            if target.exists():
                shutil.rmtree(target)
            away.rename(target)
        document = json.loads(done.stdout)
        codes = tuple(sorted({d["code"] for d in document["diagnostics"]}))
        seen[(done.returncode, document["outcome"], codes)] += 1
        new = snapshot(outside) - before
        if new:
            escapes.append((number, sorted(new)[:5]))
    assert escapes == [], escapes
    assert all(code in (0, 3) for code, _, _ in seen), seen
    assert not any("cli.internal-error" in codes for _, _, codes in seen), seen
    assert any(code == 3 for code, _, _ in seen), seen
    assert left == [], seen


SLOW_GIT = """#!{python}
import os, sys, time
if "ls-remote" in sys.argv:
    open({started!r}, "w").close()
    time.sleep(60)
os.execv({git!r}, [{git!r}, *sys.argv[1:]])
"""


@pytest.mark.req("PK-INH-036", "PK-CLI-029")
@pytest.mark.parametrize(
    ("number", "code"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)]
)
def test_v107_v202_a_real_signal_while_git_lists_references(
    git_env: Path, number: int, code: int
) -> None:
    """The operating system delivers the signal while Git lists the
    references of the upstream: the Git process group is killed and
    the private directory, with the cache directories that the run
    created, is removed before the command ends."""
    root = git_env / "work"
    upstream(root, git_env)
    bin_dir = git_env / "bin"
    bin_dir.mkdir()
    started = git_env / "started"
    script = bin_dir / "git"
    script.write_text(
        SLOW_GIT.format(
            python=sys.executable, started=str(started), git=shutil.which("git")
        ),
        encoding="utf-8",
    )
    script.chmod(0o755)
    path = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
    process = subprocess.Popen(
        [sys.executable, "-m", "processkit", "fetch", "-o", "json"],
        cwd=root,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=environment({"PATH": path}),
    )
    tmp = root / ".processkit/upstreams/v1/tmp"
    try:
        end = time.monotonic() + 30
        while not started.exists():
            assert process.poll() is None, process.communicate()
            assert time.monotonic() < end, "Git was never started"
            time.sleep(0.01)
        assert [p.name[:4] for p in tmp.iterdir()] == ["git-"]
        os.kill(process.pid, number)
        out, err = process.communicate(timeout=60)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
    # PK-CLI-029 (verification round 2, V2-02): the interrupt is the
    # outcome, also when it came while Git listed the references.
    assert process.returncode == code, err
    assert "Traceback" not in out + err
    document = json.loads(out)
    ENVELOPE.validate(document)
    assert document["outcome"] == "cancelled"
    codes = [d["code"] for d in document["diagnostics"]]
    assert "cli.interrupted" in codes and "cli.internal-error" not in codes
    interrupted = next(
        d for d in document["diagnostics"] if d["code"] == "cli.interrupted"
    )
    assert interrupted["category"] == "cancelled"
    # fetch changes no repository file; the cache it began is gone.
    assert document["changes"] == []
    assert not (root / ".processkit").exists()
