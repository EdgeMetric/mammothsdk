# `agent-access-assistant` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `agent.access.assistant.digest`

Run: `mammoth agent access assistant digest`. Exact input fields: `mammoth schema get agent.access.assistant.digest`.

Example: `mammoth agent access assistant digest --input '{"hour": 9}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantDigestResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.forget-fact`

Run: `mammoth agent access assistant forget-fact`. Exact input fields: `mammoth schema get agent.access.assistant.forget-fact`.

Example: `mammoth agent access assistant forget-fact resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAssistantForgetFactResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.get`

Run: `mammoth agent access assistant get`. Exact input fields: `mammoth schema get agent.access.assistant.get`.

Example: `mammoth agent access assistant get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.keep-fact`

Run: `mammoth agent access assistant keep-fact`. Exact input fields: `mammoth schema get agent.access.assistant.keep-fact`.

Example: `mammoth agent access assistant keep-fact resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantKeepFactResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.main-room`

Run: `mammoth agent access assistant main-room`. Exact input fields: `mammoth schema get agent.access.assistant.main-room`.

Example: `mammoth agent access assistant main-room 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantMainRoomResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.brief`

Run: `mammoth agent access assistant person brief`. Exact input fields: `mammoth schema get agent.access.assistant.person.brief`.

Example: `mammoth agent access assistant person brief 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonBriefResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.brief-update`

Run: `mammoth agent access assistant person brief-update`. Exact input fields: `mammoth schema get agent.access.assistant.person.brief-update`.

Example: `mammoth agent access assistant person brief-update 123 --input '{"shown_name": "Priya"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonBriefUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.cancel-email-move`

Run: `mammoth agent access assistant person cancel-email-move`. Exact input fields: `mammoth schema get agent.access.assistant.person.cancel-email-move`.

Example: `mammoth agent access assistant person cancel-email-move 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonCancelEmailMoveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.digest`

Run: `mammoth agent access assistant person digest`. Exact input fields: `mammoth schema get agent.access.assistant.person.digest`.

Example: `mammoth agent access assistant person digest 123 --input '{"hour": 9}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonDigestResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.get`

Run: `mammoth agent access assistant person get`. Exact input fields: `mammoth schema get agent.access.assistant.person.get`.

Example: `mammoth agent access assistant person get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.main-room`

Run: `mammoth agent access assistant person main-room`. Exact input fields: `mammoth schema get agent.access.assistant.person.main-room`.

Example: `mammoth agent access assistant person main-room 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonMainRoomResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.move-email`

Run: `mammoth agent access assistant person move-email`. Exact input fields: `mammoth schema get agent.access.assistant.person.move-email`.

Example: `mammoth agent access assistant person move-email 123 --input '{"email": "analyst@example.com"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAssistantPersonMoveEmailResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.preview-block`

Run: `mammoth agent access assistant person preview-block`. Exact input fields: `mammoth schema get agent.access.assistant.person.preview-block`.

Example: `mammoth agent access assistant person preview-block 123 --input '{"about": "Revenue this week"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonPreviewBlockResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.summary-email`

Run: `mammoth agent access assistant person summary-email`. Exact input fields: `mammoth schema get agent.access.assistant.person.summary-email`.

Example: `mammoth agent access assistant person summary-email 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonSummaryEmailResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.summary-email-test`

Run: `mammoth agent access assistant person summary-email-test`. Exact input fields: `mammoth schema get agent.access.assistant.person.summary-email-test`.

Example: `mammoth agent access assistant person summary-email-test 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAssistantPersonSummaryEmailTestResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.undo-change`

Run: `mammoth agent access assistant person undo-change`. Exact input fields: `mammoth schema get agent.access.assistant.person.undo-change`.

Example: `mammoth agent access assistant person undo-change 123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonUndoChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.switch`

Run: `mammoth agent access assistant switch`. Exact input fields: `mammoth schema get agent.access.assistant.switch`.

Example: `mammoth agent access assistant switch --input '{"on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantSwitchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.updates`

Run: `mammoth agent access assistant updates`. Exact input fields: `mammoth schema get agent.access.assistant.updates`.

Example: `mammoth agent access assistant updates --input '{"on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantUpdatesResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
