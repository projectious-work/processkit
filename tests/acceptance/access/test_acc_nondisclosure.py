"""access-control@v1 J6 and PK-TEST-006: forbidden items do not appear
through list, get, context, briefing, references, counts, errors, or
timing. Every check compares what the restricted principal A sees with
the full set that principal B sees."""

from __future__ import annotations

import statistics
import time

import helpers_access as ha
import helpers_mcp as hm
import pytest

MISSING = "never-existed"
FORBIDDEN = [("aa-secret", "engineering"), ("eng-secret", "engineering"),
             ("fin-std", "finance")]
FULL = ["aa-secret", "eng-secret", "eng-std", "fin-std"]
FIN_REF = "Standard/finance/fin-std"


def aa_secret():
    return ha.std("aa-secret", "engineering", "confidential",
                  area="vault")


@pytest.fixture
def world(cli, git, repo):
    """J6: the common fixture plus ``aa-secret``, which is forbidden to
    A and precedes ``eng-std`` in the name order."""
    return ha.common(cli, git, repo, aa_secret())


@pytest.fixture
def served(cli, world, config):
    with ha.serve(cli, world.repo, ha.merged(config, ha.HIGH_LIMITS)) \
            as found:
        yield found


def hidden(world) -> list[str]:
    """Everything that identifies an item A may not read."""
    found: list[str] = []
    for name, _ in FORBIDDEN:
        found += ha.markers(world[name])
    return found


@pytest.mark.req("PK-PROD-011", "PK-ACC-021", "PK-ACC-023", "PK-TEST-006",
                 "access-control/J6")
def test_list_pages_counts_and_cursors_ignore_forbidden_items(
        served, issuer, world):
    a, b = ha.alice(served, issuer), ha.ci_bot(served)
    full = b.ok("list", kind="Standard", limit=1)
    assert hm.names(full.data["items"]) == ["aa-secret"]
    assert full.data["nextCursor"] is not None
    assert b.listed(limit=1) == FULL

    first = a.ok("list", kind="Standard", limit=1)
    assert hm.names(first.data["items"]) == ["eng-std"]
    assert first.data["nextCursor"] is None
    assert first.data["excluded"] == {"items": []}
    assert first.diagnostics == []
    ha.absent(first.raw, *hidden(world))
    assert a.listed(limit=1) == ["eng-std"]
    for namespace, expected in (("engineering", ["eng-std"]),
                                ("finance", [])):
        page = a.ok("list", kind="Standard", namespace=namespace)
        assert hm.names(page.data["items"]) == expected
        assert page.data["nextCursor"] is None
        ha.absent(page.raw, *hidden(world))


@pytest.mark.req("PK-ACC-023", "PK-TEST-006", "access-control/J6")
def test_selector_matching_only_forbidden_items_is_an_empty_result(
        served, issuer, world):
    a, b = ha.alice(served, issuer), ha.ci_bot(served)
    assert b.listed(selector="sensitivity=confidential") == [
        "aa-secret", "eng-secret"]
    only = a.ok("list", kind="Standard",
                selector="sensitivity=confidential")
    nothing = a.ok("list", kind="Standard",
                   selector="sensitivity=no-such-value")
    assert only.data["items"] == []
    assert ha.stripped(only.data) == ha.stripped(nothing.data)
    assert only.diagnostics == nothing.diagnostics == []
    ha.absent(only.raw, *hidden(world))


@pytest.mark.req("PK-ACC-023", "PK-ACC-049", "PK-ACC-045", "PK-TEST-006",
                 "access-control/J6")
@pytest.mark.parametrize("tool", ["get", "explain"])
@pytest.mark.parametrize("name,namespace", FORBIDDEN)
def test_forbidden_get_is_byte_identical_to_a_missing_item(
        served, issuer, tool, name, namespace):
    a, b = ha.alice(served, issuer), ha.ci_bot(served)
    arguments = {"kind": "Standard", "namespace": namespace}
    assert not b.tool(tool, name=name, **arguments).is_error
    ha.not_found_twin(a.call(tool, name=name, **arguments),
                      a.call(tool, name=MISSING, **arguments),
                      name, MISSING)


@pytest.mark.req("PK-ACC-023", "PK-ACC-045", "PK-TEST-006",
                 "access-control/J6")
@pytest.mark.parametrize("name,namespace", FORBIDDEN)
def test_forbidden_resource_read_equals_a_missing_resource(
        served, issuer, name, namespace):
    a, b = ha.alice(served, issuer), ha.ci_bot(served)
    uri = f"processkit://{namespace}/Standard/"
    assert b.read_resource(uri + name)["mimeType"] == "application/json"
    forbidden = a.request("resources/read", {"uri": uri + name},
                          request_id=7)
    missing = a.request("resources/read", {"uri": uri + MISSING},
                        request_id=7)
    assert "contents" not in forbidden.get("result", {})
    assert hm.jcs(forbidden).replace(name, "<NAME>") == \
        hm.jcs(missing).replace(MISSING, "<NAME>")
    resources = a.resources()
    assert ha.item_uris(resources) == [
        "processkit://engineering/Standard/eng-std"]
    for other, _ in FORBIDDEN:
        ha.absent(hm.jcs(resources), other)


@pytest.mark.req("PK-ACC-023", "PK-TEST-006", "access-control/J6")
def test_context_ranking_is_unaffected_by_forbidden_items(
        served, issuer, world):
    a, b = ha.alice(served, issuer), ha.ci_bot(served)
    task = "aa secret topic eng secret topic fin std topic eng std topic"
    for level in (0, 1):
        assert b.context(task=task, level=level) == FULL
        mine = a.ok("get_context", task=task, level=level)
        assert hm.names(mine.data["items"]) == ["eng-std"]
        assert mine.data["excluded"] == {"items": []}
        assert mine.diagnostics == []
        # PK-ACC-024: the reference text of the readable ``eng-std``
        # names its target; the name occurs nowhere else.
        text = mine.raw
        if level >= 1:
            text = text.replace(FIN_REF, "<REFERENCE>")
        ha.absent(text, *hidden(world))
    assert a.context(task="aa secret topic", kinds=["Standard"]) == [
        "eng-std"]


@pytest.mark.req("PK-ACC-023", "PK-TEST-006", "access-control/J6")
def test_briefing_omits_forbidden_items(served, issuer, world, git):
    a = ha.alice(served, issuer)
    text = a.instructions
    only = world.standards("eng-std")
    assert hm.lines(text) == hm.full_lines(hm.head(git, world.repo),
                                           only, only)
    ha.absent(text, *hidden(world))


@pytest.mark.req("PK-ACC-023", "PK-TEST-006", "access-control/J6")
def test_summarized_briefing_counts_only_allowed_items(
        cli, git, repo, config, issuer):
    """Kind and label summary counts leave out forbidden items."""
    def filler(index: int, sensitivity: str) -> dict:
        return ha.std(f"note-{sensitivity}-{index:02d}", "engineering",
                      sensitivity, always_on=False,
                      summary=f"Filler {index} " + "x" * 480)

    allowed = [filler(i, "internal") for i in range(40)]
    secret = [filler(i, "confidential") for i in range(7)]
    world = ha.common(cli, git, repo, aa_secret(), *allowed, *secret)
    with ha.serve(cli, repo, config) as server:
        text = ha.alice(server, issuer).instructions
    index = world.standards("eng-std") + allowed
    assert hm.lines(text) == hm.summarized_lines(
        hm.head(git, repo), world.standards("eng-std"), index)
    assert "- Standard: 41 items" in text
    ha.absent(text, "confidential", "vault", "ledger", "aa-secret",
              "fin-std", "note-confidential")


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-TEST-006",
                 "access-control/J6")
def test_no_diagnostic_describes_an_invalid_forbidden_item(
        cli, git, world, config, issuer):
    """J6 second run: ``eng-secret`` is invalid."""
    broken = ha.std("eng-secret", "engineering", "confidential")
    marks = ha.markers(broken)
    del broken["spec"]["summary"]
    world.add(broken)
    git.commit_all(world.repo, "break eng-secret")
    with ha.serve(cli, world.repo, config) as server:
        b = ha.ci_bot(server)
        full = b.tool("list", kind="Standard")
        assert full.data is not None, full.diagnostics
        entry = hm.entry(full.data, "eng-secret")
        assert entry["status"]["validation"]["outcome"] == "invalid"
        a = ha.alice(server, issuer)
        calls = [
            a.ok("list", kind="Standard"),
            a.ok("list", kind="Standard",
                 selector="sensitivity=confidential"),
            a.ok("get_context", task="eng secret topic"),
            a.tool("get", kind="Standard", name="eng-secret",
                   namespace="engineering"),
        ]
        for call in calls[:3]:
            assert call.diagnostics == []
            ha.absent(call.raw, *marks)
        assert hm.names(calls[0].data["items"]) == ["eng-std"]
        ha.not_found_twin(
            calls[3], a.get(MISSING, "engineering"), "eng-secret",
            MISSING)
        ha.absent(a.instructions, *marks)
        ha.absent(hm.jcs(a.health()), *marks)


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-MCP-045", "PK-TEST-006",
                 "access-control/J6")
def test_filtered_view_equals_a_repository_without_the_forbidden_items(
        cli, git, repo, tmp_path, config, issuer):
    """Counts, pages, context, briefing, and resources of A are those of
    a repository that never held the forbidden items."""
    def items(full: bool) -> list[dict]:
        keep = [i for i in ha.common_items()
                if i["metadata"]["name"] not in
                ("eng-std", "eng-secret", "fin-std")]
        keep.append(ha.std("eng-std", "engineering", "internal"))
        if full:
            keep += [ha.std("eng-secret", "engineering", "confidential"),
                     ha.std("fin-std", "finance", area="ledger"),
                     aa_secret()]
        return keep

    views = []
    for full in (True, False):
        path = repo if full else git.init(tmp_path / "reduced")
        ha.common(cli, git, path, items=items(full))
        head = hm.head(git, path)
        with ha.serve(cli, path, config) as server:
            a = ha.alice(server, issuer)
            view = {
                "list": ha.stripped(a.ok("list", kind="Standard").data),
                "page": ha.stripped(
                    a.ok("list", kind="Standard", limit=1).data),
                "context": ha.stripped(a.ok("get_context").data),
                "task": ha.stripped(a.ok(
                    "get_context", task="eng std topic", level=1).data),
                "get": a.ok("get", kind="Standard", name="eng-std",
                            namespace="engineering").data,
                "resources": a.resources(),
                "briefing": a.instructions,
            }
        views.append(hm.jcs(view).replace(head, "<HEAD>"))
    assert views[0] == views[1]


@pytest.mark.req("PK-ACC-049", "PK-PROD-011", "PK-TEST-006",
                 "access-control/J6")
def test_forbidden_and_missing_get_take_the_same_time(served, issuer):
    """interfaces.yaml filtering.timing: after 100 warm-up requests,
    1000 forbidden and 1000 missing gets, interleaved; the medians
    differ by at most 2 ms."""
    a = ha.alice(served, issuer, keep_alive=True)

    def timed(name: str) -> float:
        start = time.perf_counter()
        call = a.get(name, "engineering")
        elapsed = time.perf_counter() - start
        assert call.is_error and call.codes == [hm.NOT_FOUND]
        return elapsed

    try:
        for index in range(100):
            timed("eng-secret" if index % 2 else MISSING)
        forbidden, missing = [], []
        for _ in range(1000):
            forbidden.append(timed("eng-secret"))
            missing.append(timed(MISSING))
    finally:
        a.close()
    difference = abs(statistics.median(forbidden)
                     - statistics.median(missing))
    assert difference <= 0.002, f"medians differ by {difference:.6f} s"
