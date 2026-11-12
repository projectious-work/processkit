"""The bound of the principal views and their release (security
verification round 2, W-02; PK-ACC-033, PK-MCP-040, PK-MCP-041)."""

from __future__ import annotations

import gc
import tracemalloc

import pytest

from fakes import MemoryFS, repos
from fakes import access as fixture
from fakes.access import Shared, grant, rule
from fakes.context import Serving
from processkit.core.operations.context import Context
from processkit.core.ports import Principal
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.serving.cache import MAX_VIEW_ITEMS, MAX_VIEWS, ViewCache

SETS = 40
BOUND = 8


def many_access_sets() -> MemoryFS:
    """Forty Standards and forty principals with distinct grants."""
    docs = [repos.container("company")]
    for index in range(SETS):
        labels = {"team": f"t{index % SETS}"}
        docs.append(repos.standard(f"std-{index:02d}", "company", labels))
    for index in range(SETS):
        selector = f"team notin (t{index})"
        docs.append(
            fixture.access_role(
                f"role-{index}", rule(["Standard"], selector=selector)
            )
        )
        docs.append(
            grant(
                f"grant-{index}",
                ("Group", f"g{index}"),
                f"role-{index}",
                "root",
            )
        )
    return repos.repo(*docs)


def person(index: int) -> Principal:
    return Principal(f"p{index}", (f"g{index}",), "oidc")


def live(kind: type) -> int:
    gc.collect()
    return sum(1 for found in gc.get_objects() if isinstance(found, kind))


@pytest.mark.req("PK-ACC-033", "PK-MCP-040", "PK-MCP-041")
def test_w_02_views_are_bounded_and_released() -> None:
    """Five times as many distinct access sets as the cache keeps, in
    rotation: the number of live views stays at the bound, evicted
    views and their requests are released, and memory plateaus."""
    shared = Shared(many_access_sets())
    views = shared.session.views = ViewCache(BOUND)
    digests = set()
    names = {}

    def round_() -> None:
        for index in range(SETS):
            rc = shared.request(person(index))
            digests.add(rc.access.digest)
            done = shared.session.call(rc, "list", {"kind": "Standard"})
            found = [row["ref"]["name"] for row in done.data["items"]]
            # Never an error and never another access set's view.
            assert found and f"std-{index:02d}" not in found
            assert names.setdefault(index, found) == found
            assert len(views) <= BOUND
        shared.audit.records.clear()

    round_()
    assert len(digests) == SETS
    assert len(views) == BOUND
    # The whole state, and one snapshot per kept view.
    assert live(Snapshot) == BOUND + 1
    assert live(Context) <= 1
    items = live(Item)
    builds = views.builds
    tracemalloc.start()
    try:
        round_()
        gc.collect()
        second, _ = tracemalloc.get_traced_memory()
        for _ in range(3):
            round_()
        gc.collect()
        fifth, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    # Every request of an evicted access set builds its view again.
    assert views.builds == builds + 4 * SETS
    assert live(Snapshot) == BOUND + 1
    assert live(Item) == items
    assert live(Context) <= 1
    # Three more rounds add no memory (a tolerance for allocator
    # noise; one leaked view is far above it).
    assert fifth <= second + 256 * 1024, (second, fifth)


@pytest.mark.req("PK-ACC-033", "PK-MCP-040")
def test_w_02_the_bounds_of_the_view_cache() -> None:
    assert (MAX_VIEWS, MAX_VIEW_ITEMS) == (64, 200_000)

    class View:
        def __init__(self, size: int) -> None:
            self.items = [None] * size

    cache = ViewCache(max_entries=3, max_items=10)
    for name in "abc":
        cache.put((1, name), View(3))
    assert (len(cache), cache.items) == (3, 9)
    # The item bound: the view used least recently goes.
    assert cache.get((1, "a")) is not None
    cache.put((1, "d"), View(3))
    assert cache.get((1, "b")) is None
    assert (len(cache), cache.items) == (3, 9)
    cache.put((1, "e"), View(7))
    assert cache.get((1, "e")) is not None
    assert (len(cache), cache.items) == (2, 10)
    # A view above the item bound is not kept; the others stay.
    cache.put((1, "f"), View(11))
    assert cache.get((1, "f")) is None
    assert (len(cache), cache.items) == (2, 10)
    # Replacing a view counts it once.
    cache.put((1, "e"), View(2))
    assert cache.items == 5
    # Views of another served state are dropped.
    cache.put((2, "a"), View(1))
    cache.retain(2)
    assert (len(cache), cache.items) == (1, 1)
    cache.retain(3)
    assert (len(cache), cache.items) == (0, 0)


@pytest.mark.req("PK-MCP-041")
def test_w_02_views_of_an_earlier_state_are_dropped() -> None:
    fs = many_access_sets()
    shared = Shared(fs)
    for index in range(5):
        shared.call(person(index), "list", kind="Standard")
    assert len(shared.session.views) == 5
    repos.add(fs, repos.standard("later", "company", {"team": "none"}))
    shared.call(person(0), "list", kind="Standard")
    assert len(shared.session.views) == 1
    assert live(Snapshot) == 2


@pytest.mark.req("PK-MCP-041")
def test_w_02_a_remembered_read_error_keeps_no_request_alive() -> None:
    """The cause of W-02: the serving file system remembered an
    ``OSError`` and raised the same object for every later caller,
    so its traceback collected the frames of every request."""
    serving = Serving(repos.repo(repos.standard("only")))
    state = serving.manager.current()
    missing = "/repo/context/nothing-here.json"

    def read() -> OSError:
        try:
            state.fs.read_bytes(missing, 10)
        except OSError as error:
            return error
        raise AssertionError("the file exists")

    first, second = read(), read()
    assert first is not second
    assert type(first) is type(second) and first.args == second.args
    kept = state.fs._memo[("read_bytes", missing, 10)][1]
    assert kept is not first and kept.__traceback__ is None
