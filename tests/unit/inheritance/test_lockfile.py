"""The lock model (PK-INH-040, -045; baseline N-33; review F-08)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from fakes.context import LIMITS, services
from processkit.core.inheritance import lockfile
from processkit.core.inheritance.lockfile import Lock, LockEntry, LockError

REPO = Path(__file__).resolve().parents[3]
COMMIT = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
DIGEST = "sha256:" + "0f" * 32


def example() -> bytes:
    text = (
        REPO / "docs" / "specs" / "inheritance" / "v1" / "interfaces.yaml"
    ).read_text("utf-8")
    files = yaml.safe_load(text)["files"]
    return files[0]["example"].encode("utf-8")


def parse(data: bytes) -> Lock:
    return lockfile.parse(data, LIMITS, services().schemas)


def document(**changes) -> dict:
    entry = {
        "name": "platform",
        "source": "/srv/platform",
        "ref": "main",
        "commit": COMMIT,
        "digest": DIGEST,
    }
    entry.update(changes.pop("entry", {}))
    base = {
        "apiVersion": lockfile.API_VERSION,
        "kind": "Lock",
        "upstreams": [entry],
    }
    base.update(changes)
    return base


def failure(value) -> LockError:
    data = value if isinstance(value, bytes) else json.dumps(value).encode()
    with pytest.raises(LockError) as caught:
        parse(data)
    return caught.value


@pytest.mark.req("PK-INH-040", "PK-STORE-049")
def test_the_interfaces_example_round_trips_byte_for_byte() -> None:
    data = example()
    lock = parse(data)
    assert [e.name for e in lock.entries] == ["platform", "platform/company"]
    assert lockfile.serialize(lock) == data
    assert parse(lockfile.serialize(lock)) == lock


@pytest.mark.req("PK-INH-040")
def test_serialization_is_canonical_and_sorted_by_code_point() -> None:
    entry = LockEntry("b", "/b", "main", COMMIT, DIGEST)
    lock = Lock.of([entry, entry.renamed("a/z"), entry.renamed("a")])
    data = lockfile.serialize(lock)
    assert data.endswith(b"}\n") and not data.endswith(b"\n\n")
    assert [e["name"] for e in json.loads(data)["upstreams"]] == [
        "a",
        "a/z",
        "b",
    ]
    assert b'\n  "apiVersion"' in data
    empty = lockfile.serialize(Lock())
    assert json.loads(empty)["upstreams"] == []
    assert parse(empty) == Lock()
    assert services().release["lockFormatVersion"] == lockfile.API_VERSION


@pytest.mark.req("PK-INH-045")
@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ({"kind": "Lock", "upstreams": []}, "schema"),
        (document(apiVersion="lock.processkit.projectious.work/v2"), "x"),
        (document(entry={"commit": COMMIT[:39]}), "schema"),
        (document(entry={"commit": COMMIT.upper()}), "schema"),
        (document(entry={"digest": "sha256:xyz"}), "schema"),
        (document(entry={"extra": 1}), "schema"),
        (document(extra=1), "schema"),
        (document(kind="Other"), "schema"),
        ([], "schema"),
    ],
)
def test_schema_violations_are_lock_invalid(value, reason: str) -> None:
    error = failure(value)
    assert error.code == "inheritance.lock-invalid"
    expected = "unsupported-version" if reason == "x" else "schema"
    assert error.evidence == {"reason": expected}


@pytest.mark.req("PK-INH-040")
def test_duplicate_names_and_bounds_are_schema_failures() -> None:
    value = document()
    value["upstreams"].append(dict(value["upstreams"][0]))
    assert failure(value).evidence == {"reason": "schema"}
    deep = "/".join(["a"] * 17)
    assert failure(document(entry={"name": deep})).code.endswith("invalid")
    assert parse(
        json.dumps(document(entry={"name": "/".join(["a"] * 16)})).encode()
    )
    many = document()
    many["upstreams"] = [
        dict(many["upstreams"][0], name=f"u{index}") for index in range(1025)
    ]
    assert failure(many).pointer == "/upstreams"


@pytest.mark.req("PK-INH-034", "PK-SEC-028", "PK-SEC-015")
@pytest.mark.parametrize(
    "source",
    [
        "https://user:s3cret-token@host/x.git",
        "ssh://-oProxyCommand=x/y",
        "ext::sh -c x",
        "http://host/x.git",
        "relative",
        "/srv/x\ny",
    ],
)
def test_a_source_no_declaration_may_hold_makes_the_lock_invalid(
    source: str,
) -> None:
    """Review F-01, baseline N-33: the value is never echoed."""
    error = failure(document(entry={"source": source}))
    assert error.code == "inheritance.lock-invalid"
    assert error.evidence == {"reason": "schema"}
    assert error.pointer == "/upstreams/0/source"
    assert "s3cret" not in repr(vars(error))
    assert failure(document(entry={"ref": "--upload-pack=x"})).pointer == (
        "/upstreams/0/ref"
    )


@pytest.mark.req("PK-SEC-021", "PK-SEC-022")
def test_unparsable_and_oversized_locks_give_one_parser_finding() -> None:
    """Review F-08: exactly one diagnostic, the parser's."""
    assert failure(b"{not json").code == "security.malformed-input"
    big = json.dumps(document(pad="x" * LIMITS.file_bytes)).encode()
    error = failure(big)
    assert error.code == "security.limit-exceeded"
    assert error.evidence["limit"] == "limits.file-bytes"
    assert failure(b'{"a": 1, "a": 2}').code == "storage.duplicate-key"


@pytest.mark.req("PK-INH-045", "PK-INH-041")
def test_matching_rule() -> None:
    entry = LockEntry("platform", "/p", "main", COMMIT, DIGEST)
    lock = Lock.of([entry, entry.renamed("platform/company")])
    declared = {"platform": ("/p", "main")}
    assert lockfile.matches(lock, declared)
    assert not lockfile.matches(lock, {})
    assert not lockfile.matches(lock, {**declared, "tools": ("/t", "v1")})
    assert not lockfile.matches(lock, {"renamed": ("/p", "main")})
    assert not lockfile.matches(lock, {"platform": ("/other", "main")})
    assert not lockfile.matches(lock, {"platform": ("/p", "v2")})
    assert lockfile.matches(Lock(), {})
    below = lock.below("platform")
    assert [e.name for e in below] == ["company"]
    assert [e.name for e in lock.direct()] == ["platform"]
    assert lock.get("platform/company").commit == COMMIT
