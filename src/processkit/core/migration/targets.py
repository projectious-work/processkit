"""Target paths and bytes of converted items (PK-MIG-012; PK1-P7 plan
4.9, invariant I-68, reading N-14). Locations come from the kind
table; a path is built only from a name that passed ``is_name`` and
from normalized relative paths that stay inside the skill directory."""

from __future__ import annotations

from typing import Any

from processkit.core import paths
from processkit.core.ontology.kinds import DIRECTORY_LAYOUT, KindTable
from processkit.core.ontology.references import is_name
from processkit.core.text.frontmatter import join_json
from processkit.core.text.jsonio import dumps


class Placer:
    """Builds target paths below the content directory."""

    def __init__(self, kinds: KindTable, content_directory: str) -> None:
        self.kinds = kinds
        self.content = content_directory

    def base(self, kind: str, name: Any) -> str | None:
        """Envelope path of an item, or None without a usable name."""
        info = self.kinds.get(kind)
        if info is None or not is_name(name):
            return None
        relative = info.item_path(name)
        return None if relative is None else f"{self.content}/{relative}"

    def skill_file(self, name: Any, relative: str) -> str | None:
        """Target path of one file of a skill directory."""
        envelope = self.base("Skill", name)
        if envelope is None:
            return None
        directory = paths.parent(envelope)
        try:
            normal = paths.normalize(relative)
        except paths.PathError:
            return None
        if not normal or normal != relative or normal == "skill.json":
            return None
        return f"{directory}/{normal}"

    def contents(
        self,
        kind: str,
        name: Any,
        document: dict[str, Any],
        body: str | None,
        files: tuple[tuple[str, bytes], ...] = (),
    ) -> dict[str, bytes] | None:
        """Every target file of one item; None when no path can be
        built."""
        envelope = self.base(kind, name)
        info = self.kinds.get(kind)
        if envelope is None or info is None:
            return None
        if info.layout != DIRECTORY_LAYOUT:
            if body is None:
                return {envelope: dumps(document).encode("utf-8")}
            return {envelope: join_json(document, body).encode("utf-8")}
        out = {envelope: dumps(document).encode("utf-8")}
        for relative, data in files:
            target = self.skill_file(name, relative)
            if target is None or target in out:
                return None
            out[target] = data
        return out

    def locations(self) -> list[str]:
        """Declared location directories of the content directory."""
        return sorted(
            f"{self.content}/{info.location}"
            for info in self.kinds.kinds
            if info.location and info.extension is None
        )
