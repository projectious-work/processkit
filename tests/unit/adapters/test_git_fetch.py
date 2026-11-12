"""The hardened Git adapter against real local repositories
(PK-INH-034, -035, -038; PK-SEC-003, -015, -028; plan section 4.4;
review F-01, F-02, F-03, F-16). No network is used."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
from pathlib import Path

import pytest

from fakes.gitrepo import git
from processkit.adapters import git_fetch
from processkit.adapters.git_fetch import GitFetcher
from processkit.core.inheritance import refs
from processkit.core.inheritance.digest import HashedStream, content_digest
from processkit.core.ports import (
    MISSING,
    UNREACHABLE,
    FetchFailure,
    TreeEntry,
)

REAL_GIT = shutil.which("git")
MARKER = "pk-marker"


def make_source(base: Path, name: str = "company", fmt: str = "sha1") -> Path:
    root = base / name
    root.mkdir()
    git(root, "init", "-q", "-b", "main", f"--object-format={fmt}")
    (root / "context").mkdir()
    (root / "context" / "a.json").write_text("{}\n", encoding="utf-8")
    (root / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(root / "run.sh", 0o755)
    os.symlink("context/a.json", root / "link")
    (root / "--upload-pack=x").write_text("option\n", encoding="utf-8")
    (root / "new\nline.md").write_text("n\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")
    return root


def head(root: Path, rev: str = "HEAD") -> str:
    return git(root, "rev-parse", rev).strip()


def independent_digest(root: Path, commit: str) -> str:
    """``git ls-tree -r`` and the blob bytes, by ``content_digest``."""
    import subprocess

    out = subprocess.run(
        ["git", "ls-tree", "-r", "-z", commit],
        cwd=root,
        check=True,
        capture_output=True,
    ).stdout
    lines = []
    kinds = {
        b"100644": b"file",
        b"100755": b"executable",
        b"120000": b"symlink",
    }
    for row in out.split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, _type, oid = meta.split(b" ")
        if mode == b"160000":
            continue
        blob = subprocess.run(
            ["git", "cat-file", "blob", oid.decode()],
            cwd=root,
            check=True,
            capture_output=True,
        ).stdout
        digest = hashlib.sha256(blob).hexdigest().encode()
        lines.append(
            (path, path + b"\0" + kinds[mode] + b"\0" + digest + b"\n")
        )
    manifest = b"".join(line for _, line in sorted(lines))
    return "sha256:" + hashlib.sha256(manifest).hexdigest()


def exported(fetcher: GitFetcher, source: str, commit: str):
    entries, contents = [], {}
    with fetcher.export(source, commit) as blobs:
        for path, kind, size, chunks in blobs:
            stream = HashedStream(chunks)
            contents[path] = b"".join(stream)
            assert stream.size == size
            entries.append(TreeEntry(path, kind, stream.sha256, size))
    return entries, contents


@pytest.fixture()
def serving(repo: Path) -> Path:
    return repo


def recorder(base: Path, body: str | None = None) -> tuple[Path, Path]:
    """A ``git`` on ``PATH`` that records every argument vector and
    environment, then runs the real program (or ``body``)."""
    bin_dir = base / "bin"
    bin_dir.mkdir()
    log = base / "git-calls.jsonl"
    script = bin_dir / "git"
    run = body or f"os.execv({REAL_GIT!r}, [{REAL_GIT!r}, *sys.argv[1:]])"
    script.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        f"with open({str(log)!r}, 'a') as handle:\n"
        "    handle.write(json.dumps({'argv': sys.argv[1:],"
        " 'env': dict(os.environ), 'cwd': os.getcwd(),"
        " 'real': {a: os.path.realpath(a.split('=', 1)[1])"
        " for a in sys.argv[1:] if '=/' in a}}) + '\\n')\n"
        f"{run}\n",
        encoding="utf-8",
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return bin_dir, log


def calls(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text().splitlines()]


def leftovers(serving: Path) -> list[Path]:
    """What a run left in the cache: nothing, not even a directory it
    created itself (verification round 1, F-05)."""
    root = serving / ".processkit"
    return sorted(root.rglob("*")) if root.exists() else []


def tmp_dir(serving: Path) -> Path:
    return serving / ".processkit" / "upstreams" / "v1" / "tmp"


@pytest.mark.req("PK-INH-038", "PK-INH-036")
@pytest.mark.parametrize("fmt", ["sha1", "sha256"])
def test_export_gives_the_independently_computed_digest(
    git_env: Path, serving: Path, fmt: str
) -> None:
    source = make_source(git_env, fmt=fmt)
    commit = head(source)
    assert len(commit) == (40 if fmt == "sha1" else 64)
    fetcher = GitFetcher(str(serving))
    fetcher.probe()
    entries, contents = exported(fetcher, str(source), commit)
    assert content_digest(entries) == independent_digest(source, commit)
    kinds = {e.path: e.type for e in entries}
    assert kinds[b"run.sh"] == "executable"
    assert kinds[b"link"] == "symlink"
    assert contents[b"link"] == b"context/a.json"
    assert contents[b"--upload-pack=x"] == b"option\n"
    assert contents[b"new\nline.md"] == b"n\n"
    assert leftovers(serving) == []


@pytest.mark.req("PK-INH-035")
def test_refs_resolve_in_the_specified_order(
    git_env: Path, serving: Path
) -> None:
    source = make_source(git_env)
    first = head(source)
    git(source, "tag", "v1")
    git(source, "tag", "-a", "v2", "-m", "annotated")
    (source / "more.md").write_text("m\n", encoding="utf-8")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "two")
    second = head(source)
    git(source, "branch", "v1")  # a branch named like the tag
    git(source, "branch", "release")
    fetcher = GitFetcher(str(serving))

    def resolve(ref: str) -> str | None:
        listed = fetcher.list_refs(str(source), refs.wanted(ref))
        return refs.resolve(ref, listed)

    assert resolve("v1") == first  # the tag wins over the branch
    assert resolve("v2") == first  # peeled to the commit
    assert resolve("refs/heads/v1") == second
    assert resolve("release") == second
    assert resolve("main") == second
    assert resolve("nothing") is None
    assert resolve(first) == first
    assert fetcher.list_refs(str(source), ["--upload-pack=x", "main"]) == {}
    for commit in (first, second):
        entries, _ = exported(fetcher, str(source), commit)
        assert content_digest(entries) == independent_digest(source, commit)


@pytest.mark.req("PK-INH-004")
def test_missing_and_unreachable_are_told_apart(
    git_env: Path, serving: Path
) -> None:
    source = make_source(git_env)
    fetcher = GitFetcher(str(serving))
    with pytest.raises(FetchFailure) as caught:
        with fetcher.export(str(source), "0" * 40):
            pass
    assert caught.value.kind == MISSING
    for bad in (str(git_env / "absent"), str(git_env / "home")):
        with pytest.raises(FetchFailure) as caught:
            fetcher.list_refs(bad, ["refs/heads/main"])
        assert caught.value.kind == UNREACHABLE
        with pytest.raises(FetchFailure) as caught:
            with fetcher.export(bad, head(source)):
                pass
        assert caught.value.kind == UNREACHABLE
    assert leftovers(serving) == []


@pytest.mark.req("PK-INH-036")
def test_a_commit_that_no_ref_reaches_directly_is_still_fetched(
    git_env: Path, serving: Path
) -> None:
    """An older commit of a branch: by ID, or through the fallback."""
    source = make_source(git_env)
    old = head(source)
    (source / "more.md").write_text("m\n", encoding="utf-8")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "two")
    entries, _ = exported(GitFetcher(str(serving)), str(source), old)
    assert content_digest(entries) == independent_digest(source, old)


@pytest.mark.req("PK-SEC-003", "PK-SEC-001")
def test_nothing_of_an_upstream_runs(git_env: Path, serving: Path) -> None:
    source = make_source(git_env)
    marker = git_env / MARKER
    hook = f"#!/bin/sh\ntouch {marker}\n"
    hooks = source / ".git" / "hooks"
    hooks.mkdir(exist_ok=True)
    for name in ("pre-upload-pack", "post-checkout", "reference-transaction"):
        (hooks / name).write_text(hook, encoding="utf-8")
        os.chmod(hooks / name, 0o755)
    (source / ".gitattributes").write_text("* filter=evil\n", encoding="utf-8")
    (source / ".gitmodules").write_text(
        '[submodule "sub"]\n\tpath = sub\n\turl = /nonexistent/sub\n',
        encoding="utf-8",
    )
    git(source, "add", "-A")
    git(
        source,
        "update-index",
        "--add",
        "--cacheinfo",
        f"160000,{'1' * 40},sub",
    )
    git(source, "commit", "-q", "-m", "evil")
    git(source, "config", "core.fsmonitor", f"touch {marker}")
    git(source, "config", "filter.evil.clean", f"touch {marker}")
    git(source, "config", "filter.evil.smudge", f"touch {marker}")
    marker.unlink(missing_ok=True)
    commit = head(source)
    entries, contents = exported(GitFetcher(str(serving)), str(source), commit)
    assert not marker.exists()
    assert b"sub" not in {e.path for e in entries}
    assert contents[b".gitmodules"].startswith(b"[submodule")
    assert content_digest(entries) == independent_digest(source, commit)


@pytest.mark.req("PK-SEC-015", "PK-SEC-028", "PK-INH-034", "PK-SEC-003")
def test_every_argument_vector_is_a_row_of_the_command_table(
    git_env: Path, serving: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = make_source(git_env)
    bin_dir, log = recorder(git_env)
    environ = dict(os.environ)
    environ["PATH"] = f"{bin_dir}{os.pathsep}{environ['PATH']}"
    environ.update(
        GIT_DIR=str(serving / ".git"),
        GIT_WORK_TREE=str(serving),
        GIT_TRACE="1",
        GIT_TRACE_PACKET="1",
        GIT_EXTERNAL_DIFF="false",
        GIT_DEFAULT_HASH="sha256",
        PROCESSKIT_ROOT="/x",
        USER_TOKEN="kept-for-the-user",
    )
    fetcher = GitFetcher(str(serving), environ=environ)
    fetcher.probe()
    commit = head(source)
    fetcher.list_refs(str(source), ["refs/tags/main", "refs/heads/main"])
    exported(fetcher, str(source), commit)
    recorded = calls(log)
    commands = []
    for call in recorded:
        argv = call["argv"]
        fixed = []
        while argv and argv[0] == "-c":
            fixed.append(argv[1])
            argv = argv[2:]
        # Git is given descriptor paths of this process; in the child
        # they lead to the private directory (V1-01).
        assert fixed[0].startswith(f"core.hooksPath=/proc/{os.getpid()}/fd/")
        hooks = Path(call["real"][fixed[0]])
        assert tuple(fixed[1:]) == git_fetch.FIXED_CONFIGURATION
        if argv[0].startswith("--git-dir="):
            assert argv[0].startswith(f"--git-dir=/proc/{os.getpid()}/fd/")
            git_dir = Path(call["real"][argv[0]])
            assert git_dir.parent == hooks.parent
            assert git_dir.name == "repo.git"
            argv = argv[1:]
        assert hooks.parent.parent == tmp_dir(serving)
        assert hooks.name == "hooks" and hooks.parent.name.startswith("git-")
        cwd = Path(call["cwd"])
        assert cwd.parent == hooks.parent and cwd.name == "work"
        commands.append(argv)
        env = call["env"]
        for name in (
            git_fetch.REMOVED
            - set(git_fetch.FIXED_ENVIRONMENT)
            - {"GIT_CEILING_DIRECTORIES"}
        ):
            assert name not in env, name
        assert not any(n.startswith(("GIT_TRACE", "PROCESSKIT_")) for n in env)
        for name, value in git_fetch.FIXED_ENVIRONMENT.items():
            assert env[name] == value
        assert env["GIT_CEILING_DIRECTORIES"] == str(tmp_dir(serving))
        assert env["USER_TOKEN"] == "kept-for-the-user"
        added = set(env) - set(environ)
        assert added <= {
            "GIT_TERMINAL_PROMPT",
            "GIT_OPTIONAL_LOCKS",
            "GIT_ALLOW_PROTOCOL",
            "GIT_NO_LAZY_FETCH",
            "GIT_DISCOVERY_ACROSS_FILESYSTEM",
            "GIT_CEILING_DIRECTORIES",
            "LC_ALL",
        }, added
    names = [argv[0] for argv in commands]
    # No ``init``: processkit lays out the private repository itself,
    # by descriptor (V1-01).
    assert names == [
        "version",
        "ls-remote",
        "fetch",
        "rev-parse",
        "ls-tree",
        "cat-file",
    ]
    by_name = dict(zip(names, commands, strict=True))
    assert by_name["ls-remote"] == [
        "ls-remote",
        "--",
        str(source),
        "refs/tags/main",
        "refs/heads/main",
        "refs/tags/main^{}",
        "refs/heads/main^{}",
    ]
    assert by_name["fetch"] == [
        *git_fetch.FETCH_OPTIONS,
        "--depth=1",
        "--",
        str(source),
        commit,
    ]
    assert by_name["rev-parse"] == [
        "rev-parse",
        "--verify",
        "--quiet",
        "--end-of-options",
        commit + "^{commit}",
    ]
    assert by_name["ls-tree"] == [
        "ls-tree",
        "-r",
        "-z",
        "--full-tree",
        "--end-of-options",
        commit,
    ]
    assert by_name["cat-file"] == ["cat-file", "--batch"]
    text = json.dumps([c["argv"] for c in recorded])
    assert "credential" not in text and "@" not in text.replace("^{", "")


@pytest.mark.req("PK-INH-021", "PK-PROD-026", "PK-SEC-003")
def test_the_serving_repository_is_neither_read_nor_changed(
    git_env: Path, serving: Path
) -> None:
    """Review F-02: no discovery of the serving repository."""
    source = make_source(git_env)
    other = make_source(git_env, "other")
    (other / "only-other.md").write_text("o\n", encoding="utf-8")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "other")
    marker = git_env / MARKER
    git(serving, "config", "core.sshCommand", f"touch {marker}")
    git(serving, "config", f"url.{other}.insteadOf", str(source))
    (serving / ".git" / "hooks").mkdir(exist_ok=True)
    hook = serving / ".git" / "hooks" / "reference-transaction"
    hook.write_text(f"#!/bin/sh\ntouch {marker}\n", encoding="utf-8")
    os.chmod(hook, 0o755)
    marker.unlink(missing_ok=True)

    def state() -> dict[str, bytes]:
        return {
            str(path.relative_to(serving)): path.read_bytes()
            for path in sorted((serving / ".git").rglob("*"))
            if path.is_file()
        }

    before = state()
    fetcher = GitFetcher(str(serving))
    commit = head(source)
    listed = fetcher.list_refs(str(source), ["refs/heads/main"])
    assert listed == {"refs/heads/main": commit}
    entries, contents = exported(fetcher, str(source), commit)
    assert b"only-other.md" not in contents
    assert state() == before
    assert not marker.exists()
    assert git(serving, "status", "--porcelain") == ""


@pytest.mark.req("PK-SEC-015", "PK-SEC-028", "PK-INH-034")
@pytest.mark.parametrize(
    "source",
    [
        "https://user:s3cret-token@127.0.0.1:1/x.git",
        "ssh://-oProxyCommand=touch pk-marker/x",
        "ext::sh -c 'touch pk-marker'",
        "http://127.0.0.1:1/x.git",
        "git://127.0.0.1:1/x.git",
        "relative/path",
        "--upload-pack=touch pk-marker",
        "/srv/x\n--upload-pack=y",
    ],
)
def test_a_source_that_is_not_accepted_starts_no_process(
    git_env: Path, serving: Path, source: str
) -> None:
    """Review F-01: the adapter refuses what the classifier rejects."""
    bin_dir, log = recorder(git_env)
    environ = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
    }
    fetcher = GitFetcher(str(serving), environ=environ)
    with pytest.raises(FetchFailure) as caught:
        fetcher.list_refs(source, ["refs/heads/main"])
    assert caught.value.reason == "source-not-accepted"
    with pytest.raises(FetchFailure):
        with fetcher.export(source, "a" * 40):
            pass
    with pytest.raises(FetchFailure):
        with fetcher.export(str(git_env), "--upload-pack=x"):
            pass
    assert calls(log) == []
    assert not tmp_dir(serving).exists() or not list(tmp_dir(serving).iterdir())


@pytest.mark.req("PK-SEC-003")
def test_a_slow_source_ends_at_the_time_limit(
    git_env: Path, serving: Path
) -> None:
    """I-36: the group is killed and the private directory is gone."""
    body = (
        "if 'ls-remote' in sys.argv:\n"
        "    import time\n"
        "    time.sleep(60)\n"
        f"os.execv({REAL_GIT!r}, [{REAL_GIT!r}, *sys.argv[1:]])"
    )
    bin_dir, log = recorder(git_env, body)
    environ = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
    }
    fetcher = GitFetcher(str(serving), environ=environ, seconds={"list": 0.3})
    with pytest.raises(FetchFailure) as caught:
        fetcher.list_refs(str(git_env / "x"), ["refs/heads/main"])
    assert (caught.value.kind, caught.value.reason) == (UNREACHABLE, "timeout")
    assert leftovers(serving) == []
    stopped = GitFetcher(
        str(serving), environ=environ, interrupted=lambda: True
    )
    with pytest.raises(FetchFailure) as caught:
        stopped.list_refs(str(git_env / "x"), ["refs/heads/main"])
    assert caught.value.reason == "interrupted"
    assert leftovers(serving) == []


@pytest.mark.req("PK-SEC-003")
def test_an_unsupported_or_missing_git_is_reported(
    git_env: Path, serving: Path
) -> None:
    """Review F-03: the floor is probed; stand-ins report versions."""
    body = (
        "print('git version 2.30.2') if 'version' in sys.argv else sys.exit(0)"
    )
    bin_dir, _ = recorder(git_env, body)
    old = GitFetcher(str(serving), environ={"PATH": str(bin_dir)})
    with pytest.raises(FetchFailure) as caught:
        old.probe()
    assert (caught.value.kind, caught.value.reason) == (
        UNREACHABLE,
        "git-version",
    )
    none = GitFetcher(str(serving), environ={"PATH": str(git_env / "nowhere")})
    with pytest.raises(FetchFailure) as caught:
        none.probe()
    assert caught.value.reason == "git-missing"
    GitFetcher(str(serving)).probe()
    assert git_fetch.MINIMUM_GIT >= (2, 45, 1)


@pytest.mark.req("PK-OUT-004", "PK-SEC-028")
def test_output_of_git_reaches_only_the_debug_callback(
    git_env: Path, serving: Path
) -> None:
    seen: list[str] = []
    fetcher = GitFetcher(str(serving), debug=seen.append)
    with pytest.raises(FetchFailure) as caught:
        fetcher.list_refs(str(git_env / "absent-marker"), ["refs/heads/main"])
    assert "absent-marker" not in str(caught.value) + caught.value.reason
    assert any("absent-marker" in text for text in seen)
    assert all(len(text) <= git_fetch.DEBUG_BYTES for text in seen)
