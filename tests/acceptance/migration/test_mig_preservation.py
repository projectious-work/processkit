"""v0-migration@v1 journey 5: unknown fields are kept as annotations or
the run stops; the per-run field-level preservation report
(PK-MIG-005, PK-MIG-014 to PK-MIG-017, PK-MIG-026)."""

from __future__ import annotations

import helpers_migration as m
import pytest

SHORT_ID = "DEC-20260601_0000-Short"
LONG_ID = "DEC-20260602_0000-Long"
SHORT = f"context/decisions/{SHORT_ID}.md"
LONG = f"context/decisions/{LONG_ID}.md"
SHORT_TARGET = f"context/decisions/{m.name_from_id(SHORT_ID)}.md"
LONG_TARGET = f"context/decisions/{m.name_from_id(LONG_ID)}.md"
RELATED = ["DEC-20260101_0000-A", "DEC-20260102_0000-B"]
RELATED_KEY = m.PREFIX + "spec/related"


def _dec(v0_id: str, **kwargs) -> str:
    return m.simple_dec(v0_id, **kwargs)


def _one(cli, git, repo, text: str, name: str = "DEC-20260601_0000-One"):
    """A repository with one v0 decision record; returns its path."""
    path = f"context/decisions/{name}.md"
    m.minimal(cli, git, repo, {path: text})
    return path


@pytest.fixture
def unknown(cli, git, repo):
    """Journey 5 state: one decision record with the unknown field
    spec.related (a short list), another with an unknown field whose
    canonical JSON value is longer than 4096 characters."""
    return m.minimal(cli, git, repo, {
        SHORT: _dec(SHORT_ID, spec=f"  related: {m.flow(RELATED)}\n"),
        LONG: _dec(LONG_ID, spec=f"  blob: {m.flow('x' * 5000)}\n"),
    })


@pytest.mark.req("PK-MIG-005", "PK-MIG-016", "PK-MIG-017", "PK-MIG-020",
                 "PK-MIG-021", "PK-MIG-026", "v0-migration/J5")
def test_too_long_field_is_reported_and_short_field_is_annotated(
        cli, unknown):
    before = m.snapshot(unknown)
    env = m.result(m.migrate(cli, unknown, "--dry-run"), rc=1)
    action = m.manual_action(env, m.NOT_PRESERVABLE, LONG)
    assert action.get("pointer") == "/spec/blob"
    assert m.errors(env) == [(m.NOT_PRESERVABLE, LONG)]
    short = m.item(env["data"], SHORT)
    assert short["status"] == "convertible"
    assert m.treatments(short, "/spec/related") == {
        ("annotated", RELATED_KEY)}
    assert m.item(env["data"], LONG)["status"] == "blocked"
    planned = {c["path"] for c in env["plan"]["changes"]}
    assert SHORT_TARGET in planned and SHORT in planned
    assert LONG_TARGET not in planned and LONG not in planned
    assert m.snapshot(unknown) == before


@pytest.mark.req("PK-MIG-005", "PK-MIG-017", "PK-MIG-021",
                 "v0-migration/J5")
def test_run_with_unpreservable_field_writes_nothing(cli, unknown):
    before = m.snapshot(unknown)
    env = m.result(m.migrate(cli, unknown, "--yes"), rc=1)
    assert env["outcome"] == "failed"
    assert env["changes"] == []
    assert m.diags(env, m.NOT_PRESERVABLE, LONG)
    assert m.snapshot(unknown) == before
    assert not (unknown / SHORT_TARGET).exists()


@pytest.mark.req("PK-MIG-005", "PK-MIG-016", "v0-migration/J5")
def test_unknown_field_is_kept_as_canonical_json_annotation(
        cli, git, unknown):
    git("rm", "-q", LONG, cwd=unknown)
    git("commit", "-q", "-m", "drop long", cwd=unknown)
    m.result(m.migrate(cli, unknown, "--yes"), rc=0)
    front, _ = m.read_decision(unknown / SHORT_TARGET)
    assert front["metadata"]["annotations"][RELATED_KEY] == m.jcs(RELATED)
    assert "related" not in front["spec"]
    env = m.validate(cli, unknown)
    assert not [d for d in env["diagnostics"] if d["severity"] == "error"
                and d.get("file") == SHORT_TARGET]


@pytest.mark.req("PK-MIG-005", "PK-MIG-016")
def test_unknown_members_of_root_and_metadata_are_annotated(
        cli, git, repo):
    nested = {"b": [1, 2], "a": {"z": None, "y": True}}
    path = _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One",
        root="owner_note: Keep me\n",
        meta=f"  tags: {m.flow(['x', 'y'])}\n",
        spec=f"  nested: {m.flow(nested)}\n  count: 3\n"))
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    entry = m.item(env["data"], path)
    for pointer in ("/owner_note", "/metadata/tags", "/spec/nested",
                    "/spec/count"):
        assert m.treatments(entry, pointer) == {
            ("annotated", m.key(pointer))}, pointer
    front, _ = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-one.md")
    notes = front["metadata"]["annotations"]
    assert notes[m.key("/owner_note")] == m.jcs("Keep me")
    assert notes[m.key("/metadata/tags")] == m.jcs(["x", "y"])
    assert notes[m.key("/spec/nested")] == m.jcs(nested)
    assert notes[m.key("/spec/count")] == "3"
    assert set(front) == {"apiVersion", "kind", "metadata", "spec"}


@pytest.mark.req("PK-MIG-026", "PK-MIG-016", "PK-MIG-022",
                 "v0-migration/J8")
@pytest.mark.parametrize("layout", list(m.LAYOUTS))
def test_decision_record_fields_report_states_every_treatment(
        cli, git, repo, layout):
    v = m.build(cli, git, repo, layout)
    data = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)["data"]
    assert m.fields(m.item(data, v.dec_main)) == (
        m.expected_dec_main_fields())


@pytest.mark.req("PK-MIG-026", "PK-MIG-016", "v0-migration/J8")
def test_process_fields_report(cli, git, repo):
    v = m.build(cli, git, repo, "v0.24")
    data = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)["data"]
    entry = m.item(data, v.proc_src)
    mapped = {
        "/kind": "/kind",
        "/metadata/version": "/spec/version",
        "/spec/name": "/metadata/name",
        "/spec/description": "/spec/summary",
        "/spec/triggers": "/spec/triggers",
    }
    for source, target in mapped.items():
        assert m.treatments(entry, source) == {("mapped", target)}, source
    for source in ("/apiVersion", "/metadata/id", "/metadata/created",
                   "/spec/roles", "/spec/steps",
                   "/spec/definition_of_done", "/spec/parallel",
                   "/spec/retryable"):
        assert m.treatments(entry, source) == {
            ("annotated", m.key(source))}, source
    assert m.treatments(entry, "/spec/v1") == {("supplement", None)}
    assert m.treatments(entry, "body") == {
        ("mapped", "/spec/title"), ("annotated", m.PREFIX + "body")}


@pytest.mark.req("PK-MIG-026", "PK-MIG-016", "v0-migration/J8")
def test_artifact_fields_report(cli, git, repo):
    v = m.build(cli, git, repo, "v0.28")
    data = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)["data"]
    entry = m.item(data, v.proc_src)
    for source, target in {"/kind": "/kind", "/spec/name": "/spec/title",
                           "/spec/version": "/spec/version",
                           "/spec/owner": "/spec/owner"}.items():
        assert m.treatments(entry, source) == {("mapped", target)}, source
    for source in ("/apiVersion", "/metadata/id", "/metadata/created"):
        assert m.treatments(entry, source) == {
            ("annotated", m.key(source))}, source
    assert {t for t, _ in m.treatments(entry, "/spec/kind")} == {"mapped"}
    assert m.treatments(entry, "/spec/v1") == {("supplement", None)}
    assert m.treatments(entry, "body") == {
        ("annotated", m.PREFIX + "body")}


@pytest.mark.req("PK-MIG-026", "PK-MIG-016", "v0-migration/J8")
@pytest.mark.parametrize("layout", ["v0.8", "v0.28"])
def test_skill_fields_report_and_no_annotations(cli, git, repo, layout):
    v = m.build(cli, git, repo, layout)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    entry = m.item(env["data"], v.skill_sources(m.SKILL_EVENT)[0])
    base = f"context/skills/{m.SKILL_EVENT}"
    assert m.treatments(entry, "SKILL.md") == {
        ("kept", f"{base}/SKILL.md")}
    assert m.treatments(entry, "references/guide.md") == {
        ("kept", f"{base}/references/guide.md")}
    for source, target in {
            "/name": "/metadata/name",
            "/description": "/spec/summary",
            "/metadata/processkit/version": "/spec/version",
            "/metadata/processkit/uses": "/spec/dependencies",
            "body": "/spec/title"}.items():
        assert m.treatments(entry, source) == {("mapped", target)}, source
    assert m.treatments(entry, "/metadata/processkit/v1") == {
        ("supplement", None)}
    for source in ("/license", "/metadata/processkit/id",
                   "/metadata/processkit/created",
                   "/metadata/processkit/category",
                   "/metadata/processkit/layer"):
        assert {t for t, _ in m.treatments(entry, source)} == {
            "kept"}, source
    assert not [f for f in entry["fields"]
                if f["treatment"] == "annotated"]
    item = m.read_json(repo / base / "skill.json")
    assert "annotations" not in item["metadata"]


# --- annotation limits (ontology@v1 metadata.annotations) -----------------

@pytest.mark.req("PK-MIG-017", "PK-MIG-016")
@pytest.mark.parametrize("length,ok", [(4094, True), (4095, False)])
def test_annotation_value_limit_is_4096_characters(
        cli, git, repo, length, ok):
    """A string of n characters has a canonical JSON value of n + 2."""
    path = _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One",
        spec=f"  blob: {m.flow('x' * length)}\n"))
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0 if ok else 1)
    entry = m.item(env["data"], path)
    if ok:
        assert entry["status"] == "convertible"
        assert m.treatments(entry, "/spec/blob") == {
            ("annotated", m.key("/spec/blob"))}
    else:
        assert entry["status"] == "blocked"
        action = m.manual_action(env, m.NOT_PRESERVABLE, path)
        assert action.get("pointer") == "/spec/blob"


@pytest.mark.req("PK-MIG-017", "PK-MIG-016")
@pytest.mark.parametrize("length,ok", [(281, True), (282, False)])
def test_annotation_key_limit_is_317_characters(
        cli, git, repo, length, ok):
    name = "k" * length
    assert len(m.key(f"/spec/{name}")) == 317 + (0 if ok else 1)
    path = _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One", spec=f"  {name}: 1\n"))
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0 if ok else 1)
    entry = m.item(env["data"], path)
    assert entry["status"] == ("convertible" if ok else "blocked")
    if not ok:
        action = m.manual_action(env, m.NOT_PRESERVABLE, path)
        assert action.get("pointer") == f"/spec/{name}"


@pytest.mark.req("PK-MIG-017", "PK-MIG-016")
@pytest.mark.parametrize("extra,ok", [(62, True), (63, False)])
def test_annotation_count_limit_is_64(cli, git, repo, extra, ok):
    """apiVersion and metadata.id are annotated; ``extra`` unknown
    fields are added to them."""
    lines = "".join(f"  extra_{i:02d}: {i}\n" for i in range(extra))
    path = _one(cli, git, repo, _dec("DEC-20260601_0000-One", spec=lines))
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0 if ok else 1)
    entry = m.item(env["data"], path)
    if ok:
        assert entry["status"] == "convertible"
        assert len([f for f in entry["fields"]
                    if f["treatment"] == "annotated"]) == 64
    else:
        assert entry["status"] == "blocked"
        m.manual_action(env, m.NOT_PRESERVABLE, path)


@pytest.mark.req("PK-MIG-017")
def test_two_fields_with_the_same_annotation_key_are_reported(
        cli, git, repo):
    """The Markdown body of a Process is annotated with the key
    ``.../body``; a root member ``body`` gets the same key."""
    path = f"context/processes/{m.PROC_ID}.md"
    m.minimal(cli, git, repo, {
        path: m.process_text(root="body: front matter member\n")})
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    m.manual_action(env, m.NOT_PRESERVABLE, path)
    assert m.item(env["data"], path)["status"] == "blocked"
    assert m.snapshot(repo) == before


# --- rules that do not apply; supplement values ---------------------------

@pytest.mark.req("PK-MIG-014", "PK-MIG-016")
def test_labels_that_are_not_valid_v1_labels_are_annotated(
        cli, git, repo):
    labels = {"area": "has space"}
    path = _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One",
        meta=f"  labels: {m.flow(labels)}\n"))
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    assert m.treatments(m.item(env["data"], path), "/metadata/labels") == {
        ("annotated", m.key("/metadata/labels"))}
    front, _ = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-one.md")
    assert "labels" not in front["metadata"]
    assert front["metadata"]["annotations"][
        m.key("/metadata/labels")] == m.jcs(labels)


@pytest.mark.req("PK-MIG-006", "PK-MIG-014", "PK-MIG-018")
def test_date_that_is_not_rfc3339_is_not_guessed(cli, git, repo):
    path = _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One", decided_at="last Tuesday"))
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    entry = m.item(env["data"], path)
    assert entry["status"] == "blocked"
    assert m.treatments(entry, "/spec/decided_at") == {
        ("annotated", m.key("/spec/decided_at"))}
    m.manual_action(env, m.ITEM_INVALID, path)
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-006", "PK-MIG-018")
@pytest.mark.parametrize("state", ["draft", "approved"])
def test_state_that_is_not_a_v1_status_blocks(cli, git, repo, state):
    path = _one(cli, git, repo, _dec("DEC-20260601_0000-One",
                                     state=state))
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    m.manual_action(env, m.ITEM_INVALID, path)
    assert m.item(env["data"], path)["status"] == "blocked"
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-015", "PK-MIG-014", "PK-MIG-016")
def test_supplement_value_replaces_the_derived_value(cli, git, repo):
    supplement = {"spec": {"triggers": ["Reading it"],
                           "applicability": m.EVERYWHERE,
                           "status": "rejected",
                           "summary": "A shorter summary."}}
    path = _one(cli, git, repo, _dec("DEC-20260601_0000-One",
                                     supplement=supplement))
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    entry = m.item(env["data"], path)
    assert m.treatments(entry, "/spec/state") == {
        ("annotated", m.key("/spec/state"))}
    assert m.treatments(entry, "/spec/v1") == {("supplement", None)}
    assert ("mapped", "/spec/title") in m.treatments(entry, "/spec/title")
    front, _ = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-one.md")
    assert front["spec"]["status"] == "rejected"
    assert front["spec"]["summary"] == "A shorter summary."
    assert front["spec"]["title"] == "Decision DEC-20260601_0000-One"
    assert front["metadata"]["annotations"][
        m.key("/spec/state")] == m.jcs("accepted")
    assert m.key("/spec/v1") not in front["metadata"]["annotations"]


@pytest.mark.req("PK-MIG-015", "PK-MIG-014")
def test_supplement_name_replaces_the_derived_name(cli, git, repo):
    supplement = {"name": "one-decision",
                  "spec": {"triggers": ["Reading it"],
                           "applicability": m.EVERYWHERE}}
    path = _one(cli, git, repo, _dec("DEC-20260601_0000-One",
                                     supplement=supplement))
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    entry = m.item(env["data"], path)
    assert entry["targetName"] == "one-decision"
    assert entry["targetPaths"] == ["context/decisions/one-decision.md"]
    front, _ = m.read_decision(repo / "context/decisions/one-decision.md")
    assert front["metadata"]["name"] == "one-decision"
    assert front["metadata"]["annotations"][
        m.key("/metadata/id")] == m.jcs("DEC-20260601_0000-One")


@pytest.mark.req("PK-MIG-014")
def test_consequences_string_is_copied_and_body_kept_without_rationale(
        cli, git, repo):
    _one(cli, git, repo, _dec(
        "DEC-20260601_0000-One", body="\nOnly a body.\n"))
    m.result(m.migrate(cli, repo, "--yes"), rc=0)
    front, body = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-one.md")
    assert front["spec"]["consequences"] == "Synthetic consequences."
    assert front["spec"]["date"] == "2026-05-05"
    assert body.strip() == "Only a body."
    assert "## Rationale" not in body
