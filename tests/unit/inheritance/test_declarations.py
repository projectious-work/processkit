"""Upstream declarations and sources (PK-INH-001, -032, -033;
baseline N-03, N-04, N-30; review F-01, F-14)."""

from __future__ import annotations

import pytest

from fakes.context import services
from processkit.core.config.project import load_project
from processkit.core.inheritance import declarations
from processkit.core.kernel import sources

HEAD = "schema-version = 1\n\n"
SECRET = "s3cret-token"


def project(text: str):
    loaded = services()
    return load_project(
        (HEAD + text).encode(), loaded.keys, loaded.schemas, loaded.catalog
    )


def upstream(source: str, name: str = "company", ref: str = "main") -> str:
    return (
        f'[[upstream]]\nname = "{name}"\nsource = "{source}"\nref = "{ref}"\n\n'
    )


@pytest.mark.req("PK-INH-033")
@pytest.mark.parametrize(
    ("source", "kind"),
    [
        ("/srv/git/company", sources.PATH),
        ("file:///srv/git/company", sources.FILE),
        ("https://git.example.com/company/standards.git", sources.HTTPS),
        ("ssh://git.example.com/company.git", sources.SSH),
        ("ssh://git@git.example.com:2222/company.git", sources.SSH),
        ("git@git.example.com:company/standards.git", sources.SCP),
    ],
)
def test_accepted_source_forms(source: str, kind: str) -> None:
    assert sources.classify_source(source) == kind
    config, found = project(upstream(source))
    assert found == []
    assert declarations.upstreams(config)[0].source == source


@pytest.mark.req("PK-INH-033", "PK-INH-032")
@pytest.mark.parametrize(
    "source",
    [
        "http://git.example.com/x.git",
        "git://git.example.com/x.git",
        "relative/path",
        "../outside",
        "ext::sh -c touch%20/tmp/x",
        "ssh://-oProxyCommand=touch/x",
        "ssh://-user@host/x",
        "git@-host:x",
        "-u@host:x",
        "user@host:-x",
        "user:pw@host:x",
        "/srv/git\\nx",
        "/srv/git\\u0000x",
        " /srv/git",
        "/srv/git ",
        "https:///x.git",
        "file://relative",
        "",
    ],
)
def test_rejected_sources_are_invalid_values(source: str) -> None:
    config, found = project(upstream(source))
    assert {d.code for d in found} == {"cli.config-invalid-value"}
    assert config.upstreams == ()
    literal = source.encode().decode("unicode_escape")
    assert sources.source_problem(literal) is not None
    assert not sources.source_problem(literal).credential


@pytest.mark.req("PK-INH-033", "PK-SEC-028", "PK-INH-034")
@pytest.mark.parametrize(
    "source",
    [
        f"https://user:{SECRET}@git.example.com/x.git",
        f"https://{SECRET}@git.example.com/x.git",
        f"http://user:{SECRET}@git.example.com/x.git",
        f"ssh://user:{SECRET}@git.example.com/x.git",
        f"file://user:{SECRET}@host/x.git",
    ],
)
def test_a_credential_is_forbidden_and_never_echoed(source: str) -> None:
    config, found = project(upstream(source))
    assert [d.code for d in found] == ["cli.config-forbidden-key"]
    assert found[0].evidence == {"key": "upstream.0.source"}
    assert SECRET not in str([d.to_json() for d in found])
    assert config.upstreams == ()
    problem = sources.source_problem(source)
    assert problem.credential and SECRET not in problem.reason


@pytest.mark.req("PK-INH-033")
def test_user_information_without_a_password_is_no_ssh_credential() -> None:
    assert sources.classify_source("ssh://user@host/x.git") == sources.SSH
    assert sources.classify_source("git@host:repo.git") == sources.SCP


@pytest.mark.req("PK-INH-032")
def test_names_are_unique_and_follow_the_pattern() -> None:
    text = upstream("/a", "company") + upstream("/b", "company")
    _, found = project(text)
    assert [(d.code, d.evidence) for d in found] == [
        ("cli.config-invalid-value", {"key": "upstream.1.name"})
    ]
    for name in ("Company", "x" * 64, "a--b", "1a"):
        _, found = project(upstream("/a", name))
        assert {d.code for d in found} == {"cli.config-invalid-value"}, name
    _, found = project(upstream("/a", "x" * 63))
    assert found == []


@pytest.mark.req("PK-INH-032", "PK-INH-001")
def test_table_order_has_no_effect_and_zero_upstreams_are_fine() -> None:
    one, _ = project(upstream("/a", "a") + upstream("/b", "b"))
    two, _ = project(upstream("/b", "b") + upstream("/a", "a"))
    assert declarations.upstreams(one) == declarations.upstreams(two)
    assert [d.name for d in declarations.upstreams(one)] == ["a", "b"]
    none, found = project("")
    assert found == [] and declarations.upstreams(none) == ()


@pytest.mark.req("PK-INH-049", "PK-INH-061")
def test_winners_and_restricted_names_in_both_typed_forms() -> None:
    config, found = project(
        upstream("/a", "team-b")
        + '[[winner]]\nitem = "Standard/logging"\nupstream = "team-b"\n\n'
        + '[[winner]]\nitem = "Standard/ops/alerts"\nupstream = "team-b"\n\n'
        + '[downstream]\nrestricted = ["Standard/ops/x", "Standard/y"]\n'
    )
    assert found == []
    assert [w.identity for w in declarations.winners(config)] == [
        ("Standard", "root", "logging"),
        ("Standard", "ops", "alerts"),
    ]
    assert declarations.restricted(config) == ("Standard/ops/x", "Standard/y")
    assert declarations.typed_name(("Standard", "root", "y")) == "Standard/y"
    assert declarations.typed_name(("Standard", "ops", "x")) == "Standard/ops/x"


@pytest.mark.req("PK-INH-059")
def test_project_configuration_cannot_import_access_rules() -> None:
    _, found = project('[inheritance]\nimport-access-rules = ["company"]\n')
    assert [d.code for d in found] == ["cli.config-unknown-key"]


@pytest.mark.req("PK-INH-035")
def test_ref_names_that_git_could_misread_are_not_valid() -> None:
    for ref in ("main", "v1.0.0", "refs/heads/release", "a" * 40, "b" * 64):
        assert sources.valid_ref_name(ref), ref
    for ref in (
        "--upload-pack=x",
        "-x",
        "a..b",
        "a b",
        "a:b",
        "a^{}",
        "@",
        "a@{1}",
        "/a",
        "a/",
        "a//b",
        "a.lock",
        ".a",
        "a.",
        "a\nb",
        "",
        "x" * 2000,
    ):
        assert not sources.valid_ref_name(ref), ref
