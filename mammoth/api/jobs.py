"""
Jobs API client for tracking job status in Mammoth.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

from ..exceptions import (
    MammothAPIError,
    MammothJobFailedError,
    MammothJobTimeoutError,
    safe_response_body,
)

if TYPE_CHECKING:
    from ..client import MammothClient


#: Job polling log; silent unless a handler is attached (see the CLI run log).
_JOB_LOG = logging.getLogger("mammoth.jobs")

#: The backend has no server-side wait (``GET /jobs/{id}`` answers at once), so
#: the first check is immediate and the gap grows from here up to ``poll_interval``.
_POLL_FIRST_DELAY = 0.2
_POLL_GROWTH = 1.5
#: A job still running after this long is a long one: stop checking as often.
_POLL_SLOW_AFTER = 60.0
_POLL_SLOW_CAP = 5.0
#: Longest one ``GET /jobs/{id}`` may take, so a stalled answer leaves room to ask again.
_POLL_REQUEST_CAP = 30.0
#: Shortest per-request timeout a poll gets while the budget allows it.
_POLL_REQUEST_FLOOR = 5.0


def _failure_message(job: dict[str, Any]) -> str:
    """The failure text of a failed job record.

    It may sit at ``response.error``, at ``response.response.detail`` /
    ``.error``, at ``response.reason`` (where failed futures carry it), or at
    ``response.message`` / ``.name`` (a failed SQL or connector read).
    """
    resp = job.get("response")
    if not isinstance(resp, dict):
        return "Job failed"
    message = resp.get("error")
    if not message and isinstance(resp.get("response"), dict):
        inner = resp["response"]
        message = inner.get("detail") or inner.get("error")
    message = message or resp.get("reason") or resp.get("message") or resp.get("name")
    return str(message) if message else "Job failed"


#: Statuses of a refused sign-in. The job was accepted before the poll was refused, so
#: its outcome stays unknown, but the next step is a new sign-in, then a read of the job.
AUTH_STATUSES = frozenset({401, 403})
AUTH_POLL_NEXT = (
    "Job {0} was accepted, but the server refused the credentials while it was being waited "
    "for, so its outcome is unknown. Do not resubmit the write: sign in again, then read the "
    "job (jobs.get_job({0})) until it is done."
)


def _polling_failure(error: MammothAPIError, job_ids: list[int]) -> None:
    """Re-label a failed job poll: the job exists, so its state is unknown.

    A poll is a read, so the request layer labels its failure ``not_started``. Once a request
    has returned a job id, the write behind it was accepted and may be running or done: the
    failure of a later poll says nothing about the write, and a caller told that nothing
    started resubmits it.

    Args:
        error: The failure of the poll request (or a malformed poll answer).
        job_ids: The job(s) being waited for; the first is the recovery handle.

    The error is changed in place to ``outcome_unknown`` in phase ``polling``, with
    ``job_handle`` set (``job_handles`` lists every job when there are several). When the
    poll was refused for its credentials (401 or 403) the label is the same, and
    ``details["next_step"]`` says to sign in again and then read the job. A 403 the network
    edge sent (``details["gateway_reply"]``) says nothing about the credentials, so it gets no
    such step.
    """
    state = {"operation_state": "outcome_unknown", "phase": "polling", "job_handle": job_ids[0]}
    error.operation_state = "outcome_unknown"
    error.phase = "polling"
    error.job_handle = job_ids[0]
    error.details.update(state)
    if len(job_ids) > 1:
        error.details["job_handles"] = list(job_ids)
    if error.status_code in AUTH_STATUSES and not _edge_reply(error):
        error.details["next_step"] = AUTH_POLL_NEXT.format(job_ids[0])


_TRANSIENT_POLL_STATUSES = frozenset({429, 502, 503, 504})


def _edge_reply(error: MammothAPIError) -> bool:
    """Whether a 403 is the network edge's own page (the client marked it ``gateway_reply``).

    Args:
        error: The failure of a request.

    Returns:
        True for a 403 whose details carry ``gateway_reply``.
    """
    return error.status_code == 403 and bool(error.details.get("gateway_reply"))


def _transient_poll_failure(error: MammothAPIError) -> bool:
    """Whether a failed poll is a gateway/transport blip worth polling again.

    A status of ``None`` with no ``protocol_error`` is a transport failure (dropped
    connection, request timeout); a malformed answer is not retried. A 403 the network
    edge sent instead of the API is a blip too: it is not a refusal of the credentials, and
    the same request passes seconds later.
    """
    if error.status_code is None:
        return "protocol_error" not in error.details
    return error.status_code in _TRANSIENT_POLL_STATUSES or _edge_reply(error)


def _poll_request_timeout(budget: float) -> float:
    """Timeout for one job poll request: a third of the budget, within 5 s and 30 s."""
    return min(_POLL_REQUEST_CAP, max(_POLL_REQUEST_FLOOR, budget / 3))


def _poll_delay(attempt: int, cap: float, elapsed: float = 0.0) -> float:
    """Gap before poll ``attempt + 1``: short first, growing, never above ``cap``.

    Past ``_POLL_SLOW_AFTER`` seconds of waiting the ceiling rises to
    ``_POLL_SLOW_CAP`` (when higher), so a long job costs about half the polls.
    """
    if elapsed >= _POLL_SLOW_AFTER:
        cap = max(cap, _POLL_SLOW_CAP)
    return min(cap, _POLL_FIRST_DELAY * _POLL_GROWTH**attempt)


class JobsAPI:
    """Client for interacting with Mammoth Jobs API."""

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    async def get_job(self, job_id: int, timeout: float | None = None) -> dict[str, Any]:
        """
        Get job status by ID.

        Args:
            job_id: ID of the job to track
            timeout: Maximum time for this observation request.  Waiters pass
                their remaining polling budget so one request cannot exceed it.

        Returns:
            Dict containing job information including status, response, timestamps

        Raises:
            MammothAPIError: If the API request fails
        """
        workspace_id = self._client.workspace_id

        headers = {"x-workspace-id": str(workspace_id)}

        request_timeout = self._observation_timeout(timeout)
        response = await self._client._request_json(
            "GET", f"/jobs/{job_id}", headers=headers, **request_timeout
        )
        return response

    async def get_jobs(
        self, job_ids: list[int] | str, timeout: float | None = None
    ) -> dict[str, Any]:
        """
        Track multiple job IDs.

        Args:
            job_ids: List of job IDs or comma-separated string of job IDs

        Returns:
            Dict containing jobs list with status information

        Raises:
            MammothAPIError: If the API request fails
        """
        workspace_id = self._client.workspace_id

        # Convert list to comma-separated string if needed
        if isinstance(job_ids, list):
            job_ids_str = ",".join(str(job_id) for job_id in job_ids)
        else:
            job_ids_str = str(job_ids)

        params = {"job_ids": job_ids_str}

        headers = {"x-workspace-id": str(workspace_id)}

        request_timeout = self._observation_timeout(timeout)
        response = await self._client._request_json(
            "GET", "/jobs", params=params, headers=headers, **request_timeout
        )
        return response

    @staticmethod
    def _observation_timeout(timeout: float | None) -> dict[str, float]:
        """Return a valid request timeout without silently dropping zero."""
        if timeout is None:
            return {}
        if timeout <= 0:
            raise ValueError("observation timeout must be positive")
        return {"timeout": timeout}

    async def wait_for_job(
        self,
        job_id: int,
        timeout: float | None = None,
        poll_interval: float | None = None,
        fetch: Callable[[int, float], Awaitable[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        """
        Wait for a job to complete and return the result.

        Args:
            job_id: ID of the job to wait for
            timeout: Maximum time to wait in seconds (default: client.job_timeout)
            poll_interval: Upper bound on the time between polls in seconds (raised to 5 after
                60 seconds of waiting)
                (default: ``client.job_poll_seconds``). The first check is
                immediate and the gap then grows from ``_POLL_FIRST_DELAY`` up
                to this bound, so a sub-second job is not held for a full
                interval.
            fetch: Optional observer ``(job_id, remaining_timeout) -> job dict``
                used instead of ``GET /jobs/{id}``. Published-dashboard jobs
                are only readable through the URL-scoped job route, for
                example, and ``GET /jobs/{id}`` answers ``4PERM002`` for them.

        Returns:
            Dict containing the completed job information

        Raises:
            MammothJobFailedError: If the job fails.
            MammothJobTimeoutError: If the job does not complete within timeout.
            MammothAPIError: If the API request fails.
        """
        if timeout is None:
            timeout = getattr(self._client, "job_timeout", 60)
        if poll_interval is None:
            poll_interval = getattr(self._client, "job_poll_seconds", 2)
        if timeout is None:
            raise TypeError("timeout must not be None — set client.job_timeout or pass explicitly")

        deadline = time.monotonic() + timeout
        last_observed: dict[str, Any] | None = None
        attempt = 0
        unread: MammothAPIError | None = None
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            # One stalled answer must not use the whole budget: cap each request so the
            # poll can be asked again inside it.
            request_timeout = min(remaining, _poll_request_timeout(timeout))
            try:
                job_response = (
                    await fetch(job_id, request_timeout)
                    if fetch is not None
                    else await self.get_job(job_id, timeout=request_timeout)
                )
            except MammothAPIError as failure:
                _polling_failure(failure, [job_id])
                left = max(0.0, deadline - time.monotonic())
                if not _transient_poll_failure(failure):
                    raise
                unread = failure
                if left <= 0:
                    break
                # One bad read says nothing about the job: poll again while time allows.
                await asyncio.sleep(min(_poll_delay(attempt, poll_interval, timeout - left), left))
                attempt += 1
                continue
            unread = None

            # Extract job from response
            if "job" in job_response:
                job = job_response["job"]
            else:
                job = job_response

            # Keep only the latest server observation for timeout/failure
            # diagnostics.  The exception sanitizer strips credential fields
            # before this is exposed to callers.
            last_observed = safe_response_body(job)

            status = job.get("status")
            observed_phase = job.get("phase") or job.get("execution_phase") or "polling"
            if not isinstance(observed_phase, str):
                observed_phase = "polling"
            if _JOB_LOG.isEnabledFor(logging.INFO):
                _JOB_LOG.info(
                    "job.poll",
                    extra={
                        "mammoth": {
                            "event": "job.poll",
                            "job_id": job_id,
                            "status": status,
                            "phase": observed_phase,
                            "operation": job.get("operation"),
                            "remaining_s": round(max(0.0, deadline - time.monotonic()), 1),
                        }
                    },
                )

            if status == "success":
                return job
            elif status in ["failure", "error"]:
                error_msg = _failure_message(job)
                raise MammothJobFailedError(
                    job_id,
                    error_msg,
                    observed_job=last_observed,
                    phase=observed_phase,
                )
            else:
                # Still running (or an unknown status): poll again shortly.
                left = max(0.0, deadline - time.monotonic())
                gap = _poll_delay(attempt, poll_interval, timeout - left)
                await asyncio.sleep(min(gap, left))
                attempt += 1

        # Timeout reached
        if unread is not None and last_observed is None:
            # The job was never read before time ran out: say that, not "still running".
            raise unread
        timeout_phase = "polling"
        if last_observed is not None:
            candidate_phase = last_observed.get("phase") or last_observed.get("execution_phase")
            if isinstance(candidate_phase, str):
                timeout_phase = candidate_phase
        raise MammothJobTimeoutError(
            job_id, timeout, observed_job=last_observed, phase=timeout_phase
        )

    async def wait_for_jobs(
        self, job_ids: list[int] | str, timeout: int | None = None, poll_interval: int = 2
    ) -> dict[str, Any]:
        """
        Wait for multiple jobs to complete.

        Args:
            job_ids: List of job IDs or comma-separated string
            timeout: Maximum time to wait in seconds (default: client.job_timeout)
            poll_interval: Upper bound on the time between polls in seconds (raised to 5 after
                60 seconds of waiting)
                (default: 2); gaps start short and grow to this bound.

        Returns:
            Dict containing all completed jobs information

        Raises:
            MammothJobFailedError: If any job fails.
            MammothJobTimeoutError: If jobs do not complete within timeout.
            MammothAPIError: If the API request fails.
        """
        if timeout is None:
            timeout = getattr(self._client, "job_timeout", 60)
        if timeout is None:
            raise TypeError("timeout must not be None — set client.job_timeout or pass explicitly")

        # Convert to list if string
        if isinstance(job_ids, str):
            job_ids_list = [int(x.strip()) for x in job_ids.split(",")]
        else:
            job_ids_list = list(job_ids)
        if not job_ids_list:
            raise ValueError("job_ids must contain at least one job id")
        if len(set(job_ids_list)) != len(job_ids_list):
            raise ValueError("job_ids must not contain duplicate job ids")
        requested_ids = set(job_ids_list)

        deadline = time.monotonic() + timeout
        completed_jobs = {}
        last_observed: dict[int, dict[str, Any]] = {}
        attempt = 0

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            # get_jobs is a read-only observation.  Supplying its remaining
            # budget prevents one poll from overrunning the public wait limit.
            try:
                jobs_response = await self.get_jobs(job_ids_list, timeout=remaining)
                jobs = jobs_response.get("jobs", [])
                if not isinstance(jobs, list):
                    raise MammothAPIError(
                        "Jobs response has an invalid 'jobs' collection.",
                        details={"protocol_error": "invalid_jobs_collection"},
                    )
                observed_ids: set[int] = set()

                for job in jobs:
                    if not isinstance(job, dict):
                        raise MammothAPIError(
                            "Jobs response contains an invalid job record.",
                            details={"protocol_error": "invalid_job_record"},
                        )
                    job_id = job.get("id")
                    status = job.get("status")
                    if not isinstance(job_id, int) or isinstance(job_id, bool):
                        raise MammothAPIError(
                            "Jobs response contains a job without an integer id.",
                            details={"protocol_error": "invalid_job_id"},
                        )
                    if job_id not in requested_ids:
                        raise MammothAPIError(
                            "Jobs response includes a job that was not requested.",
                            details={"protocol_error": "unexpected_job_id", "job_id": job_id},
                        )
                    if job_id in observed_ids:
                        raise MammothAPIError(
                            "Jobs response includes the same job more than once.",
                            details={"protocol_error": "duplicate_job_id", "job_id": job_id},
                        )
                    observed_ids.add(job_id)
                    observed_phase = job.get("phase") or job.get("execution_phase") or "polling"
                    if not isinstance(observed_phase, str):
                        observed_phase = "polling"
                    last_observed[job_id] = safe_response_body(job)

                    if status == "success":
                        completed_jobs[job_id] = job
                    elif status in ["failure", "error"]:
                        error_msg = _failure_message(job)
                        raise MammothJobFailedError(
                            job_id,
                            error_msg,
                            observed_job=last_observed.get(job_id),
                            phase=observed_phase,
                        )
            except MammothAPIError as failure:
                _polling_failure(failure, job_ids_list)
                raise
            # A partial (including empty) server response is an observation
            # that some requested jobs remain unconfirmed, never proof that
            # the whole requested set completed.
            if requested_ids <= set(completed_jobs):
                return {"jobs": [completed_jobs[job_id] for job_id in job_ids_list]}

            left = max(0.0, deadline - time.monotonic())
            gap = _poll_delay(attempt, poll_interval, timeout - left)
            await asyncio.sleep(min(gap, left))
            attempt += 1

        # Timeout reached — use first pending job ID for error
        pending_ids = [jid for jid in job_ids_list if jid not in completed_jobs]
        pending_id = pending_ids[0] if pending_ids else job_ids_list[0]
        timeout_phase = "polling"
        observed_pending = last_observed.get(pending_id)
        if observed_pending is not None:
            candidate_phase = observed_pending.get("phase") or observed_pending.get(
                "execution_phase"
            )
            if isinstance(candidate_phase, str):
                timeout_phase = candidate_phase
        raise MammothJobTimeoutError(
            pending_id,
            timeout,
            observed_job=observed_pending,
            phase=timeout_phase,
        )
