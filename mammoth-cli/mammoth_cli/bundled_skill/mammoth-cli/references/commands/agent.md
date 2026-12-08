# `agent` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `agent.action.delete`

Run: `mammoth agent action delete`. Exact input fields: `mammoth schema get agent.action.delete`.

Example: `mammoth agent action delete resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentActionDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.action.list`

Run: `mammoth agent action list`. Exact input fields: `mammoth schema get agent.action.list`.

Example: `mammoth agent action list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentActionListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.chat`

Run: `mammoth agent chat`. Exact input fields: `mammoth schema get agent.chat`.

Example: `mammoth agent chat --input '{"message": "Summarize revenue by region", "scope": {"type": "workspace", "workspace_id": 123}, "client_context": {"project_id": 456}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentChatResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.message.set-request-kind`

Run: `mammoth agent message set-request-kind`. Exact input fields: `mammoth schema get agent.message.set-request-kind`.

Example: `mammoth agent message set-request-kind 'Summarize revenue by region' --input '{"request_kind": "ask"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentMessageSetRequestKindResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.plan.approve`

Run: `mammoth agent plan approve`. Exact input fields: `mammoth schema get agent.plan.approve`.

Example: `mammoth agent plan approve resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentPlanApproveResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.plan.discard`

Run: `mammoth agent plan discard`. Exact input fields: `mammoth schema get agent.plan.discard`.

Example: `mammoth agent plan discard resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentPlanDiscardResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.plan.edit-proposal`

Run: `mammoth agent plan edit-proposal`. Exact input fields: `mammoth schema get agent.plan.edit-proposal`.

Example: `mammoth agent plan edit-proposal --input '{"plan_id": "resource-123", "action": "rename", "key": "Status"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentPlanEditProposalResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.plan.skip`

Run: `mammoth agent plan skip`. Exact input fields: `mammoth schema get agent.plan.skip`.

Example: `mammoth agent plan skip resource-123 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentPlanSkipResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.extend`

Run: `mammoth agent run extend`. Exact input fields: `mammoth schema get agent.run.extend`.

Example: `mammoth agent run extend resource-123 --session session-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunExtendResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.instance.list`

Run: `mammoth agent run instance list`. Exact input fields: `mammoth schema get agent.run.instance.list`.

Example: `mammoth agent run instance list resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunInstanceListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.instance.messages`

Run: `mammoth agent run instance messages`. Exact input fields: `mammoth schema get agent.run.instance.messages`.

Example: `mammoth agent run instance messages resource-123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunInstanceMessagesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.instance.transcript`

Run: `mammoth agent run instance transcript`. Exact input fields: `mammoth schema get agent.run.instance.transcript`.

Example: `mammoth agent run instance transcript resource-123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunInstanceTranscriptResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.list`

Run: `mammoth agent run list`. Exact input fields: `mammoth schema get agent.run.list`.

Example: `mammoth agent run list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.pause`

Run: `mammoth agent run pause`. Exact input fields: `mammoth schema get agent.run.pause`.

Example: `mammoth agent run pause resource-123 --session session-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunPauseResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.resume`

Run: `mammoth agent run resume`. Exact input fields: `mammoth schema get agent.run.resume`.

Example: `mammoth agent run resume resource-123 --session session-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunResumeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.retry`

Run: `mammoth agent run retry`. Exact input fields: `mammoth schema get agent.run.retry`.

Example: `mammoth agent run retry resource-123 --session session-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentRunRetryResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.status`

Run: `mammoth agent run status`. Exact input fields: `mammoth schema get agent.run.status`.

Example: `mammoth agent run status`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunStatusResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.stop`

Run: `mammoth agent run stop`. Exact input fields: `mammoth schema get agent.run.stop`.

Example: `mammoth agent run stop resource-123 --session session-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunStopResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.units.list`

Run: `mammoth agent run units list`. Exact input fields: `mammoth schema get agent.run.units.list`.

Example: `mammoth agent run units list resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunUnitsListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.run.units.set`

Run: `mammoth agent run units set`. Exact input fields: `mammoth schema get agent.run.units.set`.

Example: `mammoth agent run units set resource-123 --input '{"step": 1, "kind": "dataset", "units": [{"id": 12, "name": "Sales", "project_id": 3}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentRunUnitsSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.connector-handoff.cancel`

Run: `mammoth agent session connector-handoff cancel`. Exact input fields: `mammoth schema get agent.session.connector-handoff.cancel`.

Example: `mammoth agent session connector-handoff cancel SESSION_ID`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionConnectorHandoffCancelResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.connector-handoff.continue`

Run: `mammoth agent session connector-handoff continue`. Exact input fields: `mammoth schema get agent.session.connector-handoff.continue`.

Example: `mammoth agent session connector-handoff continue SESSION_ID`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionConnectorHandoffContinueResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.connector-handoff.create`

Run: `mammoth agent session connector-handoff create`. Exact input fields: `mammoth schema get agent.session.connector-handoff.create`.

Example: `mammoth agent session connector-handoff create SESSION_ID cred-1 --input '{"email": "ana@example.com"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentSessionConnectorHandoffCreateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.connector-handoff.get`

Run: `mammoth agent session connector-handoff get`. Exact input fields: `mammoth schema get agent.session.connector-handoff.get`.

Example: `mammoth agent session connector-handoff get SESSION_ID`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionConnectorHandoffGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.credentials`

Run: `mammoth agent session credentials`. Exact input fields: `mammoth schema get agent.session.credentials`.

Example: `mammoth agent session credentials resource-123 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `AgentSessionCredentialsResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.delete`

Run: `mammoth agent session delete`. Exact input fields: `mammoth schema get agent.session.delete`.

Example: `mammoth agent session delete resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentSessionDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.feedback.list`

Run: `mammoth agent session feedback list`. Exact input fields: `mammoth schema get agent.session.feedback.list`.

Example: `mammoth agent session feedback list resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionFeedbackListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.list`

Run: `mammoth agent session list`. Exact input fields: `mammoth schema get agent.session.list`.

Example: `mammoth agent session list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: sessions. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `agent.session.messages`

Run: `mammoth agent session messages`. Exact input fields: `mammoth schema get agent.session.messages`.

Example: `mammoth agent session messages resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionMessagesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.set-visibility`

Run: `mammoth agent session set-visibility`. Exact input fields: `mammoth schema get agent.session.set-visibility`.

Example: `mammoth agent session set-visibility resource-123 --input '{"visibility": "shared"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionSetVisibilityResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.workflow.keep-tables`

Run: `mammoth agent session workflow keep-tables`. Exact input fields: `mammoth schema get agent.session.workflow.keep-tables`.

Example: `mammoth agent session workflow keep-tables SESSION_ID OFFER_ID`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionWorkflowKeepTablesResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.workflow.list`

Run: `mammoth agent session workflow list`. Exact input fields: `mammoth schema get agent.session.workflow.list`.

Example: `mammoth agent session workflow list SESSION_ID`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionWorkflowListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.workflow.say`

Run: `mammoth agent session workflow say`. Exact input fields: `mammoth schema get agent.session.workflow.say`.

Example: `mammoth agent session workflow say SESSION_ID OFFER_ID --input '{"text": "Saved 2 tables from invoice-march.pdf", "warn": false}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionWorkflowSayResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.session.workflow.set`

Run: `mammoth agent session workflow set`. Exact input fields: `mammoth schema get agent.session.workflow.set`.

Example: `mammoth agent session workflow set SESSION_ID OFFER_ID --input '{"project_id": 12, "workflow_id": 77}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentSessionWorkflowSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.turn.cancel`

Run: `mammoth agent turn cancel`. Exact input fields: `mammoth schema get agent.turn.cancel`.

Example: `mammoth agent turn cancel resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentTurnCancelResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.turn.need`

Run: `mammoth agent turn need`. Exact input fields: `mammoth schema get agent.turn.need`.

Example: `mammoth agent turn need SESSION_ID TURN_ID --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentTurnNeedResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.turn.rate`

Run: `mammoth agent turn rate`. Exact input fields: `mammoth schema get agent.turn.rate`.

Example: `mammoth agent turn rate resource-123 resource-123 --input '{"rating": "up"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentTurnRateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
