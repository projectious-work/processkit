"""Usability hardening from the PK1-P6 proof, texts only (PK1-P8
WP8-06). Message and fix texts are no contract (cli@v1
``diagnostic.text_form``); each test also proves that nothing but
``message`` and ``fix`` differs from the diagnostic of the code."""

from __future__ import annotations

import pytest

from fakes import repos
from fakes.context import make_context, services
from processkit.core.kernel.result import exit_code
from processkit.core.operations import format as format_op
from processkit.core.operations import validate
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
