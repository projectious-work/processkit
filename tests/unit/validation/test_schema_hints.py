"""What a schema allows, said in the message of a schema violation
(PK1-P8 WP8-06 H-04; PK1-P6 finding F-04, message half).

The words come from the keyword that ``constraint`` names, and only
when that keyword is in a schema of the release. They are shown to the
``local`` principal (the CLI and a stdio session); a remote principal
gets the message as before until the non-disclosure oracle of the
access-control cycle covers them (PK1-P8 plan review, finding 11)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from fakes import repos
from fakes.context import make_context, services
from processkit.core.kernel.diagnostics import MAX_BYTES
from processkit.core.operations import validate
from processkit.core.operations.common import result
from processkit.core.operations.validate import ValidateRequest
from processkit.core.validation import hints

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
PROCESS = B + "process-specification.schema.json"
GENERIC = (
    "ontology.schema-violation",
    "content-kinds.schema-violation",
    "access.schema-violation",
)


def find(node, keyword, path=()):
    """Pointers of every ``keyword`` in a schema document."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == keyword:
                yield (*path, key)
            yield from find(value, keyword, (*path, key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from find(value, keyword, (*path, str(index)))


def pointer(parts) -> str:
    return "#/" + "/".join(
        part.replace("~", "~0").replace("/", "~1") for part in parts
    )


def process(**state_changes) -> dict:
    doc = repos.process("ticket-handling")
    doc["spec"]["stateMachine"]["states"][0].update(state_changes)
    return doc


def violations(done) -> list:
    return [d for d in done.diagnostics if d.code in GENERIC]


def only_the_message_differs(made, constraint_keyword: str) -> None:
    plain = S.catalog.make(
        made.code,
        file=made.file,
        pointer=made.pointer,
        constraint=made.constraint,
        reason=f"keyword {constraint_keyword}",
    )
    left, right = made.to_json(), plain.to_json()
    assert set(left) == set(right)
    for key in set(left) - {"message"}:
        assert left[key] == right[key], key
    assert left["message"].startswith(right["message"].rstrip("."))


@pytest.mark.req("PK-CONT-017", "PK-MODEL-061")
def test_h04_enum_names_the_allowed_values_and_not_the_given_one() -> None:
    doc = process(inputs=[{"class": "SECRET-ticket", "artifact": "x"}])
    ctx = make_context(repos.repo(doc))
    made = violations(validate.run(ctx, ValidateRequest()))
    assert len(made) == 1 and made[0].constraint.endswith("/class/enum")
    only_the_message_differs(made[0], "enum")
    for value in ("instruction", "reference", "working"):
        assert f'"{value}"' in made[0].message
    assert "SECRET-ticket" not in json.dumps(made[0].to_json())


@pytest.mark.req("PK-CONT-017")
def test_h04_not_names_the_members_that_exclude_each_other() -> None:
    doc = process(
        inputs=[{"class": "working", "artifact": "x", "ref": "Standard/a"}]
    )
    ctx = make_context(repos.repo(doc, repos.standard("a")))
    made = [
        d
        for d in violations(validate.run(ctx, ValidateRequest()))
        if d.constraint.endswith("/not")
    ]
    assert len(made) == 1
    only_the_message_differs(made[0], "not")
    assert "ref" in made[0].message and "artifact" in made[0].message
    assert "together" in made[0].message


@pytest.mark.req("PK-ACC-023", "PK-PROD-011")
def test_h04_a_remote_principal_gets_the_message_as_before() -> None:
    constraint = PROCESS + pointer(
        next(find(S.schemas.schema(PROCESS), "enum"))
    )
    plain = S.catalog.make(
        "content-kinds.schema-violation",
        file="context/processes/p.json",
        pointer="/spec/x",
        constraint=constraint,
        reason="keyword enum",
    )
    ctx = make_context(repos.repo())
    local = result(ctx, "validate", diagnostics=[plain]).diagnostics
    assert local[0].message != plain.message
    ctx.request = SimpleNamespace(local=True)
    assert result(ctx, "validate", diagnostics=[plain]).diagnostics == local
    ctx.request = SimpleNamespace(local=False)
    assert result(ctx, "validate", diagnostics=[plain]).diagnostics == (plain,)


@pytest.mark.req("PK-SEC-022", "PK-CONT-017")
def test_h04_every_release_keyword_gives_bounded_words_or_none() -> None:
    """Over every enum, const, not, oneOf, and anyOf of every published
    schema: the words are short, hold no line break, and the message
    stays inside the size bound of a diagnostic."""
    seen = {"enum": 0, "const": 0, "not": 0, "oneOf": 0, "anyOf": 0}
    said = 0
    for uri in S.schemas.ids():
        for keyword in seen:
            for parts in find(S.schemas.schema(uri), keyword):
                seen[keyword] += 1
                constraint = uri + pointer(parts)
                words = hints.allowed(S.schemas, constraint)
                if words is None:
                    continue
                said += 1
                assert "\n" not in words and 0 < len(words) <= 400
                made = S.catalog.make(
                    "ontology.schema-violation",
                    constraint=constraint,
                    reason="keyword " + keyword,
                )
                shown = hints.explained([made], S.schemas, S.catalog)[0]
                size = len(json.dumps(shown.to_json()).encode("utf-8"))
                assert size <= MAX_BYTES
                assert len(shown.message) <= len(made.message) + 220
    assert seen["enum"] > 20 and seen["const"] > 20 and seen["not"] >= 1
    assert said > 40


@pytest.mark.req("PK-ACC-023", "PK-MODEL-043")
def test_h04_nothing_is_said_about_a_schema_outside_the_release() -> None:
    extension = {
        "$id": B + "extensions/acme/widget.schema.json",
        "type": "object",
        "properties": {"tier": {"enum": ["secret-gold", "secret-silver"]}},
    }
    extended = S.schemas.extended([extension])
    constraint = extension["$id"] + "#/properties/tier/enum"
    # The store with the extension would know the values ...
    assert "secret-gold" in (hints.allowed(extended, constraint) or "")
    # ... the store of the release, which is the one used, does not.
    assert hints.allowed(S.schemas, constraint) is None
    made = S.catalog.make(
        "ontology.schema-violation",
        constraint=constraint,
        reason="keyword enum",
    )
    assert hints.explained([made], S.schemas, S.catalog) == [made]
    for odd in (None, "", "not a url", PROCESS, PROCESS + "#/nowhere/enum"):
        assert hints.allowed(S.schemas, odd) is None


@pytest.mark.req("PK-CONT-017")
def test_h04_other_codes_and_other_reasons_are_left_alone() -> None:
    constraint = PROCESS + pointer(
        next(find(S.schemas.schema(PROCESS), "enum"))
    )
    other = S.catalog.make(
        "ontology.invalid-reference", constraint=constraint, pointer="/x"
    )
    worded = S.catalog.make(
        "ontology.schema-violation",
        constraint=constraint,
        reason="the draft is not a JSON object",
    )
    assert hints.explained([other, worded], S.schemas, S.catalog) == [
        other,
        worded,
    ]
