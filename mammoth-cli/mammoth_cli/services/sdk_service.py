"""SDK-backed implementation of :class:`~mammoth_cli.services.protocol.MammothService`.

Wraps exactly one :class:`mammoth.client.MammothClient` built from a resolved
authentication context. All Mammoth network access goes through this public
SDK client; this module never imports a transport library and never touches
a private (``_``-prefixed) SDK member.

The SDK's methods are coroutines, because its other caller is a server that
must keep serving while a request is in flight. A CLI has nobody to yield to,
so this is the one place that runs them: every SDK call goes through
:meth:`SdkMammothService._run`, and the command layer above stays ordinary
synchronous code.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import inspect
import json
import os
import re
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from types import TracebackType
from typing import Any, NoReturn

from mammoth import __version__ as sdk_version
from mammoth.exceptions import MammothAPIError, MammothColumnError

from mammoth_cli.context.resolver import ResolvedAuth
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENTS,
    CODE_INVALID_INPUT,
    CODE_MISSING_ARGUMENT,
    CODE_RESOURCE_NOT_FOUND,
    CODE_SDK_SYMBOL_UNRESOLVED,
    EXIT_NOT_FOUND,
    EXIT_USAGE,
    CliError,
    missing_project_error,
)
from mammoth_cli.output.progress import spinner
from mammoth_cli.runtime import (
    dryrun,
    embedded,
    etag_store,
    idempotency_servers,
    parents,
    trace,
    view_dataset_cache,
)
from mammoth_cli.runtime.dryrun import DryRunStop
from mammoth_cli.runtime.embed_pool import sdk_takes_default_headers
from mammoth_cli.services.coerce import InvalidArgumentValue, coerce_arguments
from mammoth_cli.services.conditions import CONDITION_KWARG, compile_condition
from mammoth_cli.services.dispatch import resolve_sdk_method
from mammoth_cli.services.mapping import map_sdk_exception, with_dashboard_scope
from mammoth_cli.services.missing_view import TRASH_LIST_SYMBOL, explain_missing_view
from mammoth_cli.services.read_memo import ReadMemo

#: Largest ``limit`` the projects route accepts (``4GENR007`` above it).
_PROJECT_MISS = re.compile(r"^Project (ID \d+|'.*') not found\.")
_PROJECT_PAGE_SIZE = 100

#: The view metadata read whose answer, when made ahead of a write, builds the write's View.
_DATAVIEW_GET = "mammoth.api.dataviews.DataviewsAPI.get"

#: Verbatim message every project-scoped SDK sub-client's ``_proj()`` raises
#: when ``project_id`` is unset (identical across every ``mammoth/api/*.py``
#: call site). Matched by exact text, not by ``sdk_symbol``, so ``call()``
#: reports ``project_required`` for any project-scoped method, not only the
#: ones a hand-kept list happens to name.
_PROJECT_ID_UNSET = "project_id must be set on the client using client.set_project_id()"

#: View methods that take another view, mapped to (the view argument, its parent dataset argument).
#: ``call_view`` hydrates each into a rich View, taking the parent from the input or from the
#: cache of earlier reads; a method listed here gets both.
FOREIGN_VIEW_PARAMS: dict[str, tuple[str, str]] = {
    "join": ("foreign_view", "foreign_dataset_id"),
    "lookup": ("lookup_view_id", "lookup_dataset_id"),
}


_TOKEN_POSITION = re.compile(r"Unrecognized token at position (\d+)")


def _unrecognized_expression_token(message: str, expression: Any) -> str:
    """Return the unresolved name the SDK expression parser stopped at.

    The parser reports only a position; the name runs from there to the next
    operator or parenthesis. Falls back to the whole expression.
    """
    match = _TOKEN_POSITION.search(message)
    if not match or not isinstance(expression, str):
        return str(expression)
    tail = expression[int(match.group(1)) :]
    token = re.split(r"[-+*/%(),]", tail, maxsplit=1)[0].strip()
    return token or expression


def _loop_running_here() -> bool:
    """Whether the calling thread is already inside a running event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def _shares(runtime: Any) -> bool:
    """Whether this call may send through ``runtime``'s client: it exists, is open, SDK is safe."""
    return runtime is not None and bool(runtime.shares_safely)


AGENT_RUN_ENV = "MAMMOTH_AGENT_RUN"
AGENT_RUN_HEADER = "X-Mammoth-Agent-Run"


def _signature_misfit(method: Any, kwargs: dict[str, Any]) -> str | None:
    """Why ``kwargs`` do not bind to ``method``'s signature, or ``None`` when they do.

    Tells a call made with the wrong fields apart from a ``TypeError`` raised
    by a fault inside the SDK, which must not be reported as bad input.
    """
    try:
        inspect.signature(method).bind(**kwargs)
    except TypeError as exc:
        return str(exc)
    except ValueError:
        return None
    return None


#: Reads of one ``call_many`` in flight at once; the rest wait their turn.
_CALL_MANY_LIMIT = 8


async def _settle_all(works: list[Any]) -> list[Any]:
    """Await every piece of work together; each result is its value or the exception it raised."""
    turn = asyncio.Semaphore(_CALL_MANY_LIMIT)

    async def settle(work: Any) -> Any:
        async with turn:
            try:
                return await work if inspect.isawaitable(work) else work
            except Exception as exc:
                return exc

    return list(await asyncio.gather(*(settle(work) for work in works)))


def add_columns_to_view(view: Any, columns: list[dict[str, str]]) -> None:
    """Make ``view`` know the ``{COLUMN, TYPE, INTERNAL_NAME}`` columns a built task would add.

    A batch builds each step before any is sent, so a later step must see the columns an
    earlier one creates. Only the in-memory View changes; nothing is written.
    """
    for column in columns:
        name, internal = column["COLUMN"], column["INTERNAL_NAME"]
        view.columns[name] = internal
        view.column_types[name] = column["TYPE"]
        if name not in view.display_names:
            view.display_names.append(name)


class SdkMammothService:
    """Production :class:`~mammoth_cli.services.protocol.MammothService`."""

    def __init__(
        self,
        auth: ResolvedAuth,
        *,
        timeout: float | None = None,
        job_timeout: float | None = None,
        pipeline_timeout: float | None = None,
        project_id: int | None = None,
        profile: str | None = None,
        progress: bool = False,
    ) -> None:
        """Build the service from resolved authentication.

        Args:
            auth: Resolved API key, secret, workspace id, and base url.
            timeout: Optional per-request timeout override, in seconds.
            job_timeout: Optional job-wait timeout override, in seconds; bound
                on the client so async job waits honor it.
            pipeline_timeout: Optional pipeline-readiness timeout override, in
                seconds; bound on the client so pipeline waits honor it.
            project_id: Active project id to bind on the client, so SDK methods
                that read the client's project context (rather than taking an
                explicit ``project_id`` argument) resolve to it.
            profile: Resolved, non-secret credential profile used to render
                recovery commands without falling back to mutable defaults.
            progress: Whether to show a stderr spinner while a call is in
                flight. Set from the resolved output policy; false for machine
                output, ``--no-progress``, non-terminals, and CI.
        """
        self._progress = progress
        self._profile = profile
        #: Reads made ahead of a write (see :mod:`mammoth_cli.services.read_memo`).
        self.memo = ReadMemo()
        #: ``--dry-run`` hook (:mod:`mammoth_cli.runtime.dryrun`): called with
        #: the resolved symbol and arguments right before each SDK call.
        self.gate: Callable[..., None] | None = None
        self._project_id = project_id
        self._workspace_id = auth.workspace_id
        kwargs: dict[str, Any] = {}
        if timeout is not None:
            # Preserve fractional per-request timeouts; truncating 0.5 to 0
            # disables the intended request budget in requests/urllib3.
            kwargs["timeout"] = timeout
        if job_timeout is not None:
            kwargs["job_timeout"] = job_timeout
        if pipeline_timeout is not None:
            kwargs["pipeline_timeout"] = pipeline_timeout
        credential: dict[str, Any] = (
            {"token_provider": auth.token_provider, "workspace_id": auth.workspace_id}
            if auth.token_provider is not None
            else (
                # The resolver may already know the token's workspace: a hint saves the SDK
                # asking for it again.
                {"api_token": auth.api_token, "workspace_id": auth.workspace_id}
                if auth.api_token is not None
                else {
                    "api_key": auth.api_key,
                    "api_secret": auth.api_secret,
                    "workspace_id": auth.workspace_id,
                }
            )
        )
        from mammoth.client import MammothClient

        # Names the command running now; re-read before each call (see _tag_invocation).
        self._user_agent = trace.user_agent()
        # A host-owned loop and pool (``embed.invoke(runtime=...)``), used only when the
        # SDK keeps per-client headers off a shared client; else this call has its own.
        call = embedded.current()
        self._runtime = call.runtime if call is not None and _shares(call.runtime) else None
        if call is not None and call.no_retry:
            # A benchmark counts a gateway error as what it is (mammothsdk#431).
            kwargs["retry_gateway_errors"] = False
        extra_headers: dict[str, str] = dict(auth.headers or {})
        # An embedded call takes the run from ``ExplicitLogin.headers``: this
        # process's environment is shared by every user the host serves.
        run_id = "" if embedded.active() else os.environ.get(AGENT_RUN_ENV, "").strip()
        if run_id:
            # A leg of a durable agent run names its run, so the server can
            # refuse the run's own resume and extend.
            extra_headers[AGENT_RUN_HEADER] = run_id
        shared: dict[str, Any] = {}
        if self._runtime is not None:
            shared["http_client"] = self._runtime.http_client
        if sdk_takes_default_headers():
            # Forwarded headers (Cookie) replace the credential headers; they live on this
            # client's own requests, never on a pool other clients may share.
            shared["default_headers"] = extra_headers
        if auth.host_endpoint:
            # An embedding host's own address (in-cluster, or a loopback test server).
            shared["api_root"] = auth.api_root
            shared["allow_insecure_loopback_http"] = True
        self._client = MammothClient(
            **credential,
            base_url=auth.base_url,
            user_agent=self._user_agent,
            **shared,
            **kwargs,
        )
        # Which dataset holds a view survives the process (see view_dataset_cache).
        self._client.dataview_dataset_store = view_dataset_cache.store_for(auth, profile)
        # Bodies of ETag'd reads outlive this client: on disk for a command, in the host's
        # runtime for an embedded call. Otherwise the SDK keeps them for this client only.
        etags = etag_store.cache_for(auth, profile, self._runtime)
        if etags is not None:
            self._client.etag_cache = etags
        # Whether this server replays keyed writes, as an earlier command learned it.
        idempotency_servers.recall(self._client.base_url)
        self._default_job_timeout = self._client.job_timeout
        self._default_pipeline_timeout = self._client.pipeline_timeout
        # One loop for the process, not one per call: the client's connection
        # pool lives on the loop that opened it. A shared runtime owns its own.
        self._loop = asyncio.new_event_loop() if self._runtime is None else None
        # One loop serves every call; threads (view data profile fans out) take turns.
        self._loop_lock = threading.RLock()
        self._closed = False
        try:
            if "default_headers" not in shared:
                # An SDK without ``default_headers``: after construction, since the
                # client sets its credential headers in ``__init__``. Never shared.
                self._client.session.headers.update(extra_headers)
            if project_id is not None:
                self._client.set_project_id(project_id)
        except BaseException:
            if self._loop is not None:
                self._loop.close()
            raise

    def bind_timeouts(self, *, job_timeout: float | None, pipeline_timeout: float | None) -> None:
        """Set the job and pipeline waits for the next opener of this shared service.

        ``None`` is the SDK default, as at construction.
        """
        self._client.job_timeout = self._default_job_timeout if job_timeout is None else job_timeout
        self._client.pipeline_timeout = (
            self._default_pipeline_timeout if pipeline_timeout is None else pipeline_timeout
        )

    def pipeline_wait(self) -> float:
        """The longest this command may wait for a pipeline, in seconds.

        Returns:
            The ``--pipeline-timeout`` the command was given, else the SDK default.
        """
        return float(self._client.pipeline_timeout)

    def _run(self, work: Any) -> Any:
        """Run one SDK coroutine to completion and hand back its result.

        A stand-in client that answers directly is passed straight through:
        this seam is where the CLI swaps the SDK out, and what it swaps in is
        not obliged to be a coroutine.
        """
        if not inspect.isawaitable(work):
            return work
        self._tag_invocation()
        if self._runtime is not None:
            # The host's loop runs it; this thread only waits, so no helper thread is needed.
            return self._runtime.run(work)
        if _loop_running_here():
            # An async caller (the agent eval harness) already runs a loop on this
            # thread, and a thread runs one loop at a time: run ours on a helper.
            # The helper runs in a copy of this context, so it sees this command's trace
            # and embedded call as a pool thread otherwise would not.
            with ThreadPoolExecutor(max_workers=1) as helper:
                return helper.submit(copy_context().run, self._run_on_own_loop, work).result()
        return self._run_on_own_loop(work)

    def _tag_invocation(self) -> None:
        """Name the command running now in the ``User-Agent`` of the requests that follow.

        One service serves every line of a ``mammoth run`` (runtime.shared), so the
        command it was built for is not always the one calling it. The header is
        replaced only when the invocation changed since the last call.
        """
        agent = trace.user_agent()
        if agent == self._user_agent:
            return
        self._user_agent = agent
        header = {"User-Agent": f"{agent} mammoth-io/{sdk_version}"}
        add = getattr(self._client, "add_default_headers", None)
        if add is not None:
            add(header)
        else:
            # An SDK before ``add_default_headers`` never shares its session.
            self._client.session.headers.update(header)

    def _run_on_own_loop(self, work: Any) -> Any:
        """Run ``work`` on the service's loop; threads take turns."""
        assert self._loop is not None  # noqa: S101 -- a service on a runtime never gets here
        with self._loop_lock:
            return self._loop.run_until_complete(work)

    def call(self, sdk_symbol: str, /, **kwargs: Any) -> Any:
        """Resolve and invoke the public SDK method named by ``sdk_symbol``.

        Args:
            sdk_symbol: The dotted symbol naming the backing public SDK method.
            **kwargs: Keyword arguments forwarded to the method.

        Returns:
            The raw SDK return value.

        Raises:
            CliError: ``sdk_symbol_unresolved`` when no public method matches;
                ``invalid_arguments`` when the supplied fields do not fit the
                method signature; otherwise the mapped SDK exception.
        """
        found, answer = self.memo.lookup(sdk_symbol, kwargs)
        if found:
            return answer
        method, kwargs = self._prepare_call(sdk_symbol, kwargs)
        try:
            with spinner(self._progress):
                return self._run(method(**kwargs))
        except Exception as exc:
            if self._forget_stale_resolutions(exc) and dryrun.is_get_symbol(sdk_symbol):
                # A remembered view -> dataset answer was wrong: ask the server once more.
                # Only a GET read is replayed: a write may have done part of its work before
                # the 404 (add a step, then poll), and sending it twice could do it twice.
                try:
                    with spinner(self._progress):
                        return self._run(method(**kwargs))
                except Exception as again:
                    self._raise_mapped(again, sdk_symbol, method, kwargs)
            self._raise_mapped(exc, sdk_symbol, method, kwargs)

    def _forget_stale_resolutions(self, exc: Exception) -> bool:
        """Drop the view -> dataset answers this client took from disk after a 404.

        True when there were any to drop, so the call is worth one more try; False when the
        404 cannot come from a stale answer (none was used) or the error is something else.
        """
        if not (isinstance(exc, MammothAPIError) and exc.status_code == 404):
            return False
        pipeline = self._client.pipeline
        # An older SDK has no store: nothing was read from disk, so nothing is stale.
        stored = getattr(pipeline, "stored_dataview_resolutions", None)
        forget = getattr(pipeline, "forget_dataview_dataset", None)
        if stored is None or forget is None:
            return False
        stale = stored()
        for dataview_id in stale:
            forget(dataview_id)
        return bool(stale)

    def _prepare_call(self, sdk_symbol: str, kwargs: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
        """The SDK method for ``sdk_symbol`` and its coerced keyword arguments."""
        method = resolve_sdk_method(self._client, sdk_symbol)
        kwargs = self._coerce_call_arguments(method, kwargs)
        if self.gate is not None:
            self.gate(sdk_symbol, kwargs)
        return method, kwargs

    def _raise_mapped(
        self, exc: Exception, sdk_symbol: str, method: Any, kwargs: dict[str, Any]
    ) -> NoReturn:
        """Raise the stable ``CliError`` for a failed SDK call."""
        if isinstance(exc, TypeError):
            reason = _signature_misfit(method, kwargs)
            if reason is None:
                # The arguments fit; this TypeError is a fault inside the call.
                raise map_sdk_exception(
                    exc,
                    profile=self._profile,
                    project_id=self._project_id,
                    workspace_id=self._workspace_id,
                ) from exc
            raise CliError(
                code=CODE_INVALID_ARGUMENTS,
                message=f"The supplied fields do not fit '{sdk_symbol}'.",
                exit_status=EXIT_USAGE,
                hint="Check the command schema with 'mammoth schema get'.",
                details={"reason": reason},
            ) from exc
        if isinstance(exc, ValueError):
            # Every project-scoped SDK sub-client raises this exact message
            # when ``project_id`` is unset (23 call sites across mammoth/api/
            # *.py); catching it by text, rather than special-casing each
            # sdk_symbol ahead of time, covers all of them at once instead of
            # needing a new allowlist entry for every command group that
            # reaches ``_proj()``.
            if str(exc) == _PROJECT_ID_UNSET:
                raise missing_project_error() from exc
            # ``ViewsResource.get`` and the view-scoped API methods reach the
            # same project-wide parent discovery as ``call_view``; a miss must
            # read as not_found here too, not "operation failed unexpectedly".
            miss = self._discovery_miss_error(exc, kwargs.get("view_id", kwargs.get("dataview_id")))
            if miss is None:
                miss = self._project_miss_error(exc, kwargs.get("project"))
            if miss is not None:
                raise miss from exc
            raise map_sdk_exception(
                exc,
                profile=self._profile,
                project_id=self._project_id,
                workspace_id=self._workspace_id,
            ) from exc
        mapped = map_sdk_exception(
            exc,
            profile=self._profile,
            project_id=self._project_id,
            workspace_id=self._workspace_id,
            non_member_project_id=self._non_member_project(exc, kwargs),
        )
        raise self._trashed_view_error(sdk_symbol, mapped, kwargs) from exc

    def _trashed_view_error(
        self, sdk_symbol: str, error: CliError, kwargs: dict[str, Any]
    ) -> CliError:
        """A view-scoped 404 whose view is in the trash says so; any other error is kept.

        Only a hit replaces the error: a 404 on a sub-resource of a live view (an export,
        a task) must not read as a missing view.
        """
        view_id = kwargs.get("dataview_id", kwargs.get("view_id"))
        if error.code != CODE_RESOURCE_NOT_FOUND or sdk_symbol == TRASH_LIST_SYMBOL:
            return error
        project = kwargs.get("project_id") or self._client.project_id
        explained = explain_missing_view(self.call, project, view_id, error)
        return explained if (explained.details or {}).get("in_trash") else error

    def call_many(self, calls: Sequence[tuple[str, dict[str, Any]]]) -> list[Any]:
        """Run independent reads at once on the one loop; one result per call, in order.

        Threads cannot overlap here (they take turns on the loop), so a list of reads
        run one by one costs the sum of their round trips. Here they all wait together.
        A result is the SDK return value, or the ``CliError`` that call would have
        raised; one failing never stops the others.
        """
        started = [self._start_call(symbol, kwargs) for symbol, kwargs in calls]
        live = [slot for slot in started if not isinstance(slot, CliError)]
        with spinner(self._progress):
            settled = iter(self._run(_settle_all([slot[3] for slot in live])))
        return [
            slot if isinstance(slot, CliError) else self._call_result(slot, next(settled))
            for slot in started
        ]

    def _start_call(
        self, sdk_symbol: str, kwargs: dict[str, Any]
    ) -> CliError | tuple[str, Any, dict[str, Any], Any]:
        """Begin one call: its ``(symbol, method, kwargs, work)``, or the error that stopped it."""
        try:
            method, kwargs = self._prepare_call(sdk_symbol, kwargs)
        except CliError as error:
            return error
        try:
            return sdk_symbol, method, kwargs, method(**kwargs)
        except Exception as exc:
            return self._mapped(exc, sdk_symbol, method, kwargs)

    def _call_result(self, slot: tuple[str, Any, dict[str, Any], Any], settled: Any) -> Any:
        """A started call's value, or its mapped ``CliError`` when it failed."""
        if not isinstance(settled, Exception):
            return settled
        return self._mapped(settled, slot[0], slot[1], slot[2])

    def _mapped(
        self, exc: Exception, sdk_symbol: str, method: Any, kwargs: dict[str, Any]
    ) -> CliError:
        """The ``CliError`` :meth:`_raise_mapped` raises for ``exc``, returned instead."""
        try:
            self._raise_mapped(exc, sdk_symbol, method, kwargs)
        except CliError as error:
            return error
        raise AssertionError("_raise_mapped always raises")  # pragma: no cover

    def _non_member_project(self, exc: Exception, kwargs: dict[str, Any]) -> int | None:
        """The project a 403 was aimed at when the caller is not a member of it.

        The API's 403 does not say why; the member-only project list does. One
        extra read, made only on this error path, so the agent can tell a user
        they are not in the project instead of "access denied".
        """
        if not (isinstance(exc, MammothAPIError) and exc.status_code == 403):
            return None
        if exc.details.get("gateway_reply"):
            # The edge blocked the request (not Mammoth), so there is no membership to check.
            return None
        project_id = kwargs.get("project_id") or self._project_id
        if not isinstance(project_id, int):
            return None
        try:
            members = self._run(self._client.projects.list_all())
        except MammothAPIError:
            return None
        return None if any(p.get("id") == project_id for p in members) else project_id

    def _project_miss_error(self, exc: ValueError, project: Any) -> CliError | None:
        """Map ``ProjectsAPI.get``'s "Project ... not found" ValueError to not_found.

        The SDK searches the listing and names every visible project in its
        message; the envelope keeps only the id that was asked for.
        """
        text = str(exc)
        if not _PROJECT_MISS.match(text):
            return None
        return CliError(
            code=CODE_RESOURCE_NOT_FOUND,
            message=f"Project {project} was not found in workspace {self._workspace_id}.",
            exit_status=EXIT_NOT_FOUND,
            hint="List the projects you can see and use one of those ids.",
            details={"project_id": project, "workspace_id": self._workspace_id},
            recovery_commands=["mammoth project list"],
        )

    def _discovery_miss_error(self, exc: ValueError, view_id: Any) -> CliError | None:
        """Map the SDK's bare "not found in any dataset" ValueError to not_found.

        Returns None when ``exc`` is some other ValueError so the caller can
        apply the generic mapping.
        """
        if "not found in any dataset" not in str(exc):
            return None
        project = self._client.project_id
        miss = CliError(
            code=CODE_RESOURCE_NOT_FOUND,
            message=(
                f"View {view_id} was not found in any dataset of project {project}; "
                "parent discovery walked every visible dataset and folder."
            ),
            exit_status=EXIT_NOT_FOUND,
            hint=(
                "Check the project (views live in exactly one project) and pass the "
                "exact parent DATASET_ID from 'view list DATASET_ID' or a dataset "
                "read; do not rely on discovery for large projects."
            ),
            details={"view_id": view_id, "project_id": project, "reason": str(exc)},
            recovery_commands=[
                f"mammoth dataset list --project {project}",
                "mammoth dataset find NAME_SUBSTRING",
            ],
        )
        return explain_missing_view(self.call, project, view_id, miss)

    @staticmethod
    def _coerce_call_arguments(method: Any, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Coerce generic-``call`` kwargs to the method's annotated types.

        The rich ``View`` path coerces JSON-shaped input into the dataclasses,
        enums, and pydantic models the SDK expects; the generic ``call`` path
        used by every non-View command must do the same, or a command whose SDK
        method takes a pydantic model (``automation create``, ``client-app
        update``, ``external-key create``) crashes on the raw dict.

        A value that does not fit its model is refused here, before the dry-run
        gate and any confirmation, as ``invalid_input`` naming each faulty field.

        Coercion is otherwise best-effort: a method whose annotations cannot be resolved
        (for example an API module that imports its types only under
        ``TYPE_CHECKING`` and names one this module's namespace does not carry)
        falls back to the raw kwargs, so currently-working commands are never
        broken by a resolution failure. A genuinely bad value still surfaces as
        the SDK's own ``TypeError``/validation error at call time.

        Args:
            method: The resolved bound SDK method about to be invoked.
            kwargs: The raw JSON-shaped keyword arguments.

        Returns:
            The coerced kwargs, or the original kwargs if coercion is not
            possible for this method.
        """
        try:
            return coerce_arguments(method, kwargs)
        except InvalidArgumentValue as exc:
            raise CliError(
                code=CODE_INVALID_INPUT,
                message=f"The input is not valid: {exc}.",
                exit_status=EXIT_USAGE,
                hint="Fix the listed fields in --input and send it again.",
                details={"problems": exc.problems},
            ) from exc
        except Exception:
            return kwargs

    def wait_if_job(self, response: Any, *, dashboard_url: str | None = None) -> Any:
        """Wait for a recognized job response using the client's configured timeout.

        ``dashboard_url`` names a published dashboard's URL slug: jobs those
        routes dispatch are readable only through the URL-scoped job route
        (``GET /jobs/{id}`` answers ``4PERM002`` and used to fail the command
        although the job succeeded), so the wait observes ``job_by_url``.
        """
        try:
            with spinner(self._progress):
                if dashboard_url is None:
                    return self._run(self._client.wait_if_job(response))
                dashboards = self._client.dashboards
                return self._run(
                    self._client.wait_if_job(
                        response,
                        fetch=lambda job_id, _remaining: dashboards.job_by_url(
                            dashboard_url, job_id
                        ),
                    )
                )
        except Exception as exc:
            mapped = map_sdk_exception(exc)
            if dashboard_url is not None:
                mapped = with_dashboard_scope(mapped, dashboard_url)
            raise mapped from exc

    def call_view(
        self,
        view_id: int,
        method: str,
        /,
        dataset_id: int | None = None,
        build_only: bool = False,
        added_columns: list[dict[str, str]] | None = None,
        **kwargs: Any,
    ) -> Any:
        """Resolve a View and invoke one of its public methods (or a property).

        Args:
            view_id: The dataview id to resolve into a View.
            method: The public View method or property name.
            dataset_id: Optional verified parent dataset for the target view.
                When supplied, metadata is fetched from that exact parent
                endpoint rather than using a workspace-wide parent search.
            build_only: Run the method's validation and build the task without
                sending it (``View.build_only``): a transform answers
                ``{"status": "validated", "task_spec": ...}``. Nothing is
                written, so the dry-run gate is not consulted.
            added_columns: ``{COLUMN, TYPE, INTERNAL_NAME}`` columns to add to the
                View before the method runs (see :func:`add_columns_to_view`).
            **kwargs: Keyword arguments forwarded to the method; a ``condition``
                spec is compiled to an SDK condition object first.

        Returns:
            The raw return value, or the property value for a non-callable
            attribute such as ``is_draft_mode``.

        Raises:
            CliError: ``sdk_symbol_unresolved`` when the View has no such public
                member; ``invalid_arguments`` when the fields do not fit the
                method; ``invalid_condition`` for a bad condition spec;
                otherwise the mapped SDK exception.
        """
        if self._client.project_id is None:
            raise missing_project_error()
        # The checks ahead of a write read the view's metadata already; build the View from
        # that read rather than fetching the same record again.
        metadata = (
            self.memo.lookup(_DATAVIEW_GET, {"dataset_id": dataset_id, "dataview_id": view_id})[1]
            if dataset_id is not None
            else None
        )
        # A write is about to change what the reads made ahead of it saw.
        self.memo.clear()
        try:
            with spinner(self._progress):
                # A supplied parent is part of the resource identity. Calling
                # get_view would discard it and re-enter the legacy resolver,
                # potentially probing an unrelated parent and returning a
                # misleading 403.
                if dataset_id is not None and isinstance(metadata, dict):
                    from mammoth.view import View

                    view = View(self._client, metadata, dataset_id)
                elif dataset_id is None:
                    view = self._run(self._client.get_view(view_id))
                else:
                    view = self._run(self._client.views.get(view_id, dataset_id=dataset_id))
        except ValueError as exc:
            # The SDK's project-wide parent discovery reports a miss as a bare
            # ValueError. Name it, and hand back the reads that settle it,
            # instead of flattening it into "operation failed unexpectedly".
            miss = self._discovery_miss_error(exc, view_id)
            if miss is None:
                raise map_sdk_exception(exc) from exc
            raise miss from exc
        except Exception as exc:
            raise map_sdk_exception(exc) from exc
        if dataset_id is None:
            # The read just paid for parent discovery; keep the answer so the
            # next command on this view (a transform, an export) needs no
            # ``dataset_id`` and no second walk.
            discovered = getattr(view, "dataset_id", None)
            if isinstance(discovered, int):
                parents.remember(self._profile, self._workspace_id, {view_id: discovered})
        if method.startswith("_"):
            raise self._view_member_error(view_id, method)
        add_columns_to_view(view, added_columns or [])
        attribute = getattr(view, method, None)
        # Typed export conveniences live on ``view.export`` rather than on
        # ``View`` itself.  Keep the public call seam single and scoped while
        # allowing reviewed command handlers to invoke those helpers without
        # reaching into private SDK state.
        if attribute is None and not method.startswith("_"):
            export = getattr(view, "export", None)
            attribute = getattr(export, method, None)
        if attribute is None:
            raise self._view_member_error(view_id, method)
        if not callable(attribute):
            return attribute
        # Join/lookup resolve foreign display names against the foreign view's
        # own metadata. Hydrate integer references into rich Views before the
        # SDK builders run, using the exact foreign parent when supplied.
        try:
            foreign_params = FOREIGN_VIEW_PARAMS.get(method)
            if foreign_params is not None:
                kwargs = self._hydrate_foreign_view(
                    kwargs, view_kwarg=foreign_params[0], parent_kwarg=foreign_params[1]
                )
        except CliError:
            raise
        except Exception as exc:
            raise map_sdk_exception(exc) from exc
        self._reject_internal_column_inputs(view, method, kwargs)
        try:
            kwargs = coerce_arguments(attribute, kwargs)
        except (ValueError, TypeError) as exc:
            raise CliError(
                code=CODE_INVALID_ARGUMENTS,
                message=f"The supplied fields do not fit View.{method}.",
                exit_status=EXIT_USAGE,
                hint="Check the command schema with 'mammoth schema get'.",
                details={"reason": str(exc)},
            ) from exc
        if kwargs.get(CONDITION_KWARG) is not None:
            kwargs[CONDITION_KWARG] = compile_condition(kwargs[CONDITION_KWARG])
        gate = None if build_only else self.gate
        if gate is not None:
            scope = {"view_id": view_id, "dataset_id": getattr(view, "dataset_id", None)}
            if method != "math":
                gate(method, kwargs, **scope)
        try:
            if gate is not None and method == "math":
                # The SDK validates the expression while building the task,
                # before its one network call. Build without sending (the
                # public ``View.build_only``), so a dry run rejects exactly
                # what a real run would, then stop at the gate.
                with view.build_only():
                    self._run(attribute(**kwargs))
                gate(method, kwargs, **scope)
            with spinner(self._progress):
                if build_only:
                    with view.build_only():
                        return self._run(attribute(**kwargs))
                return self._run(attribute(**kwargs))
        except DryRunStop:
            raise
        except MammothColumnError as exc:
            # Column validation happens while building the task, before the
            # SDK can POST. Preserve a useful agent-facing error envelope
            # rather than flattening it into a generic API error.
            available = sorted(getattr(view, "columns", {}) or {})
            column = (getattr(exc, "details", None) or {}).get("column_name") or str(exc)
            raise self.column_input_error(str(column), available) from exc
        except ValueError as exc:
            if method == "math" and "Unrecognized token" in str(exc):
                available = sorted(getattr(view, "columns", {}) or {})
                raise self.column_input_error(
                    _unrecognized_expression_token(str(exc), kwargs.get("expression")),
                    available,
                    scope="expression",
                ) from exc
            raise CliError(
                code=CODE_INVALID_ARGUMENTS,
                message=f"The supplied fields do not fit View.{method}.",
                exit_status=EXIT_USAGE,
                hint="Check the command schema with 'mammoth schema get'.",
                details={"reason": str(exc)},
            ) from exc
        except TypeError as exc:
            reason = _signature_misfit(attribute, kwargs)
            if reason is None:
                raise map_sdk_exception(exc) from exc
            raise CliError(
                code=CODE_INVALID_ARGUMENTS,
                message=f"The supplied fields do not fit View.{method}.",
                exit_status=EXIT_USAGE,
                hint="Check the command schema with 'mammoth schema get'.",
                details={"reason": reason},
            ) from exc
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def _hydrate_foreign_view(
        self,
        kwargs: dict[str, Any],
        *,
        view_kwarg: str,
        parent_kwarg: str,
    ) -> dict[str, Any]:
        """Resolve an integer foreign view reference to a scoped rich View.

        Integer references historically skipped foreign metadata, forcing
        internal column ids and allowing an unscoped lookup. CLI column inputs
        are display names, so metadata must be fetched before the mutation.
        """
        value = kwargs.get(view_kwarg)
        # Also accept a structured reference when callers compose service calls
        # directly; the ordinary CLI shape remains id + *_dataset_id.
        if isinstance(value, dict):
            raw_view_id = value.get("view_id", value.get("dataview_id", value.get("id")))
            if raw_view_id is None:
                return kwargs
            kwargs = dict(kwargs)
            kwargs[view_kwarg] = int(raw_view_id)
            if kwargs.get(parent_kwarg) is None and value.get("dataset_id") is not None:
                kwargs[parent_kwarg] = int(value["dataset_id"])
            value = kwargs[view_kwarg]
        if not isinstance(value, int) or isinstance(value, bool):
            return kwargs
        parent = kwargs.get(parent_kwarg)
        if parent is None:
            # The CLI remembers each view's parent dataset from any earlier read; an
            # explicit id above always wins, the cache only fills the gap.
            parent = parents.lookup(self._profile, self._workspace_id, value)
        if parent is None:
            # Resolving the foreign view without its parent would re-enter the
            # SDK's project-wide browse-and-probe discovery before a mutation,
            # the same path the target view is already protected from.
            raise CliError(
                code=CODE_MISSING_ARGUMENT,
                message=(
                    f"View {value} (input '{view_kwarg}', the other view this step reads) has no "
                    f"known dataset, so its columns cannot be matched by display name. "
                    f"'{parent_kwarg}' is missing and the CLI has not read view {value} before: "
                    "project-wide parent discovery is only performed for reads."
                ),
                exit_status=EXIT_USAGE,
                hint=(
                    f"Add '{parent_kwarg}' to --input with the dataset that owns view {value}, "
                    f"or run 'mammoth view get {value}' once (a read finds its dataset and the "
                    "CLI remembers it), then run this command again."
                ),
                details={view_kwarg: value, "missing_field": parent_kwarg},
                recovery_commands=[f"mammoth view get {value}"],
            )
        foreign = self._run(self._client.views.get(value, dataset_id=int(parent)))
        hydrated = dict(kwargs)
        hydrated[view_kwarg] = foreign
        return hydrated

    @staticmethod
    def _reject_internal_column_inputs(view: Any, method: str, kwargs: dict[str, Any]) -> None:
        """Reject backend column ids at the CLI boundary.

        The SDK intentionally remains backwards-compatible with internal
        names.  Agent-facing CLI inputs are stricter: all source references
        must be display names, while output aliases remain ordinary strings.
        This check runs after metadata hydration and before any task POST.
        """
        local_columns = getattr(view, "columns", {}) or {}
        local_internal = {value for value in local_columns.values() if isinstance(value, str)}
        local_display = set(local_columns)
        local_types = getattr(view, "column_types", {}) or {}

        def check(value: Any, *, scope: str, columns: dict[str, str], display: set[str]) -> None:
            internal = {item for item in columns.values() if isinstance(item, str)}
            if isinstance(value, str):
                # Exact standalone names only; do not rewrite or mutate
                # expressions, and do not flag a display name that happens to
                # equal an internal name.
                if value in internal and value not in display:
                    raise SdkMammothService.column_input_error(
                        value, sorted(display), internal=True, scope=scope
                    )
                if value not in display and value not in internal:
                    raise SdkMammothService.column_input_error(value, sorted(display), scope=scope)
                return
            if isinstance(value, list):
                for index, item in enumerate(value):
                    check(item, scope=f"{scope}[{index}]", columns=columns, display=display)

        # Plain local references shared by the transform mixins.
        for name in (
            "column",
            "source",
            "start",
            "end",
            "existing_column",
            "columns",
            "sources",
            "group_by",
            "partition_by",
        ):
            if name in kwargs:
                check(kwargs[name], scope=name, columns=local_columns, display=local_display)

        # Internal-dataset exports use a source -> destination mapping. Only
        # the source keys identify existing view columns; destination names are
        # user-authored output labels and must remain untouched.
        column_mapping = kwargs.get("column_mapping")
        if isinstance(column_mapping, dict):
            for source_name in column_mapping:
                check(
                    source_name,
                    scope="column_mapping",
                    columns=local_columns,
                    display=local_display,
                )

        expression = kwargs.get("expression")
        if isinstance(expression, str):
            # Match the same longest-name/boundary convention as the SDK's
            # expression parser. This handles spaces, quotes and Unicode
            # display names without substring replacement or false positives
            # where an internal id is merely part of a longer display name.
            names = sorted(local_display | local_internal, key=len, reverse=True)
            pos = 0
            while pos < len(expression):
                matched = next(
                    (
                        name
                        for name in names
                        if expression.startswith(name, pos)
                        and (
                            pos + len(name) == len(expression)
                            or not (
                                expression[pos + len(name)].isalnum()
                                or expression[pos + len(name)] == "_"
                            )
                        )
                    ),
                    None,
                )
                if matched is not None:
                    if matched in local_internal and matched not in local_display:
                        raise SdkMammothService.column_input_error(
                            matched,
                            sorted(local_display),
                            internal=True,
                            scope="expression",
                        )
                    pos += len(matched)
                else:
                    pos += 1

        condition = kwargs.get(CONDITION_KWARG)

        def check_condition(spec: Any) -> None:
            if not isinstance(spec, dict):
                return
            if "column" in spec:
                check(
                    spec["column"],
                    scope="condition.column",
                    columns=local_columns,
                    display=local_display,
                )
                if not spec.get("value_is_column") and "value" in spec:
                    SdkMammothService.coerce_numeric_condition_value(spec, local_types)
            if spec.get("value_is_column") and "value" in spec:
                check(
                    spec["value"],
                    scope="condition.value",
                    columns=local_columns,
                    display=local_display,
                )
            for key in ("and", "or"):
                branches = spec.get(key)
                if isinstance(branches, list):
                    for branch in branches:
                        check_condition(branch)
            if "not" in spec:
                check_condition(spec["not"])

        check_condition(condition)

        if method == "join":
            foreign = kwargs.get("foreign_view")
            foreign_columns = getattr(foreign, "columns", {}) or {}
            foreign_display = set(foreign_columns)
            for key in kwargs.get("on", []) or []:
                if isinstance(key, dict) and "left" in key:
                    check(
                        key["left"],
                        scope="on.left",
                        columns=local_columns,
                        display=local_display,
                    )
                if isinstance(key, dict) and "right" in key:
                    check(
                        key["right"],
                        scope="on.right",
                        columns=foreign_columns,
                        display=foreign_display,
                    )
            for item in kwargs.get("select", []) or []:
                value = item.get("column") if isinstance(item, dict) else item
                check(value, scope="select", columns=foreign_columns, display=foreign_display)
        elif method == "lookup":
            foreign = kwargs.get("lookup_view_id")
            foreign_columns = getattr(foreign, "columns", {}) or {}
            foreign_display = set(foreign_columns)
            check(
                kwargs.get("key"),
                scope="key",
                columns=foreign_columns,
                display=foreign_display,
            )
            check(
                kwargs.get("value"),
                scope="value",
                columns=foreign_columns,
                display=foreign_display,
            )

    @staticmethod
    def coerce_numeric_condition_value(spec: dict[str, Any], column_types: dict[str, str]) -> None:
        """Convert a numeric-string condition value against a NUMERIC column.

        The backend accepts a filter/set-values/pivot condition whose value is
        a string even when the column is NUMERIC, then puts the whole pipeline
        into ref_error (7003 "type mismatch") on the next read. The CLI already
        knows the column's type, so it converts what it can and fails locally,
        before any request, for what it can't. DATE columns are left as is.
        """
        column = spec.get("column")
        if not isinstance(column, str) or column_types.get(column) != "NUMERIC":
            return

        def convert(item: Any) -> Any:
            if not isinstance(item, str):
                return item
            try:
                return int(item)
            except ValueError:
                pass
            try:
                number = float(item)
            except ValueError:
                raise SdkMammothService.condition_value_type_error(
                    column, "NUMERIC", item
                ) from None
            return int(number) if number.is_integer() else number

        value = spec["value"]
        spec["value"] = (
            [convert(item) for item in value] if isinstance(value, list) else convert(value)
        )

    @staticmethod
    def condition_value_type_error(column: str, column_type: str, value: str) -> CliError:
        """Build a stable pre-mutation condition-value type error."""
        return CliError(
            code="invalid_condition_value",
            message=(
                f"Condition value {value!r} for column '{column}' ({column_type}) "
                "is not a valid number."
            ),
            exit_status=EXIT_USAGE,
            hint="Use a numeric value for a NUMERIC column.",
            details={"column": column, "column_type": column_type, "value": value},
        )

    @staticmethod
    def column_input_error(
        reference: str,
        available: list[str],
        *,
        internal: bool = False,
        scope: str | None = None,
    ) -> CliError:
        """Build a stable pre-mutation display-name resolution error."""
        from mammoth_cli.services.suggest import nearest_one

        near = nearest_one(reference, available)
        if internal:
            message = f"{reference} must use a display name, not an internal column id."
            code = "internal_column_name"
        else:
            message = f"Column reference '{reference}' is not a display name in this view."
            code = "unknown_column"
        hint = "Use one of the available display names from view metadata."
        if near is not None:
            message += f" Did you mean '{near}'?"
            hint = f"Did you mean '{near}'? Display names are case-sensitive. {hint}"
        return CliError(
            code=code,
            message=message,
            exit_status=EXIT_USAGE,
            hint=hint,
            details={
                "reference": reference,
                "scope": scope,
                "available": available,
                "did_you_mean": near,
            },
        )

    @staticmethod
    def _view_member_error(view_id: int, method: str) -> CliError:
        return CliError(
            code=CODE_SDK_SYMBOL_UNRESOLVED,
            message=f"View {view_id} has no public method '{method}'.",
            exit_status=EXIT_USAGE,
        )

    def send_user_event(self, event: dict[str, Any]) -> None:
        """Store one event in Mammoth's user events, as this login's own.

        Args:
            event: The event, in the shape ``/mm-ue`` decodes.
        """
        encoded = base64.b64encode(json.dumps(event).encode()).decode()
        self._run(
            self._client.request_json(
                "POST",
                f"/workspaces/{self._workspace_id}/mm-ue",
                json={"encoded_data": encoded},
            )
        )

    def check_connection(self) -> dict[str, Any]:
        """Perform a lightweight authenticated call to verify credentials.

        Returns:
            The raw project-list response used as the connection probe.

        Raises:
            CliError: Mapped from any SDK exception (auth, network, timeout).
        """
        try:
            result: dict[str, Any] = self._run(self._client.projects.list(limit=1))
            return result
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def list_projects(
        self, limit: int = 100, offset: int = 0, include_non_members: bool = False
    ) -> dict[str, Any]:
        """List projects in the current workspace (member projects unless widened).

        The projects route caps ``limit`` at 100 and pages with a server-side
        ``offset``; a larger ``limit`` is served by walking the pages.

        Args:
            limit: Maximum number of results.
            offset: Number of leading results to skip.
            include_non_members: Also list projects the caller is not a member
                of; each row then carries ``member``.

        Returns:
            The raw project-list response, with ``projects`` holding at most
            ``limit`` records from ``offset`` on.

        Raises:
            CliError: Mapped from any SDK exception.
        """
        try:
            if limit <= _PROJECT_PAGE_SIZE:
                response = self._run(
                    self._client.projects.list(
                        limit=limit, offset=offset, include_non_members=include_non_members
                    )
                )
                return {**response, "projects": list(response.get("projects", []))}
            everything = self._run(
                self._client.projects.list_all(include_non_members=include_non_members)
            )
        except Exception as exc:
            raise map_sdk_exception(exc) from exc
        return {
            "projects": everything[offset : offset + limit],
            "limit": limit,
            "offset": offset,
            "next": "",
        }

    def list_all_projects(self, include_non_members: bool = False) -> list[dict[str, Any]]:
        """Every member project in the workspace, across the route's 100-row pages.

        Args:
            include_non_members: Also list projects the caller is not a member
                of; each row then carries ``member``.

        Raises:
            CliError: Mapped from any SDK exception.
        """
        try:
            return list(
                self._run(self._client.projects.list_all(include_non_members=include_non_members))
            )
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def get_project(self, project_id: int) -> dict[str, Any]:
        """Get one project by id.

        Args:
            project_id: The project id.

        Returns:
            The raw project response.

        Raises:
            CliError: Mapped from any SDK exception, including not-found.
        """
        try:
            result: dict[str, Any] = self._run(self._client.projects.get(project=project_id))
            return result
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def create_project(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """Create a project.

        Args:
            name: The project name.
            **kwargs: Additional creation options forwarded to the SDK.

        Returns:
            The raw created-project response.

        Raises:
            CliError: Mapped from any SDK exception.
        """
        if self.gate is not None:
            self.gate("mammoth.api.projects.ProjectsAPI.create", {"name": name, **kwargs})
        try:
            result: dict[str, Any] = self._run(self._client.projects.create(name, **kwargs))
            return result
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def delete_project(self, project_id: int) -> dict[str, Any]:
        """Delete a project.

        Args:
            project_id: The project id.

        Returns:
            The raw deletion response.

        Raises:
            CliError: Mapped from any SDK exception.
        """
        if self.gate is not None:
            self.gate("mammoth.api.projects.ProjectsAPI.delete", {"project_id": project_id})
        try:
            result: dict[str, Any] = self._run(self._client.projects.delete(project_id))
            return result
        except Exception as exc:
            raise map_sdk_exception(exc) from exc

    def close(self) -> None:
        """Close the owned HTTP session and its loop. Safe to call twice.

        On a host's shared runtime only this client's own download session closes: the
        pool and the loop belong to the host.
        """
        idempotency_servers.remember(self._client.base_url)
        if self._loop is None:
            if self._closed:
                return
            self._closed = True
            self._close_own_sessions()
            return
        if self._loop.is_closed():
            return
        try:
            self._run(self._client.close())
        finally:
            self._loop.close()

    def _close_own_sessions(self) -> None:
        """Close what this client owns on a shared runtime: its download session.

        The runtime may have closed first; then a throwaway loop closes it, and nothing
        raised here may hide the command's own outcome.
        """
        try:
            self._run(self._client.close())
            return
        except Exception:  # noqa: BLE001, S110 -- the runtime is gone or going
            pass
        throwaway = asyncio.new_event_loop()
        try:
            with contextlib.suppress(Exception):  # closing must never mask the real error
                throwaway.run_until_complete(self._client.close())
        finally:
            throwaway.close()

    def __enter__(self) -> SdkMammothService:
        """Enter the service as a context manager."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Close the service on context-manager exit."""
        self.close()
