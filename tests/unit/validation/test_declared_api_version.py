"""Stored content is judged by the schema of the content API version
it declares (PK-COMPAT-003; PK1-P7 WP7-09). v1 has one version, so a
synthetic second version with a stricter schema is registered."""

from __future__ import annotations

import copy
import json

import pytest

from fakes.context import services
from processkit.core.kernel.digest import sha256_digest
from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import Engine

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
V1 = "processkit.projectious.work/v1"
NEXT = "processkit.projectious.work/v1next"
STRICT = B + "role-next.schema.json"


def engine(table: dict) -> Engine:
    strict = copy.deepcopy(dict(S.schemas.schema(B + "role.schema.json")))
    strict["$id"] = STRICT
    strict["properties"]["apiVersion"] = {"const": NEXT}
    strict["properties"]["spec"]["required"] = ["responsibilities", "owner"]
    strict["properties"]["spec"]["properties"]["owner"] = {"type": "string"}
    made = Engine(
        S.catalog,
        S.kinds,
        S.registry,
        S.schemas.extended([strict]),
        (V1, NEXT),
    )
    made.version_schemas.update(table)
    return made


def role(api: str, **spec) -> Item:
    doc = {
        "apiVersion": api,
        "kind": "Role",
        "metadata": {"name": "dev"},
        "spec": {"responsibilities": ["Builds."], **spec},
    }
    data = json.dumps(doc).encode()
    return Item(
        "context/ontology/roles/dev.json", sha256_digest(data), "Role", doc=doc
    )


def errors(item: Item) -> list[tuple[str, str | None]]:
    return [(d.code, d.pointer) for d in item.diagnostics if d.is_error]


@pytest.mark.req("PK-COMPAT-003", "PK-STORE-031")
def test_an_item_is_judged_by_the_schema_of_its_declared_version() -> None:
    table = {("Role", NEXT): STRICT}
    old = role(V1)
    engine(table).validate([old])
    assert errors(old) == []
    new = role(NEXT)
    engine(table).validate([new])
    assert errors(new) == [("content-kinds.missing-field", "/spec/owner")]
    rewritten = role(NEXT, owner="Team")
    engine(table).validate([rewritten])
    assert errors(rewritten) == []
    # Content that declares the first version is not reinterpreted:
    # the member of the newer schema is unknown under the first one.
    early = role(V1, owner="Team")
    engine(table).validate([early])
    assert errors(early) == [("ontology.unknown-field", "/spec/owner")]


@pytest.mark.req("PK-COMPAT-003")
def test_the_release_registers_one_schema_per_kind() -> None:
    made = Engine(S.catalog, S.kinds, S.registry, S.schemas, (V1,))
    assert made.version_schemas == {}
    assert S.release["contentApiVersions"] == [V1]
    item = role(NEXT)
    made.validate([item])
    assert errors(item) == [("storage.unsupported-api-version", "/apiVersion")]
