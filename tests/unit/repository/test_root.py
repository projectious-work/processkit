"""Repository root selection (cli journey 6; PK-CLI-039)."""

from __future__ import annotations

import pytest

from fakes import MemoryFS
from fakes.context import TOML, services
from processkit.core.repository.root import select_root

CATALOG = services().catalog


def tree() -> MemoryFS:
    fs = MemoryFS("/w/a/sub/deep")
    fs.put("/w/a/processkit.toml", TOML)
    fs.mkdir("/w/a/context")
    fs.put("/w/b/processkit.toml", TOML)
    fs.put("/w/parent/c/processkit.toml", TOML)
    fs.mkdir("/w/empty")
    return fs


def select(fs, cwd, flag=None, env=None, init=False):
    fs._cwd = cwd
    return select_root(fs, CATALOG, flag=flag, environment=env, for_init=init)


@pytest.mark.req("PK-CLI-008", "PK-CLI-011")
def test_order_flag_environment_discovery() -> None:
    fs = tree()
    assert select(fs, "/w/a/sub/deep").root == "/w/a"
    assert select(fs, "/w/a/sub/deep", flag="../../../b").root == "/w/b"
    assert select(fs, "/w/a/sub/deep", env="/w/b").root == "/w/b"
    assert select(fs, "/w/a/sub/deep", flag="/w/a", env="/w/b").root == "/w/a"


@pytest.mark.req("PK-CLI-009")
def test_never_selects_a_descendant() -> None:
    found = select(tree(), "/w/parent")
    assert found.root is None
    assert [d.code for d in found.diagnostics] == ["cli.root-not-found"]
    assert found.diagnostics[0].category == "environment"


@pytest.mark.req("PK-CLI-010", "PK-CLI-048")
def test_content_directory_is_normalized_to_its_root() -> None:
    fs = tree()
    found = select(fs, "/w/a", flag="context")
    assert found.root == "/w/a"
    assert [d.code for d in found.diagnostics] == ["cli.root-normalized"]
    assert found.diagnostics[0].severity == "info"
    other = select(fs, "/w/a", flag="sub")
    assert other.root is None
    assert [d.code for d in other.diagnostics] == ["cli.root-not-found"]
    assert select(fs, "/w", flag="nowhere").root is None


@pytest.mark.req("PK-CLI-008", "PK-CLI-038")
def test_init_uses_the_directory_as_is() -> None:
    fs = tree()
    assert select(fs, "/w/empty").root is None
    assert select(fs, "/w/empty", init=True).root == "/w/empty"
    assert select(fs, "/w/a/sub/deep", init=True).root == "/w/a"
    assert select(fs, "/w", flag="empty", init=True).root == "/w/empty"


@pytest.mark.req("PK-CLI-039")
def test_discovery_stops_at_a_filesystem_boundary() -> None:
    fs = tree()
    fs.devices["/w/a/sub"] = 2
    found = select(fs, "/w/a/sub/deep")
    assert found.root is None
    assert select(fs, "/w/a/sub/deep", flag="/w/a").root == "/w/a"
    assert select(fs, "/w/a/sub/deep", env="/w/a").root == "/w/a"


@pytest.mark.req("PK-CLI-010", "PK-CLI-027")
def test_od100_a_configuration_that_vanishes_during_selection() -> None:
    """OD-100: the ancestor's ``processkit.toml`` was seen, then cannot
    be read; the selection reports the root as not found, as for an
    absent file, instead of raising."""
    fs = tree()
    real = fs.read_bytes

    def gone(path, limit, **kwargs):
        if path.endswith("/processkit.toml"):
            raise FileNotFoundError(path)
        return real(path, limit, **kwargs)

    fs.read_bytes = gone
    found = select(fs, "/w/a", flag="context")
    assert found.root is None
    assert [d.code for d in found.diagnostics] == ["cli.root-not-found"]
