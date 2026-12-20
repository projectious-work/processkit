"""Upstream declarations and credentials (inheritance@v1 journey 12),
the configuration schema, and the CLI- and stdio-observable part of
restricted items (journey 8 steps 5 to 7)."""

from __future__ import annotations

import os
import stat

import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

INVALID = "cli.config-invalid-value"
FORBIDDEN = "cli.config-forbidden-key"
UNKNOWN_KEY = "cli.config-unknown-key"
SECRET = "s3cret-token"
# Debug logging, and a guard for defective implementations: git itself
# refuses every transport but local files, so that no test can reach a
# network host even when a check that must stop the command is missing.
DEBUG = {"PROCESSKIT_LOG_LEVEL": "debug", "GIT_ALLOW_PROTOCOL": "file"}


@pytest.fixture
def proj(cli, git, tmp_path):
    return hi.project(cli, git, tmp_path / "project")


@pytest.fixture
def company(cli, git, tmp_path):
    return hi.company_repo(cli, git, tmp_path)


def table(**keys) -> str:
    lines = ["[[upstream]]"]
    lines += [f'{key} = "{value}"' for key, value in keys.items()]
    return "\n".join(lines) + "\n"


# --- journey 12 ------------------------------------------------------------

@pytest.mark.req("inheritance/J12", "PK-INH-001", "PK-INH-032",
                 "PK-INH-033", "PK-INH-034", "PK-SEC-028", "PK-INH-054")
def test_journey_12_upstream_declarations_and_credentials(
        cli, git, proj, company, tmp_path):
    # 1: two declarations with one name.
    hi.set_tables(proj, hi.upstream("company", company, "v1.0.0"),
                  hi.upstream("company", company, "main"))
    hi.fails(hi.validate(cli, proj), INVALID)

    # 2: plain http is no accepted source.
    hi.set_tables(proj, hi.upstream(
        "company", "http://git.example.com/x.git", "main"))
    hi.fails(hi.validate(cli, proj), INVALID)

    # 3: a credential in the source is forbidden and never echoed.
    hi.set_tables(proj, hi.upstream(
        "company", f"https://user:{SECRET}@git.example.com/x.git",
        "main"))
    result = cli("validate", "-o", "json", cwd=proj, env=DEBUG)
    hi.fails(result, FORBIDDEN)
    runs = [result,
            cli("config", "view", "-o", "json", cwd=proj, env=DEBUG),
            cli("config", "view", cwd=proj, env=DEBUG),
            cli("validate", cwd=proj, env=DEBUG),
            cli("get", "Standard", "-o", "json", cwd=proj, env=DEBUG),
            cli("lock", "--yes", "-o", "json", cwd=proj, env=DEBUG),
            cli("fetch", "--dry-run", "-o", "json", cwd=proj, env=DEBUG)]
    for run in runs:
        assert SECRET not in run.stdout, run.args
        assert SECRET not in run.stderr, run.args
    for path, data in hi.cache(proj).items():
        assert SECRET.encode() not in data, path
    assert not (proj / hi.LOCK).exists()

    # 4: a public local source needs no credential configuration.
    hi.set_tables(proj, hi.upstream("company", company, "v1.0.0"))
    home = h1.snapshot(cli.home, skip=())
    assert not [name for name in home if "credential" in name
                or name in (".netrc", ".gitconfig")], sorted(home)
    data = hi.fetch(cli, proj)
    assert data["refs"][0]["commit"] == hi.head(git, company, "v1.0.0")
    assert h1.snapshot(cli.home, skip=()) == home


@pytest.mark.req("inheritance/J12", "PK-INH-034", "PK-SEC-028",
                 "PK-SEC-005", "PK-SEC-015", "security/J5")
def test_fetch_passes_no_credential_to_git(cli, git, proj, company,
                                           tmp_path):
    """Journey 12 step 4: the argument vectors of every git child
    process are recorded by a wrapper that precedes git on PATH."""
    real = None
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        candidate = os.path.join(directory, "git")
        if os.access(candidate, os.X_OK):
            real = candidate
            break
    assert real, "git is not on PATH"
    log = tmp_path / "git-argv.log"
    shim = tmp_path / "shim"
    shim.mkdir()
    wrapper = shim / "git"
    wrapper.write_text("\n".join([
        "#!/bin/sh",
        "{",
        "  printf 'ARGV'",
        "  for a in \"$@\"; do printf ' [%s]' \"$a\"; done",
        "  printf '\\n'",
        "  env | sed 's/^/ENV /'",
        f"}} >> '{log}'",
        f"exec '{real}' \"$@\"",
        ""]), encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    # A credential store of the operating-system user: processkit must
    # neither read it nor hand its value to git.
    (cli.home / ".git-credentials").write_text(
        f"https://user:{SECRET}@git.example.com\n", encoding="utf-8")
    (cli.home / ".netrc").write_text(
        f"machine git.example.com login user password {SECRET}\n",
        encoding="utf-8")

    hi.set_tables(proj, hi.upstream("company", company, "v1.0.0"))
    env = {"PATH": f"{shim}{os.pathsep}{os.environ.get('PATH', '')}",
           **DEBUG}
    result = cli("fetch", "-o", "json", cwd=proj, env=env)
    assert result.returncode == 0, h1.describe_run(result)
    hi.fetch_data(result)
    assert SECRET not in result.stdout + result.stderr
    recorded = log.read_text(encoding="utf-8") if log.exists() else ""
    assert SECRET not in recorded
    lowered = recorded.lower()
    for word in ("extraheader", "authorization"):
        assert word not in lowered, (word, recorded)
    for path, data in hi.cache(proj).items():
        assert SECRET.encode() not in data, path


CREDENTIAL_SOURCES = [
    f"https://user:{SECRET}@git.example.com/x.git",
    f"https://{SECRET}@git.example.com/x.git",
    f"https://:{SECRET}@git.example.com/x.git",
]


@pytest.mark.req("PK-INH-033", "PK-SEC-028", "PK-INH-034", "security/J5")
@pytest.mark.parametrize("source", CREDENTIAL_SOURCES)
def test_https_source_with_user_information_is_forbidden(
        cli, proj, source):
    hi.set_tables(proj, hi.upstream("company", source, "main"))
    result = cli("validate", "-o", "json", cwd=proj, env=DEBUG)
    hi.fails(result, FORBIDDEN)
    assert SECRET not in result.stdout + result.stderr
    # fetch refuses as well, before any Git process could see the value.
    fetched = cli("fetch", "-o", "json", cwd=proj, env=DEBUG)
    assert fetched.returncode != 0
    assert FORBIDDEN in h2.codes(h2.envelope(fetched))
    assert SECRET not in fetched.stdout + fetched.stderr


BAD_TABLES = {
    "no-name": table(source="/srv/git/company", ref="main"),
    "no-source": table(name="company", ref="main"),
    "no-ref": table(name="company", source="/srv/git/company"),
    "empty-ref": table(name="company", source="/srv/git/company", ref=""),
    "uppercase-name": table(name="Company", source="/srv/git/company",
                            ref="main"),
    "underscore-name": table(name="the_company",
                             source="/srv/git/company", ref="main"),
    "slash-name": table(name="platform/company",
                        source="/srv/git/company", ref="main"),
    "long-name": table(name="c" * 64, source="/srv/git/company",
                       ref="main"),
    "relative-path": table(name="company", source="../company",
                           ref="main"),
    "dot-path": table(name="company", source="./company", ref="main"),
    "git-protocol": table(name="company",
                          source="git://git.example.com/x.git",
                          ref="main"),
    "http": table(name="company", source="http://git.example.com/x.git",
                  ref="main"),
    "ftp": table(name="company", source="ftp://git.example.com/x.git",
                 ref="main"),
    "name-not-a-string": '[[upstream]]\nname = 7\n'
                         'source = "/srv/git/company"\nref = "main"\n',
}


@pytest.mark.req("PK-INH-032", "PK-INH-033", "PK-INH-001")
@pytest.mark.parametrize("case", sorted(BAD_TABLES))
def test_declaration_violating_the_schema(cli, proj, case):
    hi.set_tables(proj, BAD_TABLES[case])
    found = hi.fails(hi.validate(cli, proj), INVALID)
    assert found["category"] == "validation"
    # Nothing is fetched or locked from an invalid declaration.
    fetched = cli("fetch", "-o", "json", cwd=proj, env=DEBUG)
    assert fetched.returncode != 0, h1.describe_run(fetched)
    assert hi.run_lock(cli, proj).returncode != 0
    assert not (proj / hi.LOCK).exists()


@pytest.mark.req("PK-INH-032")
def test_unknown_key_in_an_upstream_table(cli, proj):
    hi.set_tables(proj, table(name="company", source="/srv/git/company",
                              ref="main", branch="main"))
    env = h2.envelope(hi.validate(cli, proj), rc=1)
    assert {INVALID, UNKNOWN_KEY} & set(h2.codes(env)), h2.codes(env)


GOOD_SOURCES = [
    "/srv/git/company",
    "file:///srv/git/company",
    "https://git.example.com/company/standards.git",
    "ssh://git@git.example.com/company/standards.git",
    "git@git.example.com:company/standards.git",
]


@pytest.mark.req("PK-INH-033", "PK-INH-032", "PK-INH-003")
@pytest.mark.parametrize("source", GOOD_SOURCES)
def test_accepted_source_forms(cli, proj, source):
    """validate accepts the form and does not try to reach the source:
    the only finding is the missing lock."""
    hi.set_tables(proj, hi.upstream("company", source, "v3.2.0"),
                  hi.upstream("a-63-" + "x" * 58, source, "main"))
    result = hi.validate(cli, proj)
    env = h2.envelope(result)
    for code in (INVALID, FORBIDDEN, UNKNOWN_KEY,
                 "inheritance.upstream-unreachable",
                 "inheritance.upstream-missing"):
        assert code not in h2.codes(env), env["diagnostics"]
    hi.fails(result, "inheritance.lock-outdated")


@pytest.mark.req("PK-INH-001", "PK-INH-032", "PK-INH-040")
def test_any_number_of_upstreams_and_table_order_is_irrelevant(
        cli, git, tmp_path):
    names = ["delta", "alpha", "charlie", "bravo", "echo"]
    sources = {
        name: hi.governing(cli, git, tmp_path / name,
                           hi.std(f"rule-{name}"))
        for name in names}
    locks = []
    for index, order in enumerate([names, sorted(names)]):
        repo = hi.project(cli, git, tmp_path / f"project-{index}", *[
            hi.upstream(name, sources[name], "main") for name in order])
        data = hi.fetch(cli, repo)
        assert [r["upstream"] for r in data["refs"]] == sorted(names)
        hi.lock(cli, repo)
        assert list(hi.entries(repo)) == sorted(names)
        hi.passes(hi.validate(cli, repo))
        assert sorted(hi.listing(cli, repo)) == sorted(
            f"rule-{name}" for name in names)
        locks.append(hi.lock_bytes(repo))
    assert locks[0] == locks[1]


# --- journey 8, steps 5 to 7 (CLI and stdio) -------------------------------

RUNBOOK = "Standard/incident-runbook"


@pytest.fixture
def restricted(cli, git, tmp_path):
    """company marks incident-runbook restricted; platform inherits
    company; a project inherits platform."""
    company = hi.governing(cli, git, tmp_path / "company",
                           hi.std("incident-runbook"),
                           hi.std("code-review"))
    hi.set_tables(company, hi.restricted(RUNBOOK))
    git.commit_all(company, "restrict the runbook")
    platform = hi.governing(cli, git, tmp_path / "platform",
                            hi.std("api-design"))
    hi.set_tables(platform, hi.upstream("company", company, "main"))
    hi.fetch_lock(cli, git, platform)
    return company, platform


@pytest.mark.req("inheritance/J8", "PK-INH-059", "PK-INH-030")
def test_project_configuration_cannot_import_access_rules(
        cli, restricted):
    """Journey 8 step 5."""
    _company, platform = restricted
    h2.append_toml(platform / "processkit.toml",
                   '\n[inheritance]\nimport-access-rules = ["company"]\n')
    found = hi.fails(hi.validate(cli, platform), UNKNOWN_KEY)
    assert found["category"] == "validation"


@pytest.mark.req("inheritance/J8", "PK-INH-062", "PK-INH-061",
                 "PK-INH-055", "PK-INH-031")
def test_cli_and_stdio_serve_restricted_items_and_mark_them(
        cli, git, restricted, tmp_path):
    """Journey 8 step 6, and the mark along a chain of downstreams."""
    company, platform = restricted
    hi.passes(hi.validate(cli, platform))
    served = hi.item(cli, platform, "Standard", "incident-runbook")
    prov = served["status"]["provenance"]
    assert prov["restricted"] is True
    assert prov["restrictedBy"] == "company"
    assert prov["origin"]["upstream"] == "company"
    assert served["spec"]["rules"], "the item is served like every other"
    listed = hi.listing(cli, platform)
    assert listed["incident-runbook"]["status"]["provenance"] == prov
    for name in ("code-review", "api-design"):
        other = listed[name]["status"]["provenance"]
        assert other["restricted"] is False
        assert "restrictedBy" not in other
    with hm.serve(cli, platform) as server:
        got = server.ok("get", kind="Standard", name="incident-runbook",
                        level=1).data
        assert got["status"]["provenance"] == prov
        explained = server.ok("explain", kind="Standard",
                              name="incident-runbook").data["item"]
        assert explained["status"]["provenance"] == prov
        entries = server.ok("list", kind="Standard").data
        assert hm.entry(entries, "incident-runbook")["status"][
            "provenance"] == prov

    # The item stays restricted in every downstream along the chain;
    # the marking repository is named by its lock entry name.
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("platform", platform, "main"))
    hi.fetch_lock(cli, git, repo)
    prov = hi.item(cli, repo, "Standard", "incident-runbook")["status"][
        "provenance"]
    assert prov["restricted"] is True
    assert prov["restrictedBy"] == "platform/company"
    assert prov["origin"]["upstream"] == "platform/company"


@pytest.mark.req("inheritance/J8", "PK-INH-061", "PK-INH-054")
def test_restricted_mark_naming_no_local_item_is_a_warning(
        cli, restricted):
    """Journey 8 step 7."""
    company, _platform = restricted
    hi.set_tables(company, hi.restricted(RUNBOOK, "Standard/missing"))
    found = hi.warns(hi.validate(cli, company),
                     "inheritance.restricted-unknown-item")
    assert found["scope"] == "configuration", found
    assert hi.mentions(found, "Standard/missing")


@pytest.mark.req("PK-INH-061", "PK-INH-032")
def test_only_local_items_can_be_marked_restricted(cli, restricted):
    """PK-INH-061: a repository marks its own items; an inherited item
    is no local item."""
    _company, platform = restricted
    hi.set_tables(platform,
                  hi.upstream("company", _company, "main"),
                  hi.restricted("Standard/code-review"))
    hi.warns(hi.validate(cli, platform),
             "inheritance.restricted-unknown-item")


@pytest.mark.req("PK-INH-061", "PK-INH-032")
@pytest.mark.parametrize("body", [
    'restricted = ["incident-runbook"]',
    'restricted = ["Standard/incident-runbook", '
    '"Standard/incident-runbook"]',
    'restricted = "Standard/incident-runbook"',
    'restricted = []\nhidden = ["Standard/incident-runbook"]',
], ids=["untyped", "duplicate", "not-a-list", "unknown-key"])
def test_downstream_table_violating_the_schema(cli, restricted, body):
    company, _platform = restricted
    hi.set_tables(company, f"[downstream]\n{body}\n")
    env = h2.envelope(hi.validate(cli, company), rc=1)
    assert {INVALID, UNKNOWN_KEY} & set(h2.codes(env)), h2.codes(env)
