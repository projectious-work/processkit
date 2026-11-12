"""``fetch`` from an ``https`` source and from a source that needs
authentication (PK1-P8 FU-04; PK1-P4 plan amendments, "Open evidence
gaps"). A local TLS Git server stands in for the remote; no network is
used. ``ssh`` stays with the host handover."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from fakes.githttps import GitHttpsServer
from fakes.gitrepo import git
from fakes.identity import other_authority
from processkit.adapters import git_fetch
from processkit.adapters.git_fetch import GitFetcher
from processkit.core.inheritance import refs
from processkit.core.inheritance.digest import HashedStream, content_digest
from processkit.core.ports import UNREACHABLE, FetchFailure, TreeEntry

SECRET = "pk-test-password-7f3a"


def make_source(base: Path) -> Path:
    root = base / "company"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (root / "context").mkdir()
    (root / "context" / "a.json").write_text("{}\n", encoding="utf-8")
    (root / "run.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(root / "run.sh", 0o755)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")
    git(root, "tag", "v1")
    (root / "context" / "b.json").write_text("{}\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "two")
    return root


def exported(fetcher: GitFetcher, source: str, commit: str) -> list[TreeEntry]:
    entries = []
    with fetcher.export(source, commit) as blobs:
        for path, kind, size, chunks in blobs:
            stream = HashedStream(chunks)
            for _ in stream:
                pass
            entries.append(TreeEntry(path, kind, stream.sha256, size))
    return entries


def leftovers(serving: Path) -> list[Path]:
    root = serving / ".processkit"
    return sorted(root.rglob("*")) if root.exists() else []


@pytest.fixture()
def remote(git_env: Path):
    served = git_env / "served"
    served.mkdir()
    server = GitHttpsServer(served)
    yield server
    server.close()


def environment(**more: str) -> dict[str, str]:
    """The environment of the test process, as ``fetch`` would see it."""
    return {**os.environ, **more}


@pytest.mark.req("PK-INH-033", "PK-INH-034", "PK-INH-038", "PK-SEC-028")
def test_fu04_an_https_source_is_listed_and_exported(
    git_env: Path, repo: Path, remote: GitHttpsServer
) -> None:
    source = make_source(git_env)
    url = remote.publish(source, "company")
    first = git(source, "rev-parse", "v1").strip()
    second = git(source, "rev-parse", "HEAD").strip()
    fetcher = GitFetcher(
        str(repo), environ=environment(GIT_SSL_CAINFO=remote.ca_file)
    )
    fetcher.probe()
    assert (
        refs.resolve("v1", fetcher.list_refs(url, refs.wanted("v1"))) == first
    )
    listed = fetcher.list_refs(url, refs.wanted("main"))
    assert refs.resolve("main", listed) == second
    local = GitFetcher(str(repo))
    for commit in (first, second):
        over_https = exported(fetcher, url, commit)
        assert content_digest(over_https) == content_digest(
            exported(local, str(source), commit)
        )
    assert {e.path for e in exported(fetcher, url, second)} == {
        b"context/a.json",
        b"context/b.json",
        b"run.sh",
    }
    # The smart protocol was spoken, and a source that needs no
    # authentication got no credential.
    paths = {(method, path) for method, path, _, _ in remote.requests}
    assert ("GET", "/company.git/info/refs") in paths
    assert ("POST", "/company.git/git-upload-pack") in paths
    assert all(header is None for *_, header in remote.requests)
    assert leftovers(repo) == []


@pytest.mark.req("PK-INH-004", "PK-SEC-028")
def test_fu04_a_certificate_of_an_unknown_authority_is_unreachable(
    git_env: Path, repo: Path, remote: GitHttpsServer
) -> None:
    source = make_source(git_env)
    url = remote.publish(source, "company")
    commit = git(source, "rev-parse", "HEAD").strip()
    stranger = git_env / "stranger.pem"
    stranger.write_bytes(other_authority().pem)
    for extra in ({}, {"GIT_SSL_CAINFO": str(stranger)}):
        fetcher = GitFetcher(str(repo), environ=environment(**extra))
        with pytest.raises(FetchFailure) as caught:
            fetcher.list_refs(url, refs.wanted("main"))
        assert caught.value.kind == UNREACHABLE
        with pytest.raises(FetchFailure) as caught:
            with fetcher.export(url, commit):
                pass
        assert caught.value.kind == UNREACHABLE
    # The TLS handshake failed: no request reached the server.
    assert remote.requests == [] and leftovers(repo) == []


@pytest.mark.req("PK-INH-034", "PK-SEC-028", "PK-INH-004")
def test_fu04_an_authenticated_source_uses_only_the_credentials_of_git(
    git_env: Path, repo: Path
) -> None:
    served = git_env / "served"
    served.mkdir()
    remote = GitHttpsServer(served, credentials=("fetcher", SECRET))
    try:
        source = make_source(git_env)
        url = remote.publish(source, "company")
        commit = git(source, "rev-parse", "HEAD").strip()
        trusted = environment(GIT_SSL_CAINFO=remote.ca_file)
        # Without a credential configuration of the user: no prompt, no
        # credential, the source is unreachable.
        anonymous = GitFetcher(str(repo), environ=trusted)
        with pytest.raises(FetchFailure) as caught:
            anonymous.list_refs(url, refs.wanted("main"))
        assert caught.value.kind == UNREACHABLE
        assert remote.requests
        assert all(header is None for *_, header in remote.requests)
        # The user's own Git configuration names a credential helper.
        store = git_env / "home" / "git-credentials"
        store.write_text(
            f"https://fetcher:{SECRET}@127.0.0.1:{remote.port}\n",
            encoding="utf-8",
        )
        os.chmod(store, 0o600)
        subprocess.run(
            [
                "git",
                "config",
                "--global",
                "credential.helper",
                f"store --file={store}",
            ],
            check=True,
        )
        remote.requests.clear()
        seen: list[str] = []
        fetcher = GitFetcher(str(repo), environ=trusted, debug=seen.append)
        listed = fetcher.list_refs(url, refs.wanted("main"))
        assert refs.resolve("main", listed) == commit
        entries = exported(fetcher, url, commit)
        assert content_digest(entries) == content_digest(
            exported(GitFetcher(str(repo)), str(source), commit)
        )
        assert any(header for *_, header in remote.requests)
        # processkit itself holds no part of the credential: not in the
        # environment it gives Git, and not in what it reports.
        given = fetcher.environment(str(repo))
        added = set(given) - set(trusted)
        assert added <= {
            *git_fetch.FIXED_ENVIRONMENT,
            "GIT_CEILING_DIRECTORIES",
        }
        assert SECRET not in "".join(given.values())
        assert SECRET not in "".join(seen)
        assert leftovers(repo) == []
    finally:
        remote.close()
