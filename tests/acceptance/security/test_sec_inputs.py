"""security@v1 journey 3: input size limits and malformed input, as far
as the CLI shows them without a server."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

import helpers_part1 as h

MIB = 1024 * 1024
LIMITS = {
    e["key"]: e for e in h.interfaces("security")["limits"]["parser"]
}
ALPHABET = "ghijkmnpqrstvwxyz"     # no hex digits: never part of a digest
BIG = "context/standards/big.json"


def filler(length: int, seed: int = 7) -> str:
    rng = random.Random(seed)
    return "".join(rng.choices(ALPHABET, k=length))


UNIT = filler(1000)


def sized_standard(name: str, size: int) -> bytes:
    """A JSON Standard file of exactly ``size`` bytes whose strings stay
    far below limits.string-bytes and limits.collection-items."""
    item = h.standard(name)

    def text(chunks: list[str]) -> str:
        return json.dumps({**item, "padding": chunks})

    count = (size - len(text([""]))) // (len(UNIT) + 4) - 1
    assert 0 < count < 9000, count
    chunks = [UNIT] * count
    last = size - len(text(chunks + [""]))
    assert 0 <= last <= 3 * len(UNIT), last
    data = text(chunks + [filler(last, seed=11)]).encode("utf-8")
    assert len(data) == size
    return data


def leaked(result, body: str) -> list[str]:
    """16-byte sequences of ``body`` that appear in the output."""
    found = []
    for stream in (result.stdout, result.stderr):
        for start in range(len(stream) - 15):
            window = stream[start:start + 16]
            if window in body:
                found.append(window)
    return found


def only_diagnostic(result, file: str) -> dict:
    """Exactly one diagnostic for the input (PK-SEC-022), bounded."""
    found = [d for d in h.diagnostics(result) if d.get("file") == file]
    assert len(found) == 1, h.describe_run(result)
    diagnostic = found[0]
    h.assert_schema(diagnostic, "cli", "diagnostic.schema.json")
    assert len(json.dumps(diagnostic, ensure_ascii=False)
               .encode("utf-8")) <= 4096
    assert diagnostic["severity"] == "error"
    assert diagnostic["category"] == "validation"
    return diagnostic


def assert_limit(result, file: str, key: str, maximum: int | None = None):
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    diagnostic = only_diagnostic(result, file)
    assert diagnostic["code"] == "security.limit-exceeded", diagnostic
    assert diagnostic["evidence"]["limit"] == key
    expected = LIMITS[key]["default"] if maximum is None else maximum
    assert diagnostic["evidence"]["maximum"] == expected
    return diagnostic


def assert_malformed(result, file: str, fmt: str):
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    diagnostic = only_diagnostic(result, file)
    assert diagnostic["code"] == "security.malformed-input", diagnostic
    assert diagnostic["evidence"]["format"] == fmt
    return diagnostic


@pytest.fixture
def gov(cli, git, repo):
    h.governing(cli, git, repo)
    h.write_item(repo, h.standard("small"))
    git.commit_all(repo, "small standard")
    return repo


def validate_file(cli, repo, path, *extra):
    return cli("validate", "-f", path, "-o", "json", *extra, cwd=repo)


def validate_draft(cli, repo, text, *extra):
    return cli("validate", "-f", "-", "-o", "json", *extra, cwd=repo,
               stdin=text)


@pytest.mark.req("PK-SEC-020")
def test_limit_catalog_is_the_frozen_one():
    assert {k: (v["default"], v["ceiling"]) for k, v in LIMITS.items()} \
        == {
            "limits.file-bytes": (1048576, 16777216),
            "limits.nesting-depth": (64, 256),
            "limits.collection-items": (10000, 1000000),
            "limits.string-bytes": (262144, 16777216),
        }


# ------------------------------------------------------------ sizes ---

@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
def test_oversized_file_fails_with_one_bounded_diagnostic(cli, gov):
    (gov / BIG).write_bytes(sized_standard("big", 2 * MIB))
    result = validate_file(cli, gov, BIG)
    assert_limit(result, BIG, "limits.file-bytes")
    assert h.envelope(result)["outcome"] == "failed"
    assert leaked(result, UNIT + UNIT) == []

    # the whole-repository run reports it once and keeps other items
    result = cli("validate", "-o", "json", cwd=gov)
    assert_limit(result, BIG, "limits.file-bytes")
    assert "context/standards/small.json" not in h.files_named(result)
    listed = cli("get", "Standard", "-o", "json", cwd=gov)
    assert "small" in h.served_names(listed)
    assert leaked(listed, UNIT + UNIT) == []


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
def test_oversized_draft_fails_with_one_bounded_diagnostic(cli, gov):
    before = h.repo_files(gov)
    draft = sized_standard("big", 2 * MIB).decode("utf-8")
    result = validate_draft(cli, gov, draft)
    assert_limit(result, "-", "limits.file-bytes")
    assert leaked(result, UNIT + UNIT) == []
    assert h.repo_files(gov) == before


@pytest.mark.req("PK-SEC-022", "PK-SEC-021", "security/J3")
def test_diagnostic_size_does_not_grow_with_the_input(cli, gov):
    """2 MiB and 100 MiB over the same limit, at the same path."""
    path = gov / BIG
    path.write_bytes(sized_standard("big", 2 * MIB))
    small = assert_limit(validate_file(cli, gov, BIG), BIG,
                         "limits.file-bytes")

    head = json.dumps(h.standard("big"))[:-1] + ', "padding": ["'
    chunk = (UNIT * 1049).encode("utf-8")[:MIB]
    with path.open("wb") as stream:
        stream.write(head.encode("utf-8"))
        for _ in range(100):
            stream.write(chunk)
        stream.write(b'"]}')
    assert path.stat().st_size > 100 * MIB
    result = validate_file(cli, gov, BIG)
    large = assert_limit(result, BIG, "limits.file-bytes")
    assert len(json.dumps(large)) == len(json.dumps(small))
    assert leaked(result, UNIT + UNIT) == []


@pytest.mark.req("PK-SEC-021", "PK-SEC-020")
def test_file_size_limit_boundary(cli, gov):
    limit = LIMITS["limits.file-bytes"]["default"]
    (gov / BIG).write_bytes(sized_standard("big", limit))
    result = validate_file(cli, gov, BIG)
    h.assert_no_diag(result, "security.limit-exceeded")

    (gov / BIG).write_bytes(sized_standard("big", limit + 1))
    assert_limit(validate_file(cli, gov, BIG), BIG, "limits.file-bytes")


def nested(depth: int) -> str:
    """A Standard whose JSON nests ``depth`` containers (the outermost
    object is depth 1)."""
    text = json.dumps({**h.standard("deep"), "padding": "__P__"})
    arrays = depth - 1
    return text.replace('"__P__"', "[" * arrays + "]" * arrays)


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize("via", ["file", "draft"])
def test_nesting_depth_limit(cli, gov, via):
    path = "context/standards/deep.json"

    def run(depth):
        if via == "draft":
            return validate_draft(cli, gov, nested(depth)), "-"
        h.write_text(gov / path, nested(depth))
        return validate_file(cli, gov, path), path

    result, file = run(65)
    assert_limit(result, file, "limits.nesting-depth")
    result, file = run(64)
    h.assert_no_diag(result, "security.limit-exceeded")


@pytest.mark.req("PK-SEC-021", "PK-SEC-022")
def test_extreme_nesting_does_not_crash(cli, gov):
    path = "context/standards/deep.json"
    h.write_text(gov / path, nested(200_000))
    result = validate_file(cli, gov, path)
    assert_limit(result, path, "limits.nesting-depth")


def wide(count: int, as_object: bool) -> str:
    item = h.standard("wide")
    if as_object:
        item["padding"] = {f"k{i}": 0 for i in range(count)}
    else:
        item["padding"] = [0] * count
    return json.dumps(item)


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize("as_object", [True, False])
def test_collection_items_limit(cli, gov, as_object):
    path = "context/standards/wide.json"
    h.write_text(gov / path, wide(10001, as_object))
    assert_limit(validate_file(cli, gov, path), path,
                 "limits.collection-items")
    assert_limit(validate_draft(cli, gov, wide(10001, as_object)), "-",
                 "limits.collection-items")

    h.write_text(gov / path, wide(10000, as_object))
    h.assert_no_diag(validate_file(cli, gov, path),
                     "security.limit-exceeded")


def long_string(value: str, as_key: bool = False) -> str:
    item = h.standard("long")
    item["padding"] = {value: 0} if as_key else value
    return json.dumps(item, ensure_ascii=False)


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize(
    ("value", "as_key"),
    [
        (filler(262145), False),
        (filler(262145), True),
        ("é" * 131073, False),      # 262146 UTF-8 bytes
    ],
    ids=["value", "key", "multibyte"],
)
def test_string_bytes_limit(cli, gov, value, as_key):
    path = "context/standards/long.json"
    h.write_text(gov / path, long_string(value, as_key))
    result = validate_file(cli, gov, path)
    assert_limit(result, path, "limits.string-bytes")
    assert leaked(result, value) == []
    result = validate_draft(cli, gov, long_string(value, as_key))
    assert_limit(result, "-", "limits.string-bytes")


@pytest.mark.req("PK-SEC-021")
@pytest.mark.parametrize(
    "value", [filler(262144), "é" * 131072], ids=["ascii", "utf8"]
)
def test_string_at_the_limit_passes_the_size_check(cli, gov, value):
    path = "context/standards/long.json"
    h.write_text(gov / path, long_string(value))
    h.assert_no_diag(validate_file(cli, gov, path),
                     "security.limit-exceeded")


# -------------------------------------------------------- malformed ---

BODY = filler(400, seed=3)
VALID = json.dumps(h.standard("broken", summary=BODY), indent=2)
MALFORMED_JSON = {
    "truncated": VALID[: len(VALID) // 2],
    "trailing-comma": VALID[:-2] + ",\n}",
    "single-quotes": VALID.replace('"', "'"),
    "nan": VALID.replace('"0.1.0"', "NaN"),
    "infinity": VALID.replace('"0.1.0"', "-Infinity"),
    "two-documents": VALID + "\n" + VALID,
    "comment": "// comment\n" + VALID,
    "empty": "",
    "bare-word": BODY,
}


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize("case", sorted(MALFORMED_JSON))
def test_malformed_json_file(cli, gov, case):
    path = "context/standards/broken.json"
    h.write_text(gov / path, MALFORMED_JSON[case])
    result = validate_file(cli, gov, path)
    assert_malformed(result, path, "json")
    assert leaked(result, BODY) == []
    listed = cli("get", "Standard", "-o", "json", cwd=gov)
    assert "small" in h.served_names(listed)


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize("case", ["truncated", "trailing-comma", "nan"])
def test_malformed_json_draft(cli, gov, case):
    before = h.repo_files(gov)
    result = validate_draft(cli, gov, MALFORMED_JSON[case])
    assert_malformed(result, "-", "json")
    assert leaked(result, BODY) == []
    assert h.repo_files(gov) == before


DECISION = "context/decisions/example-decision.md"
FRONT = h.decision_yaml("example-decision").split("---\n")[1]


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "security/J3")
@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("---\n" + FRONT + "\nNo closing delimiter.\n",
         "storage.front-matter-delimiter"),
        ("---\n" + FRONT.replace("spec:\n", "spec: &anchor\n")
         + "---\n", "storage.unsafe-yaml"),
        ("---\n" + FRONT.replace(
            "  status: proposed\n", "  status: !!str proposed\n")
         + "---\n", "storage.unsafe-yaml"),
    ],
    ids=["unterminated", "anchor", "tag"],
)
def test_malformed_markdown_uses_the_storage_codes(
    cli, gov, text, code
):
    h.write_text(gov / DECISION, text)
    result = validate_file(cli, gov, DECISION)
    assert result.returncode == h.EXIT_VALIDATION
    diagnostic = only_diagnostic(result, DECISION)
    assert diagnostic["code"] == code

    result = validate_draft(cli, gov, text)
    assert result.returncode == h.EXIT_VALIDATION
    assert only_diagnostic(result, "-")["code"] == code


@pytest.mark.req("PK-SEC-021", "PK-SEC-022", "security/J3")
@pytest.mark.parametrize(
    ("text", "fmt"),
    [
        ("---\n" + FRONT.replace(
            "  alternatives: []\n", "  alternatives: [unclosed\n")
         + "---\n\nNotes.\n", "yaml"),
        ("---\n" + FRONT.replace(
            "  status: proposed\n", "  status: \"unterminated\n")
         + "---\n\nNotes.\n", "yaml"),
        ("---json\n{\"apiVersion\": \n---\n\nNotes.\n", "json"),
    ],
    ids=["yaml-flow", "yaml-quote", "json"],
)
def test_syntax_error_inside_front_matter(cli, gov, text, fmt):
    h.write_text(gov / DECISION, text)
    assert_malformed(validate_file(cli, gov, DECISION), DECISION, fmt)


@pytest.mark.req("PK-SEC-021", "PK-SEC-022")
def test_yaml_front_matter_nesting_limit(cli, gov):
    deep = "  context: " + "[" * 64 + "]" * 64 + "\n"   # depth 2 + 64
    text = "---\n" + FRONT.replace(
        "  context: Replace with the situation and forces that led to "
        "the decision.\n", deep) + "---\n\nNotes.\n"
    assert deep in text
    h.write_text(gov / DECISION, text)
    assert_limit(validate_file(cli, gov, DECISION), DECISION,
                 "limits.nesting-depth")


@pytest.mark.req("PK-SEC-021", "PK-SEC-004")
def test_oversized_markdown_body_counts_towards_the_file_limit(
    cli, gov
):
    text = "---\n" + FRONT + "---\n\n" + (UNIT + "\n") * 1100
    assert len(text) > MIB
    h.write_text(gov / DECISION, text)
    result = validate_file(cli, gov, DECISION)
    assert_limit(result, DECISION, "limits.file-bytes")
    assert leaked(result, UNIT + UNIT) == []


# ---------------------------------------------------- configuration ---

def config_values(result) -> dict:
    doc = h.assert_ok(result)
    assert doc["command"] == "config view"
    h.assert_schema(doc["data"], "cli", "config-report.schema.json")
    return {v["key"]: v for v in doc["data"]["values"]}


def config_view(cli, repo, *extra, env=None):
    return cli("config", "view", "-o", "json", *extra, cwd=repo, env=env)


@pytest.mark.req("PK-SEC-020", "PK-SEC-019", "security/J3")
@pytest.mark.parametrize("key", sorted(LIMITS))
def test_default_limits_are_reported(cli, gov, key):
    value = config_values(config_view(cli, gov))[key]
    assert value["value"] == LIMITS[key]["default"]
    assert value["source"] == "default"
    assert value["origin"] is None


@pytest.mark.req("PK-SEC-017", "PK-SEC-019", "security/J3")
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("file-bytes", 100),             # also a lower value
        ("file-bytes", 16777216),
        ("nesting-depth", 256),
        ("collection-items", 5),
        ("string-bytes", 1),
    ],
)
def test_project_configuration_must_not_set_a_limit(
    cli, gov, key, value
):
    h.append_toml(gov, f"\n[limits]\n{key} = {value}\n")
    for command in (("config", "view"), ("validate",),
                    ("get", "Standard")):
        result = cli(*command, "-o", "json", cwd=gov)
        h.assert_diag(result, "cli.config-forbidden-key",
                      category="validation")


@pytest.mark.req("PK-SEC-020", "security/J3")
@pytest.mark.parametrize("key", sorted(LIMITS))
@pytest.mark.parametrize("position", ["zero", "negative", "above"])
def test_operator_limit_out_of_range_is_rejected(
    cli, gov, home, key, position
):
    value = {"zero": 0, "negative": -1,
             "above": LIMITS[key]["ceiling"] + 1}[position]
    table, name = key.split(".")
    config = h.operator_config(home, f"\n[{table}]\n{name} = {value}\n")
    result = config_view(cli, gov, "--config", str(config))
    h.assert_diag(result, "cli.config-invalid-value",
                  category="validation")

    # the command does not run
    before = h.repo_files(gov)
    result = cli("create", "Standard", "not-created", "-o", "json",
                 "--config", str(config), cwd=gov)
    h.assert_diag(result, "cli.config-invalid-value")
    assert h.repo_files(gov) == before


@pytest.mark.req("PK-SEC-020")
@pytest.mark.parametrize("key", sorted(LIMITS))
@pytest.mark.parametrize("position", ["minimum", "ceiling"])
def test_operator_limit_at_its_bounds_is_accepted(
    cli, gov, home, key, position
):
    value = 1 if position == "minimum" else LIMITS[key]["ceiling"]
    table, name = key.split(".")
    config = h.operator_config(home, f"\n[{table}]\n{name} = {value}\n")
    reported = config_values(
        config_view(cli, gov, "--config", str(config)))[key]
    assert reported["value"] == value      # never clamped
    assert reported["source"] == "operator"


@pytest.mark.req("PK-SEC-017", "PK-SEC-020", "PK-SEC-021",
                 "security/J3")
def test_operator_configuration_raises_the_file_limit(cli, gov, home):
    config = h.operator_config(home, "\n[limits]\nfile-bytes = 4194304\n")
    reported = config_values(
        config_view(cli, gov, "--config", str(config))
    )["limits.file-bytes"]
    assert reported["value"] == 4194304
    assert reported["source"] == "operator"
    assert Path(reported["origin"]).resolve() == config.resolve()

    (gov / BIG).write_bytes(sized_standard("big", 2 * MIB))
    result = validate_file(cli, gov, BIG, "--config", str(config))
    h.assert_no_diag(result, "security.limit-exceeded")
    # without the operator file the default still applies
    assert_limit(validate_file(cli, gov, BIG), BIG, "limits.file-bytes")


@pytest.mark.req("PK-SEC-017", "PK-SEC-021", "PK-SEC-022")
def test_operator_configuration_lowers_a_limit(cli, gov, home):
    config = h.operator_config(home, "\n[limits]\nfile-bytes = 200\n")
    path = "context/standards/small.json"
    assert (gov / path).stat().st_size > 200
    result = validate_file(cli, gov, path, "--config", str(config))
    assert_limit(result, path, "limits.file-bytes", maximum=200)

    config = h.operator_config(home, "\n[limits]\nnesting-depth = 2\n")
    result = validate_file(cli, gov, path, "--config", str(config))
    assert_limit(result, path, "limits.nesting-depth", maximum=2)


@pytest.mark.req("PK-SEC-019")
def test_environment_cannot_set_a_limit(cli, gov):
    env = {"PROCESSKIT_LIMITS_FILE_BYTES": "100",
           "PROCESSKIT_FILE_BYTES": "100"}
    reported = config_values(config_view(cli, gov, env=env))[
        "limits.file-bytes"]
    assert reported["value"] == LIMITS["limits.file-bytes"]["default"]
    assert reported["source"] == "default"
    result = cli("validate", "-o", "json", cwd=gov, env=env)
    assert result.returncode == h.EXIT_OK, h.describe_run(result)
    h.assert_no_diag(result, "security.limit-exceeded")


@pytest.mark.req("PK-SEC-019")
@pytest.mark.parametrize(
    "option",
    ["--limits-file-bytes=100", "--file-bytes=100",
     "--max-file-bytes=100", "--limit=limits.file-bytes=100"],
)
def test_no_invocation_option_sets_a_limit(cli, gov, option):
    result = cli("validate", option, "-o", "json", cwd=gov)
    assert result.returncode == h.EXIT_USAGE, h.describe_run(result)


SECRET_LINE = "pk_config_marker_" + filler(40, seed=5)
TRUNCATED_TOML = (
    f'schema-version = 1\n# {SECRET_LINE}\n[logging]\nlevel = "warn'
)


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022",
                 "security/J3")
@pytest.mark.parametrize(
    "command",
    [("validate",), ("config", "view"), ("get", "Standard"),
     ("create", "Standard", "not-created")],
)
def test_truncated_operator_configuration(cli, gov, home, command):
    config = home / "operator.toml"
    config.write_text(TRUNCATED_TOML, "utf-8")
    before = h.repo_files(gov)
    result = cli(*command, "-o", "json", "--config", str(config),
                 cwd=gov)
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    found = h.diagnostics(result, "security.malformed-input")
    assert len(found) == 1, h.describe_run(result)
    assert found[0]["evidence"]["format"] == "toml"
    assert len(json.dumps(found[0]).encode("utf-8")) <= 4096
    assert leaked(result, SECRET_LINE) == []
    assert h.repo_files(gov) == before


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022")
def test_malformed_project_configuration(cli, gov):
    (gov / "processkit.toml").write_text(TRUNCATED_TOML, "utf-8")
    result = cli("validate", "-o", "json", cwd=gov)
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    found = h.diagnostics(result, "security.malformed-input")
    assert len(found) == 1, h.describe_run(result)
    assert found[0]["evidence"]["format"] == "toml"
    assert leaked(result, SECRET_LINE) == []


@pytest.mark.req("PK-SEC-021", "PK-SEC-022", "PK-SEC-004")
@pytest.mark.parametrize("layer", ["project", "operator"])
def test_configuration_file_over_one_mebibyte(cli, gov, home, layer):
    """limits.configuration_files.max_bytes is fixed at 1048576."""
    padding = "".join(f"# {UNIT}\n" for _ in range(1100))
    if layer == "project":
        h.append_toml(gov, padding)
        result = cli("validate", "-o", "json", cwd=gov)
    else:
        config = h.operator_config(home, padding)
        result = cli("validate", "-o", "json", "--config", str(config),
                     cwd=gov)
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    found = h.diagnostics(result, "security.limit-exceeded")
    assert len(found) == 1, h.describe_run(result)
    assert len(json.dumps(found[0]).encode("utf-8")) <= 4096
    assert leaked(result, UNIT + UNIT) == []
