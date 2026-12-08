# `room` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `room.agent-settings.get`

Run: `mammoth room agent-settings get`. Exact input fields: `mammoth schema get room.agent-settings.get`.

Example: `mammoth room agent-settings get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomAgentSettingsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.agent-settings.set`

Run: `mammoth room agent-settings set`. Exact input fields: `mammoth schema get room.agent-settings.set`.

Example: `mammoth room agent-settings set 123 --input '{"update": {"schedule": "weekly", "day": 0, "hour": 8}, "answer_style": "balanced"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomAgentSettingsSetResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.asks.count`

Run: `mammoth room asks count`. Exact input fields: `mammoth schema get room.asks.count`.

Example: `mammoth room asks count 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomAsksCountResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.asks.reset`

Run: `mammoth room asks reset`. Exact input fields: `mammoth schema get room.asks.reset`.

Example: `mammoth room asks reset 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomAsksResetResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.avatar.set`

Run: `mammoth room avatar set`. Exact input fields: `mammoth schema get room.avatar.set`.

Example: `mammoth room avatar set 123 --input '{"avatar": {"seed": "sales", "hue": 4}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomAvatarSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.block`

Run: `mammoth room block`. Exact input fields: `mammoth schema get room.block`.

Example: `mammoth room block --input '{"items": [{"project_id": 12}], "block": {"about": "Revenue by month", "shape": "chart"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomBlockResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.boards`

Run: `mammoth room boards`. Exact input fields: `mammoth schema get room.boards`.

Example: `mammoth room boards 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomBoardsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.builders.get`

Run: `mammoth room builders get`. Exact input fields: `mammoth schema get room.builders.get`.

Example: `mammoth room builders get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomBuildersGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.builders.set`

Run: `mammoth room builders set`. Exact input fields: `mammoth schema get room.builders.set`.

Example: `mammoth room builders set 123 --input '{"emails": ["a@example.com"]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomBuildersSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.copies.get`

Run: `mammoth room copies get`. Exact input fields: `mammoth schema get room.copies.get`.

Example: `mammoth room copies get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomCopiesGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.copies.update`

Run: `mammoth room copies update`. Exact input fields: `mammoth schema get room.copies.update`.

Example: `mammoth room copies update 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomCopiesUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.create`

Run: `mammoth room create`. Exact input fields: `mammoth schema get room.create`.

Example: `mammoth room create --input '{"name": "Revenue report"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomCreateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.add`

Run: `mammoth room dashboard add`. Exact input fields: `mammoth schema get room.dashboard.add`.

Example: `mammoth room dashboard add 123 456 --input '{"add_tables": true}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.candidates`

Run: `mammoth room dashboard candidates`. Exact input fields: `mammoth schema get room.dashboard.candidates`.

Example: `mammoth room dashboard candidates 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardCandidatesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.order`

Run: `mammoth room dashboard order`. Exact input fields: `mammoth schema get room.dashboard.order`.

Example: `mammoth room dashboard order 123 --input '{"dashboard_ids": [456, 457]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardOrderResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.remove`

Run: `mammoth room dashboard remove`. Exact input fields: `mammoth schema get room.dashboard.remove`.

Example: `mammoth room dashboard remove 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardRemoveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.rooms`

Run: `mammoth room dashboard rooms`. Exact input fields: `mammoth schema get room.dashboard.rooms`.

Example: `mammoth room dashboard rooms 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardRoomsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.to-check`

Run: `mammoth room dashboard to-check`. Exact input fields: `mammoth schema get room.dashboard.to-check`.

Example: `mammoth room dashboard to-check`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardToCheckResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.dashboard.topics`

Run: `mammoth room dashboard topics`. Exact input fields: `mammoth schema get room.dashboard.topics`.

Example: `mammoth room dashboard topics 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDashboardTopicsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.delete`

Run: `mammoth room delete`. Exact input fields: `mammoth schema get room.delete`.

Example: `mammoth room delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.discovery`

Run: `mammoth room discovery`. Exact input fields: `mammoth schema get room.discovery`.

Example: `mammoth room discovery 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDiscoveryResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.duplicate`

Run: `mammoth room duplicate`. Exact input fields: `mammoth schema get room.duplicate`.

Example: `mammoth room duplicate 123 --input '{"name": "Sales copy", "bring": {"today": false}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomDuplicateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.file-columns`

Run: `mammoth room file-columns`. Exact input fields: `mammoth schema get room.file-columns`.

Example: `mammoth room file-columns --input '{"items": [{"project_id": 12}], "file_id": 345}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomFileColumnsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.files`

Run: `mammoth room files`. Exact input fields: `mammoth schema get room.files`.

Example: `mammoth room files --input '{"items": [{"project_id": 12}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomFilesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.get`

Run: `mammoth room get`. Exact input fields: `mammoth schema get room.get`.

Example: `mammoth room get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.invite.answer`

Run: `mammoth room invite answer`. Exact input fields: `mammoth schema get room.invite.answer`.

Example: `mammoth room invite answer 77 --input '{"add": true}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomInviteAnswerResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.invite.get`

Run: `mammoth room invite get`. Exact input fields: `mammoth schema get room.invite.get`.

Example: `mammoth room invite get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomInviteGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.invite.set-mode`

Run: `mammoth room invite set-mode`. Exact input fields: `mammoth schema get room.invite.set-mode`.

Example: `mammoth room invite set-mode 123 --input '{"mode": "ask"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomInviteSetModeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.invite.waiting`

Run: `mammoth room invite waiting`. Exact input fields: `mammoth schema get room.invite.waiting`.

Example: `mammoth room invite waiting`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomInviteWaitingResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.join`

Run: `mammoth room join`. Exact input fields: `mammoth schema get room.join`.

Example: `mammoth room join 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomJoinResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.keep-value`

Run: `mammoth room keep-value`. Exact input fields: `mammoth schema get room.keep-value`.

Example: `mammoth room keep-value 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomKeepValueResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.leave`

Run: `mammoth room leave`. Exact input fields: `mammoth schema get room.leave`.

Example: `mammoth room leave 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomLeaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.list`

Run: `mammoth room list`. Exact input fields: `mammoth schema get room.list`.

Example: `mammoth room list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.map`

Run: `mammoth room map`. Exact input fields: `mammoth schema get room.map`.

Example: `mammoth room map 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomMapResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.menu.get`

Run: `mammoth room menu get`. Exact input fields: `mammoth schema get room.menu.get`.

Example: `mammoth room menu get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomMenuGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.menu.set`

Run: `mammoth room menu set`. Exact input fields: `mammoth schema get room.menu.set`.

Example: `mammoth room menu set 123 --input '{"order": ["today", "chats", "dashboards"], "snippets": false}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomMenuSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.person-alert.change`

Run: `mammoth room person-alert change`. Exact input fields: `mammoth schema get room.person-alert.change`.

Example: `mammoth room person-alert change 123 5 al_abc --input '{"when": "Revenue falls by 20% in a week", "condition": {"file_id": 345, "date_column": "Date", "rule": "falls_by", "amount": 20}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomPersonAlertChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.person-alert.list`

Run: `mammoth room person-alert list`. Exact input fields: `mammoth schema get room.person-alert.list`.

Example: `mammoth room person-alert list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomPersonAlertListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.person-alert.remove`

Run: `mammoth room person-alert remove`. Exact input fields: `mammoth schema get room.person-alert.remove`.

Example: `mammoth room person-alert remove 123 456 resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomPersonAlertRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.person-alert.set-up`

Run: `mammoth room person-alert set-up`. Exact input fields: `mammoth schema get room.person-alert.set-up`.

Example: `mammoth room person-alert set-up 123 --input '{"user_ids": [5], "alert": {"when": "Revenue falls by 10% in a week", "condition": {"file_id": 345, "date_column": "Date", "column": "Revenue", "rule": "falls_by", "amount": 10}}}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomPersonAlertSetUpResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.publish`

Run: `mammoth room publish`. Exact input fields: `mammoth schema get room.publish`.

Example: `mammoth room publish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomPublishResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.read-too.set`

Run: `mammoth room read-too set`. Exact input fields: `mammoth schema get room.read-too.set`.

Example: `mammoth room read-too set 123 345 --input '{"read": true}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomReadTooSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.reset-mine`

Run: `mammoth room reset-mine`. Exact input fields: `mammoth schema get room.reset-mine`.

Example: `mammoth room reset-mine --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomResetMineResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.retest`

Run: `mammoth room retest`. Exact input fields: `mammoth schema get room.retest`.

Example: `mammoth room retest 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRetestResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.add`

Run: `mammoth room rules add`. Exact input fields: `mammoth schema get room.rules.add`.

Example: `mammoth room rules add 123 --input '{"text": "Show money in EUR."}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRulesAddResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.groups`

Run: `mammoth room rules groups`. Exact input fields: `mammoth schema get room.rules.groups`.

Example: `mammoth room rules groups 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomRulesGroupsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.list`

Run: `mammoth room rules list`. Exact input fields: `mammoth schema get room.rules.list`.

Example: `mammoth room rules list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomRulesListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.move`

Run: `mammoth room rules move`. Exact input fields: `mammoth schema get room.rules.move`.

Example: `mammoth room rules move 123 r_abc --input '{"to": "every"}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomRulesMoveResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.set`

Run: `mammoth room rules set`. Exact input fields: `mammoth schema get room.rules.set`.

Example: `mammoth room rules set 123 --input '{"rules": ["Show money in EUR.", "Answer in plain words."]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRulesSetResult`; mutation `high_impact`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.set-every`

Run: `mammoth room rules set-every`. Exact input fields: `mammoth schema get room.rules.set-every`.

Example: `mammoth room rules set-every 123 --input '{"rules": ["Show money in EUR."]}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomRulesSetEveryResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.split`

Run: `mammoth room split`. Exact input fields: `mammoth schema get room.split`.

Example: `mammoth room split 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomSplitResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.split-folders`

Run: `mammoth room split-folders`. Exact input fields: `mammoth schema get room.split-folders`.

Example: `mammoth room split-folders`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomSplitFoldersResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.suggested-blocks`

Run: `mammoth room suggested-blocks`. Exact input fields: `mammoth schema get room.suggested-blocks`.

Example: `mammoth room suggested-blocks --input '{"items": [{"name": "Status"}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomSuggestedBlocksResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.suggestions`

Run: `mammoth room suggestions`. Exact input fields: `mammoth schema get room.suggestions`.

Example: `mammoth room suggestions --input '{"items": [{"project_id": 12}], "name": "Sales"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomSuggestionsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.table.change`

Run: `mammoth room table change`. Exact input fields: `mammoth schema get room.table.change`.

Example: `mammoth room table change 123 345 --input '{"use": true}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTableChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.table.confirm`

Run: `mammoth room table confirm`. Exact input fields: `mammoth schema get room.table.confirm`.

Example: `mammoth room table confirm 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `RoomTableConfirmResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.table.history`

Run: `mammoth room table history`. Exact input fields: `mammoth schema get room.table.history`.

Example: `mammoth room table history 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTableHistoryResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.tables`

Run: `mammoth room tables`. Exact input fields: `mammoth schema get room.tables`.

Example: `mammoth room tables 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTablesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.test`

Run: `mammoth room test`. Exact input fields: `mammoth schema get room.test`.

Example: `mammoth room test 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTestResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.test-add-table`

Run: `mammoth room test-add-table`. Exact input fields: `mammoth schema get room.test-add-table`.

Example: `mammoth room test-add-table 123 345 --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTestAddTableResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.test-set-questions`

Run: `mammoth room test-set-questions`. Exact input fields: `mammoth schema get room.test-set-questions`.

Example: `mammoth room test-set-questions 123 --input '{"questions": ["What was revenue last month?"]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTestSetQuestionsResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.test-use-table`

Run: `mammoth room test-use-table`. Exact input fields: `mammoth schema get room.test-use-table`.

Example: `mammoth room test-use-table 123 345 --input '{"question": "What was revenue last month?"}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTestUseTableResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.today.pick`

Run: `mammoth room today pick`. Exact input fields: `mammoth schema get room.today.pick`.

Example: `mammoth room today pick 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTodayPickResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.topics.set`

Run: `mammoth room topics set`. Exact input fields: `mammoth schema get room.topics.set`.

Example: `mammoth room topics set 123 --input '{"topic_ids": [7, 9]}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTopicsSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.try-block`

Run: `mammoth room try-block`. Exact input fields: `mammoth schema get room.try-block`.

Example: `mammoth room try-block --input '{"items": [{"name": "Status"}], "block": {"name": "Status"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTryBlockResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.unpublish`

Run: `mammoth room unpublish`. Exact input fields: `mammoth schema get room.unpublish`.

Example: `mammoth room unpublish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomUnpublishResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.update`

Run: `mammoth room update`. Exact input fields: `mammoth schema get room.update`.

Example: `mammoth room update 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomUpdateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.updates.get`

Run: `mammoth room updates get`. Exact input fields: `mammoth schema get room.updates.get`.

Example: `mammoth room updates get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomUpdatesGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.updates.set`

Run: `mammoth room updates set`. Exact input fields: `mammoth schema get room.updates.set`.

Example: `mammoth room updates set 123 --input '{"email": false}' --yes`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomUpdatesSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
