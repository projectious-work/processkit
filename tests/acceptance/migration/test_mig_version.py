"""v0-migration@v1 journey 7: ``processkit version`` reports the
independently versioned contracts (PK-COMPAT-001)."""

from __future__ import annotations

import helpers_inheritance as hi
import helpers_migration as m
import helpers_part2 as h2
import pytest

CONTRACT_FIELDS = ["contentApiVersions", "ontologyVersion",
                   "mcpToolContractVersion", "resultContractVersion",
                   "lockFormatVersion"]


def _data(cli, cwd) -> dict:
    res = cli("version", "-o", "json", cwd=cwd)
    env = h2.envelope(res, command="version", rc=0)
    h2.check_schema(env["data"], "cli", "version.schema.json")
    return env["data"]


@pytest.mark.req("PK-COMPAT-001", "PK-OUT-010", "v0-migration/J7")
def test_version_json_carries_every_contract_version(cli, tmp_path):
    data = _data(cli, tmp_path)
    for name in CONTRACT_FIELDS:
        assert data.get(name), name


@pytest.mark.req("PK-COMPAT-001", "v0-migration/J7")
def test_contract_versions_have_their_v1_values(cli, tmp_path):
    data = _data(cli, tmp_path)
    assert data["contentApiVersions"] == [m.API]
    assert data["resultContractVersion"] == h2.ENVELOPE_API
    assert data["lockFormatVersion"] == hi.LOCK_API
    assert data["ontologyVersion"] == "1.0.0"


@pytest.mark.req("PK-COMPAT-001", "PK-OUT-010", "v0-migration/J7")
def test_version_text_shows_each_contract_version(cli, tmp_path):
    data = _data(cli, tmp_path)
    res = cli("version", cwd=tmp_path)
    assert res.returncode == 0, res.stderr
    for name in CONTRACT_FIELDS:
        value = data[name]
        for entry in value if isinstance(value, list) else [value]:
            assert entry in res.stdout, name


@pytest.mark.req("PK-COMPAT-001", "v0-migration/J7")
def test_version_report_is_the_same_inside_a_repository(
        cli, git, repo, tmp_path_factory):
    m.build(cli, git, repo, "v0.28")
    outside = tmp_path_factory.mktemp("anywhere")
    assert _data(cli, repo) == _data(cli, outside)


@pytest.mark.req("PK-COMPAT-001")
def test_result_envelopes_carry_the_reported_result_contract(
        cli, git, repo):
    m.build(cli, git, repo, "v0.28")
    reported = _data(cli, repo)["resultContractVersion"]
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert env["apiVersion"] == reported
