"""The write pipeline through fakes (WP-12)."""

from __future__ import annotations

import pytest

from fakes import (
    AtomicReplaceError,
    FakeConfirmer,
    FakeGit,
    FakeInterrupt,
    MemoryFS,
)
from fakes.context import services
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import exit_code, outcome
from processkit.core.ports import CONFIRMED, DECLINED, REQUIRED
from processkit.core.writes import gitignore
from processkit.core.writes.pipeline import CLIENT, SERVER, execute
from processkit.core.writes.plan import build_plan

S = services()
B = "https://schemas.projectious.work/processkit/v1/"


def setup(existing=("a.json",)):
    fs = MemoryFS("/repo")
    for name in existing:
        fs.put(f"/repo/{name}", "old")
    return fs, FakeGit()


def plan_of(fs, contents=None, **kwargs):
    contents = contents or {"a.json": b"new", "b/c.json": b"made"}
    return build_plan(
        fs,
        operation="format",
        root="/repo",
        release="1.0.0",
        contents=contents,
        **kwargs,
    )


def run(fs, git, plan, answer=REQUIRED, interrupt=None, **kwargs):
    confirmer = kwargs.pop("confirmer", None) or FakeConfirmer(answer)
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
    return [(d.code, d.severity) for d in done.diagnostics]


@pytest.mark.req("PK-CLI-012", "PK-STORE-057")
def test_plan_shape_and_order() -> None:
    fs, _ = setup(("a.json", "same.json"))
    fs.put("/repo/same.json", "same")
    plan = plan_of(
        fs, {"b/c.json": b"made", "a.json": b"new", "same.json": b"same"}
    )
    data = plan.to_json()
    S.schemas.validator(B + "cli/plan.schema.json").validate(data)
    change = S.schemas.validator(B + "file-change.schema.json")
    for entry in data["changes"]:
        change.validate(entry)
    assert [c["path"] for c in data["changes"]] == ["a.json", "b/c.json"]
    assert [c["action"] for c in data["changes"]] == ["replace", "create"]
    assert data["changes"][0]["digest_before"] == sha256_digest(b"old")
    assert data["changes"][1]["digest_before"] is None
    assert [i["path"] for i in data["inputs"]] == [
        "a.json",
        "b/c.json",
        "same.json",
    ]
    assert data["confirmationRequired"] is True
    only_new = plan_of(fs, {"n.json": b"x"})
    assert only_new.confirmation_required is False
    assert plan_of(
        fs, {"n.json": b"x"}, always_confirm=True
    ).confirmation_required
    assert (
        plan_of(fs, {"same.json": b"same"}, always_confirm=True).changes == []
    )


@pytest.mark.req("PK-CLI-014", "PK-CLI-033", "PK-CLI-034")
def test_confirmation_required_declined_given() -> None:
    for answer, code in (
        (REQUIRED, "cli.confirmation-required"),
        (DECLINED, "cli.confirmation-declined"),
    ):
        fs, git = setup()
        done, confirmer = run(fs, git, plan_of(fs), answer)
        assert codes(done) == [(code, "error")] and done.changes == []
        assert fs.written == [] and confirmer.asked == 1
        assert exit_code(done.diagnostics) == 4
    fs, git = setup()
    done, confirmer = run(fs, git, plan_of(fs), CONFIRMED)
    assert [c.path for c in done.changes] == ["a.json", "b/c.json"]
    assert fs.files["/repo/a.json"] == b"new" and done.diagnostics == []
    assert confirmer.presented[0][1] is False
    fs, git = setup()
    done, confirmer = run(fs, git, plan_of(fs), yes=True)
    assert len(done.changes) == 2 and confirmer.asked == 0
    fs, git = setup(())
    done, confirmer = run(fs, git, plan_of(fs, {"n.json": b"x"}))
    assert len(done.changes) == 1 and confirmer.asked == 0


@pytest.mark.req("PK-STORE-056", "PK-CLI-036", "PK-CLI-052")
@pytest.mark.parametrize(
    "state", ["unstaged", "staged", "untracked", "ignored"]
)
def test_committed_target_check(state: str) -> None:
    fs, git = setup()
    getattr(git, state).add("a.json")
    git.unstaged.add("notes.txt")
    done, confirmer = run(fs, git, plan_of(fs), yes=True)
    assert codes(done) == [("storage.target-not-committed", "error")]
    assert done.diagnostics[0].next_action == "commit-or-stash"
    assert exit_code(done.diagnostics) == 4 and fs.written == []
    done, _ = run(fs, git, plan_of(fs), yes=True, dry_run=CLIENT)
    assert codes(done) == [("storage.target-not-committed", "warning")]
    assert exit_code(done.diagnostics) == 0 and fs.written == []
    done, confirmer = run(fs, git, plan_of(fs), yes=True, dry_run=SERVER)
    assert codes(done) == [("storage.target-not-committed", "error")]
    assert fs.written == [] and confirmer.presented[0][1] is True


@pytest.mark.req("PK-STORE-056", "PK-CLI-052")
def test_other_dirty_files_do_not_count_and_server_stops() -> None:
    fs, git = setup()
    git.unstaged.add("notes.txt")
    git.untracked.add("b/c.json")
    ran = []
    done, confirmer = run(
        fs, git, plan_of(fs), dry_run=SERVER, checks=lambda: ran.append(1) or []
    )
    assert done.diagnostics == [] and fs.written == [] and ran == [1]
    assert confirmer.asked == 0
    done, _ = run(
        fs, git, plan_of(fs), dry_run=CLIENT, checks=lambda: ran.append(2)
    )
    assert ran == [1] and fs.written == []
    failing = [
        S.catalog.make("ontology.unknown-field", file="a.json", field="x")
    ]
    done, _ = run(fs, git, plan_of(fs), yes=True, checks=lambda: failing)
    assert fs.written == [] and exit_code(done.diagnostics) == 1


@pytest.mark.req("PK-CLI-013", "PK-CLI-035")
def test_stale_plan_after_confirmation() -> None:
    fs, git = setup()
    confirmer = FakeConfirmer(CONFIRMED)
    confirmer.on_confirm = lambda: fs.put("/repo/a.json", "edited")
    done, _ = run(fs, git, plan_of(fs), confirmer=confirmer)
    assert codes(done) == [("cli.plan-stale", "error")]
    assert fs.written == [] and fs.files["/repo/a.json"] == b"edited"
    assert done.diagnostics[0].next_action == "rerun"
    fs, git = setup()
    plan = plan_of(fs, inputs={"input.json": None})
    fs.put("/repo/input.json", "appeared")
    done, _ = run(fs, git, plan, yes=True)
    assert [d.file for d in done.diagnostics] == ["input.json"]


@pytest.mark.req("PK-STORE-057", "PK-STORE-059", "PK-OUT-006")
def test_partial_failure_reports_changed_files() -> None:
    for error, code in (
        (OSError("disk"), "storage.write-failed"),
        (AtomicReplaceError("x"), "storage.atomic-replace-failed"),
    ):
        fs, git = setup()
        fs.fail_write["/repo/b/c.json"] = error
        done, _ = run(fs, git, plan_of(fs), yes=True)
        assert codes(done) == [(code, "error")]
        assert [c.path for c in done.changes] == ["a.json"]
        code_number = exit_code(done.diagnostics)
        assert code_number == 3 and outcome(code_number, True) == "partial"


@pytest.mark.req("PK-CLI-029")
@pytest.mark.parametrize(("signal", "code"), [(2, 130), (15, 143)])
def test_interrupt_between_writes(signal: int, code: int) -> None:
    fs, git = setup()
    done, _ = run(
        fs, git, plan_of(fs), yes=True, interrupt=FakeInterrupt(signal, after=1)
    )
    assert codes(done) == [("cli.interrupted", "error")]
    assert [c.path for c in done.changes] == ["a.json"]
    assert exit_code(done.diagnostics, done.signal) == code
    assert "/repo/b/c.json" not in fs.files


@pytest.mark.req("PK-STORE-013")
def test_link_target_is_refused() -> None:
    fs, git = setup(())
    fs.put("/repo/real.json", "old")
    fs.link("/repo/a.json", "/repo/real.json")
    done, _ = run(fs, git, plan_of(fs, {"a.json": b"new"}), yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.files["/repo/real.json"] == b"old" and fs.written == []


@pytest.mark.req("PK-CLI-015", "PK-CLI-037")
def test_gitignore_block() -> None:
    block = gitignore.BLOCK
    assert gitignore.with_block(None) == block
    assert block == (
        b"# BEGIN processkit (managed block; do not edit)\n/.processkit/\n"
        b"# END processkit\n"
    )
    assert gitignore.with_block(b"*.pyc\nbuild/") == b"*.pyc\nbuild/\n" + block
    once = gitignore.with_block(b"*.pyc\n")
    assert once == b"*.pyc\n" + block and gitignore.with_block(once) == once
    edited = b"a\n" + block.replace(b"/.processkit/", b"/old/") + b"z\n"
    assert gitignore.with_block(edited) == b"a\n" + block + b"z\n"
    assert gitignore.with_block(b"") == block


@pytest.mark.req("PK-STORE-056", "PK-CLI-036")
def test_unknown_git_state_refuses_every_existing_target() -> None:
    fs, git = setup()
    git.fail_status = True
    done, _ = run(fs, git, plan_of(fs), yes=True)
    assert codes(done) == [("storage.target-not-committed", "error")]
    assert done.diagnostics[0].file == "a.json" and fs.written == []
    done, _ = run(fs, git, plan_of(fs), yes=True, dry_run=CLIENT)
    assert codes(done) == [("storage.target-not-committed", "warning")]
    fs, git = setup(())
    git.fail_status = True
    done, _ = run(fs, git, plan_of(fs, {"n.json": b"x"}), yes=True)
    assert done.diagnostics == [] and fs.written == ["/repo/n.json"]


@pytest.mark.req("PK-STORE-013", "PK-STORE-001", "PK-STORE-044")
def test_targets_behind_a_link_or_in_a_nested_repository_are_refused() -> None:
    fs, git = setup(())
    fs.mkdir("/outside")
    fs.link("/repo/b", "/outside")
    done, _ = run(fs, git, plan_of(fs, {"b/c.json": b"x"}), yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.written == []
    fs, git = setup(())
    fs.put("/repo/v/.git", "gitdir: x")
    done, _ = run(fs, git, plan_of(fs, {"v/c.json": b"x"}), yes=True)
    assert codes(done) == [("storage.undeclared-path", "error")]
    assert fs.written == []
    fs, git = setup(())
    fs.link("/repo/context", "/outside")
    plan = plan_of(fs, {"n.json": b"x"}, directories=("context",))
    done, _ = run(fs, git, plan, yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.written == []


@pytest.mark.req("PK-OUT-001", "PK-CLI-027")
def test_a_defect_while_writing_keeps_the_change_report() -> None:
    fs, git = setup()
    fs.fail_write["/repo/b/c.json"] = RuntimeError("boom")
    done, _ = run(fs, git, plan_of(fs), yes=True)
    assert codes(done) == [("cli.internal-error", "error")]
    assert [c.path for c in done.changes] == ["a.json"]


@pytest.mark.req("PK-STORE-013", "PK-CLI-013", "PK-CLI-035")
def test_containment_is_checked_again_after_confirmation() -> None:
    for swap in (
        lambda fs: fs.link("/repo/b", "/outside"),
        lambda fs: fs.put("/repo/b/.git", "gitdir: x"),
    ):
        fs, git = setup()
        fs.mkdir("/outside")
        confirmer = FakeConfirmer(CONFIRMED)
        confirmer.on_confirm = lambda fs=fs, swap=swap: swap(fs)
        done, _ = run(fs, git, plan_of(fs), confirmer=confirmer)
        assert len(done.diagnostics) == 1 and done.diagnostics[0].is_error
        assert done.diagnostics[0].code in (
            "storage.symlink-escape",
            "storage.undeclared-path",
        )
        assert fs.written == [] and done.changes == []
    fs, git = setup()
    fs.mkdir("/outside")
    fs.before_write = lambda path: (
        fs.link("/repo/b", "/outside") if path.endswith("a.json") else None
    )
    done, _ = run(fs, git, plan_of(fs), yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.written == ["/repo/a.json"]
    assert [c.path for c in done.changes] == ["a.json"]


# -- PK1-P8 FU-01: the ancestor race of the PK1-P2 closure --------------


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-CLI-013")
def test_fu01_every_change_names_the_root_to_the_port() -> None:
    fs, git = setup(("a.json", "old/sub/gone.json"))
    plan = plan_of(
        fs,
        {"a.json": b"new", "b/c.json": b"made"},
        directories=("made",),
        deletes=("old/sub/gone.json",),
        cleanup="old",
    )
    done, _ = run(fs, git, plan, yes=True)
    assert done.diagnostics == []
    assert fs.written and fs.removed and fs.removed_dirs and fs.made_dirs
    assert fs.unrooted == []


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-CLI-013")
def test_fu01_an_ancestor_swapped_before_the_write_is_not_followed() -> None:
    fs, git = setup(("a.json",))
    fs.mkdir("/repo/b/c")
    fs.mkdir("/outside/c")

    def swap(path: str) -> None:
        if path.endswith("d.json"):
            fs.dirs.discard("/repo/b/c")
            fs.dirs.discard("/repo/b")
            fs.link("/repo/b", "/outside")

    fs.before_write = swap
    done, _ = run(
        fs, git, plan_of(fs, {"a.json": b"new", "b/c/d.json": b"x"}), yes=True
    )
    assert codes(done) == [("storage.write-failed", "error")]
    assert done.diagnostics[0].file == "b/c/d.json"
    assert fs.written == ["/repo/a.json"]
    assert [c.path for c in done.changes] == ["a.json"]
    assert "/outside/c/d.json" not in fs.files


@pytest.mark.req("PK-STORE-013", "PK-CLI-035")
def test_fu01_a_link_met_while_creating_directories_keeps_its_code() -> None:
    """Before the walk, ``make_dirs`` followed the link and the check
    after it reported ``storage.symlink-escape``; the code stays."""
    fs, git = setup(())
    fs.mkdir("/outside")
    real = fs.make_dirs

    def racing(path: str, **kwargs) -> None:
        fs.link("/repo/b", "/outside")
        real(path, **kwargs)

    fs.make_dirs = racing
    done, _ = run(fs, git, plan_of(fs, {"b/c.json": b"x"}), yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.written == [] and done.changes == []
    fs, git = setup(())
    fs.mkdir("/outside")
    real_two = fs.make_dirs

    def racing_two(path: str, **kwargs) -> None:
        fs.link("/repo/made", "/outside")
        real_two(path, **kwargs)

    fs.make_dirs = racing_two
    plan = plan_of(fs, {"n.json": b"x"}, directories=("made/deep",))
    done, _ = run(fs, git, plan, yes=True)
    assert codes(done) == [("storage.symlink-escape", "error")]
    assert fs.written == [] and done.changes == []
