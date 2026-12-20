"""access-control@v1 J8: Binding scope, validity, and the request time.

The journey's waiting times (two minutes, 30 seconds, one minute) are
shortened; the order of events is the journey's.
"""

from __future__ import annotations

import time

import helpers_access as ha
import helpers_mcp as hm
import pytest

MISSING = "never-existed"
WINDOW = 14
LEAD = 8
EVERY = ["eng-secret", "eng-std", "fin-std"]


def wait_past(moment: float) -> None:
    """Sleep until the clock is safely past ``moment``."""
    time.sleep(max(0.0, moment - time.time()) + 1.5)


@pytest.mark.req("PK-ACC-020", "PK-ACC-021", "PK-ACC-041", "PK-ACC-043",
                 "PK-ACC-044", "PK-MCP-080", "PK-MCP-042",
                 "access-control/J8")
def test_scope_validity_and_request_time(cli, git, fx, config, issuer):
    fx.add(ha.role("std-getter", ha.rule(["Standard"], ("get",))))
    git.commit_all(fx.repo, "getter role")

    def bind(scope: str, **validity) -> None:
        fx.add(ha.grant("alice-gets-standards", ha.user("alice"),
                        "std-getter", scope, **validity))
        git.commit_all(fx.repo, f"bind at {scope}")

    def missing_fin(a) -> None:
        ha.not_found_twin(a.get("fin-std", "finance"),
                          a.get(MISSING, "finance"), "fin-std", MISSING)

    with ha.serve(cli, fx.repo, config) as server:
        a = ha.alice(server, issuer)
        missing_fin(a)

        # Step 1: scoped to an ancestor of finance, valid for a while.
        end = time.time() + WINDOW
        bind("company", until=ha.stamp(WINDOW))
        assert a.has("fin-std", "finance")
        first = a.ok("get_context")
        time.sleep(3)
        second = a.ok("get_context")
        assert time.time() < end - 2, "the window was too short"
        assert hm.names(first.data["items"]) == EVERY
        assert first.raw == second.raw
        assert first.data["cacheKey"] == second.data["cacheKey"]

        # Step 2: the validity has ended; nothing else changed.
        wait_past(end)
        missing_fin(a)
        after = a.ok("get_context")
        assert hm.names(after.data["items"]) == ["eng-std"]
        assert after.data["cacheKey"] != first.data["cacheKey"]
        assert after.doc["generation"] == first.doc["generation"]

        # Step 3: valid again, but scoped beside finance.
        bind("engineering", until=ha.FAR_FUTURE)
        assert a.has("eng-secret", "engineering")
        missing_fin(a)

        # Step 4: scoped to the root Container, without validity.
        bind("root")
        assert a.has("fin-std", "finance")

        # Step 5: not valid before ``from``, valid from then on.
        start = time.time() + LEAD
        bind("root", start=ha.stamp(LEAD))
        missing_fin(a)
        assert time.time() < start - 2, "the lead was too short"
        wait_past(start)
        assert a.has("fin-std", "finance")


@pytest.mark.req("PK-ACC-021", "PK-ACC-041")
def test_expired_and_future_bindings_grant_nothing(cli, git, fx, config,
                                                   issuer):
    fx.add(ha.role("std-reader", ha.rule(["Standard"])),
           ha.grant("was-valid", ha.user("alice"), "std-reader", "root",
                    start="2001-01-01T00:00:00Z",
                    until="2002-01-01T00:00:00Z"),
           ha.grant("will-be-valid", ha.user("alice"), "std-reader",
                    "root", start="2090-01-01T00:00:00+02:00"),
           ha.grant("is-valid", ha.user("dora"), "std-reader", "finance",
                    start="2001-01-01T00:00:00Z", until=ha.FAR_FUTURE))
    git.commit_all(fx.repo, "validity windows")
    with ha.serve(cli, fx.repo, config) as server:
        assert ha.alice(server, issuer).listed() == ["eng-std"]
        assert ha.oidc(server, issuer, "dora").listed() == ["fin-std"]


@pytest.mark.req("PK-ACC-021", "PK-ACC-040")
def test_scope_covers_the_container_and_its_descendants_only(
        cli, git, fx, config, issuer):
    """Scope to the item's Container or an ancestor of it; the subject
    is matched exactly and case-sensitively; Role and Binding
    namespaces and ``spec.capabilities`` change nothing."""
    reader = ha.role("std-reader", ha.rule(["Standard"]))
    reader["metadata"]["namespace"] = "finance"
    reader["spec"]["capabilities"] = ["Skill/does-not-matter"]
    grants = [
        ha.grant("at-root", ha.user("rita"), "std-reader", "root"),
        ha.grant("at-company", ha.user("cora"), "std-reader", "company"),
        ha.grant("at-finance", ha.user("fay"), "std-reader", "finance"),
        ha.grant("by-group", ha.group("Auditors"), "std-reader",
                 "engineering"),
    ]
    for doc in grants:
        doc["spec"]["target"] = "Role/finance/std-reader"
    fx.add(reader, *grants, ha.std("root-std"))
    git.commit_all(fx.repo, "scopes")
    with ha.serve(cli, fx.repo, config) as server:
        def sees(sub: str, *groups: str) -> list[str]:
            return ha.oidc(server, issuer, sub, *groups).listed()

        assert sees("rita") == EVERY + ["root-std"]
        assert sees("cora") == EVERY
        assert sees("fay") == ["fin-std"]
        assert sees("Rita") == []
        assert sees("zed", "Auditors") == ["eng-secret", "eng-std"]
        assert sees("zed", "auditors") == []
        assert sees("Auditors") == []
