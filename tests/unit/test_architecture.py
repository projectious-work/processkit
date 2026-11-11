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
    "inheritance",
    "serving",
    "writes",
    "operations",
]


# The only modules that start a process: the read-only Git adapter of
# PK1-P2 and the fetch adapter of PK1-P4 (plan section 4.1).
SUBPROCESS_MODULES = {"adapters/git_cli.py", "adapters/git_fetch.py"}
FETCH_ADAPTER = "processkit.adapters.git_fetch"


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
    assert hits(imports_of("import subprocess"), {"subprocess"})
    for path in modules():
        if relative(path) in SUBPROCESS_MODULES:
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


# -- PK1-P3: the MCP adapter (plan section 4.1, amendment F-03) --------

SDK = {"mcp", "anyio", "asyncio", "ssl", "socket", "http", "urllib.request"}
THREADING_IN_CORE = {
    "core/serving/session.py",
    "core/serving/snapshot.py",
    "core/serving/cache.py",
}


def relative(path: Path) -> str:
    return path.relative_to(SRC).as_posix()


def test_detects_an_sdk_and_a_layer_violation() -> None:
    assert hits(imports_of("from mcp.types import Tool"), SDK) == {
        "mcp.types",
        "mcp.types.Tool",
    }
    assert hits(imports_of("import anyio"), SDK) == {"anyio"}
    found = imports_of("from processkit.cli import main")
    assert hits(found, {"processkit.cli"})
    found = imports_of("from processkit.mcp import serve")
    assert hits(found, {"processkit.mcp"})
    assert hits(imports_of("import threading"), {"threading"})


@pytest.mark.req("PK-ARCH-010", "PW-AGENT-011", "PK-SEC-005")
def test_no_module_imports_the_mcp_sdk_or_a_transport() -> None:
    for path in modules():
        bad = hits(imports_of(path.read_text("utf-8")), SDK)
        assert not bad, f"{path}: {sorted(bad)}"


@pytest.mark.req("PK-ARCH-010")
def test_the_mcp_adapter_and_the_cli_are_separate_adapters() -> None:
    for path in (SRC / "mcp").rglob("*.py"):
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.cli"}), path
        assert not hits(found, {"processkit.core.writes"}), path
    for path in (SRC / "core").rglob("*.py"):
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.mcp"}), path
    for path in (SRC / "adapters").rglob("*.py"):
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.mcp"}), path
    for path in (SRC / "cli").rglob("*.py"):
        used = {
            name
            for name in imports_of(path.read_text("utf-8"))
            if name.startswith("processkit.mcp")
        }
        if relative(path) == "cli/main.py":
            assert used <= {"processkit.mcp", "processkit.mcp.serve"}, used
        else:
            assert not used, path


@pytest.mark.req("PK-ARCH-011")
def test_threading_only_in_the_adapter_and_three_serving_modules() -> None:
    for path in modules():
        name = relative(path)
        if name.startswith("mcp/") or name in THREADING_IN_CORE:
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"threading", "concurrent"}), path
    for name in THREADING_IN_CORE:
        path = SRC / name
        if not path.is_file():
            continue
        tree = ast.parse(path.read_text("utf-8"))
        used = {
            node.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "threading"
        }
        assert used <= {"Lock", "RLock", "Event"}, f"{name}: {used}"


def test_only_the_write_pipeline_writes_files() -> None:
    for path in modules():
        name = relative(path)
        if name in ("core/writes/pipeline.py", "core/ports.py"):
            continue
        if name.startswith("adapters/"):
            continue
        tree = ast.parse(path.read_text("utf-8"))
        calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "write_atomic"
        ]
        assert not calls, name


# -- PK1-P4: inheritance (plan section 4.1, invariant I-25) ------------


def test_detects_an_import_of_the_fetch_adapter() -> None:
    found = imports_of("from processkit.adapters.git_fetch import GitFetcher")
    assert hits(found, {FETCH_ADAPTER})
    found = imports_of("from processkit.adapters import git_fetch")
    assert hits(found, {FETCH_ADAPTER})


@pytest.mark.req("PK-INH-003", "PK-SEC-005", "PK-SEC-018", "PK-CLI-044")
def test_only_the_cli_composition_root_imports_the_fetch_adapter() -> None:
    """No read operation, no ``lock``, and nothing reachable from the
    MCP adapter can reach a Git source (I-25)."""
    for path in modules():
        name = relative(path)
        if name in ("cli/main.py", "adapters/git_fetch.py"):
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {FETCH_ADAPTER}), name


@pytest.mark.req("PK-INH-003", "PK-SEC-018")
def test_only_the_fetch_operation_names_the_fetcher_port() -> None:
    for path in (SRC / "core").rglob("*.py"):
        name = relative(path)
        if name in ("core/ports.py", "core/operations/fetch.py"):
            continue
        assert "UpstreamFetcher" not in path.read_text("utf-8"), name


@pytest.mark.req("PK-STORE-003")
def test_only_the_fetch_operation_writes_the_cache() -> None:
    """Invariant I-32: the write side of ``UpstreamCache``."""
    writes = {"stage", "put_resolution", "drop", "clean"}
    for path in (SRC / "core").rglob("*.py"):
        name = relative(path)
        if name in ("core/ports.py", "core/operations/fetch.py"):
            continue
        tree = ast.parse(path.read_text("utf-8"))
        used = {
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and (
                getattr(node.func.value, "id", None) == "cache"
                or getattr(node.func.value, "attr", None) == "cache"
            )
        }
        assert not used & writes, name


@pytest.mark.req("PK-ARCH-010")
def test_nothing_below_serving_imports_the_inheritance_package() -> None:
    below = CORE_ORDER[: CORE_ORDER.index("inheritance")]
    for path in (SRC / "core").rglob("*.py"):
        if core_package(path) not in below:
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.core.inheritance"}), path
