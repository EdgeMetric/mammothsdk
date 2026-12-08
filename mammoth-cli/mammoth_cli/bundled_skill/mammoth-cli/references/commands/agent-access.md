# `agent-access` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `agent.access.alert.create`

Run: `mammoth agent access alert create`. Exact input fields: `mammoth schema get agent.access.alert.create`.

Example: `mammoth agent access alert create --input '{"when": "Tell me if weekly revenue falls by 10%", "condition": {"file_id": 101, "date_column": "Order date", "column": "Revenue", "fn": "sum", "grain": "week", "rule": "falls_by", "amount": 10, "unit": "percent"}, "channels": ["email"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAlertCreateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.delete`

Run: `mammoth agent access alert delete`. Exact input fields: `mammoth schema get agent.access.alert.delete`.

Example: `mammoth agent access alert delete resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAlertDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.draft`

Run: `mammoth agent access alert draft`. Exact input fields: `mammoth schema get agent.access.alert.draft`.

Example: `mammoth agent access alert draft --input '{"intent": "Tell me if weekly revenue falls by 10%"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAlertDraftResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.list`

Run: `mammoth agent access alert list`. Exact input fields: `mammoth schema get agent.access.alert.list`.

Example: `mammoth agent access alert list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAlertListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.pause`

Run: `mammoth agent access alert pause`. Exact input fields: `mammoth schema get agent.access.alert.pause`.

Example: `mammoth agent access alert pause alert-123 --input '{"days": 7}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAlertPauseResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.preview`

Run: `mammoth agent access alert preview`. Exact input fields: `mammoth schema get agent.access.alert.preview`.

Example: `mammoth agent access alert preview 101 --input '{"date_column": "Order date", "column": "Revenue", "rule": "falls_by", "amount": 10}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAlertPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.alert.update`

Run: `mammoth agent access alert update`. Exact input fields: `mammoth schema get agent.access.alert.update`.

Example: `mammoth agent access alert update alert-123 --input '{"when": "Tell me if weekly revenue falls by 15%", "condition": {"file_id": 101, "date_column": "Order date", "column": "Revenue", "rule": "falls_by", "amount": 15}}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAlertUpdateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.get`

Run: `mammoth agent access analytics get`. Exact input fields: `mammoth schema get agent.access.analytics.get`.

Example: `mammoth agent access analytics get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnalyticsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.dismiss`

Run: `mammoth agent access analytics unanswered dismiss`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.dismiss`.

Example: `mammoth agent access analytics unanswered dismiss KEY --input '{"question": "What was revenue last year?", "reason": "hide"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnalyticsUnansweredDismissResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.restore`

Run: `mammoth agent access analytics unanswered restore`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.restore`.

Example: `mammoth agent access analytics unanswered restore Status`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnalyticsUnansweredRestoreResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.tell-mammoth`

Run: `mammoth agent access analytics unanswered tell-mammoth`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.tell-mammoth`.

Example: `mammoth agent access analytics unanswered tell-mammoth Status --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAnalyticsUnansweredTellMammothResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.try`

Run: `mammoth agent access analytics unanswered try`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.try`.

Example: `mammoth agent access analytics unanswered try Status`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnalyticsUnansweredTryResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.try-get`

Run: `mammoth agent access analytics unanswered try-get`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.try-get`.

Example: `mammoth agent access analytics unanswered try-get resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnalyticsUnansweredTryGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.analytics.unanswered.wait-for-data`

Run: `mammoth agent access analytics unanswered wait-for-data`. Exact input fields: `mammoth schema get agent.access.analytics.unanswered.wait-for-data`.

Example: `mammoth agent access analytics unanswered wait-for-data Status --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAnalyticsUnansweredWaitForDataResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.auto`

Run: `mammoth agent access announcement auto`. Exact input fields: `mammoth schema get agent.access.announcement.auto`.

Example: `mammoth agent access announcement auto --input '{"on": true}' --yes`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `AgentAccessAnnouncementAutoResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.change`

Run: `mammoth agent access announcement change`. Exact input fields: `mammoth schema get agent.access.announcement.change`.

Example: `mammoth agent access announcement change 12 --input '{"subject": "New in Ask", "body": "You can now ask by email.", "room_ids": [12]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.create`

Run: `mammoth agent access announcement create`. Exact input fields: `mammoth schema get agent.access.announcement.create`.

Example: `mammoth agent access announcement create --input '{"subject": "New in Ask", "body": "You can now ask by email.", "room_ids": [12], "repeat": null}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.dismiss`

Run: `mammoth agent access announcement dismiss`. Exact input fields: `mammoth schema get agent.access.announcement.dismiss`.

Example: `mammoth agent access announcement dismiss 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementDismissResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.dismiss-mine`

Run: `mammoth agent access announcement dismiss-mine`. Exact input fields: `mammoth schema get agent.access.announcement.dismiss-mine`.

Example: `mammoth agent access announcement dismiss-mine 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementDismissMineResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.list`

Run: `mammoth agent access announcement list`. Exact input fields: `mammoth schema get agent.access.announcement.list`.

Example: `mammoth agent access announcement list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.mine`

Run: `mammoth agent access announcement mine`. Exact input fields: `mammoth schema get agent.access.announcement.mine`.

Example: `mammoth agent access announcement mine`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementMineResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.reach`

Run: `mammoth agent access announcement reach`. Exact input fields: `mammoth schema get agent.access.announcement.reach`.

Example: `mammoth agent access announcement reach --input '{"room_ids": [12]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementReachResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.send`

Run: `mammoth agent access announcement send`. Exact input fields: `mammoth schema get agent.access.announcement.send`.

Example: `mammoth agent access announcement send 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAnnouncementSendResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.announcement.stop`

Run: `mammoth agent access announcement stop`. Exact input fields: `mammoth schema get agent.access.announcement.stop`.

Example: `mammoth agent access announcement stop 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAnnouncementStopResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.discovery`

Run: `mammoth agent access ask-data discovery`. Exact input fields: `mammoth schema get agent.access.ask-data.discovery`.

Example: `mammoth agent access ask-data discovery`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataDiscoveryResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.files`

Run: `mammoth agent access ask-data files`. Exact input fields: `mammoth schema get agent.access.ask-data.files`.

Example: `mammoth agent access ask-data files`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataFilesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.folders`

Run: `mammoth agent access ask-data folders`. Exact input fields: `mammoth schema get agent.access.ask-data.folders`.

Example: `mammoth agent access ask-data folders`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataFoldersResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.get`

Run: `mammoth agent access ask-data get`. Exact input fields: `mammoth schema get agent.access.ask-data.get`.

Example: `mammoth agent access ask-data get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.save`

Run: `mammoth agent access ask-data save`. Exact input fields: `mammoth schema get agent.access.ask-data.save`.

Example: `mammoth agent access ask-data save --input '{"files": [101, 102], "projects": [7], "explore_cards": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.table-change`

Run: `mammoth agent access ask-data table-change`. Exact input fields: `mammoth schema get agent.access.ask-data.table-change`.

Example: `mammoth agent access ask-data table-change 101 --input '{"use": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataTableChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.tables`

Run: `mammoth agent access ask-data tables`. Exact input fields: `mammoth schema get agent.access.ask-data.tables`.

Example: `mammoth agent access ask-data tables`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataTablesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.tables-confirm`

Run: `mammoth agent access ask-data tables-confirm`. Exact input fields: `mammoth schema get agent.access.ask-data.tables-confirm`.

Example: `mammoth agent access ask-data tables-confirm`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataTablesConfirmResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.ask-data.welcome`

Run: `mammoth agent access ask-data welcome`. Exact input fields: `mammoth schema get agent.access.ask-data.welcome`.

Example: `mammoth agent access ask-data welcome`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskDataWelcomeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.asked.dismiss-proposal`

Run: `mammoth agent access asked dismiss-proposal`. Exact input fields: `mammoth schema get agent.access.asked.dismiss-proposal`.

Example: `mammoth agent access asked dismiss-proposal Status`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskedDismissProposalResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.asked.get`

Run: `mammoth agent access asked get`. Exact input fields: `mammoth schema get agent.access.asked.get`.

Example: `mammoth agent access asked get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskedGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.asked.unverify`

Run: `mammoth agent access asked unverify`. Exact input fields: `mammoth schema get agent.access.asked.unverify`.

Example: `mammoth agent access asked unverify 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAskedUnverifyResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.asked.verify`

Run: `mammoth agent access asked verify`. Exact input fields: `mammoth schema get agent.access.asked.verify`.

Example: `mammoth agent access asked verify SESSION_ID TURN_ID --input '{"question": "Revenue by month", "keys": ["KEY"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskedVerifyResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.askers`

Run: `mammoth agent access askers`. Exact input fields: `mammoth schema get agent.access.askers`.

Example: `mammoth agent access askers 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAskersResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.digest`

Run: `mammoth agent access assistant digest`. Exact input fields: `mammoth schema get agent.access.assistant.digest`.

Example: `mammoth agent access assistant digest --input '{"schedule": "weekly", "day": "monday", "hour": 8}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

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

Example: `mammoth agent access assistant main-room 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantMainRoomResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.brief`

Run: `mammoth agent access assistant person brief`. Exact input fields: `mammoth schema get agent.access.assistant.person.brief`.

Example: `mammoth agent access assistant person brief 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonBriefResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.brief-update`

Run: `mammoth agent access assistant person brief-update`. Exact input fields: `mammoth schema get agent.access.assistant.person.brief-update`.

Example: `mammoth agent access assistant person brief-update 42 --input '{"answer_style": "balanced"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonBriefUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.cancel-email-move`

Run: `mammoth agent access assistant person cancel-email-move`. Exact input fields: `mammoth schema get agent.access.assistant.person.cancel-email-move`.

Example: `mammoth agent access assistant person cancel-email-move 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonCancelEmailMoveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.digest`

Run: `mammoth agent access assistant person digest`. Exact input fields: `mammoth schema get agent.access.assistant.person.digest`.

Example: `mammoth agent access assistant person digest 42 --input '{"schedule": "daily", "hour": 8}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonDigestResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.get`

Run: `mammoth agent access assistant person get`. Exact input fields: `mammoth schema get agent.access.assistant.person.get`.

Example: `mammoth agent access assistant person get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.main-room`

Run: `mammoth agent access assistant person main-room`. Exact input fields: `mammoth schema get agent.access.assistant.person.main-room`.

Example: `mammoth agent access assistant person main-room 42 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessAssistantPersonMainRoomResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.move-email`

Run: `mammoth agent access assistant person move-email`. Exact input fields: `mammoth schema get agent.access.assistant.person.move-email`.

Example: `mammoth agent access assistant person move-email 42 --input '{"email": "new@example.com"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessAssistantPersonMoveEmailResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.assistant.person.preview-block`

Run: `mammoth agent access assistant person preview-block`. Exact input fields: `mammoth schema get agent.access.assistant.person.preview-block`.

Example: `mammoth agent access assistant person preview-block 42 --input '{"about": "Revenue this week", "shape": "words"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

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

### `agent.access.canvas.addables`

Run: `mammoth agent access canvas addables`. Exact input fields: `mammoth schema get agent.access.canvas.addables`.

Example: `mammoth agent access canvas addables`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasAddablesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.create`

Run: `mammoth agent access canvas create`. Exact input fields: `mammoth schema get agent.access.canvas.create`.

Example: `mammoth agent access canvas create --input '{"name": "Weekly numbers"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.delete`

Run: `mammoth agent access canvas delete`. Exact input fields: `mammoth schema get agent.access.canvas.delete`.

Example: `mammoth agent access canvas delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessCanvasDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.figure-add`

Run: `mammoth agent access canvas figure-add`. Exact input fields: `mammoth schema get agent.access.canvas.figure-add`.

Example: `mammoth agent access canvas figure-add 12 4567 --input '{"title": "Revenue by region", "figure": {"kind": "bar"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasFigureAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.get`

Run: `mammoth agent access canvas get`. Exact input fields: `mammoth schema get agent.access.canvas.get`.

Example: `mammoth agent access canvas get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.list`

Run: `mammoth agent access canvas list`. Exact input fields: `mammoth schema get agent.access.canvas.list`.

Example: `mammoth agent access canvas list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.objects-save`

Run: `mammoth agent access canvas objects-save`. Exact input fields: `mammoth schema get agent.access.canvas.objects-save`.

Example: `mammoth agent access canvas objects-save 12 --input '{"base_version": 3, "objects": [{"id": "o1", "kind": "text", "x": 0, "y": 0, "w": 200, "h": 80, "z": 1, "text": "Notes"}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasObjectsSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.rename`

Run: `mammoth agent access canvas rename`. Exact input fields: `mammoth schema get agent.access.canvas.rename`.

Example: `mammoth agent access canvas rename 12 --input '{"name": "Weekly numbers v2"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasRenameResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.snippet-add`

Run: `mammoth agent access canvas snippet-add`. Exact input fields: `mammoth schema get agent.access.canvas.snippet-add`.

Example: `mammoth agent access canvas snippet-add 12 session-123 --input '{"text": "Revenue rose 8% in March."}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasSnippetAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.star`

Run: `mammoth agent access canvas star`. Exact input fields: `mammoth schema get agent.access.canvas.star`.

Example: `mammoth agent access canvas star 12 fig-1 --input '{"on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasStarResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.stars`

Run: `mammoth agent access canvas stars`. Exact input fields: `mammoth schema get agent.access.canvas.stars`.

Example: `mammoth agent access canvas stars`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasStarsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.canvas.tile-add`

Run: `mammoth agent access canvas tile-add`. Exact input fields: `mammoth schema get agent.access.canvas.tile-add`.

Example: `mammoth agent access canvas tile-add 12 --input '{"kind": "chart", "ref": 55, "size": "m"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessCanvasTileAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chart-excel`

Run: `mammoth agent access chart-excel`. Exact input fields: `mammoth schema get agent.access.chart-excel`.

Example: `mammoth agent access chart-excel --input '{"title": "Revenue by region", "columns": [{"key": "region", "label": "Region", "kind": "text"}, {"key": "revenue", "label": "Revenue", "kind": "number"}], "rows": [{"region": "East", "revenue": 120.5}], "chart": {"kind": "bar", "category": "region", "series": ["revenue"]}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChartExcelResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chart.save`

Run: `mammoth agent access chart save`. Exact input fields: `mammoth schema get agent.access.chart.save`.

Example: `mammoth agent access chart save resource-123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChartSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.chart.edit`

Run: `mammoth agent access chat chart edit`. Exact input fields: `mammoth schema get agent.access.chat.chart.edit`.

Example: `mammoth agent access chat chart edit session-123 --input '{"chart": "msg-1:0", "view_id": 4567, "title": "Revenue by region", "figure": {"kind": "bar"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChatChartEditResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.chart.list`

Run: `mammoth agent access chat chart list`. Exact input fields: `mammoth schema get agent.access.chat.chart.list`.

Example: `mammoth agent access chat chart list resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChatChartListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.chart.undo`

Run: `mammoth agent access chat chart undo`. Exact input fields: `mammoth schema get agent.access.chat.chart.undo`.

Example: `mammoth agent access chat chart undo session-123 --input '{"chart": "msg-1:0"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessChatChartUndoResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.share-people`

Run: `mammoth agent access chat share-people`. Exact input fields: `mammoth schema get agent.access.chat.share-people`.

Example: `mammoth agent access chat share-people`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChatSharePeopleResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.share.get`

Run: `mammoth agent access chat share get`. Exact input fields: `mammoth schema get agent.access.chat.share.get`.

Example: `mammoth agent access chat share get resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessChatShareGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.share.refresh`

Run: `mammoth agent access chat share refresh`. Exact input fields: `mammoth schema get agent.access.chat.share.refresh`.

Example: `mammoth agent access chat share refresh resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessChatShareRefreshResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.chat.share.set`

Run: `mammoth agent access chat share set`. Exact input fields: `mammoth schema get agent.access.chat.share.set`.

Example: `mammoth agent access chat share set session-123 --input '{"access": "people", "people": [42, 43]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessChatShareSetResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore-list.get`

Run: `mammoth agent access explore-list get`. Exact input fields: `mammoth schema get agent.access.explore-list.get`.

Example: `mammoth agent access explore-list get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreListGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore-list.save`

Run: `mammoth agent access explore-list save`. Exact input fields: `mammoth schema get agent.access.explore-list.save`.

Example: `mammoth agent access explore-list save --input '{"add": [101], "remove": [102]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreListSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.cards`

Run: `mammoth agent access explore cards`. Exact input fields: `mammoth schema get agent.access.explore.cards`.

Example: `mammoth agent access explore cards 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreCardsResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.display`

Run: `mammoth agent access explore display`. Exact input fields: `mammoth schema get agent.access.explore.display`.

Example: `mammoth agent access explore display 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreDisplayResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.download`

Run: `mammoth agent access explore download`. Exact input fields: `mammoth schema get agent.access.explore.download`.

Example: `mammoth agent access explore download 4567 --input '{"format": "csv", "condition": null}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreDownloadResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.files`

Run: `mammoth agent access explore files`. Exact input fields: `mammoth schema get agent.access.explore.files`.

Example: `mammoth agent access explore files`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreFilesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.highlights`

Run: `mammoth agent access explore highlights`. Exact input fields: `mammoth schema get agent.access.explore.highlights`.

Example: `mammoth agent access explore highlights 4567 --input '{"breakdown": "Region", "number": "Revenue", "groups": [{"key": "East", "total": 120.5}, {"key": "West", "total": 80}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreHighlightsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.preview`

Run: `mammoth agent access explore preview`. Exact input fields: `mammoth schema get agent.access.explore.preview`.

Example: `mammoth agent access explore preview 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExplorePreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.explore.questions`

Run: `mammoth agent access explore questions`. Exact input fields: `mammoth schema get agent.access.explore.questions`.

Example: `mammoth agent access explore questions 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessExploreQuestionsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.file-reach`

Run: `mammoth agent access file-reach`. Exact input fields: `mammoth schema get agent.access.file-reach`.

Example: `mammoth agent access file-reach 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessFileReachResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.first-visit.prepare`

Run: `mammoth agent access first-visit prepare`. Exact input fields: `mammoth schema get agent.access.first-visit.prepare`.

Example: `mammoth agent access first-visit prepare`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessFirstVisitPrepareResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.give`

Run: `mammoth agent access grant give`. Exact input fields: `mammoth schema get agent.access.grant.give`.

Example: `mammoth agent access grant give --input '{"emails": ["analyst@example.com"], "level": "ask", "items": [{"project_id": 1}]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessGrantGiveResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.list`

Run: `mammoth agent access grant list`. Exact input fields: `mammoth schema get agent.access.grant.list`.

Example: `mammoth agent access grant list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessGrantListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.move-room`

Run: `mammoth agent access grant move-room`. Exact input fields: `mammoth schema get agent.access.grant.move-room`.

Example: `mammoth agent access grant move-room 45 7 --yes --confirm 45`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `AgentAccessGrantMoveRoomResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.previous`

Run: `mammoth agent access grant previous`. Exact input fields: `mammoth schema get agent.access.grant.previous`.

Example: `mammoth agent access grant previous --input '{"email": "ana@example.com"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessGrantPreviousResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.remove-room`

Run: `mammoth agent access grant remove-room`. Exact input fields: `mammoth schema get agent.access.grant.remove-room`.

Example: `mammoth agent access grant remove-room 45 7 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessGrantRemoveRoomResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.reset-to-preset`

Run: `mammoth agent access grant reset-to-preset`. Exact input fields: `mammoth schema get agent.access.grant.reset-to-preset`.

Example: `mammoth agent access grant reset-to-preset 45 --yes --confirm 45`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `AgentAccessGrantResetToPresetResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.revoke`

Run: `mammoth agent access grant revoke`. Exact input fields: `mammoth schema get agent.access.grant.revoke`.

Example: `mammoth agent access grant revoke 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessGrantRevokeResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.send-invite`

Run: `mammoth agent access grant send-invite`. Exact input fields: `mammoth schema get agent.access.grant.send-invite`.

Example: `mammoth agent access grant send-invite 45 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessGrantSendInviteResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.update`

Run: `mammoth agent access grant update`. Exact input fields: `mammoth schema get agent.access.grant.update`.

Example: `mammoth agent access grant update 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessGrantUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.grant.welcome-draft`

Run: `mammoth agent access grant welcome-draft`. Exact input fields: `mammoth schema get agent.access.grant.welcome-draft`.

Example: `mammoth agent access grant welcome-draft --input '{"items": [{"project_id": 12}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessGrantWelcomeDraftResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.invite-preview`

Run: `mammoth agent access invite-preview`. Exact input fields: `mammoth schema get agent.access.invite-preview`.

Example: `mammoth agent access invite-preview --input '{"email": "ana@example.com", "room_id": 7, "note": "Welcome"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessInvitePreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.main-room.get`

Run: `mammoth agent access main-room get`. Exact input fields: `mammoth schema get agent.access.main-room.get`.

Example: `mammoth agent access main-room get 7 --input '{"email": "ana@example.com"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMainRoomGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.main-room.pick`

Run: `mammoth agent access main-room pick`. Exact input fields: `mammoth schema get agent.access.main-room.pick`.

Example: `mammoth agent access main-room pick 7 --input '{"email": "ana@example.com"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMainRoomPickResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.me`

Run: `mammoth agent access me`. Exact input fields: `mammoth schema get agent.access.me`.

Example: `mammoth agent access me`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.menu.get`

Run: `mammoth agent access menu get`. Exact input fields: `mammoth schema get agent.access.menu.get`.

Example: `mammoth agent access menu get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMenuGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.menu.save`

Run: `mammoth agent access menu save`. Exact input fields: `mammoth schema get agent.access.menu.save`.

Example: `mammoth agent access menu save --input '{"menu": {"order": ["chats", "today"], "snippets": false}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMenuSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.get`

Run: `mammoth agent access my-agent get`. Exact input fields: `mammoth schema get agent.access.my-agent.get`.

Example: `mammoth agent access my-agent get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.guess`

Run: `mammoth agent access my-agent guess`. Exact input fields: `mammoth schema get agent.access.my-agent.guess`.

Example: `mammoth agent access my-agent guess`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentGuessResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.prepare`

Run: `mammoth agent access my-agent prepare`. Exact input fields: `mammoth schema get agent.access.my-agent.prepare`.

Example: `mammoth agent access my-agent prepare`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentPrepareResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.tile.add`

Run: `mammoth agent access my-agent tile add`. Exact input fields: `mammoth schema get agent.access.my-agent.tile.add`.

Example: `mammoth agent access my-agent tile add 123 --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentTileAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.tile.add-verified`

Run: `mammoth agent access my-agent tile add-verified`. Exact input fields: `mammoth schema get agent.access.my-agent.tile.add-verified`.

Example: `mammoth agent access my-agent tile add-verified 123 --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentTileAddVerifiedResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.tile.list`

Run: `mammoth agent access my-agent tile list`. Exact input fields: `mammoth schema get agent.access.my-agent.tile.list`.

Example: `mammoth agent access my-agent tile list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentTileListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.undo`

Run: `mammoth agent access my-agent undo`. Exact input fields: `mammoth schema get agent.access.my-agent.undo`.

Example: `mammoth agent access my-agent undo change-abc --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentUndoResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.my-agent.update`

Run: `mammoth agent access my-agent update`. Exact input fields: `mammoth schema get agent.access.my-agent.update`.

Example: `mammoth agent access my-agent update --input '{"words": "I run EMEA sales.", "answer_style": "charts"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessMyAgentUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.offer.answer`

Run: `mammoth agent access offer answer`. Exact input fields: `mammoth schema get agent.access.offer.answer`.

Example: `mammoth agent access offer answer fact-abc --input '{"keep": true}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessOfferAnswerResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.offer.next`

Run: `mammoth agent access offer next`. Exact input fields: `mammoth schema get agent.access.offer.next`.

Example: `mammoth agent access offer next`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessOfferNextResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.people`

Run: `mammoth agent access people`. Exact input fields: `mammoth schema get agent.access.people`.

Example: `mammoth agent access people`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessPeopleResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.pin.add`

Run: `mammoth agent access pin add`. Exact input fields: `mammoth schema get agent.access.pin.add`.

Example: `mammoth agent access pin add session-abc turn-def --input '{"title": "Revenue by region"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessPinAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.pin.list`

Run: `mammoth agent access pin list`. Exact input fields: `mammoth schema get agent.access.pin.list`.

Example: `mammoth agent access pin list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessPinListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.pin.remove`

Run: `mammoth agent access pin remove`. Exact input fields: `mammoth schema get agent.access.pin.remove`.

Example: `mammoth agent access pin remove 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessPinRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.pin.unwatch`

Run: `mammoth agent access pin unwatch`. Exact input fields: `mammoth schema get agent.access.pin.unwatch`.

Example: `mammoth agent access pin unwatch 123 --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessPinUnwatchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.pin.watch`

Run: `mammoth agent access pin watch`. Exact input fields: `mammoth schema get agent.access.pin.watch`.

Example: `mammoth agent access pin watch 123 --input '{"op": "above", "value": 1000, "channel": "email"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessPinWatchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.reach`

Run: `mammoth agent access reach`. Exact input fields: `mammoth schema get agent.access.reach`.

Example: `mammoth agent access reach`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessReachResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.report.act`

Run: `mammoth agent access report act`. Exact input fields: `mammoth schema get agent.access.report.act`.

Example: `mammoth agent access report act report-123 --input '{"action": "pause"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessReportActResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.report.list`

Run: `mammoth agent access report list`. Exact input fields: `mammoth schema get agent.access.report.list`.

Example: `mammoth agent access report list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessReportListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.request.add-to-context`

Run: `mammoth agent access request add-to-context`. Exact input fields: `mammoth schema get agent.access.request.add-to-context`.

Example: `mammoth agent access request add-to-context 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRequestAddToContextResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.request.create`

Run: `mammoth agent access request create`. Exact input fields: `mammoth schema get agent.access.request.create`.

Example: `mammoth agent access request create --input '{"kind": "access", "text": "Please share the Sales project"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRequestCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.request.list`

Run: `mammoth agent access request list`. Exact input fields: `mammoth schema get agent.access.request.list`.

Example: `mammoth agent access request list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRequestListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.request.mine`

Run: `mammoth agent access request mine`. Exact input fields: `mammoth schema get agent.access.request.mine`.

Example: `mammoth agent access request mine resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRequestMineResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.request.resolve`

Run: `mammoth agent access request resolve`. Exact input fields: `mammoth schema get agent.access.request.resolve`.

Example: `mammoth agent access request resolve 123 --input '{"status": "done"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessRequestResolveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room-map`

Run: `mammoth agent access room-map`. Exact input fields: `mammoth schema get agent.access.room-map`.

Example: `mammoth agent access room-map`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomMapResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.dashboard-hidden`

Run: `mammoth agent access room dashboard-hidden`. Exact input fields: `mammoth schema get agent.access.room.dashboard-hidden`.

Example: `mammoth agent access room dashboard-hidden 7 31 --input '{"hidden": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomDashboardHiddenResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.dashboards`

Run: `mammoth agent access room dashboards`. Exact input fields: `mammoth schema get agent.access.room.dashboards`.

Example: `mammoth agent access room dashboards 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomDashboardsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.engagement`

Run: `mammoth agent access room engagement`. Exact input fields: `mammoth schema get agent.access.room.engagement`.

Example: `mammoth agent access room engagement 7 --input '{"days": 14}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomEngagementResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.invite-ask`

Run: `mammoth agent access room invite-ask`. Exact input fields: `mammoth schema get agent.access.room.invite-ask`.

Example: `mammoth agent access room invite-ask 7 --input '{"email": "ana@example.com", "reason": "Works on the EU accounts"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessRoomInviteAskResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.invite-cancel`

Run: `mammoth agent access room invite-cancel`. Exact input fields: `mammoth schema get agent.access.room.invite-cancel`.

Example: `mammoth agent access room invite-cancel 7 19 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessRoomInviteCancelResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.people`

Run: `mammoth agent access room people`. Exact input fields: `mammoth schema get agent.access.room.people`.

Example: `mammoth agent access room people 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomPeopleResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.split.get`

Run: `mammoth agent access room split get`. Exact input fields: `mammoth schema get agent.access.room.split.get`.

Example: `mammoth agent access room split get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomSplitGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.split.set`

Run: `mammoth agent access room split set`. Exact input fields: `mammoth schema get agent.access.room.split.set`.

Example: `mammoth agent access room split set 7 --input '{"email": "ana@example.com", "values": {"region": ["EU", "UK"]}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomSplitSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.room.split.values`

Run: `mammoth agent access room split values`. Exact input fields: `mammoth schema get agent.access.room.split.values`.

Example: `mammoth agent access room split values 7 --input '{"column": "region"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRoomSplitValuesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.rules.get`

Run: `mammoth agent access rules get`. Exact input fields: `mammoth schema get agent.access.rules.get`.

Example: `mammoth agent access rules get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRulesGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.rules.save`

Run: `mammoth agent access rules save`. Exact input fields: `mammoth schema get agent.access.rules.save`.

Example: `mammoth agent access rules save --input '{"rules": ["Show money in EUR."]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessRulesSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.settings.get`

Run: `mammoth agent access settings get`. Exact input fields: `mammoth schema get agent.access.settings.get`.

Example: `mammoth agent access settings get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessSettingsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.settings.update`

Run: `mammoth agent access settings update`. Exact input fields: `mammoth schema get agent.access.settings.update`.

Example: `mammoth agent access settings update --input '{"enabled": true}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `AgentAccessSettingsUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.slack.disconnect`

Run: `mammoth agent access slack disconnect`. Exact input fields: `mammoth schema get agent.access.slack.disconnect`.

Example: `mammoth agent access slack disconnect --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessSlackDisconnectResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.slack.get`

Run: `mammoth agent access slack get`. Exact input fields: `mammoth schema get agent.access.slack.get`.

Example: `mammoth agent access slack get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessSlackGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.slack.link-code`

Run: `mammoth agent access slack link-code`. Exact input fields: `mammoth schema get agent.access.slack.link-code`.

Example: `mammoth agent access slack link-code`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessSlackLinkCodeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.slack.resolve-waiting`

Run: `mammoth agent access slack resolve-waiting`. Exact input fields: `mammoth schema get agent.access.slack.resolve-waiting`.

Example: `mammoth agent access slack resolve-waiting 12 --input '{"action": "give"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessSlackResolveWaitingResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.start-over`

Run: `mammoth agent access start-over`. Exact input fields: `mammoth schema get agent.access.start-over`.

Example: `mammoth agent access start-over --input '{"delete_chats": false, "delete_snippets": false}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessStartOverResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.start-screen.chart`

Run: `mammoth agent access start-screen chart`. Exact input fields: `mammoth schema get agent.access.start-screen.chart`.

Example: `mammoth agent access start-screen chart session-abc message-def --input '{"chart_index": 0}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessStartScreenChartResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today`

Run: `mammoth agent access today`. Exact input fields: `mammoth schema get agent.access.today`.

Example: `mammoth agent access today`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.ask`

Run: `mammoth agent access today ask`. Exact input fields: `mammoth schema get agent.access.today.ask`.

Example: `mammoth agent access today ask --input '{"question": "Why did revenue fall in March?"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAskResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.about`

Run: `mammoth agent access today asks about`. Exact input fields: `mammoth schema get agent.access.today.asks.about`.

Example: `mammoth agent access today asks about`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksAboutResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.get`

Run: `mammoth agent access today asks get`. Exact input fields: `mammoth schema get agent.access.today.asks.get`.

Example: `mammoth agent access today asks get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.ideas`

Run: `mammoth agent access today asks ideas`. Exact input fields: `mammoth schema get agent.access.today.asks.ideas`.

Example: `mammoth agent access today asks ideas`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksIdeasResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.request`

Run: `mammoth agent access today asks request`. Exact input fields: `mammoth schema get agent.access.today.asks.request`.

Example: `mammoth agent access today asks request ask-abc --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessTodayAsksRequestResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.reset`

Run: `mammoth agent access today asks reset`. Exact input fields: `mammoth schema get agent.access.today.asks.reset`.

Example: `mammoth agent access today asks reset --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessTodayAsksResetResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.reword`

Run: `mammoth agent access today asks reword`. Exact input fields: `mammoth schema get agent.access.today.asks.reword`.

Example: `mammoth agent access today asks reword ask-abc --input '{"text": "Revenue by region this quarter"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksRewordResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.save`

Run: `mammoth agent access today asks save`. Exact input fields: `mammoth schema get agent.access.today.asks.save`.

Example: `mammoth agent access today asks save --input '{"texts": ["Revenue by region", "Top customers"]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.skip`

Run: `mammoth agent access today asks skip`. Exact input fields: `mammoth schema get agent.access.today.asks.skip`.

Example: `mammoth agent access today asks skip`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksSkipResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.check`

Run: `mammoth agent access today block check`. Exact input fields: `mammoth schema get agent.access.today.block.check`.

Example: `mammoth agent access today block check --input '{"about": "Revenue this month against last month"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockCheckResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.explore`

Run: `mammoth agent access today block explore`. Exact input fields: `mammoth schema get agent.access.today.block.explore`.

Example: `mammoth agent access today block explore --input '{"block": {"about": "Revenue by month", "shape": "chart"}, "by": "region"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockExploreResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.follow-ups`

Run: `mammoth agent access today block follow-ups`. Exact input fields: `mammoth schema get agent.access.today.block.follow-ups`.

Example: `mammoth agent access today block follow-ups --input '{"about": "Revenue this month against last month"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockFollowUpsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.preview`

Run: `mammoth agent access today block preview`. Exact input fields: `mammoth schema get agent.access.today.block.preview`.

Example: `mammoth agent access today block preview --input '{"about": "Revenue this month against last month", "shape": "chart"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.suggest`

Run: `mammoth agent access today block suggest`. Exact input fields: `mammoth schema get agent.access.today.block.suggest`.

Example: `mammoth agent access today block suggest --input '{"current": [{"about": "Revenue this month"}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockSuggestResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.fact.forget`

Run: `mammoth agent access today fact forget`. Exact input fields: `mammoth schema get agent.access.today.fact.forget`.

Example: `mammoth agent access today fact forget fact-abc --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayFactForgetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.issue.get`

Run: `mammoth agent access today issue get`. Exact input fields: `mammoth schema get agent.access.today.issue.get`.

Example: `mammoth agent access today issue get --input '{"no": 3}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayIssueGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.issue.list`

Run: `mammoth agent access today issue list`. Exact input fields: `mammoth schema get agent.access.today.issue.list`.

Example: `mammoth agent access today issue list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayIssueListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.seen`

Run: `mammoth agent access today seen`. Exact input fields: `mammoth schema get agent.access.today.seen`.

Example: `mammoth agent access today seen`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodaySeenResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.tree`

Run: `mammoth agent access tree`. Exact input fields: `mammoth schema get agent.access.tree`.

Example: `mammoth agent access tree`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTreeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.usage`

Run: `mammoth agent access usage`. Exact input fields: `mammoth schema get agent.access.usage`.

Example: `mammoth agent access usage`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessUsageResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.welcome`

Run: `mammoth agent access welcome`. Exact input fields: `mammoth schema get agent.access.welcome`.

Example: `mammoth agent access welcome`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessWelcomeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.your-data`

Run: `mammoth agent access your-data`. Exact input fields: `mammoth schema get agent.access.your-data`.

Example: `mammoth agent access your-data`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessYourDataResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
