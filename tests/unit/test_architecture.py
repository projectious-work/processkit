"""The dependency rule of the plan (PK-ARCH-010, PK-ARCH-011, PK-SEC-005)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "processkit"

CORE_FORBIDDEN = {
    "os",
    "pathlib",
    "subprocess",
    "socket",
    "urllib.request",
    "http",
    "time",
    "shutil",
    "tempfile",
    "importlib.resources",
    "sys",
    "signal",
    "processkit.adapters",
    "processkit.cli",
}
NETWORK = {
    "socket",
    "ssl",
    "http",
    "urllib.request",
    "ftplib",
    "smtplib",
    "asyncio",
    "requests",
    "httpx",
    "urllib3",
    "aiohttp",
}
# Order of the core packages; a package may import only earlier ones.
CORE_ORDER = [
    "ports",
    "kernel",
    "text",
    "paths",
    "ontology",
    "config",
    "repository",
    "validation",
    "kinds",
    "serving",
    "writes",
    "operations",
]


def imports_of(source: str) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
            found.update(f"{node.module}.{alias.name}" for alias in node.names)
    return found


def hits(found: set[str], forbidden: set[str]) -> set[str]:
    return {
        name
        for name in found
        for bad in forbidden
        if name == bad or name.startswith(bad + ".")
    }


def modules() -> list[Path]:
    return sorted(SRC.rglob("*.py"))


def core_package(path: Path) -> str:
    return path.relative_to(SRC / "core").with_suffix("").parts[0]


@pytest.mark.req("PK-ARCH-011")
def test_detects_a_forbidden_import() -> None:
    found = imports_of("import os\nfrom processkit.adapters import x\n")
    assert hits(found, CORE_FORBIDDEN) == {
        "os",
        "processkit.adapters",
        "processkit.adapters.x",
    }
    assert hits(imports_of("import socket"), NETWORK) == {"socket"}


@pytest.mark.req("PK-ARCH-010", "PK-ARCH-011")
def test_core_imports_no_io_and_no_adapter() -> None:
    for path in (SRC / "core").rglob("*.py"):
        bad = hits(imports_of(path.read_text("utf-8")), CORE_FORBIDDEN)
        assert not bad, f"{path}: {sorted(bad)}"


@pytest.mark.req("PK-SEC-005")
def test_no_module_imports_a_network_module() -> None:
    for path in modules():
        bad = hits(imports_of(path.read_text("utf-8")), NETWORK)
        assert not bad, f"{path}: {sorted(bad)}"


@pytest.mark.req("PK-ARCH-011", "PK-SEC-003")
def test_subprocess_only_in_the_git_adapter() -> None:
    for path in modules():
        if path.name == "git_cli.py":
            continue
        assert not hits(imports_of(path.read_text("utf-8")), {"subprocess"})


@pytest.mark.req("PK-ARCH-010")
def test_adapters_import_only_ports_and_kernel() -> None:
    for path in (SRC / "adapters").rglob("*.py"):
        for name in imports_of(path.read_text("utf-8")):
            if name.startswith("processkit.") and name != "processkit.adapters":
                assert name.startswith(
                    ("processkit.core.ports", "processkit.core.kernel")
                ), f"{path}: {name}"


@pytest.mark.req("PK-ARCH-010")
def test_core_packages_are_layered() -> None:
    rank = {name: index for index, name in enumerate(CORE_ORDER)}
    for path in (SRC / "core").rglob("*.py"):
        own = core_package(path)
        if own == "__init__":
            continue
        for name in imports_of(path.read_text("utf-8")):
            if not name.startswith("processkit.core."):
                continue
            other = name.split(".")[2]
            if other == own or other not in rank:
                continue
            assert rank[other] < rank[own], f"{path} imports {name}"
