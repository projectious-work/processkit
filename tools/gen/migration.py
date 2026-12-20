"""The v0 field mapping as data (PK-ARCH-013, PK-MIG-026; PK1-P7 plan
D-02). ``check`` compares ``ontology/source/v0-mapping.json`` with the
frozen ``field_mapping`` of ``v0-migration@v1``; ``render`` writes the
reference page ``docs/reference/migration.md``. The page has one owner:
this module (plan review, finding 15)."""

from __future__ import annotations

import json
import re
from typing import Any

DRIFT = "ontology.gen.drift"

# The closed set of transformations (plan D-03): name -> what it does.
TRANSFORMS = {
    "const": "sets the stated constant",
    "copy": "copies the value unchanged",
    "copy-string": "copies the value when it is a string",
    "strip": "copies a string without leading and trailing white space",
    "labels": "copies the mapping when every key and value is a valid v1 label",
    "date-prefix": "takes the first 10 characters of an RFC 3339 "
    "date-time string",
    "nonempty-string-list": "copies a non-empty list of strings",
    "consequences": 'copies a string; joins a list of strings as "- '
    '<item>" lines',
    "alternatives": "turns each {option, rejected_because} into {title, "
    "reason}",
    "supersedes": "turns a v0 decision id into one DecisionRecord reference",
    "rationale-body": 'starts the body with "## Rationale" and the rationale',
    "body-append": "appends the v0 body without its leading empty lines",
    "first-heading": 'takes the text after "# " of the first such body line',
    "name-from-id": "derives the v1 name from the v0 id (`name_from_id`)",
    "uses-to-dependencies": 'turns each entry\'s skill into "Skill/<skill>"',
    "selects-mapping": "selects the mapping; carries no value",
}

# Frozen rule text (white space collapsed) -> transformation.
RULES = {
    "DecisionRecord": "const",
    "ProcessSpecification": "const",
    "copied when every key and value is a valid v1 label; otherwise "
    "annotated": "labels",
    "as for DecisionRecord": "labels",
    "copied": "copy",
    "copied; v0 states proposed, accepted, superseded, rejected are the "
    "v1 values": "copy",
    "the first 10 characters (YYYY-MM-DD) of an RFC 3339 date-time "
    "string": "date-prefix",
    "copied when a non-empty list of strings": "nonempty-string-list",
    'a string is copied; a list of strings becomes one line "- <item>" '
    "per item, joined by LF; null leaves the field unset": "consequences",
    "each {option, rejected_because} becomes {title: option, reason: "
    "rejected_because}; an empty list leaves the field unset": "alternatives",
    'a string DEC id becomes ["DecisionRecord/<n>"], where n is the v1 '
    "name of the converted item with that metadata.id, else "
    "name_from_id(id); null or [] leaves the field unset": "supersedes",
    'the body starts with "## Rationale", an empty line, the rationale '
    "without leading and trailing white space, and LF": "rationale-body",
    "appended after the rationale and one empty line, without its leading "
    "empty lines; the whole body when there is no rationale": "body-append",
    "copied, or supplement name": "copy",
    "copied without leading and trailing white space": "strip",
    'the text after "# " of the first body line that starts with "# ", '
    "without trailing white space": "first-heading",
    "as for Process": "first-heading",
    "process-definition selects this mapping": "selects-mapping",
    "copied when a string": "copy-string",
    'each entry\'s skill becomes "Skill/<skill>"; purposes stay in '
    "SKILL.md": "uses-to-dependencies",
}
NAME_RULE = "name_from_id(metadata.id), or supplement name"
SUPPLEMENT_NAME = "or supplement name"
FILE_SOURCES = ("SKILL.md", "other files of the skill directory")
CONSTANTS = ("const", "selects-mapping")


def _text(value: Any) -> str:
    return " ".join(str(value).split())


def _targets(value: Any) -> list[str]:
    return [part.strip() for part in _text(value).split(",")]


def _fixed_value(rule: str) -> Any:
    text = rule[len("fixed: ") :].split("; ")[0]
    try:
        return json.loads(text)
    except ValueError:
        return text


def _expected(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """What the frozen rows of one mapping require of the table."""
    out: dict[str, Any] = {
        "rows": [],
        "files": [],
        "fixed": {},
        "supplementOnly": [],
        "name": None,
        "supplementName": False,
        "other": None,
        "unknown": [],
    }
    for row in rows:
        source = _text(row["source"])
        rule = _text(row["rule"]) if "rule" in row else None
        treatment = row.get("treatment")
        if rule is not None and SUPPLEMENT_NAME in rule:
            out["supplementName"] = True
        if source == "none":
            if rule is not None and rule.startswith("fixed: "):
                for target in _targets(row["target"]):
                    out["fixed"][target] = _fixed_value(rule)
            elif rule is not None and rule.startswith("supplement only"):
                out["supplementOnly"] += _targets(row["target"])
            elif rule == NAME_RULE:
                out["name"] = _text(row["target"])
            else:
                out["unknown"].append(f"rule {rule!r}")
        elif source.startswith("any other member"):
            out["other"] = treatment
        elif source in FILE_SOURCES:
            out["files"].append((source, treatment, None))
        else:
            target = row.get("target")
            target = None if target in (None, "none") else _text(target)
            transform = None
            if treatment == "mapped":
                transform = RULES.get(rule or "")
                if transform is None:
                    out["unknown"].append(f"rule {rule!r}")
            elif rule is not None:
                out["unknown"].append(f"rule {rule!r}")
            constant = rule if transform == "const" else None
            if transform == "selects-mapping":
                constant = (rule or "").split(" ")[0]
            out["rows"].append((source, treatment, target, transform, constant))
    return out


def _actual(mapping: dict[str, Any]) -> dict[str, Any]:
    name = mapping.get("name")
    return {
        "rows": [
            (
                row["source"],
                row["treatment"],
                row.get("target"),
                row.get("transform"),
                row.get("value"),
            )
            for row in mapping["rows"]
        ],
        "files": [
            (row["source"], row["treatment"], row.get("target"))
            for row in mapping.get("files", [])
        ],
        "fixed": {
            entry["target"]: entry["value"] for entry in mapping["fixed"]
        },
        "supplementOnly": list(mapping["supplementOnly"]),
        "name": name["target"] if name else None,
        "supplementName": mapping["supplementName"],
        "other": mapping["other"],
        "unknown": [],
    }


def check(table: dict[str, Any], frozen: dict[str, Any]) -> list[tuple]:
    """Failures (code, subject) when the table differs from the frozen
    ``field_mapping``, names an unknown transformation, or a frozen
    rule text has no transformation."""
    failures: list[tuple[str, str]] = []
    mappings = table["mappings"]
    names = [name for name, rows in frozen.items() if isinstance(rows, list)]
    names = [name for name in names if name != "requirements"]
    if sorted(names) != sorted(mappings):
        failures.append((DRIFT, "v0-mapping mappings"))
    for name in names:
        if name not in mappings:
            continue
        expected = _expected(frozen[name])
        actual = _actual(mappings[name])
        for problem in expected["unknown"]:
            failures.append((DRIFT, f"v0-mapping {name} {problem}"))
        for part in sorted(actual):
            if part != "unknown" and actual[part] != expected[part]:
                failures.append((DRIFT, f"v0-mapping {name} {part}"))
        for row in mappings[name]["rows"]:
            transform = row.get("transform")
            if transform is not None and transform not in TRANSFORMS:
                failures.append(
                    (DRIFT, f"v0-mapping {name} transform {transform}")
                )
            if ("value" in row) != (transform in CONSTANTS):
                failures.append(
                    (DRIFT, f"v0-mapping {name} value {row['source']}")
                )
        derived = mappings[name].get("name")
        if derived is not None and derived["transform"] not in TRANSFORMS:
            failures.append((DRIFT, f"v0-mapping {name} name"))
    return failures


def annotation_limits(
    metadata_schema: dict[str, Any], preservation: dict[str, Any]
) -> tuple[dict[str, int], list[tuple]]:
    """The annotation limits of the ``resource-metadata`` schema (the
    single source, ontology@v1 PK-MODEL-012) and the failures when the
    frozen ``preservation.limits`` text states other numbers."""
    rules = metadata_schema["properties"]["annotations"]
    limits = {
        "annotations": rules["maxProperties"],
        "key": rules["propertyNames"]["maxLength"],
        "value": rules["additionalProperties"]["maxLength"],
    }
    text = _text(preservation["limits"])
    stated = [int(n) for n in re.findall(r"at most ([0-9]+)", text)]
    failures = []
    if stated != list(limits.values()):
        failures.append((DRIFT, "v0-mapping annotation limits"))
    return limits, failures


def field_limits(common_schema: dict[str, Any]) -> dict[str, int]:
    """The length limits of ``title``, ``summary``, and ``metadata.name``
    in the frozen ``content-common`` schema, for the supplement cases."""
    defs = common_schema["$defs"]
    return {
        "title_max": defs["title"]["maxLength"],
        "summary_max": defs["summary"]["maxLength"],
        "name_max": defs["name"]["maxLength"],
    }


def _code(text: Any) -> str:
    return f"`{text}`"


def _rows(head: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


INTRO = """\
# Migration from v0

`processkit migrate --from v0` converts the decision records, skills,
and process definitions of a processkit v0 repository (releases v0.8.0
to v0.28.8) to v1 content. It reads only files that Git tracks below
`context/`, never `context/templates/`. Logs, work items, notes, and
every other v0 kind stay byte-identical at their paths.

The command always shows its plan and asks for confirmation. Every file
it replaces or deletes must be committed; processkit makes no backup,
and Git is the recovery mechanism. When a run stops between writing and
deleting, restore the changed files with Git by the paths the result
lists in `changes`, remove exactly the created files listed there, and
run the command again. Copies of skill files get default permissions; a
moved script loses its executable bit, which `git diff` shows.

A value is carried into a v1 field only by the rows below. Every other
value of a decision record or process definition becomes an annotation
with the key prefix
`{prefix}`
and the RFC 8785 text of the value, or the run stops with a manual
action. A v0 source states v1 values that
have no v0 counterpart in its v1 supplement (the member named below);
the supplement has the members `name` and `spec`.

## Transformations

"""

CLASSES = """\
## Contract changes between releases

Each contract (content `apiVersion`, ontology version, MCP tool
contract, CLI result contract, lock format) carries its own version.
A change to a contract is classified as follows.

"""


SUPPLEMENTS = """\

## What a supplement must supply

A converted item is validated as `processkit validate` validates it.
A value that v1 requires and that no row derives must be in the
supplement of the v0 source; otherwise the run stops with a manual
action. A dry run reports the manual actions of all items. For one
item it reports what validation reports: the missing and wrong fields
first, and the rules that need a well-formed item (for example
`applicability`) only after those are corrected. The lists below name
everything in advance.

Decision record (`spec.v1`):

- `triggers`, always.
- `applicability`, unless `metadata.labels` holds at least one valid
  v1 label (labels are then copied).
- `date`, `deciders`, `context`, `decision`, `consequences`, `status`,
  when the v0 record lacks `decided_at`, `deciders`, `context`,
  `decision`, `consequences`, or `state`, or when the v0 value does not
  convert (for example `decided_at` with a space instead of `T`).
- `title`, when the v0 title is longer than {title_max} characters. The
  v0 title is also copied to `summary`; state `summary` too when the
  title is longer than {summary_max} characters.
- `name` (a member of the supplement beside `spec`), when the name
  derived from `metadata.id` is longer than {name_max} characters. The
  run reports `content-kinds.invalid-name` as the constraint.

```yaml
spec:
  v1:
    name: squash-merge
    spec:
      title: Squash-merge every pull request
      triggers: ["Choosing a directory layout for entity files"]
      applicability: {profiles: ["*"]}
      deciders: ["Engineering leads"]
```

Process definition (`spec.v1`):

- `status`, `owner`, `workItemType`, `stateMachine`, always (an
  Artifact copies `owner` when it is a string).
- `summary` and `triggers` for an Artifact; `triggers` for a Process
  without a non-empty list `spec.triggers`.
- `title`, when the body of a Process has no line that starts
  with `# `.
- `applicability`, unless valid labels are copied.
- Every Role that a transition names must exist as a v1 Role before
  the run.

```yaml
spec:
  v1:
    spec:
      status: active
      owner: Engineering leads
      workItemType: bug
      applicability: {profiles: ["*"]}
      stateMachine:
        initial: reported
        states:
          - {id: reported, title: Reported}
          - {id: fixed, title: Fixed, terminal: true}
        transitions:
          - {from: reported, to: fixed, roles: [Role/developer]}
```

Skill (`metadata.processkit.v1` in `SKILL.md`; `name` is not allowed):

- `triggers` and `sideEffects`, always.
- `dependencies` (for example `[]`), when the skill has no
  `metadata.processkit.uses`.
- `title`, when the body has no line that starts with `# `;
  `version`, when `metadata.processkit.version` is not `X.Y.Z`.

```yaml
metadata:
  processkit:
    v1:
      spec:
        triggers: ["Recording a decision"]
        sideEffects: project-mutating
        dependencies: []
```

## What cannot be preserved

An annotation holds at most {value} characters, its key at most {key}
characters, and an item at most {annotations} annotations. A value
with a number that the RFC 8785 text cannot represent unchanged (an
integer beyond 2^53 that is no exact double, or a decimal with more
digits than a double keeps) is not preserved either. In each case the
run stops with `migration.field-not-preservable` for that field; quote
the number as a string, or shorten or remove the field, in the v0
source. Front matter with YAML anchors or aliases cannot be read.
"""


def render(
    table: dict[str, Any],
    compatibility: dict[str, Any],
    limits: dict[str, int],
) -> dict:
    """The reference page, from the table and the frozen rules."""
    out = [
        "<!-- Generated by tools/generate.py; do not edit. -->\n\n",
        INTRO.format(prefix=table["annotationPrefix"]),
        _rows(
            ["Transformation", "Effect"],
            [[_code(name), text] for name, text in TRANSFORMS.items()],
        ),
        "\nA transformation that does not apply to the type or shape of "
        "a value\nleaves the v1 field unset; the value is then "
        "annotated.\n",
    ]
    for name, mapping in table["mappings"].items():
        out.append(f"\n## {name}\n\n")
        out.append(
            f"v0 kind {_code(mapping['sourceKind'])}, v1 kind "
            f"{_code(mapping['targetKind'])},\nsupplement at "
            f"{_code(mapping['supplement'])}.\nAny other member is "
            f"{mapping['other']}.\n\n"
        )
        rows = [
            [
                _code(row["source"]),
                row["treatment"],
                _code(row["target"]) if row.get("target") else "",
                _code(row["transform"]) if row.get("transform") else "",
            ]
            for row in (*mapping.get("files", []), *mapping["rows"])
        ]
        out.append(_rows(["Source", "Treatment", "Target", "Rule"], rows))
        derived = mapping.get("name")
        if derived is not None:
            out.append(
                f"\n{_code(derived['target'])} is derived from "
                f"{_code(derived['source'])} by "
                f"{_code(derived['transform'])}.\n"
            )
        if mapping["supplementName"]:
            out.append("\nThe supplement member `name` replaces the name.\n")
        fixed = [
            [
                _code(entry["target"]),
                _code(json.dumps(entry["value"], sort_keys=True)),
            ]
            for entry in mapping["fixed"]
        ]
        out.append("\n" + _rows(["Fixed target", "Value"], fixed))
        only = ", ".join(_code(target) for target in mapping["supplementOnly"])
        out.append(f"\nSet only by the supplement: {only}.\n")
    text = SUPPLEMENTS
    for name, number in limits.items():
        text = text.replace("{" + name + "}", str(number))
    out.append(text)
    rules = compatibility["change_classification"]
    out.append("\n" + CLASSES)
    out.append("Breaking:\n\n")
    out += [f"- {_text(entry)}\n" for entry in rules["breaking"]]
    out.append(
        "\nConditionally compatible: "
        + _text(rules["conditionally_compatible"])
        + ".\n\nCompatible: "
        + _text(rules["compatible"])
        + ".\n\nThe classification considers "
        + _text(rules["considers"])
        + ".\n"
    )
    return {"migration.md": "".join(out)}
