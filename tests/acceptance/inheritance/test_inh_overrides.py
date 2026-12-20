"""Explicit overrides, final items and rules, override effects, and
stale overrides: inheritance@v1 journeys 2, 3, and 10, content-kinds@v1
journey 11."""

from __future__ import annotations

import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part2 as h2
import pytest

SCHEMA_CODES = ("content-kinds.schema-violation",
                "content-kinds.missing-field")
CODE_REVIEW = hi.std_path("code-review")
API = hi.std_path("api-design")


@pytest.fixture
def w(cli, git, tmp_path):
    return hi.world(cli, git, tmp_path)


def check(cli, repo, *items):
    hi.write(repo, *items)
    return hi.validate(cli, repo)


# --- journey 2 -------------------------------------------------------------

@pytest.mark.req("inheritance/J2", "PK-INH-011", "PK-INH-012",
                 "PK-INH-050", "PK-INH-054", "PK-TEST-003")
def test_journey_2_local_item_that_collides_without_an_override(cli, w):
    pay = w.payments
    local = hi.std("code-review", summary="A local review policy.")

    # 1: same kind and name, no override: a conflict.
    found = hi.fails(check(cli, pay, local), "inheritance.conflict",
                     names="code-review")
    assert found["scope"] == "item", found

    # 2: an override must state a reason (schema of the Standard).
    doc = hi.replacing(local, "platform", "1.0.0")
    del doc["spec"]["overrides"]["reason"]
    result = check(cli, pay, doc)
    env = h2.envelope(result, rc=1)
    found = [d for d in env["diagnostics"]
             if d["code"] in SCHEMA_CODES and d.get("file") == CODE_REVIEW
             and d.get("pointer", "").startswith("/spec/overrides")
             and hi.mentions(d, "reason")]
    assert found, env["diagnostics"]
    assert found[0]["severity"] == "error"
    assert found[0]["category"] == "validation"

    # 3: a complete replace override validates and is served.
    doc = hi.replacing(local, "platform", "1.0.0")
    hi.passes(check(cli, pay, doc))
    served = hi.item(cli, pay, "Standard", "code-review")
    assert served["spec"]["summary"] == "A local review policy."

    # 4: the override must name the overriding item's own name.
    doc["spec"]["overrides"]["name"] = "review-policy"
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-name-mismatch")
    assert found["scope"] == "item", found

    # 5: company is not a declared upstream of payments-api.
    doc["spec"]["overrides"]["name"] = "code-review"
    doc["spec"]["overrides"]["upstream"] = "company"
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-target-not-found")
    assert found["scope"] == "item", found
    # The entry name of the transitive upstream is not a declared name
    # either (PK-INH-050: "shall name the declared upstream").
    doc["spec"]["overrides"]["upstream"] = "platform/company"
    hi.fails(check(cli, pay, doc),
             "inheritance.override-target-not-found")


@pytest.mark.req("PK-INH-012", "PK-STD-006", "PK-INH-050")
@pytest.mark.parametrize("member",
                         ["upstream", "name", "version", "reason",
                          "effect"])
def test_override_needs_every_required_member(cli, w, member):
    doc = hi.replacing(hi.std("code-review"), "platform", "1.0.0")
    del doc["spec"]["overrides"][member]
    result = check(cli, w.payments, doc)
    env = h2.envelope(result, rc=1)
    assert [d for d in env["diagnostics"]
            if d["code"] in SCHEMA_CODES and d["severity"] == "error"
            and d.get("file") == CODE_REVIEW], env["diagnostics"]


@pytest.mark.req("PK-INH-050", "PK-INH-012")
def test_override_of_an_item_no_upstream_provides(cli, w):
    doc = hi.replacing(hi.std("brand-new"), "platform", "1.0.0")
    hi.fails(check(cli, w.payments, doc),
             "inheritance.override-target-not-found")


@pytest.mark.req("PK-INH-011", "PK-INH-054")
def test_conflict_is_reported_in_item_status_and_not_hidden(cli, w):
    """interfaces.yaml errors: inheritance.conflict is reported by
    validate and by read commands in the item status."""
    pay = w.payments
    hi.write(pay, hi.std("code-review"))
    result = cli("get", "Standard", "code-review", "-o", "json", cwd=pay)
    env = h2.envelope(result)
    status_codes = []
    if env["data"] is not None:
        status = env["data"]["status"]
        assert status["validation"]["outcome"] == "invalid"
        status_codes = [d["code"]
                        for d in status["validation"]["diagnostics"]]
    reported = status_codes + h2.codes(env)
    assert "inheritance.conflict" in reported, reported
    # Other inherited items are still served.
    others = cli("get", "Standard", "-o", "json", cwd=pay)
    names = h2.envelope(others)["data"]["items"]
    assert {"api-design", "secure-coding", "release-notes"} <= {
        e["ref"]["name"] for e in names}


# --- journey 3 -------------------------------------------------------------

@pytest.fixture
def finals(cli, git, w):
    """Journey 3 preconditions: code-review is final from v1.1.0."""
    hi.bump_company(cli, git, w, "v1.1.0",
                    hi.std("code-review", final=True))
    hi.relock(cli, git, w.payments)
    return w


def secure_replace(change) -> dict:
    doc = hi.replacing(hi.secure_coding(), "platform", "1.0.0")
    change({r["id"]: r for r in doc["spec"]["rules"]}, doc)
    return doc


@pytest.mark.req("inheritance/J3", "PK-INH-013", "PK-INH-051",
                 "PK-INH-052", "PK-INH-042", "PK-INH-043", "PK-TEST-003")
def test_journey_3_final_items_and_final_rules(cli, git, finals):
    pay = finals.payments
    assert hi.entries(pay)["platform/company"]["commit"] == hi.head(
        git, finals.company, "v1.1.0")

    # 1: a replace override changes the level of a final rule.
    doc = secure_replace(
        lambda by_id, _: by_id["SEC-002"].update(level="SHOULD"))
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-final-rule")
    assert found["evidence"]["rule"] == "SEC-002", found
    assert found["scope"] == "item", found

    # 2: dropping `final` changes the rule (absent equals false).
    doc = secure_replace(lambda by_id, _: by_id["SEC-002"].pop("final"))
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-final-rule")
    assert found["evidence"]["rule"] == "SEC-002", found

    # 3: the final rule unchanged, a non-final rule changed: valid.
    doc = secure_replace(
        lambda by_id, _: by_id["SEC-001"].update(level="SHOULD"))
    hi.passes(check(cli, pay, doc))
    assert hi.rules(hi.item(cli, pay, "Standard", "secure-coding")) == [
        ("SEC-001", "SHOULD"), ("SEC-002", "MUST")]

    # 4: an amend override names the final rule in ruleLevels.
    doc = hi.amend("secure-coding", "platform", "1.0.0",
                   rule_levels=[hi.level("SEC-002", "SHOULD")])
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-final-rule")
    assert found["evidence"]["rule"] == "SEC-002", found

    # 5: a replace override of a final item.
    (pay / hi.std_path("secure-coding")).unlink()
    doc = hi.replacing(hi.std("code-review"), "platform", "1.0.0")
    found = hi.fails(check(cli, pay, doc),
                     "inheritance.override-final-item",
                     names="code-review")
    assert found["scope"] == "item", found


@pytest.mark.req("PK-INH-052", "PK-INH-013")
def test_replace_override_that_omits_a_final_rule(cli, w):
    """PK-INH-052: a replace override changes a final rule when it has
    no rule with that rule's id."""
    def drop(_by_id, doc):
        doc["spec"]["rules"] = [r for r in doc["spec"]["rules"]
                                if r["id"] != "SEC-002"]
    found = hi.fails(check(cli, w.payments, secure_replace(drop)),
                     "inheritance.override-final-rule")
    assert found["evidence"]["rule"] == "SEC-002", found


@pytest.mark.req("PK-INH-052", "PK-INH-013")
@pytest.mark.parametrize("member, value", [
    ("text", "A weaker wording."), ("rationale", "Added locally."),
    ("final", False)])
def test_replace_override_changes_a_final_rule_by_any_member(
        cli, w, member, value):
    """Unchanged means equal as a JSON value (PK-INH-052)."""
    doc = secure_replace(
        lambda by_id, _: by_id["SEC-002"].update({member: value}))
    found = hi.fails(check(cli, w.payments, doc),
                     "inheritance.override-final-rule")
    assert found["evidence"]["rule"] == "SEC-002", found


@pytest.mark.req("PK-INH-052", "PK-INH-013", "PK-INH-051")
def test_replace_override_may_reorder_and_add_around_a_final_rule(cli, w):
    def change(_by_id, doc):
        doc["spec"]["rules"] = [hi.rule("LOC-001", "MAY"),
                                *reversed(doc["spec"]["rules"])]
    doc = secure_replace(change)
    hi.passes(check(cli, w.payments, doc))
    assert hi.rules(hi.item(cli, w.payments, "Standard",
                            "secure-coding")) == [
        ("LOC-001", "MAY"), ("SEC-002", "MUST"), ("SEC-001", "MUST")]


@pytest.mark.req("PK-INH-052", "PK-INH-013")
def test_amend_may_add_rules_and_change_non_final_rules(cli, w):
    doc = hi.amend("secure-coding", "platform", "1.0.0",
                   rule_levels=[hi.level("SEC-001", "SHOULD")],
                   add_rules=[hi.rule("SEC-003", "MAY")])
    hi.passes(check(cli, w.payments, doc))
    served = hi.item(cli, w.payments, "Standard", "secure-coding")
    assert hi.rules(served) == [("SEC-001", "SHOULD"), ("SEC-002", "MUST"),
                                ("SEC-003", "MAY")]
    assert served["spec"]["rules"][1]["final"] is True


@pytest.mark.req("PK-INH-013", "PK-INH-052")
def test_amend_override_of_a_final_item_fails_too(cli, git, finals):
    """override_effects.final_item: fails for every effect."""
    doc = hi.amend("code-review", "platform", "1.0.0",
                   add_rules=[hi.rule("LOC-001", "MAY")])
    hi.fails(check(cli, finals.payments, doc),
             "inheritance.override-final-item", names="code-review")


@pytest.mark.req("PK-INH-013", "PK-INH-046", "PK-TEST-003")
def test_final_rule_set_two_levels_up_binds_the_project(cli, git, w):
    """company marks SEC-002 final; payments-api inherits it through
    platform. A final mark holds along the whole chain."""
    doc = hi.amend("secure-coding", "platform", "1.0.0",
                   rule_levels=[hi.level("SEC-002", "MAY")])
    hi.fails(check(cli, w.payments, doc),
             "inheritance.override-final-rule")
    # The middle level cannot change it either.
    doc = hi.amend("secure-coding", "company", "1.0.0",
                   rule_levels=[hi.level("SEC-002", "MAY")])
    hi.fails(check(cli, w.platform, doc),
             "inheritance.override-final-rule")


# --- journey 10 ------------------------------------------------------------

@pytest.mark.req("inheritance/J10", "PK-INH-012", "PK-INH-051",
                 "PK-INH-055", "PK-STD-006", "PK-STD-007")
def test_journey_10_override_effects(cli, git, w):
    pay = w.payments
    upstream_item = hi.api_design()
    added = hi.rule("API-003", "MAY", text="Version every endpoint.")

    # 1: addRules appends after the upstream rules.
    doc = hi.amend("api-design", "platform", "2.0.0", add_rules=[added])
    hi.passes(check(cli, pay, doc))
    first = hi.item(cli, pay, "Standard", "api-design")
    for member in ("title", "summary", "version"):
        assert first["spec"][member] == upstream_item["spec"][member]
    assert hi.rules(first) == [("API-001", "MUST"), ("API-002", "SHOULD"),
                               ("API-003", "MAY")]
    assert first["spec"]["rules"][2] == added

    # 2: ruleLevels changes one level; every other member is unchanged.
    doc["spec"]["overrides"]["ruleLevels"] = [
        hi.level("API-001", "SHOULD")]
    hi.passes(check(cli, pay, doc))
    second = hi.item(cli, pay, "Standard", "api-design")
    assert second["spec"]["rules"][0]["level"] == "SHOULD"
    second["spec"]["rules"][0]["level"] = "MUST"
    assert second["spec"] == first["spec"]
    assert second["metadata"] == first["metadata"]

    # 3: ruleLevels names a rule the upstream item does not have.
    doc["spec"]["overrides"]["ruleLevels"] = [
        hi.level("API-009", "SHOULD")]
    hi.fails(check(cli, pay, doc), "content-kinds.override-unknown-rule")

    # 4: addRules repeats an upstream rule id.
    doc["spec"]["overrides"]["ruleLevels"] = [
        hi.level("API-001", "SHOULD")]
    doc["spec"]["overrides"]["addRules"] = [dict(added, id="API-001")]
    hi.fails(check(cli, pay, doc),
             "content-kinds.override-duplicate-rule")

    # 5: a complete replace override is served in place of the item.
    local = hi.std("api-design", "3.0.0", [
        hi.rule("API-001", text="A local wording."),
        hi.rule("API-002", "SHOULD", text="Another local wording.")],
        summary="The local API rules.")
    doc = hi.replacing(local, "platform", "2.0.0")
    hi.passes(check(cli, pay, doc))
    described = hi.describe(cli, pay, "Standard", "api-design")
    prov = described["status"]["provenance"]
    assert [o["effect"] for o in prov["overrides"]] == ["replace"]
    assert prov["origin"] == hi.location(
        "platform", w.platform, hi.head(git, w.platform), API)
    assert described["spec"]["summary"] == "The local API rules."
    served = hi.item(cli, pay, "Standard", "api-design")
    assert served["spec"]["version"] == "3.0.0"
    assert [r["text"] for r in served["spec"]["rules"]] == [
        "A local wording.", "Another local wording."]


@pytest.mark.req("PK-INH-051", "PK-INH-015", "PK-INH-055", "PK-SEC-002")
def test_amended_item_is_served_alike_by_list_get_and_describe(cli, w):
    pay = w.payments
    hi.write(pay, hi.amend("api-design", "platform", "2.0.0",
                           rule_levels=[hi.level("API-002", "MUST")]))
    full = hi.item(cli, pay, "Standard", "api-design")["status"]
    listed = hi.listing(cli, pay)["api-design"]
    described = hi.describe(cli, pay, "Standard", "api-design")
    assert listed["status"]["provenance"] == full["provenance"]
    assert described["status"]["provenance"] == full["provenance"]
    assert listed["item"]["spec"]["version"] == "2.0.0"
    assert listed["item"]["spec"]["title"] == (
        hi.api_design()["spec"]["title"])
    assert listed["status"]["validation"]["outcome"] == "valid"


# --- stale overrides -------------------------------------------------------

@pytest.mark.req("PK-INH-016", "PK-INH-053", "PK-INH-055", "PK-INH-054",
                 "PK-TEST-003")
@pytest.mark.parametrize("effect", ["amend", "replace"])
def test_stale_override_fails_validation_and_still_applies(
        cli, git, w, effect):
    pay = w.payments
    if effect == "amend":
        doc = hi.amend("api-design", "platform", "2.0.0",
                       rule_levels=[hi.level("API-002", "MUST")])
    else:
        doc = hi.replacing(hi.std("api-design", "9.0.0"), "platform",
                           "2.0.0")
    hi.passes(check(cli, pay, doc))
    git.commit_all(pay, "override")
    hi.write(w.platform, hi.api_design("2.1.0"))
    git.commit_all(w.platform, "api-design 2.1.0")
    hi.relock(cli, git, pay, "platform")

    found = hi.fails(hi.validate(cli, pay), "inheritance.override-stale",
                     names="api-design")
    assert found["evidence"]["overrideVersion"] == "2.0.0", found
    assert found["evidence"]["upstreamVersion"] == "2.1.0", found
    assert found["scope"] == "item", found
    # The override still applies, and provenance flags it.
    result = cli("get", "Standard", "api-design", "--level", "1", "-o",
                 "json", cwd=pay)
    served = h2.envelope(result, command="get item")["data"]
    overrides = hi.provenance(served["status"])["overrides"]
    assert [(o["version"], o["stale"], o["effect"])
            for o in overrides] == [("2.0.0", True, effect)]
    # content-kinds@v1 serves an invalid item without spec members; the
    # contract does not say whether a stale override makes the item
    # invalid, so the applied content is checked where it is served.
    if "rules" in served.get("spec", {}):
        if effect == "amend":
            assert served["spec"]["version"] == "2.1.0"
            assert hi.rules(served)[1] == ("API-002", "MUST")
        else:
            assert served["spec"]["version"] == "9.0.0"
    # Naming the new version ends the staleness.
    doc["spec"]["overrides"]["version"] = "2.1.0"
    hi.passes(check(cli, pay, doc))
    overrides = hi.item(cli, pay, "Standard", "api-design")["status"][
        "provenance"]["overrides"]
    assert [o["stale"] for o in overrides] == [False]


# --- content-kinds journey 11 ----------------------------------------------

def git_branching() -> dict:
    return hi.std("git-branching", "1.0.0",
                  [hi.rule("GB-001"), hi.rule("GB-002", final=True)])


@pytest.fixture
def ck(cli, git, tmp_path):
    """content-kinds journey 11 preconditions."""
    company = hi.governing(
        cli, git, tmp_path / "company", git_branching(),
        hm.ticket_handling(), h2.role("triager"), hm.triage_ticket(),
        hm.issue_tracker())
    repo = hi.project(cli, git, tmp_path / "downstream",
                      hi.upstream("company", company, "main"))
    hi.fetch_lock(cli, git, repo)
    return repo


def branching_amend() -> dict:
    return hi.amend(
        "git-branching", "company", "1.0.0",
        rule_levels=[hi.level("GB-001", "SHOULD")],
        add_rules=[hi.rule("LOCAL-001", "MAY")])


@pytest.mark.req("content-kinds/J11", "PK-STD-006", "PK-STD-007",
                 "PK-CONT-023", "PK-INH-051", "PK-INH-050")
def test_content_kinds_journey_11_overriding_inherited_items(cli, ck):
    # 1: amend; the served item is the upstream item, amended.
    hi.passes(check(cli, ck, branching_amend()))
    served = hi.item(cli, ck, "Standard", "git-branching")
    assert hi.rules(served) == [("GB-001", "SHOULD"), ("GB-002", "MUST"),
                                ("LOCAL-001", "MAY")]
    upstream_spec = git_branching()["spec"]
    for member in ("title", "version", "status", "owner", "summary",
                   "triggers", "applicability"):
        assert served["spec"][member] == upstream_spec[member], member
    assert served["disclosure"]["level"] == 1

    # 2: four invalid variants, one at a time.
    def variant(change) -> dict:
        doc = branching_amend()
        change(doc["spec"])
        return doc

    doc = variant(lambda s: s["overrides"]["ruleLevels"][0].update(
        rule="GB-009"))
    hi.fails(check(cli, ck, doc), "content-kinds.override-unknown-rule")
    doc = variant(lambda s: s["overrides"]["addRules"][0].update(
        id="GB-001"))
    hi.fails(check(cli, ck, doc), "content-kinds.override-duplicate-rule")
    doc = variant(lambda s: s.update(title="Not allowed here"))
    hi.fails(check(cli, ck, doc), "content-kinds.schema-violation")

    def strip(spec):
        del spec["overrides"]["addRules"]
        del spec["overrides"]["ruleLevels"]
    hi.fails(check(cli, ck, variant(strip)),
             "content-kinds.schema-violation")

    # 3: a complete Standard with effect replace.
    local = hi.replacing(git_branching(), "company", "1.0.0")
    local["spec"]["summary"] = "The local branching rules."
    hi.passes(check(cli, ck, local))
    served = hi.item(cli, ck, "Standard", "git-branching")
    assert served["spec"]["summary"] == "The local branching rules."

    # 4: a ProcessSpecification allows replace only.
    process = hi.replacing(hm.ticket_handling(), "company", "1.0.0")
    process["spec"]["summary"] = "The local ticket process."
    hi.passes(check(cli, ck, process))
    served = hi.item(cli, ck, "ProcessSpecification", "ticket-handling")
    assert served["spec"]["summary"] == "The local ticket process."
    assert [o["effect"] for o in
            served["status"]["provenance"]["overrides"]] == ["replace"]
    process["spec"]["overrides"]["effect"] = "amend"
    hi.fails(check(cli, ck, process), "content-kinds.schema-violation")


@pytest.mark.req("PK-CONT-023", "PK-INH-050", "PK-INH-011", "PK-INH-051")
@pytest.mark.parametrize("kind, build", [
    ("Skill", hm.triage_ticket), ("MCPServer", hm.issue_tracker),
    ("ProcessSpecification", hm.ticket_handling)])
def test_other_kinds_conflict_without_and_replace_with_an_override(
        cli, ck, kind, build):
    local = build()
    name = local["metadata"]["name"]
    local["spec"]["summary"] = f"The local {kind}."
    hi.fails(check(cli, ck, local), "inheritance.conflict", names=name)
    version = local["spec"].get("version", "1.0.0")
    hi.passes(check(cli, ck, hi.replacing(local, "company", version)))
    described = hi.describe(cli, ck, kind, name)
    assert described["spec"]["summary"] == f"The local {kind}."
    prov = described["status"]["provenance"]
    assert prov["origin"]["upstream"] == "company"
    assert [(o["effect"], o["upstream"], o["name"])
            for o in prov["overrides"]] == [("replace", "company", name)]


@pytest.mark.req("PK-CONT-023", "PK-INH-013", "PK-INH-052")
@pytest.mark.parametrize("kind, build", [
    ("Skill", hm.triage_ticket), ("MCPServer", hm.issue_tracker),
    ("ProcessSpecification", hm.ticket_handling)])
def test_final_items_of_other_kinds_cannot_be_overridden(
        cli, git, tmp_path, kind, build):
    final = build()
    final["spec"]["final"] = True
    name = final["metadata"]["name"]
    company = hi.governing(
        cli, git, tmp_path / "company", hm.ticket_handling(),
        h2.role("triager"), hm.triage_ticket(), hm.issue_tracker())
    hi.write(company, final)
    git.commit_all(company, "final item")
    repo = hi.project(cli, git, tmp_path / "downstream",
                      hi.upstream("company", company, "main"))
    hi.fetch_lock(cli, git, repo)
    hi.passes(hi.validate(cli, repo))
    local = build()
    version = local["spec"].get("version", "1.0.0")
    hi.fails(check(cli, repo, hi.replacing(local, "company", version)),
             "inheritance.override-final-item", names=name)


@pytest.mark.req("PK-INH-050", "PK-INH-011")
def test_kind_without_overrides_is_always_a_conflict(cli, git, tmp_path):
    """PK-INH-050: a local item of a kind without spec.overrides that has
    the identity of an inherited item is a conflict (here: a Role)."""
    company = hi.governing(cli, git, tmp_path / "company",
                           h2.role("triager"))
    repo = hi.project(cli, git, tmp_path / "downstream",
                      hi.upstream("company", company, "main"))
    hi.fetch_lock(cli, git, repo)
    hi.passes(hi.validate(cli, repo))
    hi.fails(check(cli, repo, h2.role("triager")),
             "inheritance.conflict", names="triager")
