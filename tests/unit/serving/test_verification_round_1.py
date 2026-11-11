"""Findings of the independent verification round 1 of PK1-P3
(V-01, V-04, V-06) and two risk notes for PK1-P5."""

from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path

import pytest

from fakes import FakeGit, FakeProbe, repos, validating
from fakes.context import Serving, make_context, services
from fakes.gitrepo import git
from fakes.mcpclient import write_repo
from processkit.adapters.access_local import LocalAccess
from processkit.cli.main import main
from processkit.core.config.project import load_project
from processkit.core.operations import list_items
from processkit.core.operations.resources import Refused
from processkit.core.operations.serve import ServingBackend, load_state
from processkit.core.ports import Principal
from processkit.core.serving.snapshot import SnapshotManager

S = services()
INVALID = "mcp-context-serving.cursor-invalid"
RULE = "/repo/context/standards/release-rules.json"


def toml(budget: str) -> str:
    return repos.GOVERNED_TOML + f"\n[briefing]\nbudget-bytes = {budget}\n"


def run(*argv: str, cwd: Path) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return code, out.getvalue(), err.getvalue()


# -- V-01 -------------------------------------------------------------


@pytest.mark.req("PK-MCP-069", "PK-MCP-011", "PK-SEC-020")
@pytest.mark.parametrize(
    "value", ["4096.0", "4.096e3", "8192.5", "true", '"8192"', "[8192]"]
)
def test_v01_a_budget_that_is_not_an_integer_is_refused(value: str) -> None:
    project, found = load_project(
        toml(value).encode(), S.keys, S.schemas, S.catalog
    )
    assert [d.code for d in found] == ["cli.config-invalid-value"]
    assert found[0].evidence == {"key": "briefing.budget-bytes"}
    assert "briefing.budget-bytes" not in project.values
    served = Serving(repos.governed(toml=toml(value)))
    state = served.request().state
    assert state.snapshot is None
    assert state.loaded.configuration.code == "cli.config-invalid-value"
    done = served.call("get_context")
    assert [d.code for d in done.diagnostics] == ["cli.config-invalid-value"]


@pytest.mark.req("PK-MCP-069")
def test_v01_an_accepted_budget_is_the_budget_used() -> None:
    from processkit.core.operations import briefing

    for value in (4096, 8192, 1048576):
        served = Serving(repos.governed(toml=toml(str(value))))
        assert briefing.budget(served.context()) == value
    assert briefing.budget(Serving(repos.governed()).context()) == 16384
    for value in ("4095", "1048577", "0", "-1"):
        _, found = load_project(
            toml(value).encode(), S.keys, S.schemas, S.catalog
        )
        assert [d.code for d in found] == ["cli.config-invalid-value"], value


@pytest.mark.req("PK-MCP-069", "PK-MCP-075")
def test_v01_every_command_path_refuses_the_float(repo: Path) -> None:
    write_repo(repo, repos.governed(toml=toml("4096.0")))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    for argv in (
        ("validate", "-o", "json"),
        ("config", "view", "-o", "json"),
        ("get", "context", "-o", "json"),
        ("get", "standards", "-o", "json"),
    ):
        code, out, err = run(*argv, cwd=repo)
        assert code == 1, argv
        envelope = json.loads(out)
        assert [d["code"] for d in envelope["diagnostics"]] == [
            "cli.config-invalid-value"
        ], argv
    view = json.loads(run("config", "view", "-o", "json", cwd=repo)[1])
    assert view["data"]["rejected"] == [
        {
            "key": "briefing.budget-bytes",
            "source": "project",
            "origin": str(repo / "processkit.toml"),
            "code": "cli.config-invalid-value",
        }
    ]
    code, out, err = run("mcp", "serve", "--stdio", cwd=repo)
    assert code == 1 and out == ""
    assert "cli.config-invalid-value" in err


def test_v01_no_integer_key_falls_back_silently() -> None:
    """Every integer key of both layers refuses a float and a boolean."""
    from processkit.core.config.operator import load_operator

    keys = [e for e in S.keys.data["keys"] if e["type"] == "integer"]
    assert len(keys) >= 12
    for entry in keys:
        table, _, name = entry["key"].rpartition(".")
        for value in ("1.0", "true"):
            text = f"schema-version = 1\n\n[{table}]\n{name} = {value}\n"
            if entry["layer"] == "project":
                _, found = load_project(
                    text.encode(), S.keys, S.schemas, S.catalog
                )
            else:
                _, found = load_operator(
                    text.encode(), "/op.toml", S.keys, S.schemas, S.catalog
                )
            assert [d.code for d in found] == ["cli.config-invalid-value"], (
                entry["key"]
            )


# -- V-04 -------------------------------------------------------------


def many(count: int) -> list[dict]:
    return [repos.standard(f"rule-{i:03d}", labels={}) for i in range(count)]


def forged(cursor: str, position: int) -> str:
    padded = cursor + "=" * (-len(cursor) % 4)
    made, bound, _ = json.loads(base64.urlsafe_b64decode(padded))
    raw = json.dumps([made, bound, position], separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


@pytest.mark.req("PK-MCP-063")
def test_v04_malformed_cursors_are_cursor_invalid() -> None:
    fs = repos.governed(*many(20))
    served = Serving(fs)
    first = served.call("list", kind="Standard", limit=5)
    cursor = first.data["nextCursor"]
    assert forged(cursor, 5) == cursor
    good = served.call("list", kind="Standard", limit=5, cursor=cursor)
    assert good.diagnostics == () and len(good.data["items"]) == 5
    spaced = base64.urlsafe_b64encode(
        json.dumps(json.loads(base64.urlsafe_b64decode(cursor + "=="))).encode()
    ).decode()
    bad = [
        cursor + "=",
        cursor + "==",
        cursor + "A",
        cursor[:10] + "\n" + cursor[10:],
        cursor[:10] + " " + cursor[10:],
        cursor[:-1],
        " " + cursor,
        spaced.rstrip("="),
        forged(cursor, 23),
        forged(cursor, 24),
        forged(cursor, 10**9),
        forged(cursor, 0),
        "x" * 513,
        "",
    ]
    for given in bad:
        done = served.call("list", kind="Standard", limit=5, cursor=given)
        assert done.data is None, given
        assert [d.code for d in done.diagnostics] == [INVALID], given
        cli = list_items.run(
            make_context(fs),
            list_items.ListRequest("standard", None, None, 5, given, None),
        )
        assert [d.to_json() for d in cli.diagnostics] == [
            d.to_json() for d in done.diagnostics
        ]
    # A position the server can issue stays valid with another limit.
    last = served.call("list", kind="Standard", cursor=forged(cursor, 22))
    assert len(last.data["items"]) == 1 and last.data["nextCursor"] is None
    paged = Serving(fs, operator={"mcp.list-max-items": 5})
    session = paged.session
    rows, token = session.resources_list(paged.request())
    assert token and session.resources_list(paged.request(), token)[0]
    for given in (
        token + "=",
        token + "A",
        forged(token, 10**6),
        forged(token, 0),
    ):
        for method in (session.resources_list, session.prompts_list):
            with pytest.raises(Refused) as caught:
                method(paged.request(), given)
            assert caught.value.diagnostic.code == INVALID


# -- V-06 -------------------------------------------------------------


@pytest.mark.req("PK-MCP-042")
def test_v06_a_load_that_keeps_moving_is_never_served() -> None:
    fs = repos.governed()
    served = Serving(fs)
    base = served.base
    fake_git = FakeGit()
    state = {"loads": 0, "moving": True}
    backend = ServingBackend(base, {})

    def load(f, g):
        loaded = load_state(base, f, g)
        state["loads"] += 1
        if state["moving"]:
            fs.put(RULE, fs.files[RULE] + b" ")
        return loaded

    manager = SnapshotManager(
        fs, fake_git, FakeProbe(fs, fake_git), "/repo", load, backend.unsettled
    )
    moved = manager.current()
    assert state["loads"] == 3
    assert moved.snapshot is None and moved.generation is None
    (made,) = moved.loaded.blocking
    assert made.code == "mcp-context-serving.working-copy-changing"
    assert made.next_action == "rerun" and made.category == "environment"
    assert moved.loaded.working_copy.outcome == "unavailable"
    # The unsettled state is not kept: the next request loads again.
    state["moving"] = False
    settled = manager.current()
    assert settled.snapshot is not None and state["loads"] == 4
    assert manager.current() is settled


@pytest.mark.req("PK-MCP-042", "PK-MCP-046")
def test_v06_results_of_an_unsettled_state() -> None:
    served = Serving(repos.governed())
    fs = served.fs
    inner = served.backend.load

    def load(f, g):
        loaded = inner(f, g)
        fs.put(RULE, fs.files[RULE] + b" ")
        return loaded

    served.manager._load = load
    done = served.call("get_context", task="ticket")
    assert done.data is None and done.generation is None
    assert done.revision is None
    assert [d.code for d in done.diagnostics] == [
        "mcp-context-serving.working-copy-changing"
    ]
    report = served.session.health(served.request())
    assert report["state"] == "blocked"
    assert report["checks"][0] == {
        "id": "working-copy",
        "effect": "blocked",
        "outcome": "unavailable",
    }
    assert len(served.session.cache) == 0
    served.manager._load = inner
    assert served.call("get_context", task="ticket").data is not None


# -- risk notes for PK1-P5 --------------------------------------------


def test_request_contexts_do_not_share_configuration_diagnostics() -> None:
    base = make_context(repos.governed())
    one = base.for_request()
    two = base.for_request()
    one.config_diagnostics.append(object())
    one.diagnostics.append(object())
    assert two.config_diagnostics == [] and base.config_diagnostics == []
    assert two.diagnostics == [] and base.diagnostics == []


@pytest.mark.req("PK-ACC-044", "PK-ACC-046")
def test_the_local_access_set_and_its_digest_cover_the_same_items() -> None:
    broken = repos.standard("broken", labels={})
    del broken["spec"]["title"]
    snapshot = validating.snapshot(repos.governed(broken))
    items = snapshot.served()
    assert any(not item.valid for item in items)
    principal = Principal("tester")
    full = LocalAccess().access_set(principal, items)
    assert full.may("get", "Standard", "root", "broken")
    assert full.may("list", "Standard", "root", "broken")
    assert not full.may("get", "Standard", "root", "not-an-item")
    assert not full.may("write", "Standard", "root", "broken")
    without = [item for item in items if item.name != "broken"]
    smaller = LocalAccess().access_set(principal, without)
    assert not smaller.may("get", "Standard", "root", "broken")
    assert smaller.digest != full.digest
    again = LocalAccess().access_set(principal, list(reversed(items)))
    assert again.digest == full.digest
