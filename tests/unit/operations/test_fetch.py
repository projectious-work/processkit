"""``processkit fetch`` on fakes (PK-INH-004, -036, -037, -039;
PK-CLI-052; journeys 1, 6, 11; baseline N-05 to N-08; review F-01)."""

from __future__ import annotations

import contextlib
import json

import pytest

from fakes import FakeInterrupt
from fakes.context import make_context, services
from fakes.inheritance import (
    Project,
    Repo,
    company,
    fixture,
    platform,
    record_of,
)
from processkit.adapters import upstream_cache_fs as layout
from processkit.core.inheritance import lockfile
from processkit.core.inheritance.lockfile import LockEntry
from processkit.core.kernel.result import exit_code
from processkit.core.kernel.schemas import ID_BASE
from processkit.core.operations import fetch
from processkit.core.ports import FetchFailure

SCHEMA = ID_BASE + "inheritance/fetch-result.schema.json"
SECRET = "s3cret-token"


def run(project: Project, dry_run: str = "none", ctx=None):
    ctx = ctx or make_context(project.fs)
    done = fetch.run(
        ctx, fetch.FetchRequest(dry_run), project.fetcher, project.cache
    )
    if done.data is not None:
        errors = list(
            services().schemas.validator(SCHEMA).iter_errors(done.data)
        )
        assert not errors, errors
    return done


def fetcher_calls(project: Project) -> list[tuple[str, ...]]:
    return [call for call in project.fetcher.calls if call[0] == "export"]


def codes(done) -> list[str]:
    return [made.code for made in done.diagnostics]


def results(done) -> dict[str, str]:
    return {",".join(r["for"]): r["result"] for r in done.data["commits"]}


def unfetched() -> tuple[Project, Repo, Repo]:
    """Journey 1 step 3: declared, not locked, nothing in the cache."""
    base = company()
    middle = platform(base)
    project = Project()
    base.publish(project.fetcher)
    middle.publish(project.fetcher)
    project.configure(upstreams=[("platform", middle.source, "main")])
    return project, base, middle


@pytest.mark.req("PK-INH-036", "PK-INH-039", "PK-INH-004")
def test_journey_1_step_3_first_fetch_without_a_lock() -> None:
    project, base, middle = unfetched()
    before = dict(project.fs.files)
    done = run(project)
    assert codes(done) == [] and exit_code(done.diagnostics) == 0
    main = middle.resolve("main")
    assert done.data["refs"] == [
        {
            "upstream": "platform",
            "source": middle.source,
            "ref": "main",
            "commit": main,
        }
    ]
    assert done.data["commits"] == sorted(
        [
            {
                "source": base.source,
                "commit": base.resolve("v1.0.0"),
                "for": ["platform/company"],
                "result": "fetched",
            },
            {
                "source": middle.source,
                "commit": main,
                "for": ["platform"],
                "result": "fetched",
            },
        ],
        key=lambda row: (row["source"], row["commit"]),
    )
    assert done.plan["changes"] == [] and done.changes == ()
    assert not done.plan["confirmationRequired"]
    assert [i["path"] for i in done.plan["inputs"]] == [
        "processkit.lock",
        "processkit.toml",
    ]
    # only the local cache changed
    changed = {
        path
        for path in project.fs.files
        if project.fs.files[path] != before.get(path)
    }
    assert changed and all(
        path.startswith("/repo/.processkit/upstreams/v1/") for path in changed
    )
    assert project.fs.written == []
    assert project.cache.resolution(middle.source, "main") == main
    record = project.cache.record(middle.source, main)
    assert record == record_of(main, middle.commits[main])
    # a second run: present; the same cache
    again = run(project)
    assert set(results(again).values()) == {"present"}
    assert ("export", middle.source, main) not in project.fetcher.calls[4:]


@pytest.mark.req("PK-INH-036", "PK-STORE-003")
def test_journey_1_step_5_a_deleted_cache_is_rebuilt_from_the_lock() -> None:
    project, base, middle = fixture()
    project.cache.wipe()
    # platform main moved on: the locked commit is still fetched
    middle.add().files["README.md"] = "new\n"
    newer = middle.commit()
    middle.publish(project.fetcher)
    done = run(project)
    assert codes(done) == []
    locked = project.entries[0].commit
    assert done.data["refs"][0]["commit"] == newer
    by_commit = {r["commit"]: r for r in done.data["commits"]}
    assert by_commit[locked]["result"] == "fetched"
    assert by_commit[locked]["for"] == ["platform"]
    assert by_commit[newer]["for"] == ["platform"]
    assert by_commit[base.resolve("v1.0.0")]["for"] == ["platform/company"]


@pytest.mark.req("PK-INH-004", "PK-INH-035", "PK-INH-039")
def test_journey_6_missing_unreachable_and_tampered() -> None:
    project, base, middle = fixture()
    project.configure(upstreams=[("platform", middle.source, "nothing")])
    done = run(project)
    assert codes(done) == ["inheritance.upstream-missing"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "ref": "nothing",
    }
    assert exit_code(done.diagnostics) == 3
    assert done.data["refs"][0]["commit"] is None
    assert set(results(done).values()) == {"present"}
    # a ref that is no reference name: missing, no listing
    calls = len(project.fetcher.calls)
    project.configure(
        upstreams=[("platform", middle.source, "--upload-pack=x")]
    )
    done = run(project)
    assert codes(done) == ["inheritance.upstream-missing"]
    assert not [c for c in project.fetcher.calls[calls:] if c[0] == "list"]
    project.configure(upstreams=[("platform", "/srv/git/absent", "main")])
    project.fetcher.unreachable.add("/srv/git/absent")
    done = run(project)
    assert codes(done) == ["inheritance.upstream-unreachable"]
    assert done.diagnostics[0].evidence["upstream"] == "platform"
    assert done.diagnostics[0].category == "environment"
    assert set(results(done).values()) == {"present"}
    # step 3: another digest in the lock, the cache deleted
    project.configure(upstreams=[("platform", middle.source, "main")])
    good = project.entries
    wrong = "sha256:" + "1" * 64
    project.lock(
        *[
            e
            if e.name != "platform"
            else LockEntry(e.name, e.source, e.ref, e.commit, wrong)
            for e in good
        ]
    )
    project.cache.wipe()
    done = run(project)
    assert codes(done) == ["inheritance.digest-mismatch"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "expected": wrong,
        "actual": good[0].digest,
    }
    # Every commit of the serving lock is stored, also below the
    # entry that failed (PK-INH-036, PK-INH-039).
    assert results(done) == {
        "platform": "failed",
        "platform/company": "fetched",
    }
    assert project.cache.record(good[0].source, good[0].commit) is None
    assert project.cache.resolution(middle.source, "main") is None
    assert project.resolution().blocking[0].evidence == {"upstream": "platform"}
    project.lock(*good)
    done = run(project)
    assert codes(done) == []
    assert project.cache.record(good[0].source, good[0].commit) is not None


@pytest.mark.req("PK-INH-037")
def test_a_cached_commit_with_a_damaged_blob_is_fetched_again() -> None:
    """Baseline N-07 and N-08."""
    project, base, middle = fixture()
    locked = project.entries[0]
    record = project.cache.record(locked.source, locked.commit)
    victim = record.entries[0].sha256
    project.fs.put(f"/repo/{layout.blob_path(victim)}", b"tampered")
    done = run(project)
    assert codes(done) == []
    assert results(done)["platform"] == "fetched"
    assert project.cache.blob(victim, 1 << 20) != b"tampered"
    # one commit named with two digests: kept, one mismatch reported
    other = Repo("other")
    other.configure(upstreams=[("company", base.source, "v1.0.0")])
    entry = base.entry("company", "v1.0.0")
    wrong = "sha256:" + "2" * 64
    other.lock(
        LockEntry("company", entry.source, entry.ref, entry.commit, wrong)
    )
    other.commit()
    other.publish(project.fetcher)
    declared = [
        ("other", other.source, "main"),
        ("platform", middle.source, "main"),
    ]
    project.configure(upstreams=declared)
    done = run(project)
    assert codes(done) == ["inheritance.digest-mismatch"]
    assert done.diagnostics[0].evidence["upstream"] == "other/company"
    assert results(done)["other/company,platform/company"] == "present"
    assert project.cache.record(entry.source, entry.commit) is not None


@pytest.mark.req("PK-INH-041", "PK-INH-039")
def test_journey_11_step_4_and_one_failure_does_not_stop_the_others() -> None:
    project, base, middle = unfetched()
    loose = Repo("loose")
    loose.configure(upstreams=[("company", base.source, "v1.0.0")])
    loose.commit()
    loose.publish(project.fetcher)
    gone = Repo("gone")
    project.fetcher.unreachable.add(gone.source)
    project.configure(
        upstreams=[
            ("gone", gone.source, "main"),
            ("loose", loose.source, "main"),
            ("platform", middle.source, "main"),
        ]
    )
    done = run(project)
    assert sorted(codes(done)) == [
        "inheritance.upstream-lock-invalid",
        "inheritance.upstream-unreachable",
    ]
    by_code = {made.code: made for made in done.diagnostics}
    assert by_code["inheritance.upstream-lock-invalid"].evidence == {
        "upstream": "loose",
        "reason": "absent",
    }
    assert results(done) == {
        "loose": "fetched",
        "platform": "fetched",
        "platform/company": "fetched",
    }
    assert [r["commit"] is None for r in done.data["refs"]] == [
        True,
        False,
        False,
    ]


@pytest.mark.req("PK-INH-034", "PK-SEC-028", "PK-SEC-015")
def test_a_hostile_upstream_lock_reaches_no_process_and_no_output() -> None:
    """Review F-01: sources of an upstream lock are untrusted."""
    project, base, middle = unfetched()
    for index, source in enumerate(
        (
            f"https://user:{SECRET}@git.example.com/x.git",
            "ssh://-oProxyCommand=touch /tmp/x/y",
            "ext::sh -c x",
            "http://git.example.com/x.git",
        )
    ):
        evil = Repo(f"evil{index}")
        entry = base.entry("company", "v1.0.0")
        value = json.loads(lockfile.serialize(lockfile.Lock.of([entry])))
        value["upstreams"][0]["source"] = source
        evil.configure(upstreams=[("company", source, "v1.0.0")])
        evil.files["processkit.lock"] = json.dumps(value)
        evil.commit()
        evil.publish(project.fetcher)
        project.configure(upstreams=[("evil", evil.source, "main")])
        project.unlock()
        project.fetcher.calls.clear()
        done = run(project)
        assert codes(done) == ["inheritance.upstream-lock-invalid"]
        assert done.diagnostics[0].evidence == {
            "upstream": "evil",
            "reason": "schema",
        }
        text = json.dumps(
            [done.data, [d.to_json() for d in done.diagnostics]]
        ) + repr(project.fetcher.calls)
        assert SECRET not in text and "ProxyCommand" not in text
        assert results(done) == {"evil": "fetched"}
        reached = {call[1] for call in project.fetcher.calls if len(call) > 1}
        assert reached == {evil.source}


@pytest.mark.req("PK-CLI-052")
def test_the_dry_run_modes() -> None:
    """Baseline N-05; cli journey 4 step 3."""
    project, base, middle = fixture()
    project.cache.forget(base.source, base.resolve("v1.0.0"))
    project.cache.writes.clear()
    files = dict(project.fs.files)
    project.fetcher.refuse = True
    done = run(project, "client")
    assert codes(done) == []
    assert done.data["refs"][0]["commit"] is None
    assert results(done) == {"platform": "present"}
    project.fetcher.refuse = False
    done = run(project, "server")
    assert done.data["refs"][0]["commit"] == middle.resolve("main")
    assert results(done) == {"platform": "present"}
    assert project.cache.writes == [] and project.fs.files == files
    assert not [c for c in project.fetcher.calls if c[0] == "export"]
    project.fetcher.unreachable.add(middle.source)
    done = run(project, "server")
    assert codes(done) == ["inheritance.upstream-unreachable"]
    assert done.plan["changes"] == []


@pytest.mark.req("PK-INH-039")
def test_an_interrupt_keeps_what_was_verified() -> None:
    project, base, middle = unfetched()
    ctx = make_context(project.fs)
    ctx.interrupt = FakeInterrupt()
    writes = project.cache.writes

    def after_the_first_commit() -> int | None:
        # The signal arrives once the first commit is stored (counted
        # by checks before V3-06, which added checks before each write).
        return 2 if any(kind == "seal" for kind, _ in writes) else None

    ctx.interrupt.requested = after_the_first_commit
    done = run(project, ctx=ctx)
    assert codes(done) == ["cli.interrupted"] and done.signal == 2
    assert done.data is None
    main = middle.resolve("main")
    assert project.cache.record(middle.source, main) is not None
    assert project.cache.record(base.source, base.resolve("v1.0.0")) is None
    assert all(not staged.open for staged in project.cache.staged)


@pytest.mark.req("PK-SEC-003", "PK-INH-004")
def test_git_problems_and_bounds_fail_every_upstream() -> None:
    """Baseline N-22."""
    project, base, middle = unfetched()
    project.fetcher.probe_failure = FetchFailure("unreachable", "git-version")
    done = run(project)
    assert codes(done) == ["inheritance.upstream-unreachable"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "reason": "git-version",
    }
    project.fetcher.probe_failure = None
    from processkit.core.operations import fetch as module

    saved = module.MAX_TREE_ENTRIES
    module.MAX_TREE_ENTRIES = 2
    try:
        done = run(project)
    finally:
        module.MAX_TREE_ENTRIES = saved
    assert codes(done) == ["security.limit-exceeded"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "limit": "upstream-tree-entries",
    }
    assert results(done) == {"platform": "failed"}
    assert all(not staged.open for staged in project.cache.staged)
    assert project.cache.record(middle.source, middle.resolve("main")) is None


@pytest.mark.req("PK-INH-038")
def test_large_blobs_enter_the_digest_but_are_not_stored() -> None:
    """Baseline N-28."""
    from processkit.core.operations import fetch as module

    project, base, middle = unfetched()
    saved = module.MAX_BLOB_BYTES
    module.MAX_BLOB_BYTES = 400
    try:
        done = run(project)
    finally:
        module.MAX_BLOB_BYTES = saved
    assert codes(done) == []
    main = middle.resolve("main")
    record = project.cache.record(middle.source, main)
    assert record.digest == record_of(main, middle.commits[main]).digest
    assert any(not entry.stored for entry in record.entries)
    assert any(entry.stored for entry in record.entries)


@pytest.mark.req("PK-CLI-029", "PK-INH-039")
@pytest.mark.parametrize("step", ["probe", "list_refs", "export"])
def test_v202_an_interrupt_inside_git_is_the_outcome(step: str) -> None:
    """PK1-P8 verification round 2, V2-02: the signal arrives while a
    Git process runs; the adapter kills it and reports the failure
    ``interrupted``. The run ends ``cancelled`` with
    ``cli.interrupted``, whichever Git step was running, also when no
    commit is left to fetch afterwards."""
    project, base, middle = unfetched()
    ctx = make_context(project.fs)
    ctx.interrupt = FakeInterrupt()
    fetcher = project.fetcher
    real = getattr(fetcher, step)

    def interrupted(*args, **kwargs):
        ctx.interrupt.signal = 15
        raise FetchFailure("unreachable", "interrupted")

    if step == "export":
        calls = []

        def export(source, commit):
            calls.append(commit)
            if len(calls) == 1:
                return interrupted()
            return real(source, commit)

        project.fetcher.export = export
    else:
        setattr(fetcher, step, interrupted)
    done = run(project, ctx=ctx)
    assert done.signal == 15 and done.data is None
    assert "cli.interrupted" in codes(done)
    assert set(codes(done)) <= {
        "cli.interrupted",
        "inheritance.upstream-unreachable",
    }
    assert exit_code(done.diagnostics) == 130  # the CLI uses the signal
    assert all(not staged.open for staged in project.cache.staged)


@pytest.mark.req("PK-CLI-029", "PK-INH-039")
@pytest.mark.parametrize("moment", ["listed", "streamed", "exported"])
def test_v306_a_signal_that_git_did_not_see_stops_the_cache_writes(
    moment: str,
) -> None:
    """PK1-P8 verification round 3, V3-06: the signal arrives as
    ``git ls-tree`` ends (``listed``: before the first blob is read),
    between two blobs (``streamed``), or after the last one
    (``exported``). Git itself ended normally, so no step reported a
    failure; before, the cache was written and the run succeeded. Now
    no cache file is started after the signal: nothing is sealed, the
    staged files are discarded, and the run ends ``cancelled``."""
    project, base, middle = unfetched()
    ctx = make_context(project.fs)
    ctx.interrupt = FakeInterrupt()
    fetcher = project.fetcher
    real = fetcher.export

    @contextlib.contextmanager
    def export(source, commit):
        with real(source, commit) as entries:

            def chunks():
                for number, entry in enumerate(entries):
                    if moment == "streamed" and number == 1:
                        ctx.interrupt.signal = 2
                    yield entry
                if moment == "exported":
                    ctx.interrupt.signal = 2

            if moment == "listed":
                ctx.interrupt.signal = 2
            yield chunks()

    fetcher.export = export
    done = run(project, ctx=ctx)
    assert done.signal == 2 and done.data is None
    assert codes(done) == ["cli.interrupted"]
    assert exit_code(done.diagnostics) == 130
    writes = project.cache.writes
    assert not [w for w in writes if w[0] in ("seal", "resolution")], writes
    added = len([w for w in writes if w[0] == "add"])
    # Blobs staged before the signal; none after it.
    assert added == {"listed": 0, "streamed": 1}.get(moment, added), writes
    assert writes[-1][0] == "discard", writes
    assert all(not staged.open for staged in project.cache.staged)
    assert len(fetcher_calls(project)) == 1
