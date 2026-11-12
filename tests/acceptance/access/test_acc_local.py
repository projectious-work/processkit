"""access-control@v1 J13: stdio and the CLI make no confidentiality
claim; the local principal sees every item and no decision is logged."""

from __future__ import annotations

import helpers_access as ha
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

PLACES = [("eng-secret", "engineering"), ("eng-std", "engineering"),
          ("fin-std", "finance")]


@pytest.mark.req("PK-ACC-001", "PK-ACC-046", "access-control/J13")
def test_stdio_serves_every_item_and_logs_no_decision(cli, git, fx,
                                                      home):
    with hm.serve(cli, fx.repo, "--log-level", "debug") as server:
        text = server.instructions
        listed = server.ok("list", kind="Standard")
        assert hm.names(listed.data["items"]) == ha.ALL_STANDARDS
        for name, namespace in PLACES:
            got = server.ok("get", kind="Standard", name=name,
                            namespace=namespace)
            assert got.data["metadata"]["name"] == name
        got = server.ok("get", kind="Standard", name="eng-std",
                        namespace="engineering")
        assert got.data["status"]["references"][0]["resolved"] is True
        assert hm.names(server.ok("get_context").data["items"]) == \
            ha.ALL_STANDARDS
        server.close()
        records = server.log_records()
    every = fx.standards(*ha.ALL_STANDARDS)
    assert hm.lines(text) == hm.full_lines(hm.head(git, fx.repo), every,
                                           every)
    events = {r["event"] for r in records}
    assert "access.decision" not in events
    assert "access.impersonation" not in events
    assert "access.decision" not in server.stderr


@pytest.mark.req("PK-ACC-001", "PK-ACC-046", "PK-CLI-041")
def test_cli_read_commands_see_everything_without_decisions(cli, fx):
    """CLI commands run as the local principal (operation_declarations
    cli_principal)."""
    runs = [
        cli("get", "Standard", "-A", "-o", "json", "--log-level",
            "debug", cwd=fx.repo),
        cli("get", "context", "-o", "json", "--log-level", "debug",
            cwd=fx.repo),
        cli("get", "Standard", "eng-secret", "-n", "engineering", "-o",
            "json", "--log-level", "debug", cwd=fx.repo),
        cli("describe", "Standard", "fin-std", "-n", "finance", "-o",
            "json", "--log-level", "debug", cwd=fx.repo),
    ]
    assert h1.list_names(runs[0]) == ha.ALL_STANDARDS
    context = h2.envelope(runs[1], rc=0)["data"]
    assert hm.names(context["items"]) == ha.ALL_STANDARDS
    assert h2.envelope(runs[2], rc=0)["data"]["metadata"]["name"] == \
        "eng-secret"
    assert h2.envelope(runs[3], rc=0)["data"]["item"]["metadata"][
        "name"] == "fin-std"
    for run in runs:
        assert "access.decision" not in run.stderr


@pytest.mark.req("PK-ACC-001", "PK-ACC-046", "PK-ACC-011")
def test_stdio_ignores_shared_server_authentication(cli, fx, home, pki,
                                                    issuer):
    """An operator file for the shared server does not restrict stdio:
    ``local`` is its only authenticator."""
    doc = ha.base_config(pki, issuer)
    path = ha.write_config(home, doc)
    with hm.serve(cli, fx.repo,
                  env={"PROCESSKIT_CONFIG": str(path)}) as server:
        listed = server.ok("list", kind="Standard")
        assert hm.names(listed.data["items"]) == ha.ALL_STANDARDS
