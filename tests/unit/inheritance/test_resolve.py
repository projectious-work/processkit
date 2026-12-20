"""The resolver (PK-PROD-009; PK-INH-010, -011, -014, -046 to -049;
journeys 1, 2, 4, 11; baseline N-01, N-11, N-17, N-18, N-35; review
F-05, F-09, F-17). PK-TEST-003: the resolution matrix on fakes."""

from __future__ import annotations

import random

import pytest

from fakes.inheritance import (
    Project,
    Repo,
    company,
    fixture,
    override,
    platform,
    rule,
    standard,
    toml,
)
from processkit.core.inheritance import lockfile
from processkit.core.kernel import jcs


def served(resolution) -> dict[str, object]:
    return {
        item.typed_name(): item
        for item in resolution.items
        if item.identified and not item.shadow
    }


def codes(found) -> list[str]:
    return sorted(made.code for made in found)


def item_codes(item) -> list[str]:
    return sorted(made.code for made in item.diagnostics)


def canonical(resolution) -> bytes:
    """Everything a result could show, in canonical bytes."""
    rows = [
        [
            item.typed_name(),
            item.upstream,
            item.path,
            item.provenance,
            item.doc,
            item.file_pairs(),
            [made.to_json() for made in item.diagnostics],
        ]
        for item in resolution.items
        if not item.shadow
    ]
    return jcs.canonical_bytes(
        {
            "items": rows,
            "diagnostics": [m.to_json() for m in resolution.diagnostics],
            "profiles": list(resolution.profiles),
        }
    )


@pytest.mark.req("PK-INH-046", "PK-INH-010", "PK-INH-015", "PK-PROD-009")
def test_journey_1_step_6_two_levels() -> None:
    project, base, middle = fixture()
    found = project.resolution()
    assert found.blocking == [] and found.diagnostics == []
    assert found.state == lockfile.VALID
    items = served(found)
    assert sorted(items) == [
        "Standard/root/api-design",
        "Standard/root/code-review",
        "Standard/root/release-notes",
        "Standard/root/secure-coding",
    ]
    api = items["Standard/root/api-design"]
    assert api.upstream == "platform"
    assert api.provenance["origin"] == {
        "upstream": "platform",
        "source": middle.source,
        "commit": middle.resolve("main"),
        "path": "context/standards/api-design.json",
    }
    secure = items["Standard/root/secure-coding"]
    assert secure.upstream == "platform/company"
    assert secure.provenance["origin"]["upstream"] == "platform/company"
    assert secure.provenance["origin"]["source"] == base.source
    assert secure.provenance["origin"]["commit"] == base.resolve("v1.0.0")
    assert secure.provenance["overrides"] == []
    assert secure.local_paths() == set()
    assert canonical(project.resolution()) == canonical(found)


@pytest.mark.req("PK-INH-011", "PK-INH-050")
def test_journey_2_conflict_and_override_checks() -> None:
    project, _, _ = fixture()
    local = standard("code-review", rules=[rule("LOC-001")])
    project.add(local)
    found = project.resolution()
    items = served(found)
    mine = items["Standard/root/code-review"]
    assert mine.upstream is None and not mine.valid
    assert item_codes(mine) == ["inheritance.conflict"]
    assert mine.diagnostics[0].evidence["item"] == "Standard/code-review"
    assert mine.provenance["origin"]["upstream"] is None
    assert len(items) == 4  # the inherited one is not served
    stated = {
        "upstream": "platform",
        "name": "code-review",
        "version": "1.0.0",
        "reason": "stricter",
        "effect": "replace",
    }
    local["spec"]["overrides"] = dict(stated)
    project.add(local)
    mine = served(project.resolution())["Standard/root/code-review"]
    assert mine.valid and mine.upstream is None
    assert mine.provenance["origin"]["upstream"] == "platform/company"
    assert mine.provenance["overrides"][0]["effect"] == "replace"
    assert mine.provenance["overrides"][0]["declaredAt"]["upstream"] is None
    local["spec"]["overrides"]["name"] = "review-policy"
    project.add(local)
    mine = served(project.resolution())["Standard/root/code-review"]
    assert item_codes(mine) == ["inheritance.override-name-mismatch"]
    local["spec"]["overrides"] = {**stated, "upstream": "company"}
    project.add(local)
    mine = served(project.resolution())["Standard/root/code-review"]
    assert item_codes(mine) == ["inheritance.override-target-not-found"]
    # an override without a reason is left to the kind's schema
    local["spec"]["overrides"] = {
        k: v for k, v in stated.items() if k != "reason"
    }
    project.add(local)
    found = project.resolution()
    mine = served(found)["Standard/root/code-review"]
    assert mine.diagnostics == [] and mine.upstream is None
    assert len(served(found)) == 4


@pytest.mark.req("PK-INH-051", "PK-INH-055", "PK-INH-012")
def test_journey_1_step_7_amend_is_served_in_place() -> None:
    project, _, middle = fixture()
    project.add(
        override(
            "api-design",
            "platform",
            "2.0.0",
            reason="public API must version endpoints",
            ruleLevels=[{"rule": "API-002", "level": "MUST"}],
        )
    )
    found = project.resolution(commit=None)
    api = served(found)["Standard/root/api-design"]
    assert api.upstream == "platform" and api.valid
    assert api.spec["version"] == "2.0.0"
    assert [(r["id"], r["level"]) for r in api.spec["rules"]] == [
        ("API-001", "MUST"),
        ("API-002", "MUST"),
    ]
    assert api.provenance["origin"]["upstream"] == "platform"
    assert api.provenance["overrides"] == [
        {
            "declaredAt": {
                "upstream": None,
                "source": None,
                "commit": None,
                "path": "context/standards/api-design.json",
            },
            "upstream": "platform",
            "name": "api-design",
            "version": "2.0.0",
            "reason": "public API must version endpoints",
            "effect": "amend",
            "stale": False,
        }
    ]
    assert api.local_paths() == {"context/standards/api-design.json"}
    # the local path equals the upstream path: both pairs are kept
    assert [p for p, _ in api.file_pairs()] == [
        "context/standards/api-design.json"
    ] * 2
    shadows = [i for i in found.items if i.shadow]
    assert len(shadows) == 1 and api.amended_by is shadows[0]


def teams(same: bool = False) -> tuple[Project, Repo, Repo]:
    one, two = Repo("team-a"), Repo("team-b")
    one.add(standard("logging", rules=[rule("LOG-001")]))
    two.add(standard("logging", rules=[rule("LOG-002")]))
    one.commit()
    two.commit()
    project = Project().store(one, two)
    project.use(("team-a", one, "main"), ("team-b", two, "main"))
    return project, one, two


@pytest.mark.req("PK-INH-014", "PK-INH-049", "PK-INH-047")
def test_journey_4_two_upstreams_provide_one_item() -> None:
    project, one, two = teams()
    found = project.resolution()
    assert served(found) == {}
    assert codes(found.diagnostics) == ["inheritance.winner-missing"]
    assert found.diagnostics[0].evidence == {
        "item": "Standard/logging",
        "upstreams": ["team-a", "team-b"],
    }
    declared = [("team-a", one.source, "main"), ("team-b", two.source, "main")]
    winner = [("Standard/logging", "team-b")]
    project.configure(upstreams=declared, winners=winner)
    found = project.resolution()
    assert found.diagnostics == []
    logging = served(found)["Standard/root/logging"]
    assert logging.provenance["origin"]["upstream"] == "team-b"
    assert logging.spec["rules"][0]["id"] == "LOG-002"
    # swapped tables and swapped lock entries: nothing changes
    project.configure(upstreams=declared[::-1], winners=winner)
    project.fs.put(
        "/repo/processkit.lock",
        project.fs.files["/repo/processkit.lock"],
    )
    assert canonical(project.resolution()) == canonical(found)
    project.configure(
        upstreams=declared, winners=[("Standard/logging", "team-c")]
    )
    found = project.resolution()
    assert codes(found.diagnostics) == [
        "inheritance.winner-invalid",
        "inheritance.winner-missing",
    ]
    # two winners for one item; a winner whose upstream does not
    # provide the item
    project.configure(
        upstreams=declared,
        winners=[
            ("Standard/logging", "team-a"),
            ("Standard/logging", "team-b"),
        ],
    )
    assert "inheritance.winner-invalid" in codes(
        project.resolution().diagnostics
    )
    project.configure(
        upstreams=declared, winners=[("Standard/other", "team-a")]
    )
    assert "inheritance.winner-invalid" in codes(
        project.resolution().diagnostics
    )
    # step 5: team-a drops the item; the winner is unused (warning)
    one.remove(standard("logging")).commit()
    project.store(one).use(
        ("team-a", one, "main"), ("team-b", two, "main"), winners=winner
    )
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.winner-unused"]
    assert not found.diagnostics[0].is_error
    assert "Standard/root/logging" in served(found)


def diamond() -> tuple[Project, Repo, Repo, Repo]:
    base = company()
    middle = platform(base)
    security = Repo("security")
    security.configure(upstreams=[("company", base.source, "v1.0.0")])
    security.lock(base.entry("company", "v1.0.0"))
    security.add(standard("threat-model", rules=[rule("THR-001")]))
    security.commit()
    project = Project().store(base, middle, security)
    project.use(("platform", middle, "main"), ("security", security, "main"))
    return project, base, middle, security


@pytest.mark.req("PK-INH-047", "PK-INH-041", "PK-INH-046")
def test_journey_11_diamonds() -> None:
    project, base, middle, security = diamond()
    assert [e.name for e in project.entries] == [
        "platform",
        "platform/company",
        "security",
        "security/company",
    ]
    found = project.resolution()
    assert found.diagnostics == []  # identical candidates are one item
    items = served(found)
    assert len(items) == 5
    # the first declared upstream in code point order is reported
    review = items["Standard/root/code-review"]
    assert review.provenance["origin"]["upstream"] == "platform/company"
    # step 2: security moves to company v1.1.0 with a changed item
    base.add(standard("code-review", "1.1.0", rules=[rule("REV-002")]))
    base.commit("refs/tags/v1.1.0")
    security.configure(upstreams=[("company", base.source, "v1.1.0")])
    security.lock(base.entry("company", "v1.1.0")).commit()
    project.store(base, security)
    project.use(("platform", middle, "main"), ("security", security, "main"))
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.winner-missing"] * 2
    assert sorted(d.evidence["item"] for d in found.diagnostics) == [
        "Standard/code-review",
        "Standard/secure-coding",
    ]
    declared = project.settings["upstreams"]
    project.configure(
        upstreams=declared, winners=[("Standard/code-review", "security")]
    )
    found = project.resolution()
    assert [d.evidence["item"] for d in found.diagnostics] == [
        "Standard/secure-coding"
    ]
    review = served(found)["Standard/root/code-review"]
    assert review.provenance["origin"]["upstream"] == "security/company"
    assert review.spec["version"] == "1.1.0"
    # a winner for a merged item is not unused (E-03)
    project, base, middle, security = diamond()
    project.configure(
        upstreams=project.settings["upstreams"],
        winners=[("Standard/code-review", "security")],
    )
    found = project.resolution()
    assert found.diagnostics == []
    review = served(found)["Standard/root/code-review"]
    assert review.provenance["origin"]["upstream"] == "security/company"
    # an override may name any declared upstream that provides it
    local = standard(
        "secure-coding", rules=[rule("SEC-001"), rule("SEC-002", final=True)]
    )
    local["spec"]["overrides"] = {
        "upstream": "security",
        "name": "secure-coding",
        "version": "1.0.0",
        "reason": "r",
        "effect": "replace",
    }
    project.add(local)
    mine = served(project.resolution())["Standard/root/secure-coding"]
    assert mine.diagnostics == [] and mine.upstream is None


@pytest.mark.req("PK-INH-047")
def test_two_entry_names_for_one_repository_do_not_merge() -> None:
    """Review F-09: compared in the providing upstream's own frame."""
    base = company()
    middle = platform(base)
    other = Repo("security")
    other.configure(upstreams=[("corp", base.source, "v1.0.0")])
    other.lock(base.entry("corp", "v1.0.0")).commit()
    project = Project().store(base, middle, other)
    project.use(("platform", middle, "main"), ("security", other, "main"))
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.winner-missing"] * 2


@pytest.mark.req("PK-INH-048")
def test_journey_11_step_5_upstream_invalid() -> None:
    project, base, middle, security = diamond()
    middle.add(standard("code-review", rules=[rule("PLA-001")])).commit()
    project.store(middle)
    project.use(("platform", middle, "main"), ("security", security, "main"))
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.upstream-invalid"]
    assert found.diagnostics[0].evidence == {
        "upstream": "platform",
        "code": "inheritance.conflict",
        "item": "Standard/code-review",
    }
    # the item the upstream error concerns is not served from platform
    review = served(found)["Standard/root/code-review"]
    assert review.provenance["origin"]["upstream"] == "security/company"


@pytest.mark.req("PK-INH-048", "PK-INH-046")
def test_three_levels_with_an_override_at_each_level() -> None:
    base = company()
    middle = platform(base)
    amended = override(
        "secure-coding", "company", "1.0.0", addRules=[rule("SEC-003")]
    )
    middle.add(amended).commit()
    project = Project().store(base, middle)
    project.use(("platform", middle, "main"))
    project.add(
        override(
            "secure-coding",
            "platform",
            "1.0.0",
            ruleLevels=[{"rule": "SEC-003", "level": "MAY"}],
        )
    )
    found = project.resolution()
    assert found.diagnostics == []
    secure = served(found)["Standard/root/secure-coding"]
    assert [(r["id"], r["level"]) for r in secure.spec["rules"]] == [
        ("SEC-001", "MUST"),
        ("SEC-002", "MUST"),
        ("SEC-003", "MAY"),
    ]
    assert secure.upstream == "platform/company"
    records = secure.provenance["overrides"]
    assert [r["declaredAt"]["upstream"] for r in records] == ["platform", None]
    assert [r["upstream"] for r in records] == ["company", "platform"]
    assert len(secure.override_files) == 2
    # a rule a middle level added as final is final below it
    middle.add(
        override(
            "secure-coding",
            "company",
            "1.0.0",
            addRules=[rule("SEC-003", final=True)],
        )
    ).commit()
    project.store(middle).use(("platform", middle, "main"))
    secure = served(project.resolution())["Standard/root/secure-coding"]
    assert item_codes(secure) == ["inheritance.override-final-rule"]
    assert secure.upstream is None
    # a stale override in an upstream is an inheritance error there
    middle.add(
        override(
            "secure-coding", "company", "0.9.0", addRules=[rule("SEC-003")]
        )
    ).commit()
    project.store(middle).use(("platform", middle, "main"))
    project.remove(amended)
    found = project.resolution()
    assert [d.evidence for d in found.diagnostics] == [
        {
            "upstream": "platform",
            "code": "inheritance.override-stale",
            "item": "Standard/secure-coding",
        }
    ]
    assert "Standard/root/secure-coding" not in served(found)


@pytest.mark.req("PK-INH-048", "PK-SEC-017", "PK-SEC-019")
def test_upstream_configuration_and_own_lock_problems() -> None:
    """N-11, N-17 with F-17."""
    base = company()
    broken = Repo("tools")
    broken.add(standard("tooling", rules=[rule("TOO-001")]))
    broken.files["processkit.toml"] = "schema-version = 9\n"
    broken.commit()
    project = Project().store(base, broken).use(("tools", broken, "main"))
    found = project.resolution()
    assert [d.evidence for d in found.diagnostics] == [
        {"upstream": "tools", "code": "cli.config-version-unsupported"}
    ]
    assert served(found) == {}
    # operator keys, limits, and unknown keys change nothing downstream
    broken.files["processkit.toml"] = toml(
        extra="\n[limits]\nfile-bytes = 1\n\n[unknown]\nkey = 1\n"
    )
    broken.commit()
    project.store(broken).use(("tools", broken, "main"))
    found = project.resolution()
    assert found.diagnostics == [] and len(served(found)) == 1
    # declares an upstream, commits no lock: its own items only
    loose = Repo("loose")
    loose.configure(upstreams=[("company", base.source, "v1.0.0")])
    loose.add(standard("loose-rule", rules=[rule("LOO-001")]))
    loose.commit()
    project = Project().store(base, loose).use(("loose", loose, "main"))
    found = project.resolution()
    assert [d.code for d in found.diagnostics] == [
        "inheritance.upstream-lock-invalid"
    ]
    assert found.diagnostics[0].evidence == {
        "upstream": "loose",
        "reason": "absent",
    }
    assert sorted(served(found)) == ["Standard/root/loose-rule"]
    # the serving lock differs from the upstream's own lock (N-11)
    middle = platform(base)
    project = Project().store(base, middle)
    project.configure(upstreams=[("platform", middle.source, "main")])
    project.lock(middle.entry("platform", "main"))
    found = project.resolution()
    assert found.state == lockfile.OUTDATED
    assert codes(found.diagnostics) == ["inheritance.lock-outdated"]
    assert len(served(found)) == 2


@pytest.mark.req("PK-INH-045", "PK-CLI-005", "PK-INH-002")
def test_lock_states_for_reads() -> None:
    """Every row of the N-01 table, with N-35."""
    project, base, middle = fixture()
    project.add(standard("local-rule", rules=[rule("LOC-001")]))
    bare = Project().add(standard("local-rule", rules=[rule("LOC-001")]))
    found = bare.resolution()
    assert (found.state, found.diagnostics) == (lockfile.NONE, [])
    assert found.lock_check.outcome == "passed"
    bare.lock()
    assert bare.resolution().state == lockfile.NONE
    # no upstream declared, lock with entries: served as it is
    kept = project.settings["upstreams"]
    project.configure()
    found = project.resolution()
    assert found.state == lockfile.OUTDATED
    assert codes(found.diagnostics) == ["inheritance.lock-outdated"]
    assert found.diagnostics[0].severity == "warning"
    assert len(served(found)) == 5
    assert found.lock_check.code == "inheritance.lock-outdated"
    # a re-sourced declaration: the entry's own source is used
    project.configure(upstreams=[("platform", "/srv/git/elsewhere", "main")])
    found = project.resolution()
    api = served(found)["Standard/root/api-design"]
    assert api.provenance["origin"]["source"] == middle.source
    # upstreams declared, lock absent: local items
    project.configure(upstreams=kept).unlock()
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.lock-outdated"]
    assert sorted(served(found)) == ["Standard/root/local-rule"]
    # an invalid lock: local items only, one diagnostic
    project.fs.put("/repo/processkit.lock", '{"kind": "Lock", "upstreams": []}')
    found = project.resolution()
    assert codes(found.diagnostics) == ["inheritance.lock-invalid"]
    assert found.diagnostics[0].evidence == {"reason": "schema"}
    assert sorted(served(found)) == ["Standard/root/local-rule"]
    assert found.lock_check.code == "inheritance.lock-invalid"
    project.fs.put("/repo/processkit.lock", "{not json")
    found = project.resolution()
    assert codes(found.diagnostics) == ["security.malformed-input"]
    assert found.state == lockfile.BROKEN
    # an entry that is not in the cache: nothing is served
    project.use(("platform", middle, "main"))
    project.cache.forget(base.source, base.resolve("v1.0.0"))
    found = project.resolution()
    assert [d.evidence for d in found.blocking] == [
        {"upstream": "platform/company"}
    ]
    assert found.blocking[0].code == "cli.upstream-not-fetched"
    assert found.fetched_check.code == "cli.upstream-not-fetched"
    project.cache.wipe()
    found = project.resolution()
    # what lies below a missing entry is not known to be needed
    assert [d.evidence["upstream"] for d in found.blocking] == ["platform"]
    # a recorded digest that differs from the entry is not fetched
    project.store(base, middle)
    entries = [
        e
        if e.name != "platform"
        else type(e)(e.name, e.source, e.ref, e.commit, "sha256:" + "0" * 64)
        for e in project.entries
    ]
    project.lock(*entries)
    found = project.resolution()
    assert [d.evidence["upstream"] for d in found.blocking] == ["platform"]


@pytest.mark.req("PK-INH-061", "PK-INH-062")
def test_journey_8_restricted_marks() -> None:
    base = company()
    base.add(standard("incident-runbook", rules=[rule("INC-001")]))
    base.configure(restricted=["Standard/incident-runbook", "Standard/missing"])
    base.commit("refs/tags/v1.0.0")
    middle = platform(base)
    project = Project().store(base, middle).use(("company", base, "v1.0.0"))
    found = project.resolution()
    # the unknown name is a warning in company only
    assert found.diagnostics == []
    runbook = served(found)["Standard/root/incident-runbook"]
    assert runbook.provenance["restricted"] is True
    assert runbook.provenance["restrictedBy"] == "company"
    other = served(found)["Standard/root/code-review"]
    assert other.provenance["restricted"] is False
    project = Project().store(base, middle).use(("platform", middle, "main"))
    runbook = served(project.resolution())["Standard/root/incident-runbook"]
    assert runbook.provenance["restrictedBy"] == "platform/company"
    own = Project().add(standard("incident-runbook", rules=[rule("INC-001")]))
    own.configure(restricted=["Standard/incident-runbook", "Standard/missing"])
    found = own.resolution()
    assert codes(found.diagnostics) == ["inheritance.restricted-unknown-item"]
    assert found.diagnostics[0].severity == "warning"
    assert found.diagnostics[0].evidence == {"item": "Standard/missing"}


@pytest.mark.req("PK-INH-010", "PK-TEST-003")
def test_resolution_does_not_depend_on_any_order() -> None:
    """Property test: declaration order, lock entry order, and file
    order are shuffled; the canonical bytes stay the same."""
    project, base, middle, security = diamond()
    project.add(
        override("api-design", "platform", "2.0.0", addRules=[rule("API-003")]),
        standard("local-rule", rules=[rule("LOC-001")]),
    )
    expected = canonical(project.resolution())
    generator = random.Random(4)
    declared = list(project.settings["upstreams"])
    for _ in range(8):
        generator.shuffle(declared)
        project.configure(upstreams=declared)
        entries = [e.to_json() for e in project.entries]
        generator.shuffle(entries)
        import json

        project.fs.put(
            "/repo/processkit.lock",
            json.dumps(
                {
                    "apiVersion": lockfile.API_VERSION,
                    "kind": "Lock",
                    "upstreams": entries,
                }
            ),
        )
        files = list(project.fs.files.items())
        generator.shuffle(files)
        project.fs.files = dict(files)
        assert canonical(project.resolution()) == expected
