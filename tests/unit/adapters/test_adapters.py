"""Local adapters against a real directory and a real Git repository."""

from __future__ import annotations

import errno
import os
import stat
import subprocess
from pathlib import Path

import pytest

from fakes.gitrepo import git
from processkit.adapters.fs_local import LocalFileSystem
from processkit.adapters.git_cli import GitCli
from processkit.adapters.release_data import PackageReleaseData
from processkit.core.ports import (
    DIRECTORY,
    FILE,
    LINK,
    SPECIAL,
    AtomicReplaceError,
    GitError,
    LinkRefused,
    NotRegularFile,
    UnmergedIndex,
)

FS = LocalFileSystem()


def leftovers(directory: Path) -> list[str]:
    return [p.name for p in directory.rglob(".*processkit-tmp-*")]


@pytest.mark.req("PK-STORE-020", "PK-STORE-058")
def test_write_atomic_creates_and_keeps_mode(tmp_path: Path) -> None:
    target = tmp_path / "a.json"
    FS.write_atomic(str(target), b"one")
    assert target.read_bytes() == b"one"
    os.chmod(target, 0o640)
    FS.write_atomic(str(target), b"two")
    assert target.read_bytes() == b"two"
    assert stat.S_IMODE(target.stat().st_mode) == 0o640
    assert leftovers(tmp_path) == []


@pytest.mark.req("PK-STORE-059")
def test_failed_replace_leaves_destination_and_no_temporary(
    tmp_path: Path,
) -> None:
    target = tmp_path / "dir"
    target.mkdir()
    (target / "keep").write_text("x", encoding="utf-8")
    with pytest.raises(AtomicReplaceError):
        FS.write_atomic(str(target), b"data")
    assert (target / "keep").read_text("utf-8") == "x"
    assert leftovers(tmp_path) == []
    with pytest.raises(OSError):
        FS.write_atomic(str(tmp_path / "missing" / "a"), b"data")


@pytest.mark.req("PK-STORE-013", "PK-SEC-021")
def test_stat_kinds_and_bounded_read(tmp_path: Path) -> None:
    (tmp_path / "f").write_bytes(b"0123456789")
    os.symlink(tmp_path / "f", tmp_path / "l")
    os.mkfifo(tmp_path / "p")
    assert FS.lstat(str(tmp_path / "f")).kind == FILE
    assert FS.lstat(str(tmp_path / "l")).kind == LINK
    assert FS.stat(str(tmp_path / "l")).kind == FILE
    assert FS.lstat(str(tmp_path / "p")).kind == SPECIAL
    assert FS.lstat(str(tmp_path)).kind == DIRECTORY
    assert FS.lstat(str(tmp_path / "none")) is None
    assert FS.lstat(str(tmp_path)).device == os.stat(tmp_path).st_dev
    assert FS.read_bytes(str(tmp_path / "f"), 4) == b"01234"
    assert FS.real_path(str(tmp_path / "l")) == os.path.realpath(tmp_path / "f")
    assert FS.list_dir(str(tmp_path)) == ["f", "l", "p"]
    with pytest.raises(OSError):
        FS.read_bytes(str(tmp_path / "p"), 4)


def snapshot(root: Path) -> dict[str, bytes]:
    out = {}
    for name in ("index", "HEAD", "config"):
        out[name] = (root / ".git" / name).read_bytes()
    out["refs"] = git(root, "for-each-ref").encode()
    return out


@pytest.mark.req("PK-STORE-040", "PK-CLI-006")
def test_git_reader_facts_and_no_state_change(repo: Path) -> None:
    reader = GitCli()
    (repo / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
    git(repo, "add", ".gitignore")
    git(repo, "commit", "-q", "-m", "ignore")
    (repo / "sub").mkdir()
    (repo / "sub" / "new.txt").write_text("n", encoding="utf-8")
    (repo / "ignored.txt").write_text("i", encoding="utf-8")
    (repo / "README.md").write_text("changed\n", encoding="utf-8")
    (repo / "staged.txt").write_text("s", encoding="utf-8")
    git(repo, "add", "staged.txt")
    before = snapshot(repo)
    top = reader.toplevel(str(repo / "sub"))
    assert os.path.realpath(top) == os.path.realpath(repo)
    assert (
        reader.head_commit(str(repo)) == git(repo, "rev-parse", "HEAD").strip()
    )
    status = reader.status(str(repo))
    assert status.untracked == {"sub/new.txt"}
    assert status.unstaged == {"README.md"}
    assert status.staged == {"staged.txt"}
    assert status.ignored == frozenset()
    only = reader.status(str(repo), ["ignored.txt", ".gitignore"])
    assert only.dirty("ignored.txt") and not only.dirty(".gitignore")
    assert not reader.status(str(repo), []).all_paths()
    assert snapshot(repo) == before


@pytest.mark.req("PK-STORE-043", "PK-STORE-062")
def test_git_reader_without_commit_and_outside(git_env: Path) -> None:
    reader = GitCli()
    fresh = git_env / "fresh"
    fresh.mkdir()
    git(fresh, "init", "-q")
    assert reader.head_commit(str(fresh)) is None
    outside = git_env / "plain"
    outside.mkdir()
    assert reader.toplevel(str(outside)) is None


@pytest.mark.req("PK-STORE-043")
def test_linked_worktree_is_its_own_toplevel(repo: Path, git_env: Path) -> None:
    linked = git_env / "linked"
    git(repo, "worktree", "add", "-q", str(linked), "-b", "other")
    top = GitCli().toplevel(str(linked))
    assert os.path.realpath(top) == os.path.realpath(linked)


@pytest.mark.req("PK-SEC-015", "PK-CLI-017")
def test_git_argument_vector_has_no_shell(repo: Path, monkeypatch) -> None:
    seen = []
    real = subprocess.run

    def record(command, **kwargs):
        seen.append((command, kwargs))
        return real(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", record)
    GitCli().status(str(repo), ["a b; rm -rf x"])
    command, kwargs = seen[0]
    assert isinstance(command, list) and not kwargs.get("shell")
    assert command[:2] == ["git", "--no-optional-locks"]
    assert kwargs["env"]["GIT_OPTIONAL_LOCKS"] == "0"
    assert kwargs["env"]["GIT_TERMINAL_PROMPT"] == "0"


@pytest.mark.req("PK-STORE-030")
def test_release_data_reads_packaged_files() -> None:
    data = PackageReleaseData()
    assert data.read("release.json").startswith(b"{")
    names = data.names("templates")
    assert "templates/standard.template.json" in names


@pytest.mark.req("PK-STORE-056", "PK-STORE-062")
def test_git_status_fails_closed(repo: Path, monkeypatch) -> None:
    from processkit.core.ports import GitError

    reader = GitCli()
    for output in (b"XY", b"?? a\0garbage\0", b"zz a\0", b"M  a\0 Mb\0"):
        monkeypatch.setattr(GitCli, "_run", lambda self, *a, out=output: out)
        with pytest.raises(GitError):
            reader.status(str(repo))
    monkeypatch.setattr(GitCli, "_run", lambda self, *a: None)
    with pytest.raises(GitError):
        reader.status(str(repo))
    monkeypatch.setattr(GitCli, "_run", lambda self, *a: b" M a\0?? b c\0")
    status = reader.status(str(repo))
    assert status.unstaged == {"a"} and status.untracked == {"b c"}


@pytest.mark.req("PK-MIG-013", "PK-STORE-013")
def test_remove_file_and_remove_dir(tmp_path: Path) -> None:
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "f").write_bytes(b"x")
    (tmp_path / "real").write_bytes(b"keep")
    os.symlink(tmp_path / "real", tmp_path / "link")
    with pytest.raises(OSError):
        FS.remove_file(str(tmp_path / "link"))
    assert (tmp_path / "real").read_bytes() == b"keep"
    assert (tmp_path / "link").is_symlink()
    with pytest.raises(OSError):
        FS.remove_file(str(tmp_path / "d"))
    with pytest.raises(OSError):
        FS.remove_file(str(tmp_path / "missing"))
    os.mkfifo(tmp_path / "pipe")
    with pytest.raises(OSError):
        FS.remove_file(str(tmp_path / "pipe"))
    with pytest.raises(OSError):
        FS.remove_dir(str(tmp_path / "d"))
    with pytest.raises(OSError):
        FS.remove_dir(str(tmp_path / "real"))
    FS.remove_file(str(tmp_path / "d" / "f"))
    assert not (tmp_path / "d" / "f").exists()
    os.symlink(tmp_path / "d", tmp_path / "dirlink")
    with pytest.raises(OSError):
        FS.remove_dir(str(tmp_path / "dirlink"))
    with pytest.raises(OSError):
        FS.remove_file(str(tmp_path / "dirlink" / "f"))
    FS.remove_dir(str(tmp_path / "d"))
    assert not (tmp_path / "d").exists()


@pytest.mark.req("PK-STORE-013", "PK-SEC-001")
def test_read_regular_follows_no_link(tmp_path: Path) -> None:
    (tmp_path / "real").write_bytes(b"0123456789")
    os.symlink(tmp_path / "real", tmp_path / "link")
    os.mkfifo(tmp_path / "pipe")
    assert FS.read_regular(str(tmp_path / "real"), 4) == b"01234"
    assert FS.read_bytes(str(tmp_path / "link"), 99) == b"0123456789"
    for name in ("link", "pipe", "missing"):
        with pytest.raises(OSError):
            FS.read_regular(str(tmp_path / name), 99)


@pytest.mark.req("PK-MIG-008", "PK-STORE-040")
def test_tracked_lists_the_index_below_a_prefix(repo: Path) -> None:
    reader = GitCli()
    context = repo / "context"
    (context / "notes" / "private").mkdir(parents=True)
    (context / "b.md").write_text("b", encoding="utf-8")
    (context / "a\nb.md").write_text("n", encoding="utf-8")
    (context / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(context / "run.sh", 0o755)
    os.symlink("b.md", context / "link.md")
    (context / "notes" / "private" / "n.md").write_text("p", encoding="utf-8")
    (context / "untracked.md").write_text("u", encoding="utf-8")
    (repo / "contextual.md").write_text("o", encoding="utf-8")
    (repo / ".gitignore").write_text("context/**/private/\n", "utf-8")
    git(repo, "add", ".gitignore", "contextual.md", "context/b.md")
    git(repo, "add", "context/a\nb.md", "context/run.sh", "context/link.md")
    before = git(repo, "status", "--porcelain")
    found = reader.tracked(str(repo), "context/")
    assert git(repo, "status", "--porcelain") == before
    assert [(entry.path, entry.mode) for entry in found] == [
        ("context/a\nb.md", "100644"),
        ("context/b.md", "100644"),
        ("context/link.md", "120000"),
        ("context/run.sh", "100755"),
    ]
    assert [entry.regular for entry in found] == [True, True, False, True]
    assert reader.tracked(str(repo), "context") == found
    assert reader.tracked(str(repo), "missing/") == ()
    git(repo, "add", "-f", "context/notes/private/n.md")
    paths = [entry.path for entry in reader.tracked(str(repo), "context/")]
    assert "context/notes/private/n.md" in paths
    assert "context/untracked.md" not in paths
    with pytest.raises(GitError):
        reader.tracked(str(repo / "nowhere"), "context/")


@pytest.mark.req("PK-MIG-008")
def test_tracked_fails_closed_on_an_unmerged_entry(repo: Path) -> None:
    (repo / "context").mkdir()
    target = repo / "context" / "a.md"
    target.write_text("base\n", encoding="utf-8")
    git(repo, "add", "context/a.md")
    git(repo, "commit", "-q", "-m", "base")
    git(repo, "checkout", "-q", "-b", "other")
    target.write_text("theirs\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "theirs")
    git(repo, "checkout", "-q", "main")
    target.write_text("ours\n", encoding="utf-8")
    git(repo, "commit", "-q", "-am", "ours")
    done = subprocess.run(
        ["git", "merge", "other"], cwd=repo, capture_output=True, check=False
    )
    assert done.returncode != 0
    with pytest.raises(GitError):
        GitCli().tracked(str(repo), "context/")
    # PK1-P8 FU-10: the listing is still available to a caller that may
    # go on (a client dry run), with each path once.
    (repo / "context" / "b.md").write_text("b\n", encoding="utf-8")
    git(repo, "add", "context/b.md")
    with pytest.raises(UnmergedIndex) as caught:
        GitCli().tracked(str(repo), "context/")
    assert caught.value.path == "context/a.md"
    assert [(e.path, e.mode) for e in caught.value.entries] == [
        ("context/a.md", "100644"),
        ("context/b.md", "100644"),
    ]


# -- PK1-P8 FU-01: every component below the root by descriptor ---------


def swapped(tmp_path: Path) -> tuple[Path, Path]:
    """A root whose ancestor directory ``a`` was replaced by a link to
    an outside directory of the same shape, after the checks."""
    root = tmp_path / "root"
    (root / "a.real" / "b").mkdir(parents=True)
    outside = tmp_path / "outside"
    (outside / "b").mkdir(parents=True)
    (outside / "b" / "victim.json").write_bytes(b"keep")
    (outside / "b" / "empty").mkdir()
    os.symlink(outside, root / "a")
    return root, outside


def names(directory: Path) -> list[str]:
    return sorted(str(p.relative_to(directory)) for p in directory.rglob("*"))


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-CLI-013")
def test_fu01_no_write_passes_an_ancestor_that_became_a_link(
    tmp_path: Path,
) -> None:
    root, outside = swapped(tmp_path)
    before = names(outside)
    base = str(root)
    with pytest.raises(OSError):
        FS.write_atomic(f"{base}/a/b/new.json", b"x", root=base)
    with pytest.raises(OSError):
        FS.write_atomic(f"{base}/a/b/victim.json", b"x", root=base)
    with pytest.raises(OSError):
        FS.make_dirs(f"{base}/a/b/made/deeper", root=base)
    with pytest.raises(OSError):
        FS.remove_file(f"{base}/a/b/victim.json", root=base)
    with pytest.raises(OSError):
        FS.remove_dir(f"{base}/a/b/empty", root=base)
    assert names(outside) == before
    assert (outside / "b" / "victim.json").read_bytes() == b"keep"
    assert leftovers(tmp_path) == []


@pytest.mark.req("PK-STORE-013", "PK-STORE-020")
def test_fu01_the_walk_keeps_the_ordinary_behaviour(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    os.symlink(real, tmp_path / "root")
    # The root itself is trusted and may be reached through a link.
    base = str(tmp_path / "root")
    FS.make_dirs(f"{base}/x/y", root=base)
    FS.make_dirs(f"{base}/x/y", root=base)
    FS.make_dirs(base, root=base)
    FS.write_atomic(f"{base}/x/y/f.json", b"one", root=base)
    FS.write_atomic(f"{base}/top.json", b"top", root=base)
    assert (real / "x/y/f.json").read_bytes() == b"one"
    assert (real / "top.json").read_bytes() == b"top"
    os.chmod(real / "x/y/f.json", 0o640)
    FS.write_atomic(f"{base}/x/y/f.json", b"two", root=base)
    assert stat.S_IMODE((real / "x/y/f.json").stat().st_mode) == 0o640
    with pytest.raises(OSError):
        FS.write_atomic(f"{base}/missing/f.json", b"x", root=base)
    with pytest.raises(OSError):
        FS.make_dirs(f"{base}/top.json/below", root=base)
    FS.remove_file(f"{base}/x/y/f.json", root=base)
    FS.remove_dir(f"{base}/x/y", root=base)
    assert names(real) == ["top.json", "x"]
    assert leftovers(tmp_path) == []


@pytest.mark.req("PK-STORE-013")
def test_fu01_a_path_outside_the_root_is_refused(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (tmp_path / "other").mkdir()
    base = str(root)
    for path in (
        f"{tmp_path}/other/f.json",
        f"{base}/../other/f.json",
        f"{base}-x/f.json",
    ):
        with pytest.raises(OSError):
            FS.write_atomic(path, b"x", root=base)
        with pytest.raises(OSError):
            FS.make_dirs(path, root=base)
    assert names(tmp_path) == ["other", "root"]


@pytest.mark.req("PK-CLI-027", "PK-SEC-004")
def test_v106_real_path_survives_a_component_that_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PK1-P8 verification round 1, V1-06: a racing writer turns a
    link back into a directory (or removes it) between the two steps
    of the resolution. The path is resolved again; it never raises."""
    real = tmp_path / "real"
    real.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "context"
    link.symlink_to(outside)
    readlink = os.readlink
    swaps = []

    def racing(path, *args, **kwargs):
        if not swaps:
            # The writer puts the directory back before the link is read.
            swaps.append(path)
            link.unlink()
            real.rename(link)
        return readlink(path, *args, **kwargs)

    monkeypatch.setattr(os, "readlink", racing)
    assert FS.real_path(str(link)) == str(link)
    assert swaps == [str(link)]

    def gone(path, *args, **kwargs):
        raise FileNotFoundError(path)

    link.rename(real)
    link.symlink_to(outside)
    monkeypatch.setattr(os, "readlink", gone)
    # A path that keeps changing is inside no repository.
    assert FS.real_path(str(link)) == "/"


@pytest.mark.req("PK-CLI-045", "PK-STORE-013")
def test_real_path_resolves_by_its_own_walk(tmp_path: Path) -> None:
    """The resolution does not depend on ``os.path.realpath``, whose
    answer for a link that cannot be read differs between CPython 3.12
    and 3.13. For a tree that does not change, the answers are those
    that every supported interpreter gives."""
    base = Path(os.path.realpath(tmp_path))
    (base / "real/sub").mkdir(parents=True)
    (base / "out").mkdir()
    (base / "file").write_text("x")
    (base / "link").symlink_to(base / "out")
    (base / "relative").symlink_to("real/sub")
    (base / "up").symlink_to("../" + base.name + "/real")
    (base / "chain").symlink_to("relative")
    (base / "dangling").symlink_to(base / "nowhere")
    (base / "loop1").symlink_to("loop2")
    (base / "loop2").symlink_to("loop1")
    (base / "self").symlink_to("self")
    cases = {
        "": "",
        "real/sub": "real/sub",
        "real/./sub//": "real/sub",
        "link/f": "out/f",
        "relative": "real/sub",
        "relative/..": "real",
        "up/sub": "real/sub",
        "chain/x": "real/sub/x",
        "missing/tail/x": "missing/tail/x",
        "link/missing/../y": "out/y",
        "dangling/x": "nowhere/x",
        "file/x": "file/x",
        # A link that leads to itself stays in the answer, unresolved:
        # the callers refuse it as a link.
        "loop1/x": "loop1/x",
        "self": "self",
        "real/../loop2": "loop2",
    }
    for given, expected in cases.items():
        path = f"{base}/{given}" if given else str(base)
        wanted = f"{base}/{expected}" if expected else str(base)
        assert FS.real_path(path) == wanted, given
        assert os.path.realpath(path) == wanted, given
    assert FS.real_path("/") == "/" and FS.real_path("/..") == "/"
    previous = os.getcwd()
    os.chdir(base)
    try:
        assert FS.real_path("link/f") == f"{base}/out/f"
    finally:
        os.chdir(previous)
    assert FS.real_path("a\0b") == "/"


@pytest.mark.req("PK-CLI-045", "PK-STORE-013")
@pytest.mark.parametrize("number", [errno.ENOENT, errno.EINVAL, errno.EACCES])
def test_real_path_of_a_link_that_cannot_be_read_is_outside(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, number: int
) -> None:
    """A component that was a link and whose target cannot be read is
    never taken for a directory of that name: the answer is ``/`` on
    every interpreter (3.13 and 3.14 answer the unresolved path)."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (tmp_path / "context").symlink_to(outside)
    calls = []

    def failing(path, *args, **kwargs):
        calls.append(path)
        raise OSError(number, os.strerror(number), path)

    monkeypatch.setattr(os, "readlink", failing)
    assert FS.real_path(str(tmp_path / "context/standards/a.json")) == "/"
    assert len(calls) == 8  # resolved again, a bounded number of times


@pytest.mark.req("PK-STORE-013")
@pytest.mark.skipif(os.geteuid() == 0, reason="needs an unprivileged user")
def test_real_path_keeps_a_component_it_cannot_examine(tmp_path: Path) -> None:
    """A component below a directory that cannot be searched is kept
    as it is named, as on every interpreter; nothing below it can be
    opened either."""
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "in").symlink_to(tmp_path)
    locked.chmod(0)
    try:
        assert FS.real_path(f"{locked}/in/f") == f"{locked}/in/f"
    finally:
        locked.chmod(0o755)


def _tree(base: Path) -> Path:
    """root/content/{a.json, sub/b.json, links}, root/other.json, and
    outside/secret.json next to the root."""
    root = base / "root"
    (root / "content/sub").mkdir(parents=True)
    (root / "content/a.json").write_text("a")
    (root / "content/sub/b.json").write_text("b")
    (root / "other.json").write_text("other")
    (base / "outside").mkdir()
    (base / "outside/secret.json").write_text("SECRET")
    (root / "content/rel.json").symlink_to("sub/b.json")
    (root / "content/abs.json").symlink_to(root / "content/a.json")
    (root / "content/chain.json").symlink_to("rel.json")
    (root / "content/up.json").symlink_to("../other.json")
    (root / "content/out.json").symlink_to(base / "outside/secret.json")
    (root / "content/far.json").symlink_to("../../outside/secret.json")
    (root / "content/loop.json").symlink_to("loop.json")
    (root / "content/dir").symlink_to("sub")
    (root / "content/linked").symlink_to(base / "outside")
    os.mkfifo(root / "content/pipe")
    return root


@pytest.mark.req("PK-STORE-013")
def test_v201_a_rooted_read_follows_links_only_inside_its_boundary(
    tmp_path: Path,
) -> None:
    """The contract allows a link whose target is a regular file
    inside the root; the walk resolves it itself, never by path."""
    root = _tree(Path(os.path.realpath(tmp_path)))
    content = f"{root}/content"

    def read(name: str, within: str | None = content) -> bytes:
        return FS.read_bytes(
            f"{content}/{name}", 100, root=str(root), within=within
        )

    assert read("a.json") == b"a"
    assert read("sub/b.json") == b"b"
    assert read("rel.json") == b"b"
    assert read("abs.json") == b"a"
    assert read("chain.json") == b"b"
    assert read("dir/b.json") == b"b"
    assert read("up.json", within=None) == b"other"
    for name in ("up.json", "out.json", "far.json", "linked/secret.json"):
        with pytest.raises(LinkRefused):
            read(name)
    for name in ("out.json", "far.json", "linked/secret.json"):
        with pytest.raises(LinkRefused):
            read(name, within=None)
    with pytest.raises(LinkRefused):
        read("loop.json")
    with pytest.raises(NotRegularFile):
        read("pipe")  # never blocks on the FIFO
    with pytest.raises(NotRegularFile):
        read("sub")
    with pytest.raises(FileNotFoundError):
        read("missing.json")
    with pytest.raises(OSError):
        read("a.json/x")
    with pytest.raises(LinkRefused):
        FS.read_bytes(f"{tmp_path}/outside/secret.json", 100, root=str(root))


@pytest.mark.req("PK-STORE-013")
def test_v201_rooted_reads_that_follow_no_link(tmp_path: Path) -> None:
    root = _tree(Path(os.path.realpath(tmp_path)))
    content = f"{root}/content"
    assert FS.read_regular(f"{content}/sub/b.json", 9, root=str(root)) == b"b"
    for name in ("rel.json", "dir/b.json", "out.json"):
        with pytest.raises(LinkRefused):
            FS.read_regular(f"{content}/{name}", 9, root=str(root))
    # Without a root only the last component is not followed.
    assert FS.read_regular(f"{content}/dir/b.json", 9) == b"b"
    with pytest.raises(LinkRefused):
        FS.read_regular(f"{content}/rel.json", 9)
    with pytest.raises(NotRegularFile):
        FS.read_regular(f"{content}/pipe", 9, root=str(root))
    assert FS.list_dir(f"{content}/sub", root=str(root)) == ["b.json"]
    for name in ("dir", "linked"):
        with pytest.raises(OSError):
            FS.list_dir(f"{content}/{name}", root=str(root))
    assert "a.json" in FS.list_dir(content, root=str(root))


@pytest.mark.req("PK-STORE-013", "PK-SEC-001")
@pytest.mark.parametrize(
    "ancestor", ["content", "content/sub", "content/sub/b.json"]
)
@pytest.mark.parametrize("hold", [None, 1, 2])
def test_v201_a_rooted_read_under_a_swap_at_every_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ancestor: str, hold
) -> None:
    """The ancestor is replaced by a link to a copy outside the root
    with other content before each system call of the read in turn,
    and optionally put back: the read returns the real bytes or
    fails; it never returns the outside copy."""
    from fakes.swap import LINK, Swapper

    base = Path(os.path.realpath(tmp_path))
    root = base / "root"
    (root / "content/sub").mkdir(parents=True)
    (root / "content/sub/b.json").write_text("inside")
    outside = base / "outside"
    swapper = Swapper(monkeypatch, root, ancestor, outside, LINK)
    path = f"{root}/content/sub/b.json"
    swapper.arm(None)
    assert FS.read_bytes(path, 99, root=str(root), within=f"{root}/content")
    total = swapper.count
    assert total >= 3
    seen = set()
    for at in range(1, total + 1):
        swapper.arm(None)
        swapper.mirror()
        for found in [outside, *outside.rglob("*")]:
            if found.is_file():
                found.write_text("OUTSIDE")
        swapper.arm(at, hold)
        for reader in ("bytes", "regular", "list"):
            try:
                if reader == "bytes":
                    data = FS.read_bytes(
                        path, 99, root=str(root), within=f"{root}/content"
                    )
                elif reader == "regular":
                    data = FS.read_regular(path, 99, root=str(root))
                else:
                    data = " ".join(
                        FS.list_dir(f"{root}/content/sub", root=str(root))
                    ).encode()
                seen.add(data)
            except OSError as error:
                seen.add(type(error).__name__)
        swapper.arm(None)
        swapper.restore()
    assert b"OUTSIDE" not in seen
