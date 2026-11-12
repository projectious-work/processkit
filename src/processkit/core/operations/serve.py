"""Use cases behind a serving session: loading the served state and
running the tools, resources, and prompts of one request."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from processkit.core import paths
from processkit.core.config.project import ProjectConfig
from processkit.core.kernel.result import OperationResult
from processkit.core.operations import (
    briefing,
    get_context,
    get_item,
    health,
    list_items,
    ontology,
    resources,
    validate,
)
from processkit.core.operations.common import (
    Cancelled,
    check_cancelled,
    invalid_argument,
    result,
)
from processkit.core.operations.context import Context, read_project
from processkit.core.operations.disclosure import blocked_for_remote
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import (
    DIRECTORY,
    FAILED,
    PASSED,
    UNAVAILABLE,
    CheckOutcome,
    FileSystem,
    GitReader,
)
from processkit.core.serving import arguments, catalog
from processkit.core.serving.cache import ResultCache
from processkit.core.serving.session import RequestContext
from processkit.core.serving.snapshot import Loaded

_SKIPPED = CheckOutcome(UNAVAILABLE)


def load_state(base: Context, fs: FileSystem, git: GitReader) -> Loaded:
    """Load and validate the repository of ``base.root`` once.

    Errors of the working copy, the configuration, or the upstreams do
    not raise: they give a blocked state (baseline N-10)."""
    root = base.root
    assert root is not None
    ctx = base.for_request(
        fs=fs,
        git=git,
        project=ProjectConfig(),
        project_bytes=None,
        config_diagnostics=[],
        request=None,
    )
    catalog = ctx.catalog
    found = fs.stat(root)
    if found is None or found.kind != DIRECTORY:
        made = catalog.make("cli.root-not-found", directory=root)
        return _blocked(made, working_copy=CheckOutcome(FAILED, made.code))
    top = git.toplevel(root)
    if top is None or fs.real_path(top) != root:
        made = catalog.make("storage.not-a-working-copy", root=root)
        return _blocked(made, working_copy=CheckOutcome(FAILED, made.code))
    if fs.lstat(paths.join(root, "processkit.toml")) is None:
        made = catalog.make("cli.root-not-found", directory=root)
        return _blocked(made, configuration=CheckOutcome(FAILED, made.code))
    usable = read_project(ctx)
    errors = [d for d in ctx.diagnostics if d.is_error]
    if not usable or errors:
        return Loaded(
            snapshot=None,
            blocking=tuple(ctx.diagnostics),
            configuration=CheckOutcome(FAILED, errors[0].code),
            lock=_SKIPPED,
            upstreams=_SKIPPED,
        )
    notices = tuple(ctx.diagnostics)
    opened = open_snapshot(ctx)
    # The lock and the upstream copies are judged by the same
    # resolution that serves them (baseline N-02): an outdated or
    # invalid lock fails the check ``lock`` while reads keep serving.
    lock = opened.lock
    upstreams = opened.fetched if lock.outcome == PASSED else _SKIPPED
    return Loaded(
        snapshot=opened.snapshot,
        blocking=tuple(opened.diagnostics),
        project=ctx.project,
        project_bytes=ctx.project_bytes,
        notices=notices,
        lock=lock,
        upstreams=upstreams,
    )


def _blocked(made, **outcomes: CheckOutcome) -> Loaded:
    checks = {
        "working_copy": CheckOutcome(PASSED),
        "configuration": _SKIPPED,
        "lock": _SKIPPED,
        "upstreams": _SKIPPED,
    }
    if "working_copy" in outcomes:
        checks["configuration"] = _SKIPPED
    checks.update(outcomes)
    return Loaded(snapshot=None, blocking=(made,), **checks)


TOOLS = ("get_context", "list", "get", "explain", "validate", "ontology")
COMMANDS = {
    "get_context": get_context.COMMAND,
    "list": list_items.COMMAND,
    "get": get_item.GET,
    "explain": get_item.DESCRIBE,
    "validate": validate.COMMAND,
    "ontology": "api-resources",
}


def _tuple(value: Any) -> tuple[str, ...] | None:
    return None if value is None else tuple(value)


def run_tool(ctx: Context, tool: str, given: Mapping[str, Any]):
    """Map checked tool arguments to the one operation of the tool."""
    arg = given.get
    if tool == "get_context":
        return get_context.run(
            ctx,
            get_context.ContextRequest(
                arg("task"),
                _tuple(arg("profiles")),
                _tuple(arg("paths")),
                _tuple(arg("kinds")),
                arg("level"),
                arg("excluded"),
                exact=True,
            ),
        )
    if tool == "list":
        return list_items.run(
            ctx,
            list_items.ListRequest(
                given["kind"],
                arg("selector"),
                arg("namespace"),
                arg("limit"),
                arg("cursor"),
                arg("excluded"),
                exact=True,
            ),
        )
    if tool in ("get", "explain"):
        request = get_item.GetRequest(
            given["kind"],
            given["name"],
            arg("namespace"),
            arg("level"),
            arg("section"),
            exact=True,
        )
        if tool == "get":
            return get_item.get(ctx, request)
        return get_item.describe(ctx, request)
    if tool == "validate":
        draft = given["content"].encode("utf-8", "surrogatepass")
        return validate.run(
            ctx,
            validate.ValidateRequest(
                kind=given["kind"], draft=draft, exact=True
            ),
        )
    if arg("concept") is None:
        return ontology.api_resources(ctx)
    return ontology.explain(ctx, given["concept"], exact=True)


class ServingBackend:
    """The use cases of a serving session over one base context."""

    tools = TOOLS

    def __init__(self, base: Context, schemas: Mapping[str, Any]) -> None:
        self._base = base
        self._schemas = schemas

    def use_schemas(self, schemas: Mapping[str, Any]) -> None:
        """Set the published input schema of each tool."""
        self._schemas = schemas

    def load(self, fs: FileSystem, git: GitReader) -> Loaded:
        return load_state(self._base, fs, git)

    def unsettled(self) -> Loaded:
        """The state of a request whose load never settled: blocked,
        with a diagnostic that asks to repeat the request."""
        made = self._base.catalog.make(
            "mcp-context-serving.working-copy-changing", root=self._base.root
        )
        return Loaded(
            snapshot=None,
            blocking=(made,),
            working_copy=_SKIPPED,
            configuration=_SKIPPED,
            lock=_SKIPPED,
            upstreams=_SKIPPED,
        )

    def context(
        self, rc: RequestContext, cache: ResultCache | None = None
    ) -> Context:
        """The context of one request: nothing is shared with another
        request but release data and the snapshot (PK-MCP-041)."""
        state = rc.state
        ctx = self._base.for_request(
            fs=state.fs,
            git=state.git,
            project=state.loaded.project,
            project_bytes=state.loaded.project_bytes,
            interrupt=rc.interrupt,
            request=rc,
            cache=cache,
            correlation_id=rc.correlation_id,
        )
        ctx.diagnostics.extend(state.loaded.notices)
        return ctx

    def call(
        self, rc: RequestContext, cache: ResultCache, tool: str, arguments: Any
    ) -> OperationResult:
        ctx = self.context(rc, cache)
        command = COMMANDS[tool]
        try:
            check_cancelled(ctx)
            return self._call(ctx, rc, tool, command, arguments)
        except Cancelled:
            # The scheduler already answered or dropped this request.
            made = ctx.catalog.make(
                "cli.interrupted", signal=rc.interrupt.requested()
            )
            return OperationResult(
                command=command, diagnostics=(made,), root=ctx.root
            )
        except Exception as error:  # noqa: BLE001 - a defect inside a tool
            made = ctx.catalog.make(
                "cli.internal-error", kind=type(error).__name__
            )
            ctx.log("error", "cli.internal-error", type(error).__name__)
            return OperationResult(
                command=command, diagnostics=(made,), root=ctx.root
            )

    def _call(
        self, ctx: Context, rc: RequestContext, tool: str, command: str, given
    ) -> OperationResult:
        loaded = rc.state.loaded
        if loaded.working_copy.outcome != PASSED:
            return OperationResult(
                command=command,
                diagnostics=tuple(
                    loaded.blocking
                    if rc.local
                    else blocked_for_remote(loaded.blocking, ctx.catalog)
                ),
                root=ctx.root,
            )
        try:
            arguments.check(tool, given, self._schemas[tool])
        except arguments.ArgumentError as error:
            return result(
                ctx,
                command,
                diagnostics=[
                    invalid_argument(ctx, error.argument, error.reason)
                ],
                snapshot=rc.state.snapshot,
            )
        return run_tool(ctx, tool, given)

    def briefing(self, rc: RequestContext) -> str:
        return briefing.run(self.context(rc))

    def health(self, rc: RequestContext) -> dict[str, Any]:
        return health.run(self.context(rc))

    def resources_list(self, rc: RequestContext, cursor: Any):
        return resources.list_resources(self.context(rc), cursor)

    def resource_read(self, rc: RequestContext, uri: Any) -> str:
        ctx = self.context(rc)
        if uri == catalog.HEALTH_URI:
            return health.text(ctx)
        return resources.read_resource(ctx, uri)

    def prompts_list(self, rc: RequestContext, cursor: Any):
        return resources.list_prompts(self.context(rc), cursor)

    def prompt_get(self, rc: RequestContext, name: Any):
        return resources.get_prompt(self.context(rc), name)
