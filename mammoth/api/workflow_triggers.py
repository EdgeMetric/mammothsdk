"""Workflow triggers API client: run a workflow now, on a clock, after another, or by link."""

from __future__ import annotations

import asyncio
import re
import time
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from mammoth.api.workflows import check_positive_id, check_timeout, workflow_path
from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_FREQUENCY = "`frequency` must be one of hourly, daily, weekly, monthly; got {0!r}."
ERR_INTERVAL = "`interval` must be an integer from 1 to 366, got {0!r}."
ERR_WEEK_DAYS = "`by_week_day` must be a list of mo, tu, we, th, fr, sa, su; got {0!r}."
ERR_MONTH_DAYS = (
    "`by_month_day` must be a list of days 1 to 31, or -1 to -31 counted from the month's"
    " end (-1 is the last day), got {0!r}."
)
ERR_CALLBACK_URL = "`callback_url` must be a non-empty URL when given."
ERR_LINK = (
    "`link` must be the link's path (from its /) or full URL (from its https://), ending in "
    "/workflow-runs/<workflow id>/<secret>; "
    "the link itself is not echoed."
)
ERR_LINK_HOST = (
    "`link` belongs to another server than this client's ({0}); use a client (or CLI profile) of "
    "the link's server. The link itself is not echoed."
)
_DEFAULT_PORTS = {"http": 80, "https": 443}
_LINK_TAIL = re.compile(r"/workflow-runs/(\d+)/([^/?#\s]+)/?(?:[?#].*)?$")
FREQUENCIES = ("hourly", "daily", "weekly", "monthly")
WEEK_DAYS = ("mo", "tu", "we", "th", "fr", "sa", "su")
#: How a run ends, as Recent runs says it.
RUN_RUNNING = "running"
#: A run paused at an approval step; it goes on only once someone answers the approval.
RUN_WAITING = "waiting"
RUN_SUCCESS = "success"
RUN_FAILURE = "failure"
_POLL_SECONDS = 3.0
#: The fields of a Recent runs row that :func:`run_summary` keeps.
_SUMMARY_FIELDS = ("rows_out", "seconds", "finished_at", "reason")


def run_summary(started: dict[str, Any], row: dict[str, Any] | None) -> dict[str, Any]:
    """A short account of a started run: what ``run`` answered plus how the run ended.

    A Recent runs row carries report lines, deliveries, values and the failed run's fallout
    (several KB); this keeps what a caller decides on, about a hundred bytes. The full row
    stays readable with :meth:`WorkflowTriggersAPI.runs`.

    Args:
        started: What starting the run answered (``run_id``, ``already_running``, and
            ``callback_secret`` when a callback was set up; all kept).
        row: The run's Recent runs row, or None when it has not shown yet.

    Returns:
        *started* without the full ``run`` row, plus ``result`` (``running`` while the run
        has not ended or not shown yet), ``rows_out``, ``seconds``, ``finished_at`` and
        ``reason``.
    """
    summary = {key: value for key, value in started.items() if key not in ("run", "result")}
    summary["result"] = row.get("result", RUN_RUNNING) if row else RUN_RUNNING
    for field in _SUMMARY_FIELDS:
        summary[field] = row.get(field) if row else None
    return summary


def check_callback_url(callback_url: object) -> None:
    """Refuse a run's callback URL that is not a non-empty string.

    Args:
        callback_url: The URL to check; None means no callback.

    Raises:
        MammothValidationError: If *callback_url* is given and empty or not a string.
    """
    if callback_url is None:
        return
    if not isinstance(callback_url, str) or not callback_url.strip():
        raise MammothValidationError(ERR_CALLBACK_URL)


class WorkflowTriggersAPI:
    """Client for what starts a workflow: Run now, a clock, another workflow, a link.

    Each trigger is stored as an automation (``client.automations``): pause, resume or
    remove a clock or an "after" there, by the ``automation_id`` the setter returns.
    The link has its own ``link_remove``. ``runs`` lists every kind of run, newest
    first.

    Access via ``client.workflow_triggers``::

        started = await client.workflow_triggers.run(41, wait=True)
        await client.workflow_triggers.schedule_set(41, "weekly", by_week_day=["mo"])
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _path(self, workflow_id: int, project_id: int | None, tail: str) -> str:
        return workflow_path(self._client, workflow_id, project_id, tail)

    async def run(
        self,
        workflow_id: int,
        *,
        wait: bool = False,
        timeout: float = 600.0,
        callback_url: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Run a workflow on the server now, as its clock would.

        A workflow already running is not started twice: ``already_running`` is true
        and ``run_id`` names the run in flight.

        Args:
            workflow_id: ID of the workflow.
            wait: Poll Recent runs until the run ends or *timeout* passes.
            timeout: Seconds to wait when *wait* is true.
            callback_url: Public https URL Mammoth POSTs a small signed JSON to when the run
                ends; check it with :func:`mammoth.verify_callback`. Starts the run through
                the Workflows API, which refuses (429) more than six starts of one workflow
                a minute. Nothing is set up when the workflow was already running.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"run_id", "already_running"}``; with *callback_url*, also ``callback_secret``
            (shown only here); with *wait*, also ``run`` (the Recent runs
            row, or ``None`` before it shows) and ``result``: ``running`` (still running
            when the wait ended), ``waiting`` (paused at an approval step: the wait stops
            there, as only a person can let it go on), ``success``, ``failure`` or
            ``skipped``.

        Raises:
            MammothValidationError: If an id is not positive, *timeout* is negative or
                *callback_url* is empty.
        """
        # Checked before the POST: a refused wait must not leave a run started.
        if wait:
            check_timeout(timeout)
        if callback_url is None:
            started = await self._client._request_json(
                "POST", self._path(workflow_id, project_id, "run")
            )
        else:
            check_callback_url(callback_url)
            started = await self._client._request_json(
                "POST",
                self._path(workflow_id, project_id, "start"),
                json={"callback_url": callback_url},
            )
        if not wait:
            return started
        row = await self.wait_for_run(
            workflow_id, str(started["run_id"]), timeout=timeout, project_id=project_id
        )
        result = row["result"] if row else RUN_RUNNING
        return {**started, "run": row, "result": result}

    async def wait_for_run(
        self,
        workflow_id: int,
        run_id: str,
        *,
        timeout: float = 600.0,
        project_id: int | None = None,
    ) -> dict[str, Any] | None:
        """Poll Recent runs until the run ends, pauses for approval or *timeout* passes.

        Args:
            workflow_id: ID of the workflow.
            run_id: The run's id (``run`` returns it).
            timeout: Seconds to wait; ``0`` reads once.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The run's latest row (``result`` running when *timeout* passed; waiting when it
            paused at an approval step, which only a person can answer; success, failure or
            skipped once it ended), or ``None`` when it has not shown in Recent runs yet.

        Raises:
            MammothValidationError: If *timeout* is negative.
        """
        check_timeout(timeout)
        deadline = time.monotonic() + timeout
        while True:
            rows = (await self.runs(workflow_id, project_id=project_id))["runs"]
            row = next((r for r in rows if r.get("id") == run_id), None)
            left = deadline - time.monotonic()
            if (row is not None and row.get("result") != RUN_RUNNING) or left <= 0:
                return row
            await asyncio.sleep(min(_POLL_SECONDS, left))

    async def runs(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """List a workflow's recent runs of every kind, newest first.

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"runs": [...]}``: ``id``, ``trigger`` (manual, schedule, file, after,
            called, ...), ``result`` (running, waiting, success, failure, skipped),
            ``started_at``, ``finished_at``, ``seconds``, ``rows_out``, ``reason``. A
            server since 2026-12-12 also answers ``as_of``, ``running`` (the run in flight)
            and ``latest`` (the newest that ended), kept as sent; an older one answers a
            bare array, which is wrapped.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        answer = await self._client._request_list(
            "GET", self._path(workflow_id, project_id, "runs")
        )
        # The list endpoint now answers one object whose ``runs`` holds the rows; the
        # list helper hands an object back as a one-item list.
        if len(answer) == 1 and isinstance(answer[0].get("runs"), list):
            return answer[0]
        return {"runs": answer}

    async def schedule_set(
        self,
        workflow_id: int,
        frequency: str,
        *,
        interval: int = 1,
        by_week_day: list[str] | None = None,
        by_month_day: list[int] | None = None,
        start_at: str | None = None,
        start_now: bool = True,
        until: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Run a workflow on a clock (replaces its clock if it has one).

        Args:
            workflow_id: ID of the workflow.
            frequency: ``hourly``, ``daily``, ``weekly`` or ``monthly``.
            interval: Every how many of *frequency* (1 to 366).
            by_week_day: Days for a weekly clock (``mo`` .. ``su``).
            by_month_day: Days of the month for a monthly clock: 1 to 31, or -1 to -31
                counted from the month's end (-1 is the last day).
            start_at: First run, ISO 8601 in UTC (``2026-11-10T07:00:00Z``).
            start_now: Run once now as well.
            until: Last day the clock runs, ISO 8601.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"automation_id"}``: pause, resume or remove it with ``client.automations``.

        Raises:
            MammothValidationError: If an argument is out of range.
        """
        body = schedule_body(
            frequency,
            interval=interval,
            by_week_day=by_week_day,
            by_month_day=by_month_day,
            start_at=start_at,
            start_now=start_now,
            until=until,
        )
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "schedule"), json=body
        )

    async def after_set(
        self,
        workflow_id: int,
        source_workflow_id: int,
        *,
        only_when_ok: bool = True,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Run a workflow each time another one finishes.

        The server refuses a source that would make a loop; ``after_loops`` names them.

        Args:
            workflow_id: ID of the workflow to start.
            source_workflow_id: ID of the workflow whose end starts it.
            only_when_ok: Start only when the source run succeeded.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"automation_id"}``: pause, resume or remove it with ``client.automations``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("source_workflow_id", source_workflow_id)
        return await self._client._request_json(
            "PUT",
            self._path(workflow_id, project_id, "after"),
            json={"source_workflow_id": source_workflow_id, "only_when_ok": bool(only_when_ok)},
        )

    async def after_loops(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """List the workflows this one cannot be set to start after (each would loop).

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"would_loop": [workflow ids]}``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json("GET", self._path(workflow_id, project_id, "after"))

    async def link_create(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Make the workflow's secret link (a new one replaces the old).

        Anyone with the link can start the workflow with ``POST`` and no sign-in. The
        secret is shown only in this answer.

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"automation_id", "made_at", "path", "secret"}``; ``path`` is the link
            under the API root.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json("POST", self._path(workflow_id, project_id, "link"))

    async def link_fire(self, link: str) -> dict[str, Any]:
        """Run a workflow from its secret link, as anyone holding the link can.

        A workflow already running is not started twice.

        Args:
            link: The link ``link_create`` made: its ``path`` (``/workflow-runs/41/<secret>``)
                or the full URL.

        Returns:
            ``{"run_id", "already_running"}``.

        Raises:
            MammothValidationError: If *link* does not end in ``/workflow-runs/<id>/<secret>``,
                or is a URL of another server than this client's.
        """
        workflow_id, secret = parse_link(link)
        check_link_host(link, self._client.base_url)
        return await self._client._request_json("POST", f"/workflow-runs/{workflow_id}/{secret}")

    async def schedule_unset(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Take the workflow's clock off; it stops starting on it at once.

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            An empty dict (the server answers 204). The server answers 404 (error code
            4AUTO001) when the workflow has no clock, so a second call fails.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "schedule")
        )

    async def after_unset(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Stop the workflow running after another one; it stops starting at once.

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            An empty dict (the server answers 204). The server answers 404 (error code
            4AUTO001) when the workflow has no such start, so a second call fails.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "after")
        )

    async def link_remove(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Turn the workflow's secret link off; it stops working at once.

        Args:
            workflow_id: ID of the workflow.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "link")
        )


def parse_link(link: str) -> tuple[int, str]:
    """Cut a workflow link's path or URL into its workflow id and secret.

    Args:
        link: ``/workflow-runs/41/<secret>``, or an http(s) URL ending in it.

    Returns:
        ``(workflow_id, secret)``.

    Raises:
        MammothValidationError: If *link* is neither a path nor an http(s) URL, or does not end
            in ``/workflow-runs/<id>/<secret>``.
    """
    _link_server(link)
    found = _LINK_TAIL.search(link.strip())
    if found is None:
        raise MammothValidationError(ERR_LINK)
    return int(found.group(1)), found.group(2)


def check_link_host(link: str, base_url: str) -> None:
    """Refuse a link of another server, so its secret is never sent to this one.

    Args:
        link: A path starting with ``/`` (no host, always accepted), or an http(s) URL.
        base_url: The client's API base URL.

    Raises:
        MammothValidationError: If *link* is neither, or names another host or port than
            *base_url*'s.
    """
    server = _link_server(link)
    if server is not None and server != _host_and_port(base_url):
        raise MammothValidationError(ERR_LINK_HOST.format(urlsplit(base_url).netloc))


def _link_server(link: str) -> tuple[str, int] | None:
    """The host and port a link names; ``None`` for a path.

    Raises:
        MammothValidationError: If *link* is neither a path nor an http(s) URL.
    """
    link = link.strip()
    if link.startswith("/") and not link.startswith("//"):
        return None
    try:
        return _host_and_port(link)
    except ValueError:
        raise MammothValidationError(ERR_LINK) from None


def _host_and_port(url: str) -> tuple[str, int]:
    """The host and port of an http(s) URL, the scheme's default port filled in."""
    parts = urlsplit(url)
    if parts.scheme not in _DEFAULT_PORTS or not parts.hostname:
        raise ValueError("not an http(s) URL")
    return parts.hostname, parts.port or _DEFAULT_PORTS[parts.scheme]


def schedule_body(
    frequency: str,
    *,
    interval: int = 1,
    by_week_day: list[str] | None = None,
    by_month_day: list[int] | None = None,
    start_at: str | None = None,
    start_now: bool = True,
    until: str | None = None,
) -> dict[str, Any]:
    """Build and check a workflow clock (the body of ``PUT .../schedule``).

    Args:
        frequency: ``hourly``, ``daily``, ``weekly`` or ``monthly``.
        interval: Every how many of *frequency* (1 to 366).
        by_week_day: Days for a weekly clock (``mo`` .. ``su``).
        by_month_day: Days of the month for a monthly clock: 1 to 31, or -1 to -31
            counted from the month's end (-1 is the last day).
        start_at: First run, ISO 8601 in UTC.
        start_now: Run once now as well.
        until: Last day the clock runs, ISO 8601.

    Returns:
        The request body, with only the fields given.

    Raises:
        MammothValidationError: If an argument is out of range.
    """
    if frequency not in FREQUENCIES:
        raise MammothValidationError(ERR_FREQUENCY.format(frequency))
    if isinstance(interval, bool) or not isinstance(interval, int) or not 1 <= interval <= 366:
        raise MammothValidationError(ERR_INTERVAL.format(interval))
    body: dict[str, Any] = {"frequency": frequency, "interval": interval, "start_now": start_now}
    if by_week_day is not None:
        if not isinstance(by_week_day, list) or any(d not in WEEK_DAYS for d in by_week_day):
            raise MammothValidationError(ERR_WEEK_DAYS.format(by_week_day))
        body["by_week_day"] = by_week_day
    if by_month_day is not None:
        bad = not isinstance(by_month_day, list) or any(
            isinstance(d, bool) or not isinstance(d, int) or not 1 <= abs(d) <= 31
            for d in by_month_day
        )
        if bad:
            raise MammothValidationError(ERR_MONTH_DAYS.format(by_month_day))
        body["by_month_day"] = by_month_day
    if start_at is not None:
        body["start_at"] = start_at
    if until is not None:
        body["until"] = until
    return body
