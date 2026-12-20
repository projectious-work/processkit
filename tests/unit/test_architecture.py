"""The dependency rule of the plan (PK-ARCH-010, PK-ARCH-011, PK-SEC-005)."""

from __future__ import annotations

import ast
import re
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
    "migration",
    "repository",
    "validation",
    "kinds",
    "inheritance",
    "access",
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
        if relative(path) in NETWORK_MODULES:
            continue
        forbidden = NETWORK
        if relative(path).startswith("mcp/"):
            # The SDK adapter runs an event loop; it opens no socket.
            forbidden = NETWORK - {"asyncio"}
        bad = hits(imports_of(path.read_text("utf-8")), forbidden)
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
        allowed: tuple[str, ...] = (
            "processkit.core.ports",
            "processkit.core.kernel",
        )
        if relative(path) == ACCESS_ADAPTER:
            # The one adapter over the access evaluator (PK-ACC-017).
            allowed = (*allowed, "processkit.core.access")
        for name in imports_of(path.read_text("utf-8")):
            if name.startswith("processkit.") and name != "processkit.adapters":
                assert name.startswith(allowed), f"{path}: {name}"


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

SDK = {"mcp", "mcp_types", "anyio", "asyncio", "pydantic"}
# The SDK is used by the MCP adapter only (PK-ARCH-010, ANI-064): the
# core, the other adapters, the CLI, and the shared server's HTTP layer
# see none of its types. Of the SDK, the adapter uses the lowlevel
# server, its dispatcher, and the protocol types; its transports and
# its client are never imported.
SDK_TRANSPORTS = {
    "mcp.client",
    "mcp.server.stdio",
    "mcp.server.sse",
    "mcp.server.streamable_http",
    "mcp.server.streamable_http_manager",
    "starlette",
    "uvicorn",
    "httpx2",
    "sse_starlette",
}
THREADING_IN_CORE = {
    "core/serving/session.py",
    "core/serving/snapshot.py",
    "core/serving/cache.py",
    "core/access/records.py",
}


def relative(path: Path) -> str:
    return path.relative_to(SRC).as_posix()


# PK1-P5: the shared server (plan section 4.1). The only modules that
# open a socket or speak TLS or HTTP, and the only users of the three
# packages of the extra ``processkit[server]``.
NETWORK_MODULES = {
    "server/listener.py",
    "server/tls.py",
    "adapters/oidc_http.py",
}
THREADING_ADAPTERS = {
    "adapters/log_sinks.py",
    "adapters/oidc_http.py",
    "adapters/access_rules.py",
    "adapters/x509_leaf.py",
}
ACCESS_ADAPTER = "adapters/access_rules.py"
EXTRA_PACKAGES = {
    "h11": {"server/http11.py"},
    "jwt": {"adapters/jwt_pyjwt.py"},
    "cryptography": {"adapters/jwt_pyjwt.py", "adapters/x509_leaf.py"},
}


def test_detects_an_sdk_and_a_layer_violation() -> None:
    assert hits(imports_of("from mcp.types import Tool"), SDK) == {
        "mcp.types",
        "mcp.types.Tool",
    }
    assert hits(imports_of("import anyio"), SDK) == {"anyio"}
    assert hits(imports_of("import uvicorn"), SDK_TRANSPORTS) == {"uvicorn"}
    found = imports_of("from processkit.cli import main")
    assert hits(found, {"processkit.cli"})
    found = imports_of("from processkit.mcp import serve")
    assert hits(found, {"processkit.mcp"})
    assert hits(imports_of("import threading"), {"threading"})


@pytest.mark.req("PK-ARCH-010", "PW-AGENT-011", "PK-SEC-005")
def test_only_the_mcp_adapter_imports_the_mcp_sdk() -> None:
    for path in modules():
        found = imports_of(path.read_text("utf-8"))
        bad = hits(found, SDK_TRANSPORTS)
        assert not bad, f"{path}: {sorted(bad)}"
        if relative(path).startswith("mcp/"):
            continue
        bad = hits(found, SDK - {"asyncio"})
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
        if name.startswith(("mcp/", "server/")) or name in THREADING_IN_CORE:
            continue
        if name in THREADING_ADAPTERS:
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
        assert used <= {"Lock", "RLock", "Event", "Condition"}, (
            f"{name}: {used}"
        )


WRITING_CALLS = {"write_atomic", "remove_file", "remove_dir"}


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
            and node.func.attr in WRITING_CALLS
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


# -- PK1-P5: the shared server and access control (plan section 4.1) ---
SERVER_ONLY = {
    "processkit.server",
    "processkit.adapters.jwt_pyjwt",
    "processkit.adapters.oidc_http",
    "processkit.adapters.x509_leaf",
    "processkit.adapters.access_rules",
    "processkit.adapters.pin_groups",
    "h11",
    "jwt",
    "cryptography",
}
EVALUATOR = {
    "processkit.core.access.evaluate",
    "processkit.core.access.model",
    "processkit.core.access.sources",
}
PURE_SERVER = (
    "server/auth/",
    "server/http/",
    "server/limits.py",
    "server/startup.py",
    "server/pipeline.py",
    "server/credfile.py",
    "server/listen.py",
    "server/settings.py",
)
IO_MODULES = {
    "os",
    "pathlib",
    "subprocess",
    "socket",
    "ssl",
    "select",
    "http",
    "urllib.request",
    "shutil",
    "tempfile",
    "sys",
    "signal",
    "time",
    "h11",
    "jwt",
    "cryptography",
}


def top_level_imports(source: str) -> set[str]:
    """Imports a module runs when it is loaded: not those inside a
    function, and not those under ``if TYPE_CHECKING``."""
    found: set[str] = set()

    def visit(body: list[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module)
                found.update(
                    f"{node.module}.{alias.name}" for alias in node.names
                )
            elif isinstance(node, ast.Try):
                visit(node.body)
            elif isinstance(node, ast.ClassDef):
                visit(node.body)

    visit(ast.parse(source).body)
    return found


def module_file(name: str) -> Path | None:
    parts = name.split(".")
    if parts[0] != "processkit":
        return None
    base = SRC.joinpath(*parts[1:])
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.is_file():
            return candidate
    return None


def loaded_with(start: str) -> set[str]:
    """Every name that loading the module ``start`` imports."""
    seen: set[str] = set()
    names: set[str] = set()
    pending = [start]
    while pending:
        name = pending.pop()
        path = module_file(name)
        if path is None or path in seen:
            continue
        seen.add(path)
        found = top_level_imports(path.read_text("utf-8"))
        names |= found
        for other in found:
            pending.append(other)
            pending.append(other.rsplit(".", 1)[0])
    return names


def test_detects_the_samples_of_the_shared_server_rules() -> None:
    assert hits(imports_of("import h11"), {"h11"}) == {"h11"}
    assert hits(imports_of("from jwt import decode"), {"jwt"})
    assert hits(imports_of("from cryptography import x509"), {"cryptography"})
    found = imports_of("from processkit.core.access import evaluate")
    assert hits(found, EVALUATOR)
    found = imports_of("from processkit.adapters.access_local import X")
    assert hits(found, {"processkit.adapters.access_local"})
    lazy = "def run():\n    import processkit.server.serve\n"
    assert not top_level_imports(lazy)
    assert top_level_imports("import processkit.server.serve")
    assert hits(imports_of("import select"), IO_MODULES) == {"select"}
    assert _writes("open(path, 'w')") and _writes("x.write_text('a')")
    assert _writes("fs.remove_file(path)") and _writes("fs.remove_dir(path)")
    assert not _writes("stream.write(data)")


@pytest.mark.req("PK-SEC-011", "PK-ARCH-010")
def test_the_extra_packages_are_imported_only_by_their_adapters() -> None:
    for package, allowed in EXTRA_PACKAGES.items():
        for path in modules():
            if relative(path) in allowed:
                continue
            found = imports_of(path.read_text("utf-8"))
            assert not hits(found, {package}), f"{path}: {package}"


@pytest.mark.req("PK-SEC-005", "PK-SEC-011")
def test_nothing_but_the_shared_server_loads_the_server_modules() -> None:
    """The CLI and the stdio server load without the extra: only the
    composition root ``server/serve.py`` reaches the network modules,
    and the CLI imports it inside the branch of ``mcp serve --http``."""
    for start in ("processkit.cli.main", "processkit.mcp.serve"):
        bad = hits(loaded_with(start), SERVER_ONLY)
        assert not bad, f"{start}: {sorted(bad)}"
    for path in modules():
        name = relative(path)
        if name.startswith("server/") or name == "cli/main.py":
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.server"}), name
    main = (SRC / "cli" / "main.py").read_text("utf-8")
    used = {
        name
        for name in imports_of(main)
        if name.startswith("processkit.server")
    }
    assert used <= {
        "processkit.server",
        "processkit.server.serve",
        "processkit.server.listen",
        "processkit.server.listen.parse",
    }, used
    for path in (SRC / "server").rglob("*.py"):
        if relative(path) == "server/serve.py":
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.adapters", "processkit.cli"}), path


@pytest.mark.req("PK-ARCH-011")
def test_the_pure_server_modules_import_no_io() -> None:
    for path in (SRC / "server").rglob("*.py"):
        name = relative(path)
        if not name.startswith(PURE_SERVER):
            continue
        bad = hits(imports_of(path.read_text("utf-8")), IO_MODULES)
        assert not bad, f"{name}: {sorted(bad)}"


@pytest.mark.req("PK-ACC-017")
def test_adapters_never_reach_the_access_evaluator() -> None:
    """The CLI, the MCP adapter, and the shared server pass the
    principal and decide nothing (invariant I-48)."""
    for package in ("cli", "mcp", "server"):
        for path in (SRC / package).rglob("*.py"):
            found = imports_of(path.read_text("utf-8"))
            assert not hits(found, EVALUATOR), path
    for path in (SRC / "adapters").rglob("*.py"):
        if relative(path) == ACCESS_ADAPTER:
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.core.access"}), path
    for path in (SRC / "core").rglob("*.py"):
        name = relative(path)
        if name.startswith(("core/access/", "core/serving/")):
            continue
        if name == "core/operations/auth.py":
            continue
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, EVALUATOR), name


@pytest.mark.req("PK-ACC-046", "PK-ACC-020")
def test_the_shared_server_cannot_wire_the_allow_all_policy() -> None:
    """Review F-07: structural deny by default."""
    for path in (SRC / "server").rglob("*.py"):
        found = imports_of(path.read_text("utf-8"))
        assert not hits(found, {"processkit.adapters.access_local"}), path


def _writes(source: str) -> bool:
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        called = getattr(func, "id", None) or getattr(func, "attr", None)
        if called in {
            "open",
            "write_text",
            "write_bytes",
            "write_atomic",
            "mkdir",
            "makedirs",
            "make_dirs",
            "mkdtemp",
            "unlink",
            "rename",
            "replace_file",
            *WRITING_CALLS,
        }:
            return True
    return False


@pytest.mark.req("PK-ACC-010", "PK-ACC-032")
def test_the_server_and_the_access_core_write_no_file() -> None:
    """Invariant I-47: the server holds identities, keys, and counters
    in memory only and creates no key material."""
    for package in (SRC / "server", SRC / "core" / "access"):
        for path in package.rglob("*.py"):
            assert not _writes(path.read_text("utf-8")), path
    for name in ("jwt_pyjwt", "oidc_http", "x509_leaf", "access_rules"):
        path = SRC / "adapters" / f"{name}.py"
        if path.is_file():
            assert not _writes(path.read_text("utf-8")), path


# -- PK1-P5 delta review DR-03: the reviewed read sites ------------------
SNAPSHOT_ACCESSORS = {
    "served",
    "find",
    "all_diagnostics",
    "items",
    "diagnostics",
}
# (module, function, accessor): every place outside the repository
# loader, the validation, and the inheritance packages that reads
# items or findings from a snapshot. Each was reviewed for the access
# set (plan section 4.9; ``plan-review-delta.md`` section 2). A new
# site fails this test until it is reviewed and listed.
REVIEWED_READ_SITES = {
    # Enforcement points of the serving operations.
    ("core/operations/common.py", "access_of", "served"),
    ("core/operations/common.py", "decide_candidates", "served"),
    ("core/operations/common.py", "find_item", "find"),
    ("core/operations/common.py", "repository_diagnostics", "diagnostics"),
    ("core/operations/common.py", "repository_diagnostics", "find"),
    ("core/operations/common.py", "tables", "served"),
    ("core/operations/get_context.py", "build", "served"),
    ("core/operations/resources.py", "get_prompt", "find"),
    ("core/operations/resources.py", "list_prompts", "served"),
    ("core/operations/resources.py", "list_resources", "served"),
    ("core/serving/briefing.py", "build", "served"),
    ("core/serving/health.py", "content_outcome", "all_diagnostics"),
    ("core/serving/health.py", "content_outcome", "served"),
    ("core/serving/listing.py", "select", "served"),
    ("core/serving/session.py", "request", "served"),
    # The view of a non-local principal: existence of the served
    # items it may not read (residuals N-17 and N-32).
    ("core/operations/repository.py", "open_snapshot", "served"),
    # Every identified item, for the rule base of a non-local
    # principal only (verification round 1, V-02).
    ("core/serving/snapshot.py", "candidates", "items"),
    # The size of a view, for the bound of the view cache only.
    ("core/serving/cache.py", "put", "items"),
    # ``auth can-i``: a local invocation behind the impersonate
    # privilege.
    ("core/operations/auth.py", "can_i", "served"),
    # CLI-only operations of the local principal.
    ("core/operations/apply.py", "_place", "items"),
    ("core/operations/create.py", "run", "items"),
    # ``migrate`` (PK1-P7): never served; validates its own planned
    # content with the rights of the working copy.
    ("core/operations/migrate.py", "_from_v0", "items"),
    ("core/operations/planned.py", "bound_inputs", "items"),
    ("core/operations/planned.py", "validate_planned", "items"),
    ("core/operations/selection.py", "_declared", "items"),
    ("core/operations/selection.py", "select_items", "items"),
    # Start of the shared server: warnings for the operator only.
    ("server/serve.py", "run", "diagnostics"),
}
READ_PACKAGES = (
    "core/operations",
    "core/serving",
    "core/access",
    "mcp",
    "server",
    "adapters",
    "cli",
)


def _is_snapshot(node: ast.AST) -> bool:
    if isinstance(node, ast.Name):
        return node.id in ("snapshot", "shot", "view")
    return isinstance(node, ast.Attribute) and node.attr == "snapshot"


def read_sites(source: str, module: str) -> set[tuple[str, str, str]]:
    found: set[tuple[str, str, str]] = set()

    def visit(node: ast.AST, function: str) -> None:
        for child in ast.iter_child_nodes(node):
            inner = function
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                inner = child.name
            if (
                isinstance(child, ast.Attribute)
                and child.attr in SNAPSHOT_ACCESSORS
                and _is_snapshot(child.value)
            ):
                found.add((module, function, child.attr))
            visit(child, inner)

    visit(ast.parse(source), "<module>")
    return found


def test_detects_an_unreviewed_read_of_the_snapshot() -> None:
    sample = (
        "def leak(ctx, snapshot):\n"
        "    return [item.name for item in snapshot.served()]\n"
        "def other(rc):\n"
        "    return rc.state.snapshot.find('a', 'b', 'c')\n"
    )
    assert read_sites(sample, "core/operations/new.py") == {
        ("core/operations/new.py", "leak", "served"),
        ("core/operations/new.py", "other", "find"),
    }
    assert not read_sites("def f(data):\n    return data.items()\n", "x.py")


@pytest.mark.req("PK-ACC-017", "PK-ACC-023", "PK-PROD-011")
def test_only_reviewed_sites_read_items_from_a_snapshot() -> None:
    """Delta review DR-03: the access set is enforced at call sites,
    so the call sites are pinned."""
    found: set[tuple[str, str, str]] = set()
    for package in READ_PACKAGES:
        for path in sorted((SRC / package).rglob("*.py")):
            found |= read_sites(path.read_text("utf-8"), relative(path))
    assert found - REVIEWED_READ_SITES == set()
    assert REVIEWED_READ_SITES - found == set()


def test_the_traceability_matrix_names_test_files_that_exist() -> None:
    """Security verification round 1, V-10."""
    root = SRC.parents[1]
    matrix = (
        root / "docs" / "dev-notes" / "cycles" / "PK1-P5" / "traceability.md"
    )
    text = matrix.read_text("utf-8")
    named = set(re.findall(r"tests/[A-Za-z0-9_/-]+(?:\.py)?", text))
    assert named
    assert sorted(path for path in named if not (root / path).exists()) == []


# -- PK1-P7: the v0 adapter (plan section 4.1) --------------------------

MIGRATION = "processkit.core.migration"
MIGRATION_MAY_IMPORT = {"ports", "kernel", "text", "paths", "ontology"}
MIGRATION_USER = "core/operations/migrate.py"


def migration_violations(name: str, source: str) -> list[str]:
    """Imports that break the rules of the v0 adapter."""
    found = imports_of(source)
    bad = []
    inside = name.startswith("core/migration/")
    for item in sorted(found):
        if not item.startswith("processkit."):
            continue
        if inside:
            parts = item.split(".")
            if item == "processkit.core":
                continue
            if len(parts) < 3 or parts[1] != "core":
                bad.append(item)
            elif parts[2] not in (*MIGRATION_MAY_IMPORT, "migration"):
                bad.append(item)
        elif hits({item}, {MIGRATION}) and name != MIGRATION_USER:
            bad.append(item)
    return bad


def test_detects_violations_of_the_v0_adapter_rules() -> None:
    inside = "core/migration/planner.py"
    for line in (
        "from processkit.core.validation.engine import validate",
        "from processkit.core.writes import pipeline",
        "from processkit.core.repository.loader import load",
        "from processkit.core.config.project import FILE_NAME",
        "import processkit.cli.main",
    ):
        assert migration_violations(inside, line), line
    ok = "from processkit.core.text.yamlsubset import parse_yaml"
    assert not migration_violations(inside, ok)
    assert not migration_violations(
        inside, "from processkit.core.migration.model import V0File"
    )
    use = "from processkit.core.migration import planner"
    assert migration_violations("core/operations/apply.py", use)
    assert migration_violations("cli/main.py", use)
    assert not migration_violations(MIGRATION_USER, use)
    tree = ast.parse("fs.remove_file(path)\nfs.remove_dir(path)")
    calls = [
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and node.func.attr in WRITING_CALLS
    ]
    assert calls == ["remove_file", "remove_dir"]


@pytest.mark.req("PK-ARCH-002", "PK-MIG-007")
def test_the_v0_adapter_is_isolated() -> None:
    """``core.migration`` imports only ports, kernel, text, paths, and
    ontology; only the migrate operation imports it."""
    for path in modules():
        name = relative(path)
        bad = migration_violations(name, path.read_text("utf-8"))
        assert not bad, f"{name}: {bad}"
