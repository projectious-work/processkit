"""Usability hardening from the PK1-P6 proof, texts only (PK1-P8
WP8-06). Message and fix texts are no contract (cli@v1
``diagnostic.text_form``); each test also proves that nothing but
``message`` and ``fix`` differs from the diagnostic of the code."""

from __future__ import annotations

import pytest

from fakes import repos
from fakes.context import make_context, services
from processkit.core.kernel.result import exit_code
from processkit.core.operations import create, validate
from processkit.core.operations import format as format_op
from processkit.core.operations.create import CreateRequest
from processkit.core.operations.format import FormatRequest
from processkit.core.operations.validate import ValidateRequest

S = services()
TEXT = ("message", "fix")


def only_text_differs(made, plain) -> None:
    left, right = made.to_json(), plain.to_json()
    assert set(left) == set(right)
    for key in set(left) - set(TEXT):
        assert left[key] == right[key], key


def context():
    return make_context(repos.repo(repos.standard("example-rule")))


# -- H-08 (F-08): ``validate PATH`` is read as a kind --------------------

PATHS = (
    # As the CLI splits ``context/workitems/tkt-1.json`` at the first "/".
    ("context", ("workitems/tkt-1.json",)),
    ("tkt-1.json", ()),
    (".", ("tkt-1.json",)),
    ("notes.md", ()),
    ("context", ("standards",)),
)


@pytest.mark.req("PK-CLI-042", "PK-CLI-043")
@pytest.mark.parametrize(("kind", "names"), PATHS)
def test_h08_a_path_given_as_type_gets_a_fix_that_names_f(
    kind: str, names: tuple[str, ...]
) -> None:
    plain = S.catalog.make("content-kinds.unknown-kind", kind=kind)
    for done in (
        validate.run(context(), ValidateRequest(kind, names)),
        format_op.run(context(), FormatRequest(kind, names)),
    ):
        assert [d.code for d in done.diagnostics] == [plain.code]
        made = done.diagnostics[0]
        only_text_differs(made, plain)
        assert made.message == plain.message
        assert "-f" in made.fix and "api-resources" in made.fix
        assert exit_code(done.diagnostics) == 2


@pytest.mark.req("PK-CLI-049")
def test_h08_a_mistyped_kind_keeps_its_text() -> None:
    plain = S.catalog.make("content-kinds.unknown-kind", kind="standrads")
    for names in ((), ("example-rule",)):
        done = validate.run(context(), ValidateRequest("standrads", names))
        assert done.diagnostics == (plain,)
    # The draft form has no path operand.
    draft = ValidateRequest("standrads.json", draft=b"{}")
    done = validate.run(context(), draft)
    assert done.diagnostics[0].fix == plain.fix


# -- H-05 (F-05): no template for Role, Container, Binding ---------------

COMMON = ["apiVersion", "kind", "metadata.name"]
HAND_WRITTEN = {
    "Role": ("context/ontology/roles/triager.json", ["responsibilities"]),
    "Container": (
        "context/ontology/containers/triager.json",
        ["title", "owner", "lifecycle"],
    ),
    "Binding": (
        "context/ontology/bindings/triager.json",
        ["relation", "subject", "target"],
    ),
    "OntologyExtension": (
        "context/ontology/extensions/triager.json",
        ["namespace", "namespaceOwner"],
    ),
}


@pytest.mark.req("PK-CONT-020")
@pytest.mark.parametrize("kind", sorted(HAND_WRITTEN))
def test_h05_no_template_names_the_location_and_the_required_members(
    kind: str,
) -> None:
    path, required = HAND_WRITTEN[kind]
    schema = S.schemas.schema(S.kinds.get(kind).schema)
    # The table of this test states what the frozen schema requires.
    assert schema["properties"]["spec"]["required"] == required
    members = COMMON + [f"spec.{name}" for name in required]
    plain = S.catalog.make("content-kinds.no-template", kind=kind)
    done = create.run(context(), CreateRequest(kind, "triager"))
    assert len(done.diagnostics) == 1
    made = done.diagnostics[0]
    only_text_differs(made, plain)
    assert made.message == plain.message
    assert path in made.fix
    for member in members:
        assert member in made.fix, member
    assert schema["properties"]["apiVersion"]["const"] in made.fix
    assert exit_code(done.diagnostics) == 2 and done.plan is None


@pytest.mark.req("PK-CONT-020", "PK-SEC-022")
def test_h05_the_fix_takes_nothing_from_the_invocation_but_a_valid_name() -> (
    None
):
    done = create.run(context(), CreateRequest("role", "Not A Name; rm -rf"))
    made = done.diagnostics[0]
    assert made.code == "content-kinds.no-template"
    assert "rm -rf" not in made.fix
    assert "context/ontology/roles/<name>.json" in made.fix
    # A kind without a location keeps the general text.
    plain = S.catalog.make("content-kinds.no-template", kind="Document")
    done = create.run(context(), CreateRequest("Document", "x"))
    assert done.diagnostics == (plain,)
