"""The v0 reader, the provenance marker, and recognition (PK1-P7
WP7-04; PK-MIG-002, -008 to -011; review findings 6, 7, 8, 10, 14)."""

from __future__ import annotations

import pytest

from fakes.context import LIMITS, services
from processkit.core.kernel.limits import Limits
from processkit.core.migration import release, v0reader
from processkit.core.migration.model import Unreadable, V0File
from processkit.core.migration.recognize import BAD, recognize
from processkit.core.ports import TrackedFile

S = services()
V1 = "processkit.projectious.work/v1"
V2 = "processkit.projectious.work/v2"


def front(kind="DecisionRecord", ident="DEC-1", api=V1, extra="") -> bytes:
    return (
        f"---\napiVersion: {api}\nkind: {kind}\nmetadata:\n  id: {ident}\n"
        f"spec:\n  title: T\n{extra}---\nbody\n"
    ).encode()


def skill(ident="SKILL-a", api=V1, block="") -> bytes:
    return (
        f"---\nname: a\ndescription: d\nmetadata:\n  processkit:\n"
        f"    apiVersion: {api}\n    id: {ident}\n{block}---\n\n# A\n"
    ).encode()


# -- reader ----------------------------------------------------------------


@pytest.mark.req("PK-MIG-011")
def test_reader_reads_front_matter_and_body() -> None:
    data = b"---\r\nkind: Note\r\ncreated: 2026-04-10T09:00:00Z\r\n---\r\nb\r\n"
    got = v0reader.read("p", data, LIMITS)
    assert isinstance(got, V0File)
    assert got.front == {"kind": "Note", "created": "2026-04-10T09:00:00Z"}
    assert got.body == "b\n"
    assert v0reader.read("p", b"---\nkind: Note\n---", LIMITS).body == ""


@pytest.mark.req("PK-MIG-011")
@pytest.mark.parametrize(
    "data",
    [
        b"# heading\n",
        b"",
        b"---json\n{}\n---\n",
        b"--- \nkind: Note\n---\n",
        b"\x89PNG\r\n\x1a\n" + b"\xff" * 64,
        b"x" * (2 << 20),
        b"\xef\xbb\xbf# text\n",
    ],
)
def test_a_file_without_a_first_line_of_three_dashes_is_no_candidate(
    data: bytes,
) -> None:
    assert v0reader.read("p", data, LIMITS) is None


@pytest.mark.req("PK-MIG-011", "PK-SEC-021")
@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"---\nkind: Note\n", "storage.front-matter-delimiter"),
        (b"---", "storage.front-matter-delimiter"),
        (b"\xef\xbb\xbf---\nkind: Note\n---\n", "storage.invalid-encoding"),
        (b"---\nkind: \xff\n---\n", "storage.invalid-encoding"),
        (b"---\na: &x 1\nb: *x\n---\n", "storage.unsafe-yaml"),
        (b"---\na: !!python/object x\n---\n", "storage.unsafe-yaml"),
        (b"---\na: 1\na: 2\n---\n", "storage.duplicate-key"),
        (b'---\na: "open\n---\n', "security.malformed-input"),
        (b"---\n- a\n- b\n---\n", "storage.front-matter-delimiter"),
        (b"---\nscalar\n---\n", "storage.front-matter-delimiter"),
        (b"---\n" + b"a: " + b"[" * 80 + b"]" * 80 + b"\n---\n", None),
        (b"---\na: " + b"x" * 300000 + b"\n---\n", "security.limit-exceeded"),
        (b"---\n" + b"x" * (2 << 20), "security.limit-exceeded"),
    ],
)
def test_unreadable_candidates(data: bytes, code: str | None) -> None:
    got = v0reader.read("p", data, LIMITS)
    assert isinstance(got, Unreadable) and got.path == "p"
    if code is not None:
        assert got.code == code
    assert v0reader.reason(got.code)
    assert "x" * 20 not in v0reader.reason(got.code)


def test_reader_applies_the_configured_limits() -> None:
    small = Limits(64, 4, 3, 16)
    assert isinstance(
        v0reader.read("p", b"---\na: [1, 2, 3, 4]\n---\n", small), Unreadable
    )
    assert isinstance(
        v0reader.read("p", b"---\na: " + b"y" * 70 + b"\n---\n", small),
        Unreadable,
    )


# -- marker ----------------------------------------------------------------


def marker(value: str) -> bytes:
    return f"[install]\nprocesskit_version = {value}\n".encode()


@pytest.mark.req("PK-MIG-009")
@pytest.mark.parametrize(
    ("data", "release_", "code"),
    [
        (None, None, None),
        (marker('"v0.8.0"'), "v0.8.0", None),
        (marker('"v0.28.8"'), "v0.28.8", None),
        (marker('"v0.9.0"'), "v0.9.0", None),
        (marker('"v0.7.0"'), "v0.7.0", release.UNSUPPORTED),
        (marker('"v0.28.9"'), "v0.28.9", release.UNSUPPORTED),
        (marker('"v0.29.0"'), "v0.29.0", release.UNSUPPORTED),
        (marker('"v1.0.0"'), None, release.UNSUPPORTED),
        (marker('"0.28.4"'), None, release.UNSUPPORTED),
        (marker('"v0.08.0"'), None, release.UNSUPPORTED),
        (marker("28"), None, None),
        (b"[other]\nx = 1\n", None, None),
        (b"install = 3\n", None, None),
        (b"[install\n", None, "security.malformed-input"),
        (b"\xff\xfe", None, "storage.invalid-encoding"),
    ],
)
def test_marker(data, release_, code) -> None:
    got = release.check(data, 1 << 20)
    assert (got.release, got.code) == (release_, code)


def test_marker_over_the_size_limit_is_an_error() -> None:
    got = release.check(marker('"v0.8.0"'), 8)
    assert got.code == "security.limit-exceeded" and got.release is None


# -- recognition -----------------------------------------------------------


def run(files: dict, v1_dirs=(), modes=None, bad=()):
    modes = modes or {}
    tracked = tuple(
        TrackedFile(path, modes.get(path, "100644")) for path in sorted(files)
    )

    def read(path: str):
        if path in bad:
            return BAD
        return files.get(path)

    return recognize(tracked, read, lambda d: d in v1_dirs, LIMITS, S.catalog)


def codes(found):
    return sorted((d.code, d.file) for d in found.diagnostics)


@pytest.mark.req("PK-MIG-010")
def test_each_converted_type_is_recognized_by_front_matter() -> None:
    files = {
        "context/decisions/DEC-1.md": front(),
        "context/decisions/2026/04/DEC-2.md": front(ident="DEC-2"),
        "context/processes/PROC-a.md": front("Process", "PROC-a"),
        "context/artifacts/ART-p.md": front(
            "Artifact", "ART-p", V2, "  kind: process-definition\n"
        ),
        "context/artifacts/ART-d.md": front(
            "Artifact", "ART-d", V2, "  kind: document\n"
        ),
        "context/skills/cat/a/SKILL.md": skill(),
        "context/skills/cat/a/assets/t.yaml": front(ident="DEC-template"),
        "context/skills/cat/a/assets/open.yaml": b"---\nkind: Binding\n",
        "context/logs/LOG-1.md": front("LogEntry", "LOG-1"),
        "context/logs/LOG-2.md": front("LogEntry", "LOG-2"),
        "context/notes/NOTE-1.md": front("Note", "NOTE-1"),
        "context/notes/plain.md": b"# no front matter\n",
        "context/notes/DEC-elsewhere.md": front(ident="DEC-9"),
        "context/decisions/no-id.md": b"---\nkind: DecisionRecord\n---\n",
        "context/decisions/number-id.md": (
            b"---\nkind: DecisionRecord\nmetadata:\n  id: 7\n---\n"
        ),
        "context/decisions/DEC-3.yaml": front(ident="DEC-3"),
        "context/templates/processkit/v0.28.8/DEC-t.md": front(ident="DEC-t"),
        "docs/DEC-out.md": front(ident="DEC-out"),
    }
    found = run(files)
    assert [(s.kind, s.id, s.path) for s in found.sources] == [
        ("Artifact", "ART-p", "context/artifacts/ART-p.md"),
        ("DecisionRecord", "DEC-2", "context/decisions/2026/04/DEC-2.md"),
        ("DecisionRecord", "DEC-1", "context/decisions/DEC-1.md"),
        ("Process", "PROC-a", "context/processes/PROC-a.md"),
        ("Skill", "SKILL-a", "context/skills/cat/a/SKILL.md"),
    ]
    one = found.sources[-1]
    assert one.directory == "context/skills/cat/a"
    assert [name for name, _ in one.files] == [
        "SKILL.md",
        "assets/open.yaml",
        "assets/t.yaml",
    ]
    assert one.paths == (
        "context/skills/cat/a/SKILL.md",
        "context/skills/cat/a/assets/open.yaml",
        "context/skills/cat/a/assets/t.yaml",
    )
    assert (
        dict(one.files)["assets/t.yaml"]
        == files["context/skills/cat/a/assets/t.yaml"]
    )
    assert found.untouched == {
        "Artifact": 1,
        "DecisionRecord": 2,
        "LogEntry": 2,
        "Note": 1,
    }
    assert found.diagnostics == [] and found.actions == {}
    assert "context/notes/DEC-elsewhere.md" not in found.claimed
    assert "context/skills/cat/a/assets/t.yaml" in found.claimed
    assert release.detect(found.sources) == release.MIXED


@pytest.mark.req("PK-MIG-011")
def test_api_versions() -> None:
    files = {
        "context/decisions/DEC-1.md": front(api=V2),
        "context/decisions/DEC-3.md": front(
            ident="DEC-3", api="processkit.projectious.work/v3"
        ),
        "context/decisions/DEC-4.md": (
            b"---\nkind: DecisionRecord\nmetadata:\n  id: DEC-4\n---\n"
        ),
        "context/skills/a/SKILL.md": skill(api="other/v1"),
        "context/skills/b/SKILL.md": skill("SKILL-b", V2),
    }
    found = run(files)
    assert len(found.sources) == 5 and found.diagnostics == []
    got = {
        path: [(a.code, a.pointer, a.file) for a in actions]
        for path, actions in found.actions.items()
    }
    unsupported = "migration.unsupported-source"
    assert got == {
        "context/decisions/DEC-3.md": [
            (unsupported, "/apiVersion", "context/decisions/DEC-3.md")
        ],
        "context/decisions/DEC-4.md": [
            (unsupported, "/apiVersion", "context/decisions/DEC-4.md")
        ],
        "context/skills/a/SKILL.md": [
            (
                unsupported,
                "/metadata/processkit/apiVersion",
                "context/skills/a/SKILL.md",
            )
        ],
    }
    action = found.actions["context/skills/a/SKILL.md"][0]
    assert action.severity == "error" and action.category == "validation"
    assert action.scope == "item" and action.fix


@pytest.mark.req("PK-MIG-010", "PK-MIG-023")
def test_skill_directories() -> None:
    files = {
        "context/skills/a/SKILL.md": skill(),
        "context/skills/a/sub/SKILL.md": skill("SKILL-nested"),
        "context/skills/v1/SKILL.md": skill("SKILL-v1"),
        "context/skills/v1/skill.json": b"{}",
        "context/skills/v1/notes.md": front("Note", "NOTE-in-skill"),
        "context/skills/agent/SKILL.md": b"---\nname: agent\n---\n# A\n",
        "context/skills/broken/SKILL.md": b"---\nname: x\n",
        "context/skills/broken/asset.yaml": b"---\nkind: X\n",
        "context/skills/plain/SKILL.md": b"# no front matter\n",
        "context/skills/INDEX.md": b"# index\n",
    }
    found = run(files, v1_dirs=("context/skills/v1",))
    assert [s.id for s in found.sources] == ["SKILL-a"]
    assert [n for n, _ in found.sources[0].files] == [
        "SKILL.md",
        "sub/SKILL.md",
    ]
    assert codes(found) == [
        ("migration.unreadable-source", "context/skills/broken/SKILL.md")
    ]
    assert found.untouched == {}
    for path in files:
        inside = path.startswith(
            (
                "context/skills/a/",
                "context/skills/v1/",
                "context/skills/broken/",
            )
        )
        assert (path in found.claimed) == inside, path


@pytest.mark.req("PK-MIG-011")
def test_unreadable_front_matter_by_directory() -> None:
    broken = b"---\nkind: X\n"
    files = {
        "context/decisions/a.md": broken,
        "context/processes/a.md": broken,
        "context/artifacts/a.md": b"---\na: &x [1]\nb: *x\n---\n",
        "context/skills/loose.yaml": broken,
        "context/logs/a.md": broken,
        "context/schemas/a.yaml": broken,
        "context/decisions/big.bin": b"\x00" * (2 << 20),
        "context/decisions/bom.md": b"\xef\xbb\xbf---\nkind: X\n---\n",
        "context/notes/bom.md": b"\xef\xbb\xbf---\nkind: X\n---\n",
    }
    found = run(files)
    source, other = "migration.unreadable-source", "migration.unreadable-file"
    assert codes(found) == [
        (other, "context/logs/a.md"),
        (other, "context/notes/bom.md"),
        (other, "context/schemas/a.yaml"),
        (source, "context/artifacts/a.md"),
        (source, "context/decisions/a.md"),
        (source, "context/decisions/bom.md"),
        (source, "context/processes/a.md"),
        (source, "context/skills/loose.yaml"),
    ]
    by_code = {d.code: d for d in found.diagnostics}
    assert by_code[source].severity == "error" and by_code[source].fix
    assert by_code[other].severity == "warning"
    assert by_code[source].pointer is None
    assert found.sources == [] and found.untouched == {}
    assert "context/decisions/a.md" in found.claimed
    assert "context/logs/a.md" not in found.claimed


@pytest.mark.req("PK-MIG-008", "PK-STORE-013", "PK-SEC-001")
def test_links_special_files_and_missing_files() -> None:
    files = {
        "context/decisions/DEC-1.md": front(),
        "context/decisions/link.md": front(ident="DEC-link"),
        "context/decisions/swapped.md": front(ident="DEC-swapped"),
        "context/notes/swapped.md": front("Note", "NOTE-s"),
        "context/notes/gone.md": None,
        "context/sub": b"",
        "context/skills/a/SKILL.md": skill(),
        "context/skills/a/link": b"",
        "context/skills/a/swapped.txt": b"x",
        "context/skills/a/gone.txt": None,
        "context/skills/b/SKILL.md": skill("SKILL-b"),
    }
    found = run(
        files,
        modes={
            "context/decisions/link.md": "120000",
            "context/sub": "160000",
            "context/skills/a/link": "120000",
        },
        bad=(
            "context/decisions/swapped.md",
            "context/notes/swapped.md",
            "context/skills/a/swapped.txt",
            "context/skills/b/SKILL.md",
        ),
    )
    assert [s.id for s in found.sources] == ["DEC-1", "SKILL-a"]
    assert codes(found) == [
        ("migration.unreadable-file", "context/notes/swapped.md"),
        ("migration.unreadable-source", "context/decisions/swapped.md"),
        ("migration.unreadable-source", "context/skills/b/SKILL.md"),
    ]
    actions = found.actions["context/skills/a/SKILL.md"]
    assert {a.code for a in actions} == {"migration.unsupported-source"}
    assert [n for n, _ in found.sources[1].files] == ["SKILL.md"]
    assert found.untouched == {}


def test_a_skill_file_over_the_size_limit_blocks_the_skill() -> None:
    files = {
        "context/skills/a/SKILL.md": skill(),
        "context/skills/a/big.bin": b"\x00" * (LIMITS.file_bytes + 1),
    }
    action = run(files).actions["context/skills/a/SKILL.md"][0]
    assert action.code == "migration.converted-item-invalid"
    assert action.constraint == "security.limit-exceeded"


def test_format_detection() -> None:
    flat = run(
        {
            "context/skills/a/SKILL.md": skill(),
            "context/processes/bug-fix.md": front("Process", "PROC-b"),
            "context/decisions/DEC-1.md": front(),
        }
    )
    assert release.detect(flat.sources) == "v0.8.0"
    nested = run(
        {
            "context/skills/c/a/SKILL.md": skill(),
            "context/processes/PROC-b.md": front("Process", "PROC-b"),
        }
    )
    assert release.detect(nested.sources) == "v0.10.0 to v0.24.0"
    v2 = run(
        {
            "context/skills/c/a/SKILL.md": skill(api=V2),
            "context/artifacts/ART-p.md": front(
                "Artifact", "ART-p", V2, "  kind: process-definition\n"
            ),
        }
    )
    assert release.detect(v2.sources) == "v0.25.0 to v0.28.8"
    assert release.detect([]) is None


@pytest.mark.req("PK-MIG-016")
def test_reader_marks_floats_whose_text_has_more_digits() -> None:
    data = (
        b"---\na: 0.5\nb: 0.12345678901234567891\nc: 1.0e3\n"
        b'd: "0.12345678901234567891"\ne: 3\nf: [1.1, 2.00000000000000000001]\n'
        b"---\n"
    )
    got = v0reader.read("p", data, LIMITS)
    assert got.inexact == frozenset({0.12345678901234567891, 2.0})
    assert v0reader.inexact_floats("a: [unclosed\n") == frozenset()
