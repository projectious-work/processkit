"""Helpers for the PK1-P7 acceptance tests (v0-migration@v1).

Black-box only: nothing here imports ``processkit``. The module builds
synthetic v0 repositories in the three source formats that
``docs/specs/v0-migration/v1/interfaces.yaml`` (``v0_sources``) names, states
the v1 content the field mapping must produce for them, and checks the
shape of ``processkit migrate`` results.

Layouts (``v0_sources.supported_releases.formats``):

- ``v0.8``: item apiVersion v1, flat skills, ``Process`` in
  ``context/processes/<name>.md``, no provenance marker;
- ``v0.24``: item apiVersion v1, nested skills, ``Process`` in
  ``context/processes/PROC-*.md``, marker ``v0.24.0``;
- ``v0.28``: item apiVersion v2, nested skills, an ``Artifact`` process
  definition in ``context/artifacts/``, marker ``v0.28.8``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2

SLUG = "v0-migration"
API = h1.API
V0_V1 = "processkit.projectious.work/v1"
V0_V2 = "processkit.projectious.work/v2"
PREFIX = "v0.processkit.projectious.work/"
MARKER_PATH = "context/.processkit-provenance.toml"
LAYOUTS = ("v0.8", "v0.24", "v0.28")
LAYOUT_API = {"v0.8": V0_V1, "v0.24": V0_V1, "v0.28": V0_V2}
LAYOUT_RELEASE = {"v0.8": None, "v0.24": "v0.24.0", "v0.28": "v0.28.8"}

UNSUPPORTED_RELEASE = "migration.unsupported-v0-release"
UNREADABLE_SOURCE = "migration.unreadable-source"
UNSUPPORTED_SOURCE = "migration.unsupported-source"
UNREADABLE_FILE = "migration.unreadable-file"
INVALID_SUPPLEMENT = "migration.invalid-supplement"
NOT_PRESERVABLE = "migration.field-not-preservable"
ITEM_INVALID = "migration.converted-item-invalid"
TARGET_CONFLICT = "migration.target-conflict"
LEFTOVER = "migration.leftover-in-content-location"
NOTHING = "migration.nothing-to-migrate"
NOT_COMMITTED = "storage.target-not-committed"
MANUAL_ACTIONS = (UNREADABLE_SOURCE, UNSUPPORTED_SOURCE,
                  INVALID_SUPPLEMENT, NOT_PRESERVABLE, ITEM_INVALID,
                  TARGET_CONFLICT)

CORPORA = [c["name"] for c in h1.interfaces(SLUG)["verification"][
    "golden_corpora"]["corpora"]]
GOLDEN = h2.REPO_ROOT / "tests" / "golden" / "v0-migration"

jcs = hm.jcs
sha = h2.sha
canonical = h2.canonical
snapshot = h2.snapshot


# --------------------------------------------------------------------------
# v0 text
# --------------------------------------------------------------------------

def name_from_id(v0_id: str) -> str:
    """interfaces.yaml ``name_from_id``."""
    return re.sub(r"[^a-z0-9]+", "-", v0_id.lower()).strip("-")


def flow(value: Any) -> str:
    """A value as one line of YAML flow syntax (JSON)."""
    return json.dumps(value, ensure_ascii=False)


def doc(front: str, body: str = "") -> str:
    """A v0 Markdown file: YAML front matter between ``---`` lines."""
    assert front.endswith("\n")
    return "---\n" + front + "---\n" + body


def key(pointer: str) -> str:
    """The annotation key of a v0 field (``preservation.key``)."""
    return PREFIX + pointer.lstrip("/")


DEC_MAIN_ID = "DEC-20260409_2102-GrandGlade-no-state-based-directory"
DEC_OLD_ID = "DEC-20260301_0900-OldOak-directory-per-state"
DEC_MAIN = name_from_id(DEC_MAIN_ID)
DEC_OLD = name_from_id(DEC_OLD_ID)
DEC_TRIGGERS = ["Choosing a directory layout for entity files"]
# content-kinds@v1 PK-CONT-021: every item declares spec.applicability,
# at least one label, or both. No field_mapping row derives
# applicability for a DecisionRecord or a ProcessSpecification, so a v0
# source gives it by valid labels or in its supplement.
EVERYWHERE = {"profiles": ["*"]}
LABELS = {"area": "delivery"}
LABELS_LINE = f"  labels: {json.dumps(LABELS)}\n"
DEC_OLD_TRIGGERS = ["Reading the history of the directory layout"]
DEC_MAIN_BODY = (
    "## Rationale\n\nStable paths keep Git history readable.\n\n"
    "Body paragraph of the decision.\n"
)


def dec_main_text(api: str = V0_V2) -> str:
    return doc(
        f"apiVersion: {api}\n"
        "kind: DecisionRecord\n"
        "metadata:\n"
        f"  id: {DEC_MAIN_ID}\n"
        "  created: 2026-04-09T21:02:00Z\n"
        "  updated: 2026-04-10T08:00:00Z\n"
        "  labels:\n"
        "    area: storage\n"
        "spec:\n"
        "  title: No state-based directories\n"
        "  state: accepted\n"
        "  decided_at: 2026-04-09T21:02:00Z\n"
        "  deciders:\n"
        "    - ACTOR-owner\n"
        "  context: Entity files moved on every state change.\n"
        "  decision: Keep every entity file at one stable path.\n"
        "  rationale: |\n"
        "    Stable paths keep Git history readable.\n"
        "  consequences:\n"
        "    - Paths never change.\n"
        "    - State lives in front matter.\n"
        "  alternatives:\n"
        "    - option: Directory per state\n"
        "      rejected_because: Every transition renames a file.\n"
        f"  supersedes: {DEC_OLD_ID}\n"
        "  superseded_by: null\n"
        "  related_workitems:\n"
        "    - BACK-20260401_1000-BoldFox-layout\n"
        f"  v1: {flow({'spec': {'triggers': DEC_TRIGGERS}})}\n",
        "\nBody paragraph of the decision.\n",
    )


def expected_dec_main(api: str = V0_V2) -> dict:
    """The converted front matter of ``dec_main_text`` (field_mapping
    ``DecisionRecord``, ``preservation``)."""
    return {
        "apiVersion": API,
        "kind": "DecisionRecord",
        "metadata": {
            "name": DEC_MAIN,
            "labels": {"area": "storage"},
            "annotations": {
                key("/apiVersion"): jcs(api),
                key("/metadata/id"): jcs(DEC_MAIN_ID),
                key("/metadata/created"): jcs("2026-04-09T21:02:00Z"),
                key("/metadata/updated"): jcs("2026-04-10T08:00:00Z"),
                key("/spec/superseded_by"): "null",
                key("/spec/related_workitems"): jcs(
                    ["BACK-20260401_1000-BoldFox-layout"]),
            },
        },
        "spec": {
            "title": "No state-based directories",
            "summary": "No state-based directories",
            "status": "accepted",
            "date": "2026-04-09",
            "deciders": ["ACTOR-owner"],
            "context": "Entity files moved on every state change.",
            "decision": "Keep every entity file at one stable path.",
            "consequences": (
                "- Paths never change.\n- State lives in front matter."),
            "alternatives": [{
                "title": "Directory per state",
                "reason": "Every transition renames a file.",
            }],
            "supersedes": [f"DecisionRecord/{DEC_OLD}"],
            "triggers": DEC_TRIGGERS,
        },
    }


def expected_dec_main_fields() -> set[tuple]:
    """``data.items[].fields`` of ``dec_main_text`` as
    (source, treatment, target)."""
    mapped = [
        ("/kind", "/kind"),
        ("/metadata/labels", "/metadata/labels"),
        ("/spec/title", "/spec/title"),
        ("/spec/title", "/spec/summary"),
        ("/spec/state", "/spec/status"),
        ("/spec/decided_at", "/spec/date"),
        ("/spec/deciders", "/spec/deciders"),
        ("/spec/context", "/spec/context"),
        ("/spec/decision", "/spec/decision"),
        ("/spec/consequences", "/spec/consequences"),
        ("/spec/alternatives", "/spec/alternatives"),
        ("/spec/supersedes", "/spec/supersedes"),
        ("/spec/rationale", "body"),
        ("body", "body"),
    ]
    annotated = ["/apiVersion", "/metadata/id", "/metadata/created",
                 "/metadata/updated", "/spec/superseded_by",
                 "/spec/related_workitems"]
    return (
        {(s, "mapped", t) for s, t in mapped}
        | {(s, "annotated", key(s)) for s in annotated}
        | {("/spec/v1", "supplement", None)}
    )


DEC_OLD_SUPPLEMENT = {"spec": {"triggers": DEC_OLD_TRIGGERS,
                               "applicability": EVERYWHERE}}


def dec_old_text(api: str = V0_V2) -> str:
    return doc(
        f"apiVersion: {api}\n"
        "kind: DecisionRecord\n"
        "metadata:\n"
        f"  id: {DEC_OLD_ID}\n"
        "  created: 2026-03-01T09:00:00Z\n"
        "spec:\n"
        "  title: Directory per state\n"
        "  state: superseded\n"
        "  decided_at: 2026-03-01T09:00:00Z\n"
        "  deciders:\n"
        "    - ACTOR-owner\n"
        "  context: The first layout needed a rule.\n"
        "  decision: Move entity files into a directory per state.\n"
        "  consequences: Files move on every transition.\n"
        f"  superseded_by: {DEC_MAIN_ID}\n"
        f"  v1: {flow(DEC_OLD_SUPPLEMENT)}\n"
    )


def expected_dec_old(api: str = V0_V2) -> dict:
    return {
        "apiVersion": API,
        "kind": "DecisionRecord",
        "metadata": {
            "name": DEC_OLD,
            "annotations": {
                key("/apiVersion"): jcs(api),
                key("/metadata/id"): jcs(DEC_OLD_ID),
                key("/metadata/created"): jcs("2026-03-01T09:00:00Z"),
                key("/spec/superseded_by"): jcs(DEC_MAIN_ID),
            },
        },
        "spec": {
            "title": "Directory per state",
            "summary": "Directory per state",
            "status": "superseded",
            "date": "2026-03-01",
            "deciders": ["ACTOR-owner"],
            "context": "The first layout needed a rule.",
            "decision": "Move entity files into a directory per state.",
            "consequences": "Files move on every transition.",
            "triggers": DEC_OLD_TRIGGERS,
            "applicability": EVERYWHERE,
        },
    }


def simple_dec(v0_id: str, *, api: str = V0_V2, spec: str = "",
               meta: str = "", root: str = "", body: str = "",
               supplement: Any = "default", state: str = "accepted",
               decided_at: str | None = "2026-05-05T10:00:00Z") -> str:
    """A small convertible v0 decision record; ``spec``, ``meta``, and
    ``root`` add YAML lines to those mappings. The default supplement
    gives ``triggers`` and ``applicability`` (PK-CONT-021)."""
    if supplement == "default":
        supplement = {"spec": {"triggers": [f"Reading {v0_id}"],
                               "applicability": EVERYWHERE}}
    lines = (
        f"apiVersion: {api}\n"
        "kind: DecisionRecord\n"
        + root +
        "metadata:\n"
        f"  id: {v0_id}\n"
        + meta +
        "spec:\n"
        f"  title: Decision {v0_id}\n"
        f"  state: {state}\n"
    )
    if decided_at is not None:
        lines += f"  decided_at: {decided_at}\n"
    lines += (
        "  deciders:\n"
        "    - ACTOR-owner\n"
        "  context: Synthetic context.\n"
        "  decision: Synthetic decision.\n"
        "  consequences: Synthetic consequences.\n"
        + spec
    )
    if supplement is not None:
        lines += f"  v1: {flow(supplement)}\n"
    return doc(lines, body)


def process_supplement() -> dict:
    """The values journey 6 step 4 adds: ``status``, ``owner``,
    ``workItemType``, and ``stateMachine`` (from the published
    ProcessSpecification template, which validates), and
    ``applicability`` (PK-CONT-021)."""
    spec = h1.process_spec("example-process")["spec"]
    value = {k: spec[k] for k in (
        "status", "owner", "workItemType", "stateMachine")}
    value["applicability"] = EVERYWHERE
    return {"spec": value}


PROC_ID = "PROC-code-review"
PROC_NAME = "code-review"
ART_ID = "ART-20260501_1000-CalmRiver-release-process"
ART_NAME = "release-process"
ART_SUMMARY = "How a release is cut and published."
ART_TRIGGERS = ["Cutting a release"]


def process_text(supplement: Any = "default", *, extra: str = "",
                 root: str = "", meta: str = "") -> str:
    """A v0 ``Process`` (v0.8.0 to v0.24.0)."""
    if supplement == "default":
        supplement = process_supplement()
    lines = (
        f"apiVersion: {V0_V1}\n"
        "kind: Process\n"
        + root +
        "metadata:\n"
        f"  id: {PROC_ID}\n"
        "  version: 1.0.0\n"
        "  created: 2026-04-06T00:00:00Z\n"
        + meta +
        "spec:\n"
        f"  name: {PROC_NAME}\n"
        "  description: |\n"
        "    Review a change before merge.\n"
        "  triggers:\n"
        "    - A pull request is opened\n"
        "  roles:\n"
        "    - author\n"
        "    - reviewer\n"
        "  steps:\n"
        "    - id: review\n"
        "      description: Read the diff.\n"
        "  definition_of_done: The change is approved.\n"
        "  parallel: false\n"
        "  retryable: true\n"
        + extra
    )
    if supplement is not None:
        lines += f"  v1: {flow(supplement)}\n"
    return doc(lines, "\n# Code review\n\nProse of the process.\n")


def expected_process() -> dict:
    """Converted ``process_text`` (``ProcessSpecification_from_Process``);
    the value of the body annotation is checked apart."""
    spec = {
        "title": "Code review",
        "version": "1.0.0",
        "summary": "Review a change before merge.",
        "triggers": ["A pull request is opened"],
    }
    spec.update(process_supplement()["spec"])
    return {
        "apiVersion": API,
        "kind": "ProcessSpecification",
        "metadata": {
            "name": PROC_NAME,
            "annotations": {
                key("/apiVersion"): jcs(V0_V1),
                key("/metadata/id"): jcs(PROC_ID),
                key("/metadata/created"): jcs("2026-04-06T00:00:00Z"),
                key("/spec/roles"): jcs(["author", "reviewer"]),
                key("/spec/steps"): jcs(
                    [{"id": "review", "description": "Read the diff."}]),
                key("/spec/definition_of_done"): jcs(
                    "The change is approved."),
                key("/spec/parallel"): "false",
                key("/spec/retryable"): "true",
                PREFIX + "body": "\n# Code review\n\nProse of the "
                                 "process.\n",
            },
        },
        "spec": spec,
    }


def artifact_supplement() -> dict:
    value = process_supplement()
    del value["spec"]["owner"]
    value["spec"]["summary"] = ART_SUMMARY
    value["spec"]["triggers"] = ART_TRIGGERS
    value["name"] = ART_NAME
    return value


def artifact_text(supplement: Any = "default", *,
                  meta: str = "") -> str:
    """A v0 process-definition ``Artifact`` (v0.25.0 to v0.28.8)."""
    if supplement == "default":
        supplement = artifact_supplement()
    lines = (
        f"apiVersion: {V0_V2}\n"
        "kind: Artifact\n"
        "metadata:\n"
        f"  id: {ART_ID}\n"
        "  created: 2026-05-01T10:00:00Z\n"
        + meta +
        "spec:\n"
        "  name: Release process\n"
        "  kind: process-definition\n"
        "  version: 1.2.0\n"
        "  owner: ACTOR-owner\n"
    )
    if supplement is not None:
        lines += f"  v1: {flow(supplement)}\n"
    return doc(lines, "\n# Release process\n\nSteps in prose.\n")


def expected_artifact() -> dict:
    """Converted ``artifact_text``
    (``ProcessSpecification_from_Artifact``)."""
    spec = {
        "title": "Release process",
        "version": "1.2.0",
        "owner": "ACTOR-owner",
    }
    supplement = artifact_supplement()
    spec.update(supplement["spec"])
    return {
        "apiVersion": API,
        "kind": "ProcessSpecification",
        "metadata": {
            "name": ART_NAME,
            "annotations": {
                key("/apiVersion"): jcs(V0_V2),
                key("/metadata/id"): jcs(ART_ID),
                key("/metadata/created"): jcs("2026-05-01T10:00:00Z"),
                PREFIX + "body": "\n# Release process\n\nSteps in "
                                 "prose.\n",
            },
        },
        "spec": spec,
    }


SKILL_EVENT = "event-log"
SKILL_INDEX = "index-management"
SKILL_GUIDE = "# Guide\n\nReference detail of the event log.\n"


def skill_text(name: str, api: str = V0_V2, *,
               supplement: Any = "default", uses: tuple = (),
               extra: str = "", title: str | None = None) -> str:
    """A v0 ``SKILL.md`` (Agent Skills front matter with the
    ``metadata.processkit`` block)."""
    if supplement == "default":
        supplement = {"spec": {
            "triggers": [f"Using {name}"],
            "sideEffects": "project-mutating",
        }}
        if not uses:
            supplement["spec"]["dependencies"] = []
    lines = (
        f"name: {name}\n"
        "description: |\n"
        f"  Synthetic skill {name}. Use it in tests.\n"
        "license: Apache-2.0\n"
        "metadata:\n"
        "  processkit:\n"
        f"    apiVersion: {api}\n"
        f"    id: SKILL-{name}\n"
        '    version: "1.0.0"\n'
        "    created: 2026-04-06T00:00:00Z\n"
        "    category: processkit\n"
        "    layer: 1\n"
    )
    if uses:
        lines += "    uses:\n"
        for other in uses:
            lines += (f"      - skill: {other}\n"
                      f"        purpose: Needs {other}.\n")
    lines += extra
    if supplement is not None:
        lines += f"    v1: {flow(supplement)}\n"
    title = title or name.replace("-", " ").capitalize()
    return doc(lines, f"\n# {title}\n\n## Intro\n\nBody of {name}.\n")


def expected_skill(name: str, uses: tuple = ()) -> dict:
    """``skill.json`` of ``skill_text`` (field_mapping ``Skill``)."""
    return {
        "apiVersion": API,
        "kind": "Skill",
        "metadata": {"name": name},
        "spec": {
            "title": name.replace("-", " ").capitalize(),
            "version": "1.0.0",
            "summary": f"Synthetic skill {name}. Use it in tests.",
            "dependencies": [f"Skill/{other}" for other in uses],
            "applicability": {"profiles": ["*"]},
            "inputs": [],
            "outputs": [],
            "safetyConstraints": [],
            "requiredMcpServers": [],
            "parts": [{"path": "SKILL.md", "role": "normative"}],
            "triggers": [f"Using {name}"],
            "sideEffects": "project-mutating",
        },
    }


def history_text(kind: str, v0_id: str, api: str = V0_V2,
                 spec: str = "  summary: Synthetic history.\n") -> str:
    """A v0 item that the conversion leaves untouched."""
    return doc(
        f"apiVersion: {api}\n"
        f"kind: {kind}\n"
        "metadata:\n"
        f"  id: {v0_id}\n"
        "  created: 2026-04-09T21:02:00Z\n"
        "spec:\n" + spec,
        f"\nHistorical record {v0_id}; its bytes must not change.\n",
    )


# --------------------------------------------------------------------------
# v0 repositories
# --------------------------------------------------------------------------

@dataclass
class V0:
    """A synthetic v0 repository with ``processkit.toml``."""

    repo: Path
    layout: str
    dec_main: str
    dec_old: str
    proc_src: str
    proc_name: str
    skill_dirs: dict[str, str]
    history: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def api(self) -> str:
        return LAYOUT_API[self.layout]

    @property
    def flat(self) -> bool:
        return self.layout == "v0.8"

    def skill_sources(self, name: str) -> list[str]:
        base = self.skill_dirs[name]
        files = [f"{base}/SKILL.md"]
        if name == SKILL_EVENT:
            files.append(f"{base}/references/guide.md")
        return sorted(files)

    def skill_targets(self, name: str) -> list[str]:
        base = f"context/skills/{name}"
        files = [f"{base}/SKILL.md", f"{base}/skill.json"]
        if name == SKILL_EVENT:
            files.append(f"{base}/references/guide.md")
        return sorted(files)

    @property
    def dec_main_target(self) -> str:
        return f"context/decisions/{DEC_MAIN}.md"

    @property
    def dec_old_target(self) -> str:
        return f"context/decisions/{DEC_OLD}.md"

    @property
    def proc_target(self) -> str:
        return f"context/processes/{self.proc_name}.json"

    @property
    def sources(self) -> dict[str, list[str]]:
        """Source files per converted item, by first source path."""
        groups = [[self.dec_main], [self.dec_old], [self.proc_src]]
        groups += [self.skill_sources(n) for n in self.skill_dirs]
        return {g[0]: g for g in sorted(groups)}

    @property
    def targets(self) -> dict[str, list[str]]:
        """Target files per converted item, keyed like ``sources``."""
        out = {
            self.dec_main: [self.dec_main_target],
            self.dec_old: [self.dec_old_target],
            self.proc_src: [self.proc_target],
        }
        for name in self.skill_dirs:
            out[self.skill_sources(name)[0]] = self.skill_targets(name)
        return out

    @property
    def source_files(self) -> list[str]:
        return sorted(p for g in self.sources.values() for p in g)

    @property
    def target_files(self) -> list[str]:
        return sorted(p for g in self.targets.values() for p in g)

    @property
    def planned_creates(self) -> list[str]:
        """Targets that are not an unchanged source file
        (PK-MIG-013)."""
        return sorted(set(self.target_files) - set(self.source_files))

    @property
    def planned_deletes(self) -> list[str]:
        return sorted(set(self.source_files) - set(self.target_files))

    @property
    def names(self) -> dict[str, list[str]]:
        """Converted item names per v1 kind."""
        return {
            "DecisionRecord": sorted([DEC_MAIN, DEC_OLD]),
            "ProcessSpecification": [self.proc_name],
            "Skill": sorted(self.skill_dirs),
        }

    @property
    def untouched(self) -> list[dict]:
        return [{"kind": k, "count": self.counts[k]}
                for k in sorted(self.counts)]

    def expected_process(self) -> dict:
        if self.layout == "v0.28":
            return expected_artifact()
        return expected_process()

    def write(self, relative: str, text: str | bytes) -> Path:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, str):
            text = text.encode("utf-8")
        path.write_bytes(text)
        return path

    def add_history(self, relative: str, kind: str, v0_id: str,
                    **kwargs) -> str:
        self.write(relative, history_text(kind, v0_id, self.api,
                                          **kwargs))
        self.history.append(relative)
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return relative


def marker(release: str) -> str:
    return f'[install]\nprocesskit_version = "{release}"\n'


def empty(cli, git, repo: Path) -> Path:
    """``processkit init`` in an empty working copy, not committed; the
    content directory is ``context``."""
    return h2.init_repo(cli, git, repo, commit=False)


def build(cli, git, repo: Path, layout: str = "v0.28", *,
          commit: bool = True) -> V0:
    """A v0 repository of one source format with two decision records,
    one process definition, two skills, logs, a work item, a note,
    another Artifact, and ``context/templates/``."""
    assert layout in LAYOUTS
    empty(cli, git, repo)
    api = LAYOUT_API[layout]
    skills = "context/skills" if layout == "v0.8" else (
        "context/skills/processkit")
    if layout == "v0.8":
        proc_src, proc_name = f"context/processes/{PROC_NAME}.md", PROC_NAME
    elif layout == "v0.24":
        proc_src, proc_name = f"context/processes/{PROC_ID}.md", PROC_NAME
    else:
        proc_src, proc_name = f"context/artifacts/{ART_ID}.md", ART_NAME
    v = V0(
        repo=repo, layout=layout,
        dec_main=f"context/decisions/{DEC_MAIN_ID}.md",
        dec_old=f"context/decisions/{DEC_OLD_ID}.md",
        proc_src=proc_src, proc_name=proc_name,
        skill_dirs={SKILL_EVENT: f"{skills}/{SKILL_EVENT}",
                    SKILL_INDEX: f"{skills}/{SKILL_INDEX}"},
    )
    v.write(v.dec_main, dec_main_text(api))
    v.write(v.dec_old, dec_old_text(api))
    v.write(proc_src, artifact_text() if layout == "v0.28"
            else process_text())
    v.write(f"{skills}/{SKILL_EVENT}/SKILL.md",
            skill_text(SKILL_EVENT, api, uses=(SKILL_INDEX,)))
    v.write(f"{skills}/{SKILL_EVENT}/references/guide.md", SKILL_GUIDE)
    v.write(f"{skills}/{SKILL_INDEX}/SKILL.md",
            skill_text(SKILL_INDEX, api))
    if LAYOUT_RELEASE[layout]:
        v.write(MARKER_PATH, marker(LAYOUT_RELEASE[layout]))
    v.add_history("context/logs/2026/04/LOG-20260409_2102-QuietLake.md",
                  "LogEntry", "LOG-20260409_2102-QuietLake")
    v.add_history("context/logs/2026/04/LOG-20260410_0800-CalmPine.md",
                  "LogEntry", "LOG-20260410_0800-CalmPine")
    v.add_history("context/workitems/BACK-20260401_1000-BoldFox-layout.md",
                  "WorkItem", "BACK-20260401_1000-BoldFox-layout")
    v.add_history("context/notes/NOTE-20260402_0900-WarmSun-idea.md",
                  "Note", "NOTE-20260402_0900-WarmSun-idea")
    v.add_history("context/artifacts/ART-20260503_1424-ModelSpec-x.md",
                  "Artifact", "ART-20260503_1424-ModelSpec-x",
                  spec="  name: Synthetic model\n  kind: model-spec\n")
    v.write("context/templates/processkit/v0.28.8/context/decisions/"
            "DEC-20260101_0000-Template-sample.md",
            simple_dec("DEC-20260101_0000-Template-sample", api=api))
    if commit:
        git.commit_all(repo, f"v0 content ({layout})")
    return v


def minimal(cli, git, repo: Path, files: dict[str, str | bytes], *,
            release: str | None = None, commit: bool = True) -> Path:
    """An initialized repository with exactly the given v0 files."""
    empty(cli, git, repo)
    for relative, text in files.items():
        path = repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") if isinstance(text, str)
                         else text)
    if release is not None:
        h1.write_text(repo / MARKER_PATH, marker(release))
    if commit:
        git.commit_all(repo, "v0 content")
    return repo


# --------------------------------------------------------------------------
# Running migrate and checking its result
# --------------------------------------------------------------------------

def migrate(cli, repo: Path, *args: str, from_v0: bool = True):
    """``processkit migrate [--from v0] ARGS -o json``."""
    head = ("migrate", "--from", "v0") if from_v0 else ("migrate",)
    return cli(*head, *args, "-o", "json", cwd=repo)


def _field_key(entry: dict) -> tuple:
    target = entry["target"]
    return (entry["source"], target is not None, target or "")


def check_data(data: Any) -> dict:
    """``data`` against migrate-result.schema.json and the orders the
    schema and ``result`` state (PK-MIG-022)."""
    h2.check_schema(data, SLUG, "migrate-result.schema.json")
    firsts = [i["sourcePaths"][0] for i in data["items"]]
    assert firsts == sorted(firsts), firsts
    kinds = [u["kind"] for u in data["untouched"]]
    assert kinds == sorted(kinds) and len(set(kinds)) == len(kinds), kinds
    for entry in data["items"]:
        assert entry["sourcePaths"] == sorted(entry["sourcePaths"])
        assert entry["targetPaths"] == sorted(entry["targetPaths"])
        keys = [_field_key(f) for f in entry["fields"]]
        assert keys == sorted(keys), keys
        for f in entry["fields"]:
            if f["treatment"] == "supplement":
                assert f["target"] is None, f
            else:
                assert isinstance(f["target"], str) or (
                    f["treatment"] == "mapped"), f
    return data


def result(res, rc: int | None = None) -> dict:
    """The checked envelope of a ``migrate -o json`` run: envelope,
    plan, and change shapes, exit code and outcome, and ``data``."""
    env = h2.envelope(res, command="migrate", rc=rc)
    check_data(env["data"])
    if "plan" in env:
        plan = env["plan"]
        assert plan["operation"] == "migrate"
        paths = [c["path"] for c in plan["changes"]]
        assert paths == sorted(paths) and len(set(paths)) == len(paths)
    paths = [c["path"] for c in env.get("changes", [])]
    assert paths == sorted(paths)
    return env


def item(data: dict, source: str) -> dict:
    """The ``items`` entry that lists ``source`` in ``sourcePaths``."""
    found = [i for i in data["items"] if source in i["sourcePaths"]]
    assert len(found) == 1, (source, [i["sourcePaths"]
                                      for i in data["items"]])
    return found[0]


def fields(entry: dict) -> set[tuple]:
    return {(f["source"], f["treatment"], f["target"])
            for f in entry["fields"]}


def treatments(entry: dict, source: str) -> set[tuple]:
    """(treatment, target) of every ``fields`` row of ``source``."""
    return {(f["treatment"], f["target"]) for f in entry["fields"]
            if f["source"] == source}


def by_action(changes: list[dict]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"create": [], "replace": [], "delete": []}
    for change in changes:
        out[change["action"]].append(change["path"])
    return out


def diags(env: dict, code: str, file: str | None = None) -> list[dict]:
    return [d for d in env["diagnostics"] if d["code"] == code
            and (file is None or d.get("file") == file)]


def manual_action(env: dict, code: str, file: str) -> dict:
    """One manual action in the shape of PK-MIG-020 and
    ``manual_actions.representation``."""
    found = diags(env, code, file)
    assert found, (code, file, [(d["code"], d.get("file"))
                                for d in env["diagnostics"]])
    for d in found:
        assert d["severity"] == "error", d
        assert d["category"] == "validation", d
        assert d["scope"] == "item", d
        assert d.get("fix"), d
        assert d.get("nextAction") == "fix-content", d
    return found[0]


def errors(env: dict) -> list[tuple]:
    return sorted((d["code"], d.get("file", "")) for d in
                  env["diagnostics"] if d["severity"] == "error")


def actual_changes(before: dict[str, bytes],
                   after: dict[str, bytes]) -> list[dict]:
    """The file changes between two snapshots, as a change report."""
    out = []
    for path in sorted(set(before) | set(after)):
        if path.startswith(".processkit/"):
            continue
        old, new = before.get(path), after.get(path)
        if old == new:
            continue
        action = ("create" if old is None else
                  "delete" if new is None else "replace")
        out.append({
            "path": path, "action": action,
            "digest_before": None if old is None else sha(old),
            "digest_after": None if new is None else sha(new),
        })
    return out


def files(repo: Path) -> dict[str, bytes]:
    """Every file of the working copy except ``.git/`` and the local
    cache ``.processkit/``."""
    return {p: b for p, b in snapshot(repo).items()
            if not p.startswith(".processkit/")}


def empty_dirs(root: Path) -> list[str]:
    """Directories below ``root`` that hold no file at any depth."""
    out = []
    for path in sorted(root.rglob("*")):
        if path.is_dir() and not path.is_symlink() and not any(
                p.is_file() or p.is_symlink() for p in path.rglob("*")):
            out.append(path.relative_to(root).as_posix())
    return out


def read_decision(path: Path) -> tuple[dict, str]:
    """Front matter and body of a converted DecisionRecord; the file has
    the line ``---json``, the front matter in deterministic
    serialization, the line ``---``, then the body (``targets.paths``,
    PK-STORE-049)."""
    text = path.read_bytes().decode("utf-8")
    assert text.startswith("---json\n"), text[:80]
    end = text.index("\n---\n", len("---json\n") - 1)
    raw = text[len("---json\n"):end + 1]
    front = json.loads(raw)
    assert raw == canonical(front), "not in deterministic serialization"
    return front, text[end + len("\n---\n"):]


def read_json(path: Path) -> dict:
    """A converted JSON item in deterministic serialization."""
    raw = path.read_bytes().decode("utf-8")
    value = json.loads(raw)
    assert raw == canonical(value), "not in deterministic serialization"
    return value


def applied(cli, v: V0) -> dict:
    """``processkit migrate --from v0 --yes -o json`` that succeeds."""
    return result(migrate(cli, v.repo, "--yes"), rc=0)


def validate(cli, repo: Path) -> dict:
    """The envelope of ``processkit validate -o json`` (any exit)."""
    return h2.envelope(cli("validate", "-o", "json", cwd=repo),
                       command="validate")


def listed(cli, repo: Path, kind: str, *args: str) -> list[str]:
    """Names that ``processkit get KIND -o json`` serves."""
    res = cli("get", kind, *args, "-o", "json", cwd=repo)
    env = h2.envelope(res, command="get", rc=0)
    return sorted(e["ref"]["name"] for e in env["data"]["items"])
