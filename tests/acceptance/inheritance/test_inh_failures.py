"""Missing, unreachable, and tampered upstreams (inheritance@v1 journey
6), the content digest, and ref resolution."""

from __future__ import annotations

import os
import shutil
import subprocess

import helpers_inheritance as hi
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

MISSING = "inheritance.upstream-missing"
UNREACHABLE = "inheritance.upstream-unreachable"
MISMATCH = "inheritance.digest-mismatch"
OTHER_DIGEST = "sha256:" + "ab" * 32


@pytest.fixture
def w(cli, git, tmp_path):
    return hi.world(cli, git, tmp_path)


def served_from(cli, repo) -> dict[str, str]:
    """Commit of the origin of every inherited Standard served."""
    result = cli("get", "Standard", "-o", "json", cwd=repo)
    data = h2.envelope(result)["data"] or {"items": []}
    return {e["ref"]["name"]: e["status"]["provenance"]["origin"]["commit"]
            for e in data["items"]
            if e["status"]["provenance"]["origin"]["upstream"]}


# --- journey 6 -------------------------------------------------------------

@pytest.mark.req("inheritance/J6", "PK-INH-004", "PK-INH-002",
                 "PK-INH-035", "PK-INH-037", "PK-INH-038", "PK-INH-039",
                 "PK-INH-054", "PK-CLI-005", "PK-TEST-003")
def test_journey_6_missing_unreachable_and_tampered_upstreams(
        cli, git, w, tmp_path):
    pay, platform = w.payments, w.platform
    main = hi.head(git, platform)
    v1 = hi.head(git, w.company, "v1.0.0")
    locked = hi.lock_bytes(pay)
    truth = {"api-design": main, "release-notes": main,
             "secure-coding": v1, "code-review": v1}

    # 1: a ref that does not exist.
    hi.set_tables(pay, hi.upstream("platform", platform, "no-such-ref"))
    result = hi.run_fetch(cli, pay)
    found = hi.fails(result, MISSING, hi.ENVIRONMENT, names="platform")
    assert found["evidence"]["ref"] == "no-such-ref", found
    assert found["scope"] == "upstream", found
    data = hi.fetch_data(result)
    assert data["refs"] == [{"upstream": "platform",
                             "source": str(platform),
                             "ref": "no-such-ref", "commit": None}]
    assert {(c["commit"], c["result"]) for c in data["commits"]} == {
        (main, "present"), (v1, "present")}
    hi.not_fetched(hi.run_lock(cli, pay), "platform")
    assert hi.lock_bytes(pay) == locked
    assert served_from(cli, pay) == truth

    # 2: a source that does not exist.
    gone = tmp_path / "does-not-exist"
    hi.set_tables(pay, hi.upstream("platform", gone, "main"))
    result = hi.run_fetch(cli, pay)
    found = hi.fails(result, UNREACHABLE, hi.ENVIRONMENT,
                     names="platform")
    assert found["scope"] == "upstream", found
    assert hi.fetch_data(result)["refs"][0]["commit"] is None
    hi.not_fetched(hi.run_lock(cli, pay), "platform")
    assert hi.lock_bytes(pay) == locked
    assert served_from(cli, pay) == truth

    # 3: the lock names another digest than the content has.
    hi.set_tables(pay, hi.upstream("platform", platform, "main"))
    real = hi.entries(pay)["platform"]["digest"]

    def tamper(doc):
        assert doc["upstreams"][0]["name"] == "platform"
        doc["upstreams"][0]["digest"] = OTHER_DIGEST
    hi.edit_lock(pay, tamper)
    git.commit_all(pay, "tampered lock")
    tampered = hi.lock_bytes(pay)
    shutil.rmtree(pay / hi.CACHE)
    result = hi.run_fetch(cli, pay)
    found = hi.fails(result, MISMATCH, hi.ENVIRONMENT, names="platform")
    assert found["evidence"]["expected"] == OTHER_DIGEST, found
    assert found["evidence"]["actual"] == real, found
    assert found["scope"] == "upstream", found
    by_commit = {c["commit"]: c["result"]
                 for c in hi.fetch_data(result)["commits"]}
    assert by_commit[main] == "failed"
    assert by_commit[v1] == "fetched"  # verified commits are kept
    hi.not_fetched(cli("get", "Standard", "-o", "json", cwd=pay),
                   "platform")
    assert served_from(cli, pay) == {}
    assert hi.lock_bytes(pay) == tampered

    # 4: with the true digest, fetch succeeds; the digest equals an
    # independent computation.
    (pay / hi.LOCK).write_bytes(locked)
    git.commit_all(pay, "restore lock")
    hi.fetch(cli, pay)
    assert real == hi.content_digest(git, platform, main)
    assert hi.entries(pay)["platform/company"]["digest"] == (
        hi.content_digest(git, w.company, v1))

    # 5: the lock never changed, and only locked revisions are served.
    assert hi.lock_bytes(pay) == locked
    assert served_from(cli, pay) == truth
    hi.passes(hi.validate(cli, pay))


@pytest.mark.req("PK-INH-004", "PK-INH-037", "PK-INH-054", "PK-INH-002")
def test_cached_commit_is_not_used_for_another_digest(cli, git, w):
    """PK-INH-037: a cached commit is used only for a lock entry whose
    digest equals the digest computed when it was stored; lock reports
    the mismatch and does not write (interfaces.yaml lock
    cached_digest_mismatch)."""
    pay = w.payments

    def tamper(doc):
        doc["upstreams"][0]["digest"] = OTHER_DIGEST
    hi.edit_lock(pay, tamper)
    git.commit_all(pay, "tampered lock")
    tampered = hi.lock_bytes(pay)

    result = hi.run_lock(cli, pay)
    found = hi.fails(result, MISMATCH, hi.ENVIRONMENT, names="platform")
    assert found["evidence"]["expected"] == OTHER_DIGEST, found
    assert hi.lock_bytes(pay) == tampered

    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    env = h2.envelope(listed)
    assert listed.returncode == 3, h1.describe_run(listed)
    assert {MISMATCH, hi.NOT_FETCHED} & set(h2.codes(env))
    assert "api-design" not in served_from(cli, pay)


@pytest.mark.req("PK-INH-039", "PK-INH-004", "PK-INH-036")
def test_fetch_tries_every_upstream_and_reports_each_failure(
        cli, git, tmp_path):
    company = hi.company_repo(cli, git, tmp_path)
    good = hi.governing(cli, git, tmp_path / "good", hi.std("good-rule"))
    repo = hi.project(
        cli, git, tmp_path / "project",
        hi.upstream("alpha", company, "no-such-tag"),
        hi.upstream("beta", tmp_path / "nowhere", "main"),
        hi.upstream("good", good, "main"))
    files = h1.repo_files(repo)
    result = hi.run_fetch(cli, repo)
    env = h2.envelope(result, command="fetch", rc=3)
    errors = [d for d in env["diagnostics"] if d["severity"] == "error"]
    assert sorted(d["code"] for d in errors) == [MISSING, UNREACHABLE]
    assert hi.fails(result, MISSING, hi.ENVIRONMENT, names="alpha")
    assert hi.fails(result, UNREACHABLE, hi.ENVIRONMENT, names="beta")
    data = hi.fetch_data(result)
    head = hi.head(git, good)
    assert [(r["upstream"], r["commit"]) for r in data["refs"]] == [
        ("alpha", None), ("beta", None), ("good", head)]
    assert [c for c in data["commits"] if c["result"] == "fetched"] == [
        {"source": str(good), "commit": head, "for": ["good"],
         "result": "fetched"}]
    assert h1.repo_files(repo) == files
    # What was fetched is kept: after the bad declarations are removed,
    # lock resolves from the cache without another fetch.
    hi.set_tables(repo, hi.upstream("good", good, "main"))
    with hi.unreachable(good):
        hi.lock(cli, repo)
    assert hi.entries(repo)["good"]["commit"] == head


@pytest.mark.req("PK-INH-004", "PK-INH-002", "PK-INH-021",
                 "PK-TEST-003")
def test_moved_upstream_ref_never_replaces_the_locked_revision(
        cli, git, w):
    """PK-INH-004: no upstream is silently replaced by another revision,
    also after a fetch that stored a newer commit."""
    pay, platform = w.payments, w.platform
    main = hi.head(git, platform)
    hi.write(platform, hi.api_design("2.1.0"), hi.std("observability"))
    newer = hi.commit(git, platform, "newer main")
    hi.fetch(cli, pay)
    served = served_from(cli, pay)
    assert served["api-design"] == main != newer
    assert "observability" not in served
    assert hi.item(cli, pay, "Standard", "api-design")["spec"][
        "version"] == "2.0.0"
    hi.passes(hi.validate(cli, pay))


# --- content digest (PK-INH-038) -------------------------------------------

@pytest.mark.req("PK-INH-038", "PK-INH-037", "PK-INH-002")
def test_digest_covers_files_executables_and_symlinks(
        cli, git, tmp_path):
    upstream = hi.governing(cli, git, tmp_path / "upstream",
                            hi.std("digest-rule"))
    tools = upstream / "tools"
    tools.mkdir()
    script = tools / "run.sh"
    script.write_text("#!/bin/sh\necho synthetic\n", encoding="utf-8")
    script.chmod(0o755)
    (tools / "blob.bin").write_bytes(bytes(range(256)) * 4)
    (tools / "empty").write_bytes(b"")
    (upstream / "docs" / "unterlagen").mkdir(parents=True)
    (upstream / "docs" / "unterlagen" / "übersicht.md").write_text(
        "# Übersicht\r\nCRLF stays as it is.\r\n", encoding="utf-8")
    os.symlink("unterlagen/übersicht.md",
               upstream / "docs" / "overview.md")
    commit_id = hi.commit(git, upstream, "files of every type")
    kinds = git("ls-tree", "-r", commit_id, cwd=upstream)
    assert "100755" in kinds and "120000" in kinds

    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("upstream", upstream, "main"))
    hi.fetch_lock(cli, git, repo)
    entry = hi.entries(repo)["upstream"]
    assert entry["commit"] == commit_id
    assert entry["digest"] == hi.content_digest(git, upstream, commit_id)
    hi.passes(hi.validate(cli, repo))

    # Any content change changes the digest; the mode alone does too.
    script.chmod(0o644)
    changed = hi.commit(git, upstream, "mode change")
    hi.fetch(cli, repo)
    hi.lock(cli, repo, "--update")
    entry = hi.entries(repo)["upstream"]
    assert entry["commit"] == changed
    assert entry["digest"] == hi.content_digest(git, upstream, changed)
    assert entry["digest"] != hi.content_digest(git, upstream, commit_id)


@pytest.mark.req("PK-INH-038", "PK-INH-040")
def test_digest_does_not_depend_on_the_git_object_format(
        cli, git, tmp_path):
    sha1 = hi.governing(cli, git, tmp_path / "sha1", hi.std("same-rule"))
    sha256 = tmp_path / "sha256"
    sha256.mkdir()
    try:
        git("init", "-q", "-b", "main", "--object-format=sha256",
            cwd=sha256)
    except subprocess.CalledProcessError:
        pytest.skip("this git cannot create SHA-256 repositories")
    for path, data in h1.repo_files(sha1).items():
        h1.write_text(sha256 / path, "").write_bytes(data)
    commit_256 = hi.commit(git, sha256, "same tree")
    commit_1 = hi.head(git, sha1)
    assert len(commit_256) == 64 and len(commit_1) == 40
    assert hi.content_digest(git, sha256, commit_256) == (
        hi.content_digest(git, sha1, commit_1))

    locked = {}
    for name, source in (("one", sha1), ("two", sha256)):
        repo = hi.project(cli, git, tmp_path / f"project-{name}",
                          hi.upstream("upstream", source, "main"))
        hi.fetch_lock(cli, git, repo)
        locked[name] = hi.entries(repo)["upstream"]
    assert locked["one"]["commit"] == commit_1
    assert locked["two"]["commit"] == commit_256
    assert locked["one"]["digest"] == locked["two"]["digest"]


# --- ref resolution (PK-INH-035) -------------------------------------------

@pytest.fixture
def refs(cli, git, tmp_path):
    """An upstream with a tag and a branch of one name at two commits,
    an annotated tag, and a branch named like no tag."""
    repo = hi.governing(cli, git, tmp_path / "upstream", hi.std("one"))
    first = hi.head(git, repo)
    hi.tag(git, repo, "release")                    # tag at `first`
    hi.tag(git, repo, "v-annotated", annotated=True)
    hi.write(repo, hi.std("two"))
    second = hi.commit(git, repo, "second")
    git("branch", "release", cwd=repo)              # branch at `second`
    git("branch", "only-branch", cwd=repo)
    hi.write(repo, hi.std("three"))
    third = hi.commit(git, repo, "third")
    return repo, {"first": first, "second": second, "third": third}


RESOLVED = [
    ("release", "first"),                 # refs/tags before refs/heads
    ("refs/heads/release", "second"),     # a full reference name
    ("refs/tags/release", "first"),
    ("v-annotated", "first"),             # peeled to the commit
    ("only-branch", "second"),
    ("main", "third"),
]


@pytest.mark.req("PK-INH-035", "PK-INH-036", "PK-INH-040")
@pytest.mark.parametrize("ref, commit_name", RESOLVED)
def test_ref_resolution_order(cli, git, tmp_path, refs, ref, commit_name):
    upstream, commits = refs
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("upstream", upstream, ref))
    data = hi.fetch(cli, repo)
    assert data["refs"] == [{"upstream": "upstream",
                             "source": str(upstream), "ref": ref,
                             "commit": commits[commit_name]}]
    hi.lock(cli, repo)
    entry = hi.entries(repo)["upstream"]
    assert (entry["ref"], entry["commit"]) == (ref, commits[commit_name])


@pytest.mark.req("PK-INH-035", "PK-INH-036")
def test_full_commit_id_is_a_ref(cli, git, tmp_path, refs):
    upstream, commits = refs
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("upstream", upstream, commits["second"]))
    data = hi.fetch(cli, repo)
    assert data["refs"][0]["commit"] == commits["second"]
    hi.lock(cli, repo)
    assert sorted(hi.listing(cli, repo)) == ["one", "two"]


@pytest.mark.req("PK-INH-035", "PK-INH-004", "PK-INH-054")
@pytest.mark.parametrize("form", ["abbreviated", "uppercase", "unknown",
                                  "unknown-commit", "refs-unknown"])
def test_ref_that_yields_no_commit_is_missing(
        cli, git, tmp_path, refs, form):
    upstream, commits = refs
    ref = {
        "abbreviated": commits["second"][:12],
        "uppercase": commits["second"].upper(),
        "unknown": "no-such-ref",
        "unknown-commit": "0123456789abcdef0123456789abcdef01234567",
        "refs-unknown": "refs/heads/no-such-branch",
    }[form]
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("upstream", upstream, ref))
    result = hi.run_fetch(cli, repo)
    found = hi.fails(result, MISSING, hi.ENVIRONMENT, names="upstream")
    evidence = found["evidence"]
    assert ref in (evidence.get("ref"), evidence.get("commit")), found
    assert hi.fetch_data(result)["refs"][0]["commit"] is None
    hi.not_fetched(hi.run_lock(cli, repo), "upstream")
    assert not (repo / hi.LOCK).exists()
