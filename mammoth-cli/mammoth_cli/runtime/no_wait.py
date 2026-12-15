"""``--no-wait``: start a run and return at once, for the commands that wait by default.

``workflow run-now`` waits for the run to end unless told not to, with this flag or with
``{"wait": false}``. Kept apart from :mod:`mammoth_cli.services.workflow_run_wait` so that
:mod:`mammoth_cli.runtime.strict` can list the flag without importing the wait itself.
"""

from __future__ import annotations

#: The flag.
NO_WAIT_FLAG = "--no-wait"
#: The commands that wait by default, and so take :data:`NO_WAIT_FLAG`.
NO_WAIT_COMMANDS = frozenset({"workflow.run-now"})
