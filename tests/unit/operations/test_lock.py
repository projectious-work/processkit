"""``processkit lock`` on fakes (PK-INH-002, -020, -041 to -044, -057,
-058; PK-CLI-004, -044; PK-SEC-018; journeys 1, 4, 5, 6, 9, 11;
interim readings E-01, E-02; baseline N-09 to N-12, N-25)."""

from __future__ import annotations

import json

import pytest

from fakes import FakeConfirmer, FakeGit
from fakes.context import make_context, services
from fakes.inheritance import (
    Project,
    Repo,
    company,
    override,
    platform,
    rule,
    standard,
)
from processkit.adapters import upstream_cache_fs as layout
from processkit.core.inheritance import lockfile
from processkit.core.inheritance.lockfile import Lock, LockEntry
from processkit.core.kernel.result import exit_code
from processkit.core.kernel.schemas import ID_BASE
from processkit.core.operations import lock as lock_op
from processkit.core.operations.lock import LockRequest
from processkit.core.ports import CONFIRMED

SCHEMA = ID_BASE + "inheritance/lock-result.schema.json"
LOCK = "/repo/processkit.lock"
FOUR = [
    "Standard/api-design",
    "Standard/code-review",
    "Standard/release-notes",
    "Standard/secure-coding",
]


def run(
    project: Project,
    *upstreams: str,
    update=False,
    dry_run="none",
    yes=True,
    ctx=None,
    git=None,
):
    ctx = ctx or make_context(project.fs, git)
    request = LockRequest(update, tuple(upstreams), dry_run, yes)
    done = lock_op.run(ctx, request)
    if done.data is not None:
        errors = list(
            services().schemas.validator(SCHEMA).iter_errors(done.data)
        )
        assert not errors, errors
    return done


def codes(done) -> list[str]:
    return [made.code for made in done.diagnostics]


def lock_of(project: Project) -> Lock:
    from fakes.context import LIMITS

    return lockfile.parse(project.fs.files[LOCK], LIMITS, services().schemas)


def fetched(*repos: Repo) -> Project:
    """A project whose cache holds every commit and the resolutions
    of the current refs, as after ``processkit fetch``."""
    project = Project().store(*repos)
    for repo in repos:
        for name, commit in repo.refs.items():
            short = name.split("/", 2)[2]
            project.cache.put_resolution(repo.source, short, commit)
    project.cache.writes.clear()
    return project


def journey_1() -> tuple[Project, Repo, Repo]:
    base = company()
    middle = platform(base)
    project = fetched(base, middle)
    project.configure(upstreams=[("platform", middle.source, "main")])
    return project, base, middle


@pytest.mark.req("PK-INH-002", "PK-CLI-044", "PK-INH-004")
def test_journey_1_step_2_lock_before_fetch_fails() -> None:
    base = company()
    middle = platform(base)
    project = Project()
    project.configure(upstreams=[("platform", middle.source, "main")])
    done = run(project)
    assert codes(done) == ["cli.upstream-not-fetched"]
    made = done.diagnostics[0]
    assert made.evidence == {"upstream": "platform"}
    assert made.fix == "Run processkit fetch." and exit_code([made]) == 3
    assert LOCK not in project.fs.files and done.data is None


@pytest.mark.req("PK-INH-040", "PK-INH-041", "PK-INH-057", "PK-INH-044")
def test_journey_1_step_4_first_lock() -> None:
    project, base, middle = journey_1()
    confirmer = FakeConfirmer()
    ctx = make_context(project.fs)
    ctx.confirmer = confirmer
    done = run(project, yes=False, ctx=ctx)
    assert codes(done) == [] and confirmer.asked == 0
    assert done.plan["changes"][0]["action"] == "create"
    assert not done.plan["confirmationRequired"]
    assert done.data["added"] == FOUR
    assert done.data["changed"] == done.data["removed"] == []
    assert done.data["upstreams"] == [
        {
            "name": "platform",
            "previousCommit": None,
            "commit": middle.resolve("main"),
        },
        {
            "name": "platform/company",
            "previousCommit": None,
            "commit": base.resolve("v1.0.0"),
        },
    ]
    written = project.fs.files[LOCK]
    assert lock_of(project).entries == tuple(middle.locked("platform", "main"))
    assert lockfile.serialize(lock_of(project)) == written
    assert project.fs.written == [LOCK]
    assert project.cache.writes == []
    # the summary is shown before the plan
    assert confirmer.notes == [([f"added {name}" for name in FOUR], False)]
    # plan inputs (N-25): configuration, cache files, the target
    inputs = {row["path"] for row in done.plan["inputs"]}
    assert "processkit.toml" in inputs and "processkit.lock" in inputs
    assert layout.refs_path(middle.source) in inputs
    assert layout.manifest_path(middle.source, middle.resolve("main")) in inputs
    # a second run: empty plan, nothing written
    project.fs.written.clear()
    again = run(project)
    assert again.plan["changes"] == [] and project.fs.written == []
    assert again.data == {
        "upstreams": [],
        "added": [],
        "changed": [],
        "removed": [],
        "newlyConflicting": [],
    }


@pytest.mark.req("PK-INH-042", "PK-INH-044")
def test_journey_9_plain_lock() -> None:
    project, base, middle = journey_1()
    run(project)
    before = project.fs.files[LOCK]
    # step 1: a newer commit of platform main is fetched; plain lock
    # keeps the entry
    middle.add(standard("observability", rules=[rule("OBS-001")]))
    newer = middle.commit()
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", newer)
    done = run(project)
    assert done.plan["changes"] == [] and project.fs.files[LOCK] == before
    # N-09: a run that keeps every entry needs no cached data
    cache_files = dict(project.fs.files)
    project.cache.wipe()
    assert run(project).plan["changes"] == []
    project.fs.files.update(cache_files)
    for path in cache_files:
        project.fs.mkdir(path.rsplit("/", 1)[0])
    # step 3: a second upstream is added; the others are unchanged
    tools = Repo("tools")
    tools.add(standard("tooling", rules=[rule("TOO-001")]))
    tools.commit("refs/tags/v1")
    project.store(tools)
    project.cache.put_resolution(tools.source, "v1", tools.resolve("v1"))
    declared = [
        ("tools", tools.source, "v1"),
        ("platform", middle.source, "main"),
    ]
    project.configure(upstreams=declared)
    git = FakeGit()
    done = run(project, git=git)
    assert codes(done) == []
    assert [e.name for e in lock_of(project).entries] == [
        "platform",
        "platform/company",
        "tools",
    ]
    assert done.data["added"] == ["Standard/tooling"]
    assert [row["name"] for row in done.data["upstreams"]] == ["tools"]
    assert lock_of(project).entries[0].commit != newer
    # step 5: the lock is not committed; a changed ref is refused
    tools.add(standard("more", rules=[rule("MOR-001")]))
    tools.commit("refs/tags/v2")
    project.store(tools)
    project.cache.put_resolution(tools.source, "v2", tools.resolve("v2"))
    project.configure(upstreams=[("tools", tools.source, "v2"), declared[1]])
    git.unstaged.add("processkit.lock")
    kept = project.fs.files[LOCK]
    done = run(project, git=git)
    assert codes(done) == ["storage.target-not-committed"]
    assert exit_code(done.diagnostics) == 4
    assert project.fs.files[LOCK] == kept
    assert done.data["added"] == ["Standard/more"]  # data on a refusal
    # step 6: the declaration is removed
    git.unstaged.clear()
    project.configure(upstreams=[declared[1]])
    done = run(project, git=git)
    assert done.data["upstreams"] == [
        {
            "name": "tools",
            "previousCommit": tools.resolve("v1"),
            "commit": None,
        }
    ]
    assert done.data["removed"] == ["Standard/tooling"]
    assert [e.name for e in lock_of(project).entries] == [
        "platform",
        "platform/company",
    ]


@pytest.mark.req("PK-INH-020", "PK-INH-043", "PK-INH-057", "PK-INH-053")
def test_journey_5_upstream_changes_and_the_summary() -> None:
    project, base, middle = journey_1()
    run(project)
    project.add(
        override(
            "api-design",
            "platform",
            "2.0.0",
            ruleLevels=[{"rule": "API-002", "level": "MUST"}],
        ),
        standard("secrets", rules=[rule("SCR-001")]),
    )
    old = lock_of(project).entries[0].commit
    middle.add(
        standard(
            "api-design",
            "2.1.0",
            rules=[rule("API-001"), rule("API-002", "SHOULD")],
        ),
        standard("observability", rules=[rule("OBS-001")]),
        standard("secrets", rules=[rule("SEC-900")]),
    )
    middle.remove(standard("release-notes"))
    newer = middle.commit()
    # step 2: before fetching nothing changes
    before = project.fs.files[LOCK]
    done = run(project, "platform", update=True)
    assert codes(done) == [] and done.plan["changes"] == []
    assert done.data["added"] == [] and done.data["upstreams"] == []
    # step 3: after fetching, a dry run reports and writes nothing
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", newer)
    project.fs.written.clear()
    confirmer = FakeConfirmer(CONFIRMED)
    ctx = make_context(project.fs)
    ctx.confirmer = confirmer
    done = run(project, "platform", update=True, dry_run="client", ctx=ctx)
    # E-01: an item that only the new lock provides is added, also
    # when it conflicts (PK-INH-057 over journey 5 step 3).
    assert done.data == {
        "upstreams": [
            {"name": "platform", "previousCommit": old, "commit": newer}
        ],
        "added": ["Standard/observability", "Standard/secrets"],
        "changed": ["Standard/api-design"],
        "removed": ["Standard/release-notes"],
        "newlyConflicting": ["Standard/secrets"],
    }
    assert project.fs.files[LOCK] == before and project.fs.written == []
    assert confirmer.notes == [
        (
            [
                "added Standard/observability",
                "added Standard/secrets",
                "changed Standard/api-design",
                "removed Standard/release-notes",
                "newly-conflicting Standard/secrets",
            ],
            True,
        )
    ]
    server = run(project, "platform", update=True, dry_run="server")
    assert server.data == done.data and project.fs.files[LOCK] == before
    # step 4: interactive, answered yes; the summary precedes the prompt
    confirmer = FakeConfirmer(CONFIRMED)
    ctx = make_context(project.fs)
    ctx.confirmer = confirmer
    events: list[str] = []
    confirmer.on_confirm = lambda: events.extend(confirmer.events)
    done = run(project, "platform", update=True, yes=False, ctx=ctx)
    assert events == ["note"] and confirmer.asked == 1
    assert done.plan["confirmationRequired"]
    assert lock_of(project).entries[0].commit == newer
    assert codes(done) == []  # a new conflict does not stop the lock
    # step 5: the stale override and the conflict are found by reads
    found = project.resolution()
    by_name = {i.typed_name(): i for i in found.items if not i.shadow}
    shadow = [i for i in found.items if i.shadow][0]
    assert [d.code for d in shadow.diagnostics] == [
        "inheritance.override-stale"
    ]
    assert shadow.diagnostics[0].evidence == {
        "overrideVersion": "2.0.0",
        "upstreamVersion": "2.1.0",
    }
    api = by_name["Standard/root/api-design"]
    assert api.provenance["overrides"][0]["stale"] is True
    assert [d.code for d in by_name["Standard/root/secrets"].diagnostics] == [
        "inheritance.conflict"
    ]
    # step 7: an unknown upstream
    kept = project.fs.files[LOCK]
    done = run(project, "unknown", "platform", update=True)
    assert codes(done) == ["inheritance.unknown-upstream"]
    assert exit_code(done.diagnostics) == 2 and project.fs.files[LOCK] == kept
    done = run(project, "platform")
    assert codes(done) == ["cli.unexpected-argument"]


@pytest.mark.req("PK-INH-043", "PK-INH-041")
def test_journey_11_update_one_upstream_of_a_diamond() -> None:
    base = company()
    middle = platform(base)
    security = Repo("security")
    security.configure(upstreams=[("company", base.source, "v1.0.0")])
    security.lock(base.entry("company", "v1.0.0")).commit()
    project = fetched(base, middle, security)
    project.configure(
        upstreams=[
            ("security", security.source, "main"),
            ("platform", middle.source, "main"),
        ]
    )
    done = run(project)
    entries = {e.name: e for e in lock_of(project).entries}
    assert sorted(entries) == [
        "platform",
        "platform/company",
        "security",
        "security/company",
    ]
    assert (
        entries["platform/company"].commit == entries["security/company"].commit
    )
    assert done.data["newlyConflicting"] == []
    base.add(standard("code-review", "1.1.0", rules=[rule("REV-002")]))
    base.commit("refs/tags/v1.1.0")
    security.configure(upstreams=[("company", base.source, "v1.1.0")])
    security.lock(base.entry("company", "v1.1.0"))
    moved = security.commit()
    project.store(base, security)
    project.cache.put_resolution(security.source, "main", moved)
    # platform main also moved, but only security is updated
    middle.add(standard("extra", rules=[rule("EXT-001")]))
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", middle.commit())
    project.store(middle)
    done = run(project, "security", update=True)
    assert codes(done) == []
    assert [row["name"] for row in done.data["upstreams"]] == [
        "security",
        "security/company",
    ]
    after = {e.name: e for e in lock_of(project).entries}
    assert after["platform"] == entries["platform"]
    assert after["security/company"].commit == base.resolve("v1.1.0")
    assert done.data["newlyConflicting"] == [
        "Standard/code-review",
        "Standard/secure-coding",
    ]
    # both names: every declaration is resolved again
    done = run(project, "platform", "security", update=True)
    assert [row["name"] for row in done.data["upstreams"]] == ["platform"]
    assert done.data["added"] == ["Standard/extra"]


@pytest.mark.req("PK-INH-004", "PK-INH-041", "PK-INH-037")
def test_lock_failures_write_nothing() -> None:
    """Journey 6; baseline N-10, N-11, N-12."""
    project, base, middle = journey_1()
    run(project)
    kept = project.fs.files[LOCK]
    # a changed ref that was never fetched
    project.configure(upstreams=[("platform", middle.source, "nothing")])
    done = run(project)
    assert codes(done) == ["cli.upstream-not-fetched"]
    assert done.diagnostics[0].evidence == {"upstream": "platform"}
    project.configure(upstreams=[("platform", "/srv/git/absent", "main")])
    assert codes(run(project)) == ["cli.upstream-not-fetched"]
    assert project.fs.files[LOCK] == kept
    # a transitive commit is missing from the cache
    project.configure(upstreams=[("platform", middle.source, "main")])
    project.cache.forget(base.source, base.resolve("v1.0.0"))
    done = run(project, update=True)
    assert [d.evidence for d in done.diagnostics] == [
        {"upstream": "platform/company"}
    ]
    # a copied entry whose digest differs from the cache
    project.store(base)
    wrong = "sha256:" + "3" * 64
    entry = base.entry("company", "v1.0.0")
    middle.lock(
        LockEntry("company", entry.source, entry.ref, entry.commit, wrong)
    )
    bad = middle.commit()
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", bad)
    done = run(project, update=True)
    assert codes(done) == ["inheritance.digest-mismatch"]
    made = done.diagnostics[0]
    assert made.evidence == {
        "upstream": "platform/company",
        "expected": wrong,
        "actual": entry.digest,
    }
    assert made.next_action == "run-fetch" and exit_code([made]) == 3
    # an upstream that declares upstreams and commits no lock
    del middle.files["processkit.lock"]
    loose = middle.commit()
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", loose)
    done = run(project, update=True)
    assert codes(done) == ["inheritance.upstream-lock-invalid"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "reason": "absent",
    }
    assert project.fs.files[LOCK] == kept and done.data is None
    # an invalid current lock stops the run
    project.fs.put(LOCK, "{}")
    done = run(project)
    assert codes(done) == ["inheritance.lock-invalid"]
    assert project.fs.files[LOCK] == b"{}"


@pytest.mark.req("PK-INH-058")
def test_a_previous_commit_that_is_not_cached_counts_as_absent() -> None:
    project, base, middle = journey_1()
    run(project)
    old = lock_of(project).entries[0].commit
    middle.add(standard("observability", rules=[rule("OBS-001")]))
    newer = middle.commit()
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", newer)
    project.cache.forget(middle.source, old)
    done = run(project, update=True)
    assert codes(done) == ["inheritance.previous-lock-unavailable"]
    assert done.diagnostics[0].severity == "warning"
    assert done.diagnostics[0].evidence == {"upstream": "platform"}
    assert exit_code(done.diagnostics) == 0
    # Everything the missing entry provided, also through the entries
    # below it, counts as absent on the current side.
    assert done.data["added"] == sorted([*FOUR, "Standard/observability"])
    assert done.data["removed"] == []
    assert lock_of(project).entries[0].commit == newer


@pytest.mark.req("PK-INH-044", "PK-INH-040", "PK-CLI-013")
def test_edge_cases_of_the_plan() -> None:
    """F-12, N-09, N-25, journey 4 step 3."""
    bare = Project()
    done = run(bare)
    assert done.plan["changes"][0]["action"] == "create"
    assert json.loads(bare.fs.files[LOCK])["upstreams"] == []
    assert run(bare).plan["changes"] == []
    # a lock with entries and no declaration: planned empty
    project, base, middle = journey_1()
    run(project)
    declared = project.settings["upstreams"]
    project.configure()
    done = run(project)
    assert done.data["removed"] == FOUR
    assert lock_of(project).entries == ()
    # an equal lock in another formatting is rewritten once
    project.configure(upstreams=declared)
    run(project)
    canonical = project.fs.files[LOCK]
    project.fs.put(LOCK, json.dumps(json.loads(canonical)))
    done = run(project)
    assert done.plan["changes"][0]["action"] == "replace"
    assert done.data["upstreams"] == [] and project.fs.files[LOCK] == canonical
    # swapped tables: an empty plan
    one, two = Repo("team-a"), Repo("team-b")
    one.add(standard("logging", rules=[rule("LOG-001")])).commit()
    two.add(standard("logging", rules=[rule("LOG-002")])).commit()
    teams = fetched(one, two)
    both = [("team-a", one.source, "main"), ("team-b", two.source, "main")]
    teams.configure(upstreams=both)
    done = run(teams)
    assert done.data["newlyConflicting"] == ["Standard/logging"]
    assert done.data["added"] == ["Standard/logging"]
    teams.configure(upstreams=both[::-1])
    assert run(teams).plan["changes"] == []
    # a cache file that changes after the plan makes the plan stale
    project, base, middle = journey_1()
    confirmer = FakeConfirmer(CONFIRMED)
    ctx = make_context(project.fs)
    ctx.confirmer = confirmer
    run(project, ctx=ctx)
    newer = middle.add(standard("x", rules=[rule("XXX-001")])).commit()
    project.store(middle)
    project.cache.put_resolution(middle.source, "main", newer)
    refs = f"/repo/{layout.refs_path(middle.source)}"
    confirmer.on_confirm = lambda: project.fs.put(refs, b"{}\n")
    kept = project.fs.files[LOCK]
    done = run(project, update=True, yes=False, ctx=ctx)
    assert codes(done) == ["cli.plan-stale"]
    assert project.fs.files[LOCK] == kept
