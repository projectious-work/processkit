"""Deletes in the write pipeline (PK1-P7 WP7-02; plan review finding
4): write before delete, the checks before each unlink, the cleanup of
emptied directories."""

from __future__ import annotations

import pytest

from fakes import FakeConfirmer, FakeGit, FakeInterrupt, MemoryFS
from fakes.context import services
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import exit_code, outcome
from processkit.core.ports import CONFIRMED, GitError
from processkit.core.writes.overlay import OverlayFS
from processkit.core.writes.pipeline import (
    CLIENT,
    SERVER,
    execute,
    present_only,
)
from processkit.core.writes.plan import build_plan, deletable

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
OLD = "context/decisions/DEC-1.md"
OLD2 = "context/skills/cat/tool/SKILL.md"
ASSET = "context/skills/cat/tool/assets/a.txt"
NEW = "context/decisions/dec-1.md"
NEW2 = "context/skills/tool/skill.json"


def setup():
    fs = MemoryFS("/repo")
    for path in (OLD, OLD2, ASSET, "context/logs/LOG-1.md"):
        fs.put(f"/repo/{path}", f"v0 {path}")
    return fs, FakeGit()


def plan_of(fs, contents=None, deletes=(OLD, OLD2, ASSET), **kwargs):
    if contents is None:
        contents = {NEW: b"v1 record", NEW2: b"{}"}
    kwargs.setdefault("cleanup", "context")
    kwargs.setdefault("protected", ("context/templates",))
    return build_plan(
        fs,
        operation="migrate",
        root="/repo",
        release="1.0.0",
        contents=contents,
        always_confirm=True,
        deletes=deletes,
        **kwargs,
    )


def run(fs, git, plan, interrupt=None, **kwargs):
    confirmer = kwargs.pop("confirmer", None) or FakeConfirmer()
    kwargs.setdefault("yes", True)
    done = execute(
        plan,
        fs=fs,
        git=git,
        catalog=S.catalog,
        confirmer=confirmer,
        interrupt=interrupt or FakeInterrupt(),
        **kwargs,
    )
    return done, confirmer


def codes(done):
    return [(d.code, d.file) for d in done.diagnostics]


def untouched(fs, *paths):
    return all(fs.files[f"/repo/{p}"] == f"v0 {p}".encode() for p in paths)


@pytest.mark.req("PK-MIG-013", "PK-STORE-057")
def test_plan_shape_with_deletes() -> None:
    fs, _ = setup()
    fs.put(f"/repo/{NEW2}", "{}")
    plan = plan_of(fs, {NEW: b"v1 record", NEW2: b"{}", OLD2: b"changed"})
    data = plan.to_json()
    S.schemas.validator(B + "cli/plan.schema.json").validate(data)
    check = S.schemas.validator(B + "file-change.schema.json")
    for entry in data["changes"]:
        check.validate(entry)
    assert [(c["path"], c["action"]) for c in data["changes"]] == [
        (OLD, "delete"),
        (NEW, "create"),
        (OLD2, "replace"),
        (ASSET, "delete"),
    ]
    first = data["changes"][0]
    assert first["digest_before"] == sha256_digest(f"v0 {OLD}".encode())
    assert first["digest_after"] is None
    bound = dict(plan.inputs)
    assert bound[OLD] == first["digest_before"] and NEW2 in bound
    assert data["confirmationRequired"] is True and plan.cleanup == "context"
    # Equal path and bytes: not listed, and not deleted either.
    same = plan_of(fs, {OLD: f"v0 {OLD}".encode()}, deletes=(OLD,))
    assert same.changes == [] and same.confirmation_required is False
    only = build_plan(
        fs,
        operation="migrate",
        root="/repo",
        release="1",
        contents={},
        deletes=(OLD,),
        cleanup="context",
    )
    assert only.confirmation_required is True


@pytest.mark.req("PK-MIG-013")
@pytest.mark.parametrize(
    "path",
    [
        "README.md",
        "context",
        "contextual/a.md",
        "context/../README.md",
        "/repo/context/a.md",
        "context/templates/processkit/DEC-1.md",
        "context/missing.md",
        "context/decisions",
        "context/link.md",
        "context/pipe",
    ],
)
def test_build_plan_refuses_other_deletes(path: str) -> None:
    fs, _ = setup()
    fs.put("/repo/README.md", "x")
    fs.put("/repo/contextual/a.md", "x")
    fs.put("/repo/context/templates/processkit/DEC-1.md", "x")
    fs.link("/repo/context/link.md", f"/repo/{OLD}")
    fs.special("/repo/context/pipe")
    with pytest.raises(ValueError):
        plan_of(fs, deletes=(path,))
    with pytest.raises(ValueError):
        plan_of(fs, deletes=(OLD,), cleanup=None)
    assert deletable(OLD, "context", ()) and not deletable(OLD, "", ())


@pytest.mark.req("PK-CLI-013", "PK-CLI-027", "PK-MIG-004")
@pytest.mark.parametrize("now", ["missing", "directory", "link"])
def test_v106_a_source_that_changed_kind_after_it_was_read_is_stale(
    now: str,
) -> None:
    """PK1-P8 verification round 1, V1-06: the caller read a source
    and binds its digest (``known``); before the plan is built a
    racing writer removes the file or its directory, or puts something
    else in its place. That is no defect of the caller: the plan is
    built with the digest that was read, and the run finds it stale
    and changes nothing."""
    fs, git = setup()
    known = {OLD: sha256_digest(f"v0 {OLD}".encode())}
    fs.remove(f"/repo/{OLD}")
    if now == "directory":
        fs.mkdir(f"/repo/{OLD}")
    elif now == "link":
        fs.link(f"/repo/{OLD}", "/repo/context/logs/LOG-1.md")
    plan = plan_of(fs, deletes=(OLD,), known=known)
    (change,) = [c for c in plan.changes if c.action == "delete"]
    assert (change.path, change.digest_before) == (OLD, known[OLD])
    assert dict(plan.inputs)[OLD] == known[OLD]
    done, _ = run(fs, git, plan)
    if now == "link":
        # The containment check comes first, as for every link.
        assert codes(done) == [("storage.symlink-escape", OLD)]
    else:
        assert exit_code(done.diagnostics) == 4
        assert ("cli.plan-stale", OLD) in codes(done)
    assert fs.written == [] and fs.removed == [] and done.changes == []
    # Without a digest that was read, such a delete stays a defect.
    with pytest.raises(ValueError):
        plan_of(fs, deletes=(OLD,))


@pytest.mark.req("PK-MIG-013")
def test_writes_then_deletes_then_removes_emptied_directories() -> None:
    fs, git = setup()
    fs.put("/repo/context/skills/other/keep.md", "keep")
    order: list[str] = []
    fs.before_write = lambda path: order.append(f"w {path[6:]}")
    fs.before_remove = lambda path: order.append(f"d {path[6:]}")
    done, confirmer = run(fs, git, plan_of(fs))
    assert done.diagnostics == []
    assert order == [f"w {NEW}", f"w {NEW2}", f"d {OLD}", f"d {OLD2}"] + [
        f"d {ASSET}"
    ]
    assert [c.path for c in done.changes] == sorted(
        c.path for c in done.changes
    )
    assert [c.action for c in done.changes].count("delete") == 3
    assert fs.removed_dirs == [
        "/repo/context/skills/cat/tool/assets",
        "/repo/context/skills/cat/tool",
        "/repo/context/skills/cat",
    ]
    for kept in ("context", "context/decisions", "context/skills/other"):
        assert f"/repo/{kept}" in fs.dirs
    assert untouched(fs, "context/logs/LOG-1.md")
    names = [path for path in fs.files if "tmp" in path or "bak" in path]
    assert names == [] and confirmer.presented[0][1] is False


@pytest.mark.req("PK-MIG-013")
def test_a_failed_write_deletes_nothing() -> None:
    fs, git = setup()
    fs.fail_write[f"/repo/{NEW2}"] = OSError("disk")
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("storage.write-failed", NEW2)]
    assert [c.path for c in done.changes] == [NEW]
    assert fs.removed == [] and fs.removed_dirs == []
    assert untouched(fs, OLD, OLD2, ASSET)
    code = exit_code(done.diagnostics)
    assert code == 3 and outcome(code, True) == "partial"


@pytest.mark.req("PK-MIG-004", "PK-STORE-056", "PK-CLI-036")
@pytest.mark.parametrize("state", ["unstaged", "staged", "untracked"])
def test_an_uncommitted_delete_target_refuses(state: str) -> None:
    fs, git = setup()
    getattr(git, state).add(OLD)
    git.untracked.add("notes.txt")
    git.unstaged.add("context/logs/LOG-1.md")
    for mode in ("none", SERVER):
        done, _ = run(fs, git, plan_of(fs), dry_run=mode)
        assert codes(done) == [("storage.target-not-committed", OLD)]
        assert done.diagnostics[0].severity == "error"
        assert exit_code(done.diagnostics) == 4
        assert fs.written == [] and fs.removed == [] and done.changes == []
    done, _ = run(fs, git, plan_of(fs), dry_run=CLIENT)
    assert codes(done) == [("storage.target-not-committed", OLD)]
    assert done.diagnostics[0].severity == "warning"
    assert fs.written == [] and fs.removed == []
    git2 = FakeGit()
    git2.untracked.add("notes.txt")
    git2.unstaged.add("context/logs/LOG-1.md")
    done, _ = run(fs, git2, plan_of(fs))
    assert done.diagnostics == [] and len(done.changes) == 5


@pytest.mark.req("PK-MIG-004")
def test_no_argument_skips_the_committed_check() -> None:
    import inspect

    names = set(inspect.signature(execute).parameters)
    assert names == {
        "plan",
        "fs",
        "git",
        "catalog",
        "confirmer",
        "interrupt",
        "dry_run",
        "yes",
        "checks",
    }
    fs, git = setup()
    git.fail_status = True
    done, _ = run(fs, git, plan_of(fs))
    assert {d.code for d in done.diagnostics} == {
        "storage.target-not-committed"
    }
    assert fs.written == [] and fs.removed == []


@pytest.mark.req("PK-CLI-013", "PK-CLI-035", "PK-MIG-004")
def test_a_source_edited_at_the_prompt_is_stale() -> None:
    fs, git = setup()
    confirmer = FakeConfirmer(CONFIRMED)
    confirmer.on_confirm = lambda: fs.put(f"/repo/{OLD2}", "edited")
    done, _ = run(fs, git, plan_of(fs), confirmer=confirmer, yes=False)
    assert codes(done) == [("cli.plan-stale", OLD2)]
    assert fs.written == [] and fs.removed == [] and done.changes == []
    assert fs.files[f"/repo/{OLD2}"] == b"edited"


@pytest.mark.req("PK-MIG-004", "PK-MIG-013")
def test_a_source_edited_after_the_first_write_is_not_deleted() -> None:
    fs, git = setup()
    fs.before_write = lambda path: (
        fs.put(f"/repo/{OLD2}", "edited") if path.endswith(NEW2) else None
    )
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("cli.plan-stale", OLD2)]
    assert [(c.path, c.action) for c in done.changes] == [
        (OLD, "delete"),
        (NEW, "create"),
        (NEW2, "create"),
    ]
    assert fs.removed == [f"/repo/{OLD}"] and fs.removed_dirs == []
    assert fs.files[f"/repo/{OLD2}"] == b"edited"
    assert untouched(fs, ASSET)


@pytest.mark.req("PK-MIG-004")
def test_a_source_that_became_dirty_or_a_link_is_not_deleted() -> None:
    fs, git = setup()
    seen: list[str] = []

    def dirty(paths) -> None:
        seen.append(",".join(paths or ()))
        if fs.written and paths == [OLD2]:
            git.staged.add(OLD2)

    git.on_status = dirty
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("storage.target-not-committed", OLD2)]
    assert fs.removed == [f"/repo/{OLD}"] and untouched(fs, OLD2, ASSET)
    assert seen[-2:] == [OLD, OLD2]
    fs, git = setup()

    def swap(path: str) -> None:
        if path.endswith(NEW2):
            data = fs.files.pop(f"/repo/{OLD}")
            fs.put("/repo/outside.md", data)
            fs.link(f"/repo/{OLD}", "/repo/outside.md")

    fs.before_write = swap
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("storage.symlink-escape", OLD)]
    assert fs.removed == [] and "/repo/outside.md" in fs.files
    fs, git = setup()
    fs.before_write = lambda path: (
        fs.remove(f"/repo/{OLD}") if path.endswith(NEW2) else None
    )
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("cli.plan-stale", OLD)] and fs.removed == []
    fs, git = setup()
    git.on_status = lambda paths: (
        (_ for _ in ()).throw(GitError("x")) if fs.written else None
    )
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("storage.target-not-committed", OLD)]
    assert fs.removed == []


@pytest.mark.req("PK-MIG-013", "PK-STORE-013")
def test_a_delete_behind_a_link_is_refused_before_any_write() -> None:
    fs, git = setup()
    fs.put("/outside/tool/SKILL.md", f"v0 {OLD2}")
    fs.put("/outside/tool/assets/a.txt", f"v0 {ASSET}")
    plan = plan_of(fs)
    for path in (f"/repo/{OLD2}", f"/repo/{ASSET}"):
        fs.remove(path)
    fs.dirs -= {d for d in fs.dirs if d.startswith("/repo/context/skills/cat")}
    fs.link("/repo/context/skills/cat", "/outside")
    done, _ = run(fs, git, plan)
    assert {d.code for d in done.diagnostics} == {"storage.symlink-escape"}
    assert fs.written == [] and fs.removed == []
    assert "/outside/tool/SKILL.md" in fs.files


@pytest.mark.req("PK-MIG-013")
def test_the_pipeline_refuses_a_delete_outside_the_prefix() -> None:
    fs, git = setup()
    plan = plan_of(fs)
    plan.cleanup = "context/skills"
    done, _ = run(fs, git, plan)
    assert [d.code for d in done.diagnostics] == ["cli.internal-error"]
    assert fs.written == [] and fs.removed == []
    assert exit_code(done.diagnostics) == 5


@pytest.mark.req("PK-MIG-013", "PK-CLI-027")
def test_a_failed_delete_stops_and_skips_the_cleanup() -> None:
    fs, git = setup()
    fs.fail_remove[f"/repo/{OLD2}"] = PermissionError("EACCES")
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [("storage.write-failed", OLD2)]
    assert [(c.path, c.action) for c in done.changes] == [
        (OLD, "delete"),
        (NEW, "create"),
        (NEW2, "create"),
    ]
    assert fs.removed_dirs == [] and untouched(fs, OLD2, ASSET)
    code = exit_code(done.diagnostics)
    assert code == 3 and outcome(code, True) == "partial"
    fs, git = setup()
    fs.fail_remove[f"/repo/{OLD2}"] = RuntimeError("boom")
    done, _ = run(fs, git, plan_of(fs))
    assert [d.code for d in done.diagnostics] == ["cli.internal-error"]
    assert len(done.changes) == 3


@pytest.mark.req("PK-CLI-029", "PK-MIG-013")
@pytest.mark.parametrize(("after", "kept"), [(2, 0), (3, 1)])
def test_interrupt_between_writes_and_deletes(after: int, kept: int) -> None:
    fs, git = setup()
    done, _ = run(fs, git, plan_of(fs), interrupt=FakeInterrupt(2, after=after))
    assert [d.code for d in done.diagnostics] == ["cli.interrupted"]
    assert sorted(c.path for c in done.changes if c.action == "create") == [
        NEW,
        NEW2,
    ]
    assert len(fs.removed) == kept and fs.removed_dirs == []
    assert exit_code(done.diagnostics, done.signal) == 130


@pytest.mark.req("PK-MIG-013")
def test_directories_with_other_entries_stay_silently() -> None:
    fs, git = setup()
    fs.put("/repo/context/skills/cat/tool/local-notes.txt", "untracked")
    git.untracked.add("context/skills/cat/tool/local-notes.txt")
    done, _ = run(fs, git, plan_of(fs))
    assert done.diagnostics == [] and len(done.changes) == 5
    assert fs.removed_dirs == ["/repo/context/skills/cat/tool/assets"]
    assert fs.files["/repo/context/skills/cat/tool/local-notes.txt"]
    # A directory that gains a file between the listing and the removal.
    fs, git = setup()
    real = fs.remove_dir

    def racing(path: str, **kwargs) -> None:
        if path.endswith("/tool"):
            fs.put(path + "/late.txt", "late")
        real(path, **kwargs)

    fs.remove_dir = racing
    done, _ = run(fs, git, plan_of(fs))
    assert done.diagnostics == []
    assert "/repo/context/skills/cat/tool/late.txt" in fs.files
    # An unexpected error on an empty directory is reported.
    fs, git = setup()

    def failing(path: str, **kwargs) -> None:
        raise PermissionError(path)

    fs.remove_dir = failing
    done, _ = run(fs, git, plan_of(fs))
    assert codes(done) == [
        ("storage.write-failed", "context/skills/cat/tool/assets")
    ]
    assert len(done.changes) == 5
    # A link in place of an emptied directory is left alone.
    fs, git = setup()
    fs.before_remove = lambda path: (
        (
            fs.dirs.discard("/repo/context/skills/cat/tool/assets"),
            fs.link("/repo/context/skills/cat/tool/assets", "/elsewhere"),
        )
        if path.endswith("a.txt")
        else None
    )
    done, _ = run(fs, git, plan_of(fs, deletes=(ASSET,), contents={}))
    assert "/repo/context/skills/cat/tool/assets" in fs.links
    assert fs.removed_dirs == []


def test_present_only_shows_the_plan_and_does_nothing_else() -> None:
    fs, _ = setup()
    confirmer = FakeConfirmer()
    plan = plan_of(fs)
    present_only(plan, confirmer, True)
    assert confirmer.presented == [(plan.to_json(), True)]
    assert confirmer.asked == 0 and fs.written == [] and fs.removed == []


def test_overlay_hides_deleted_sources() -> None:
    fs, _ = setup()
    overlay = OverlayFS(
        fs,
        {f"/repo/{NEW}": b"new", f"/repo/{OLD2}": b"kept"},
        hidden=(f"/repo/{OLD}", f"/repo/{OLD2}", f"/repo/{ASSET}"),
    )
    assert overlay.lstat(f"/repo/{OLD}") is None
    assert overlay.stat(f"/repo/{ASSET}") is None
    assert overlay.lstat(f"/repo/{OLD2}") is not None
    assert overlay.read_bytes(f"/repo/{OLD2}", 99) == b"kept"
    for read in (overlay.read_bytes, overlay.read_regular):
        with pytest.raises(OSError):
            read(f"/repo/{OLD}", 99)
    assert overlay.list_dir("/repo/context/decisions") == ["dec-1.md"]
    assert overlay.list_dir("/repo/context/skills/cat/tool") == [
        "SKILL.md",
        "assets",
    ]
    assert overlay.list_dir("/repo/context/skills/cat/tool/assets") == []
    for method in (overlay.remove_file, overlay.remove_dir):
        with pytest.raises(PermissionError):
            method(f"/repo/{OLD}")
    assert fs.files[f"/repo/{OLD}"]


@pytest.mark.req("PK-MIG-013", "PK-CLI-012")
def test_known_digests_are_bound_instead_of_a_second_read() -> None:
    """Verification round 1, F-02."""
    fs, git = setup()
    read = {
        OLD: sha256_digest(b"what the caller read"),
        OLD2: sha256_digest(f"v0 {OLD2}".encode()),
    }
    plan = plan_of(fs, {NEW: b"n", OLD2: f"v0 {OLD2}".encode()}, known=read)
    bound = dict(plan.inputs)
    assert bound[OLD] == read[OLD] and bound[OLD2] == read[OLD2]
    by_path = {c.path: c for c in plan.changes}
    assert by_path[OLD].digest_before == read[OLD] and OLD2 not in by_path
    done, _ = run(fs, git, plan)
    assert codes(done) == [("cli.plan-stale", OLD)]
    assert fs.written == [] and fs.removed == []
