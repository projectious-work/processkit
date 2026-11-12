"""The private Git directory of ``fetch`` is reached by descriptor
(PK-STORE-013; PK1-P8 verification round 1, V1-01, V1-06, V1-07).

A racing writer is made deterministic with ``fakes.swap.Swapper``: the
ancestor is replaced by a link to a directory outside the repository
before each single file-system call and each start of Git in turn."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from fakes.gitrepo import git
from fakes.swap import GONE, LINK, Swapper, snapshot
from processkit.adapters import git_fetch
from processkit.adapters.git_fetch import GitFetcher
from processkit.core.inheritance.digest import HashedStream
from processkit.core.ports import UNREACHABLE, FetchFailure

CACHE = "cache-directory"
ANCESTORS = [".processkit", ".processkit/upstreams", ".processkit/upstreams/v1"]


def make_source(base: Path) -> Path:
    root = base / "company"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / "a.json").write_text("{}\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")
    return root


def head(root: Path) -> str:
    return git(root, "rev-parse", "HEAD").strip()


def tmp_dir(serving: Path) -> Path:
    return serving / ".processkit" / "upstreams" / "v1" / "tmp"


def export(fetcher: GitFetcher, source: Path, commit: str) -> dict:
    contents = {}
    with fetcher.export(str(source), commit) as blobs:
        for path, _kind, _size, chunks in blobs:
            contents[path] = b"".join(HashedStream(chunks))
    return contents


def everything(fetcher: GitFetcher, source: Path, commit: str) -> dict:
    fetcher.probe()
    assert fetcher.list_refs(str(source), ["refs/heads/main"]) == {
        "refs/heads/main": commit
    }
    return export(fetcher, source, commit)


def private(serving: Path) -> list[str]:
    """Private directories that a run left, wherever the cache is."""
    return sorted(
        str(path.relative_to(serving))
        for path in serving.rglob("git-*")
        if ".git" not in path.relative_to(serving).parts
    )


def sweep(
    repo: Path,
    git_env: Path,
    monkeypatch,
    pin: str,
    ancestor: str,
    mode: str,
    step: int,
    run=everything,
) -> None:
    """Repeat ``run`` with the ancestor changed before call 1, 1 +
    step, ...: nothing is created behind the link, the outcome is the
    commit or the reason ``cache-directory``, and no private
    directory is left."""
    source = make_source(git_env)
    commit = head(source)
    (repo / ancestor).mkdir(parents=True)
    outside = git_env / "outside"
    swapper = Swapper(monkeypatch, repo, ancestor, outside, mode)
    fetcher = GitFetcher(str(repo), pin=pin)
    swapper.arm(None)
    assert run(fetcher, source, commit) == {b"a.json": b"{}\n"}
    total = swapper.count
    assert total > 40 and private(repo) == []
    outcomes, swaps, runs = set(), 0, 0
    for at in range(1, total + 1, step):
        before = swapper.mirror()
        swapper.arm(at)
        try:
            run(fetcher, source, commit)
            outcomes.add("fetched")
        except FetchFailure as failure:
            assert (failure.kind, failure.reason) == (UNREACHABLE, CACHE), at
            outcomes.add(CACHE)
        # The size check of a running Git makes the number of calls
        # vary a little; a run that ended before call ``at`` is not
        # swapped.
        runs += 1
        swaps += swapper.swapped
        assert snapshot(outside) == before, at
        swapper.restore()
        assert private(repo) == [], at
    assert CACHE in outcomes and swaps > 0.9 * runs


@pytest.mark.req("PK-STORE-013", "PK-SEC-001", "PK-CLI-027")
@pytest.mark.parametrize(
    ("pin", "ancestor", "mode", "step"),
    [
        ("proc", ".processkit", LINK, 3),
        ("chdir", ".processkit/upstreams", LINK, 7),
        ("proc", ".processkit/upstreams/v1", GONE, 7),
    ],
)
def test_v101_an_ancestor_swapped_at_a_call_is_never_followed(
    repo: Path, git_env: Path, monkeypatch, pin, ancestor, mode, step
) -> None:
    """The ancestor becomes a link (or disappears) before every
    ``step``-th file-system call and start of Git of one export."""
    sweep(repo, git_env, monkeypatch, pin, ancestor, mode, step, export)


@pytest.mark.slow
@pytest.mark.req("PK-STORE-013", "PK-SEC-001", "PK-CLI-027")
@pytest.mark.parametrize("pin", ["proc", "chdir"])
@pytest.mark.parametrize("ancestor", ANCESTORS)
@pytest.mark.parametrize("mode", [LINK, GONE])
def test_v101_an_ancestor_swapped_at_any_call_is_never_followed(
    repo: Path, git_env: Path, monkeypatch, pin: str, ancestor: str, mode: str
) -> None:
    """The same before every single call of probe, listing, and
    export, for each ancestor, both changes, and both ways of
    pinning."""
    sweep(repo, git_env, monkeypatch, pin, ancestor, mode, 1)


@pytest.mark.req("PK-STORE-013")
@pytest.mark.skipif(
    os.geteuid() == 0 or not os.path.isdir("/proc/self/fd"),
    reason="needs an unprivileged user and /proc",
)
def test_v101_git_needs_no_path_of_the_private_directory(
    repo: Path, git_env: Path, monkeypatch
) -> None:
    """While Git runs, no path from the root leads to the private
    directory at all: Git, its hooks path, its working directory, and
    the output files are reached through the descriptors only."""
    source = make_source(git_env)
    commit = head(source)
    real = subprocess.Popen
    locked = repo / ".processkit"
    seen = []

    class Popen(real):
        def __init__(self, argv, **kwargs) -> None:
            seen.append([a for a in argv if a.startswith("--git-dir=")])
            os.chmod(locked, 0)
            try:
                super().__init__(argv, **kwargs)
            finally:
                if "cat-file" not in argv:
                    self.wait()
                    os.chmod(locked, 0o755)

    monkeypatch.setattr(subprocess, "Popen", Popen)
    monkeypatch.setattr(git_fetch._Run, "check", lambda self: None)
    fetcher = GitFetcher(str(repo), pin="proc")
    try:
        listed = fetcher.list_refs(str(source), ["refs/heads/main"])
        contents = export(fetcher, source, commit)
    finally:
        os.chmod(locked, 0o755)
    assert listed == {"refs/heads/main": commit}
    assert contents == {b"a.json": b"{}\n"}
    assert seen and all(
        found == [] or found[0].startswith("--git-dir=/proc/") for found in seen
    )
    assert len(seen) == 5 and private(repo) == []


@pytest.mark.req("PK-SEC-003")
@pytest.mark.parametrize("pin", ["proc", "chdir"])
def test_v101_the_hooks_path_is_the_private_empty_directory(
    repo: Path, git_env: Path, monkeypatch, pin: str
) -> None:
    """The hooks path that Git is given is the directory that the run
    created: a hook placed there runs, so no other directory is read."""
    source = make_source(git_env)
    marker = git_env / "ran"
    real = git_fetch._Run.__init__

    def with_hook(self, *args, **kwargs) -> None:
        real(self, *args, **kwargs)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        name = "reference-transaction"
        descriptor = os.open(name, flags, 0o755, dir_fd=self.hooks_fd)
        os.write(descriptor, f"#!/bin/sh\ntouch {marker}\n".encode())
        os.close(descriptor)

    monkeypatch.setattr(git_fetch._Run, "__init__", with_hook)
    call = git_fetch._Run.call

    def no_shallow_fetch(self, arguments, seconds, **kwargs):
        # The fallback writes references, which runs the hook.
        if "--depth=1" in arguments:
            return 1, b""
        return call(self, arguments, seconds, **kwargs)

    monkeypatch.setattr(git_fetch._Run, "call", no_shallow_fetch)
    fetcher = GitFetcher(str(repo), pin=pin)
    assert export(fetcher, source, head(source)) == {b"a.json": b"{}\n"}
    assert marker.exists()
    assert private(repo) == []


@pytest.mark.req("PK-STORE-013")
def test_v101_the_pin_is_chosen_by_what_the_platform_offers(
    repo: Path, monkeypatch
) -> None:
    fetcher = GitFetcher(str(repo))
    run = fetcher._open()
    try:
        assert run.pin == (
            "proc" if os.path.isdir("/proc/self/fd") else "chdir"
        )
        mode = os.stat(run.run_fd).st_mode & 0o777
        assert mode == 0o700
    finally:
        run.close()
    monkeypatch.setattr(git_fetch, "_PROC", "/nonexistent/{pid}/{fd}")
    run = fetcher._open()
    try:
        assert run.pin == "chdir"
    finally:
        run.close()
    assert private(repo) == []


@pytest.mark.req("PK-CLI-027", "PK-SEC-004")
def test_v106_a_failing_scratch_file_is_a_cache_failure(
    repo: Path, git_env: Path, monkeypatch
) -> None:
    """An operating-system error of the private directory is reported
    as the fetch failure ``cache-directory``, never raised."""
    source = make_source(git_env)
    fetcher = GitFetcher(str(repo))
    real = os.open

    def failing(path, flags, *args, **kwargs):
        if isinstance(path, str) and path.startswith(("out-", "err-")):
            raise FileNotFoundError(path)
        return real(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", failing)
    for call in (
        fetcher.probe,
        lambda: fetcher.list_refs(str(source), ["refs/heads/main"]),
        lambda: export(fetcher, source, head(source)),
    ):
        with pytest.raises(FetchFailure) as caught:
            call()
        assert (caught.value.kind, caught.value.reason) == (UNREACHABLE, CACHE)
    assert private(repo) == []
