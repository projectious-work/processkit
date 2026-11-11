"""Snapshots, generations, and change detection (WP3-02)."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from fakes import FakeGit, FakeProbe, MemoryFS, repos
from fakes.context import make_context
from fakes.gitrepo import git
from processkit.adapters.fs_local import LocalFileSystem
from processkit.adapters.git_cli import GitCli
from processkit.adapters.probe_local import LocalProbe
from processkit.core.operations.serve import load_state
from processkit.core.ports import Stamp
from processkit.core.serving.snapshot import (
    ReadOnlyFileSystem,
    SnapshotManager,
)

LOCK = "/repo/processkit.lock"
RULE = "/repo/context/standards/release-rules.json"


def manager(fs: MemoryFS, fake_git: FakeGit | None = None):
    fake_git = fake_git or FakeGit()
    base = make_context(fs, fake_git)
    probe = FakeProbe(fs, fake_git)
    made = SnapshotManager(
        fs, fake_git, probe, "/repo", lambda f, g: load_state(base, f, g)
    )
    return made, probe, fake_git


def edit(fs: MemoryFS, path: str, old: str, new: str) -> None:
    text = fs.files[path].decode()
    assert old in text
    fs.put(path, text.replace(old, new))


@pytest.mark.req("PK-MCP-092", "PK-MCP-042")
def test_equal_content_gives_an_equal_generation_and_one_load() -> None:
    fs = repos.governed()
    first, probe, _ = manager(fs)
    served = first.current()
    assert served.snapshot is not None and served.generation
    assert first.current() is served and first.loads == 1
    other, _, _ = manager(repos.governed())
    again = other.current()
    assert again.generation == served.generation
    assert again.source_digest == served.source_digest
    assert served.revision == {"commit": "a" * 40, "uncommitted": False}
    assert served.known_profiles == ("service", "documentation")


@pytest.mark.req("PK-MCP-042", "PK-MCP-092")
def test_every_input_change_gives_a_new_generation() -> None:
    fs = repos.governed()
    made, probe, fake_git = manager(fs)
    seen = [made.current().generation]

    def changed() -> str:
        served = made.current()
        assert served.generation not in seen, "the generation is stale"
        seen.append(served.generation)
        return served.generation

    edit(fs, RULE, "How to release.", "How to release well.")
    changed()
    repos.add(fs, repos.standard("another-rule"))
    changed()
    fs.remove("/repo/context/standards/another-rule.json")
    removed = made.current()
    assert removed.generation == seen[-2] and removed.serial == 4
    seen.append("removed")
    fake_git.commit = "b" * 40
    changed()
    edit(
        fs, "/repo/processkit.toml", '"documentation"]', '"documentation", "x"]'
    )
    changed()
    fs.put(LOCK, "lock one\n")
    changed()
    fs.put(LOCK, "lock two\n")
    changed()
    assert made.loads == len(seen)


@pytest.mark.req("PK-MCP-042")
def test_touch_keeps_the_generation_and_bad_files_change_the_source() -> None:
    fs = repos.governed()
    made, probe, _ = manager(fs)
    first = made.current()
    probe.touched[RULE] = 1
    touched = made.current()
    assert touched is not first and made.loads == 2
    assert touched.generation == first.generation
    assert touched.source_digest == first.source_digest
    fs.put("/repo/context/standards/broken.json", "{ not json")
    broken = made.current()
    fs.put("/repo/context/standards/broken.json", "{ still not json")
    edited = made.current()
    assert broken.generation == edited.generation
    assert broken.source_digest != edited.source_digest


@pytest.mark.req("PK-MCP-042")
def test_a_change_during_a_load_causes_a_reload() -> None:
    fs = repos.governed()
    fake_git = FakeGit()
    base = make_context(fs, fake_git)
    probe = FakeProbe(fs, fake_git)
    state = {"loads": 0}

    def load(f, g):
        loaded = load_state(base, f, g)
        state["loads"] += 1
        if state["loads"] == 1:
            edit(fs, RULE, "How to release.", "Changed during the load.")
        return loaded

    made = SnapshotManager(fs, fake_git, probe, "/repo", load)
    served = made.current()
    assert state["loads"] == 2
    item = served.snapshot.find("Standard", "root", "release-rules")
    assert item.spec["summary"] == "Changed during the load."


@pytest.mark.req("PK-MCP-042")
def test_a_request_keeps_its_snapshot_and_racy_stamps_reload() -> None:
    fs = repos.governed()
    made, probe, _ = manager(fs)
    old = made.current()
    edit(fs, RULE, "How to release.", "New text.")
    new = made.current()
    get = "release-rules"
    assert old.snapshot.find("Standard", "root", get).spec["summary"] == (
        "How to release."
    )
    assert new.snapshot.find("Standard", "root", get).spec["summary"] == (
        "New text."
    )
    # The old state still answers from its own files.
    assert b"How to release." in old.fs.read_bytes(RULE, 1 << 20)
    probe.racy.add(RULE)
    racy = made.current()
    assert racy is not new and racy.generation == new.generation
    assert made.current() is not racy
    probe.racy.clear()
    settled = made.current()
    assert made.current() is settled


def test_two_threads_asking_at_once_cause_one_load() -> None:
    fs = repos.governed()
    fake_git = FakeGit()
    base = make_context(fs, fake_git)
    gate = threading.Event()
    loads = []

    def load(f, g):
        loads.append(1)
        gate.wait(5)
        return load_state(base, f, g)

    made = SnapshotManager(fs, fake_git, FakeProbe(fs, fake_git), "/repo", load)
    results = []
    threads = [
        threading.Thread(target=lambda: results.append(made.current()))
        for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    time.sleep(0.05)
    gate.set()
    for thread in threads:
        thread.join(5)
    assert len(loads) == 1 and results[0] is results[1]


@pytest.mark.req("PK-MCP-046")
def test_blocked_states_do_not_raise() -> None:
    fs = repos.governed()
    made, probe, fake_git = manager(fs)
    assert made.current().snapshot is not None
    fake_git.top = None
    blocked = made.current()
    assert blocked.snapshot is None and blocked.generation is None
    assert [d.code for d in blocked.loaded.blocking] == [
        "storage.not-a-working-copy"
    ]
    assert blocked.loaded.working_copy.code == "storage.not-a-working-copy"
    fake_git.top = "/repo"
    fs.put("/repo/processkit.toml", "schema-version = 1\nnope = 1\n")
    bad = made.current()
    assert bad.snapshot is None
    assert bad.loaded.configuration.code == "cli.config-unknown-key"
    from fakes.inheritance import company, toml
    from processkit.core.inheritance.lockfile import Lock, serialize

    base = company()
    declared = [("company", base.source, "v1.0.0")]
    fs.put("/repo/processkit.toml", toml(upstreams=declared))
    lock = Lock.of([base.entry("company", "v1.0.0")])
    fs.put("/repo/processkit.lock", serialize(lock))
    missing = made.current()
    assert [d.code for d in missing.loaded.blocking] == [
        "cli.upstream-not-fetched"
    ]
    assert missing.loaded.upstreams.code == "cli.upstream-not-fetched"
    assert missing.loaded.lock.outcome == "passed"


@pytest.mark.req("PK-MCP-003", "PK-STORE-003")
def test_the_serving_filesystem_refuses_to_write() -> None:
    fs = repos.governed()
    made, _, _ = manager(fs)
    served = made.current()
    for target in (served.fs, ReadOnlyFileSystem(fs)):
        with pytest.raises(PermissionError):
            target.write_atomic("/repo/x", b"x")
        with pytest.raises(PermissionError):
            target.make_dirs("/repo/.processkit")
    assert fs.written == [] and "/repo/.processkit" not in fs.dirs
    with pytest.raises(FileNotFoundError):
        served.fs.read_bytes("/repo/missing", 10)


# -- the real probe against a real Git repository ---------------------


def real(root: Path):
    from fakes import FakeClock, FakeConfirmer, FakeIdentity, FakeInterrupt
    from fakes.context import services
    from processkit.adapters.access_local import LocalAccess
    from processkit.adapters.upstream_cache_fs import LocalUpstreams
    from processkit.core.operations.context import (
        Context,
        default_settings,
    )

    loaded = services()
    fs, cli = LocalFileSystem(), GitCli()
    base = Context(
        services=loaded,
        fs=fs,
        git=cli,
        clock=FakeClock(),
        identity=FakeIdentity(),
        upstreams=LocalUpstreams(),
        access=LocalAccess(),
        confirmer=FakeConfirmer(),
        interrupt=FakeInterrupt(),
        settings=default_settings(loaded),
        root=str(root),
    )
    return SnapshotManager(
        fs, cli, LocalProbe(), str(root), lambda f, g: load_state(base, f, g)
    )


def write_governed(root: Path) -> None:
    memory = repos.governed()
    for path, data in memory.files.items():
        target = root / path.removeprefix("/repo/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def git_tree(root: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(root)): p.read_bytes()
        for p in sorted((root / ".git").rglob("*"))
        if p.is_file()
    }


@pytest.mark.req("PK-MCP-042", "PK-MCP-092", "PK-STORE-003")
def test_real_working_copy_changes(repo: Path, monkeypatch) -> None:
    write_governed(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    made = real(repo)
    first = made.current()
    assert first.snapshot is not None, first.loaded.blocking
    assert first.revision["uncommitted"] is False
    before = git_tree(repo)
    rule = repo / "context/standards/release-rules.json"
    text = rule.read_text("utf-8")
    # A same-size edit right after the load must not be missed.
    rule.write_text(text.replace("How to release.", "How to RELEASE."))
    edited = made.current()
    assert edited.generation != first.generation
    assert edited.revision["uncommitted"] is True
    git(repo, "add", "-A")
    staged = made.current()
    assert staged.generation == edited.generation
    git(repo, "commit", "-q", "-m", "edit")
    committed = made.current()
    assert committed.generation not in (first.generation, edited.generation)
    assert committed.revision["uncommitted"] is False
    git(repo, "checkout", "-q", "HEAD~1")
    back = made.current()
    assert back.generation == first.generation
    assert back.source_digest == first.source_digest
    git(repo, "checkout", "-q", "main")
    # Nothing is written into the working copy or under .processkit/.
    assert not (repo / ".processkit").exists()
    (repo / ".processkit").mkdir()
    (repo / ".processkit" / "cache").write_text("x")
    kept = made.current()
    (repo / ".processkit" / "cache").unlink()
    (repo / ".processkit").rmdir()
    assert made.current().generation == kept.generation
    assert kept.generation == committed.generation
    assert set(git_tree(repo)) >= set(before)


def test_the_probe_starts_no_process_when_nothing_changed(
    repo: Path, monkeypatch
) -> None:
    write_governed(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    made = real(repo)
    made.current()
    monkeypatch.setattr("processkit.adapters.probe_local.RACY_NANOSECONDS", 0)
    settled = made.current()
    import subprocess

    def refuse(*args, **kwargs):
        raise AssertionError("a process was started")

    monkeypatch.setattr(subprocess, "run", refuse)
    assert made.current() is settled
    probe = LocalProbe()
    assert probe.stamp(str(repo / "missing")) == Stamp(None, False)


def test_removed_working_copy_blocks(repo: Path) -> None:
    import shutil

    write_governed(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    made = real(repo)
    assert made.current().snapshot is not None
    shutil.rmtree(repo)
    gone = made.current()
    assert gone.snapshot is None
    assert gone.loaded.working_copy.outcome == "failed"
    assert gone.loaded.working_copy.code == "cli.root-not-found"
