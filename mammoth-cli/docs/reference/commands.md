# Command reference

Generated from the reviewed command manifests for mammoth-cli 2.5.11.
Do not edit by hand; run `python scripts/gen_docs.py`.
Sensitive structured input must come from a private file or pipe; never put secrets in literal argv.

Total commands: 1413.

## activity

### `mammoth activity export`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.activity_logs.ActivityLogsAPI.export`
- Agent example: `mammoth activity export`

### `mammoth activity list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.activity_logs.ActivityLogsAPI.list`
- Agent example: `mammoth activity list`

## addon

### `mammoth addon connector add`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.add_connector`
- Agent example: `mammoth addon connector add --input '{"connector_id": 42}' --yes`

### `mammoth addon connector remove`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.remove_connector`
- Agent example: `mammoth addon connector remove --input '{"connector_id": 42}' --yes`

### `mammoth addon storage add`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.add_storage`
- Agent example: `mammoth addon storage add --input '{"additional_storage_gb": 1}' --yes`

### `mammoth addon storage remove`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.remove_storage`
- Agent example: `mammoth addon storage remove --input '{"removal_storage_gb": 1}' --yes`

### `mammoth addon user add`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.add_users`
- Agent example: `mammoth addon user add --yes`

### `mammoth addon user remove`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.addons.AddonsAPI.remove_users`
- Agent example: `mammoth addon user remove --input '{"user_count": 1}' --yes`

## agent

### `mammoth agent access alert create`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_create`
- Agent example: `mammoth agent access alert create --input '{"when": "Tell me if weekly revenue falls by 10%", "condition": {"name": "Status"}}' --yes`

### `mammoth agent access alert delete`

**Arguments**

- `ALERT_ID` (str, required) — ID of the alert.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_delete`
- Agent example: `mammoth agent access alert delete resource-123 --yes`

### `mammoth agent access alert draft`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_draft`
- Agent example: `mammoth agent access alert draft`

### `mammoth agent access alert list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_list`
- Agent example: `mammoth agent access alert list`

### `mammoth agent access alert pause`

**Arguments**

- `ALERT_ID` (str, required) — ID of the alert.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_pause`
- Agent example: `mammoth agent access alert pause resource-123 --input '{"days": 1}'`

### `mammoth agent access alert preview`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_preview`
- Agent example: `mammoth agent access alert preview 123 --input '{"date_column": "Status"}'`

### `mammoth agent access alert update`

**Arguments**

- `ALERT_ID` (str, required) — ID of the alert.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.alert_update`
- Agent example: `mammoth agent access alert update resource-123 --input '{"when": "Tell me if weekly revenue falls by 15%", "condition": {"name": "Status"}}' --yes`

### `mammoth agent access analytics get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.analytics_get`
- Agent example: `mammoth agent access analytics get`

### `mammoth agent access analytics unanswered dismiss`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_dismiss`
- Agent example: `mammoth agent access analytics unanswered dismiss Status --input '{"question": "Summarize revenue by region", "reason": "hide"}'`

### `mammoth agent access analytics unanswered restore`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_restore`
- Agent example: `mammoth agent access analytics unanswered restore Status`

### `mammoth agent access analytics unanswered tell-mammoth`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_tell_mammoth`
- Agent example: `mammoth agent access analytics unanswered tell-mammoth Status --yes`

### `mammoth agent access analytics unanswered try`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_try`
- Agent example: `mammoth agent access analytics unanswered try Status`

### `mammoth agent access analytics unanswered try-get`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_try_get`
- Agent example: `mammoth agent access analytics unanswered try-get resource-123`

### `mammoth agent access analytics unanswered wait-for-data`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.unanswered_wait_for_data`
- Agent example: `mammoth agent access analytics unanswered wait-for-data Status --yes`

### `mammoth agent access announcement auto`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcements_auto_set`
- Agent example: `mammoth agent access announcement auto --input '{"on": true}' --yes`

### `mammoth agent access announcement change`

**Arguments**

- `ANNOUNCEMENT_ID` (int, required) — ID of the announcement.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_change`
- Agent example: `mammoth agent access announcement change 123 --input '{"subject": "New in Ask", "body": "Quarterly revenue summary", "room_ids": [1]}'`

### `mammoth agent access announcement create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_create`
- Agent example: `mammoth agent access announcement create --input '{"subject": "New in Ask", "body": "Quarterly revenue summary", "room_ids": [1]}'`

### `mammoth agent access announcement dismiss`

**Arguments**

- `ANNOUNCEMENT_ID` (int, required) — ID of the announcement.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_dismiss`
- Agent example: `mammoth agent access announcement dismiss 123`

### `mammoth agent access announcement dismiss-mine`

**Arguments**

- `CARD_ID` (int, required) — ID of the card.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_mine_dismiss`
- Agent example: `mammoth agent access announcement dismiss-mine 123`

### `mammoth agent access announcement list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcements_list`
- Agent example: `mammoth agent access announcement list`

### `mammoth agent access announcement mine`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcements_mine`
- Agent example: `mammoth agent access announcement mine`

### `mammoth agent access announcement reach`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_reach`
- Agent example: `mammoth agent access announcement reach --input '{"room_ids": [1]}'`

### `mammoth agent access announcement send`

**Arguments**

- `ANNOUNCEMENT_ID` (int, required) — ID of the announcement.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_send`
- Agent example: `mammoth agent access announcement send 123 --yes`

### `mammoth agent access announcement stop`

**Arguments**

- `ANNOUNCEMENT_ID` (int, required) — ID of the announcement.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.announcement_stop`
- Agent example: `mammoth agent access announcement stop 123`

### `mammoth agent access ask-data discovery`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_discovery`
- Agent example: `mammoth agent access ask-data discovery`

### `mammoth agent access ask-data files`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_files`
- Agent example: `mammoth agent access ask-data files`

### `mammoth agent access ask-data folders`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_folders`
- Agent example: `mammoth agent access ask-data folders`

### `mammoth agent access ask-data get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_get`
- Agent example: `mammoth agent access ask-data get`

### `mammoth agent access ask-data save`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_save`
- Agent example: `mammoth agent access ask-data save`

### `mammoth agent access ask-data table-change`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_table_change`
- Agent example: `mammoth agent access ask-data table-change 123 --input '{"use": true}'`

### `mammoth agent access ask-data tables`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_tables`
- Agent example: `mammoth agent access ask-data tables`

### `mammoth agent access ask-data tables-confirm`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_tables_confirm`
- Agent example: `mammoth agent access ask-data tables-confirm`

### `mammoth agent access ask-data welcome`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.ask_data_welcome`
- Agent example: `mammoth agent access ask-data welcome`

### `mammoth agent access asked dismiss-proposal`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.proposal_dismiss`
- Agent example: `mammoth agent access asked dismiss-proposal Status`

### `mammoth agent access asked get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.asked_get`
- Agent example: `mammoth agent access asked get`

### `mammoth agent access asked unverify`

**Arguments**

- `VERIFIED_ID` (int, required) — ID of the verified.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.answer_unverify`
- Agent example: `mammoth agent access asked unverify 123 --yes`

### `mammoth agent access asked verify`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `TURN_ID` (str, required) — ID of the turn.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.answer_verify`
- Agent example: `mammoth agent access asked verify resource-123 resource-123 --input '{"question": "Summarize revenue by region", "keys": ["Status"]}'`

### `mammoth agent access askers`

**Arguments**

- `PROJECT_ID` (int, required) — ID of the project whose askers to list.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_project_askers`
- Agent example: `mammoth agent access askers 123`

### `mammoth agent access assistant digest`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_digest_set`
- Agent example: `mammoth agent access assistant digest --input '{"hour": 9}'`

### `mammoth agent access assistant forget-fact`

**Arguments**

- `FACT_ID` (str, required) — ID of the fact.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_fact_forget`
- Agent example: `mammoth agent access assistant forget-fact resource-123 --yes`

### `mammoth agent access assistant get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_get`
- Agent example: `mammoth agent access assistant get`

### `mammoth agent access assistant keep-fact`

**Arguments**

- `FACT_ID` (str, required) — ID of the fact.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_fact_keep`
- Agent example: `mammoth agent access assistant keep-fact resource-123`

### `mammoth agent access assistant main-room`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_main_room_set`
- Agent example: `mammoth agent access assistant main-room 123`

### `mammoth agent access assistant person brief`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_brief_get`
- Agent example: `mammoth agent access assistant person brief 123`

### `mammoth agent access assistant person brief-update`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_brief_update`
- Agent example: `mammoth agent access assistant person brief-update 123 --input '{"shown_name": "Priya"}'`

### `mammoth agent access assistant person cancel-email-move`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_email_move_cancel`
- Agent example: `mammoth agent access assistant person cancel-email-move 123`

### `mammoth agent access assistant person digest`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_digest_set`
- Agent example: `mammoth agent access assistant person digest 123 --input '{"hour": 9}'`

### `mammoth agent access assistant person get`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_assistant_get`
- Agent example: `mammoth agent access assistant person get 123`

### `mammoth agent access assistant person main-room`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.
- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_main_room_set`
- Agent example: `mammoth agent access assistant person main-room 123 456`

### `mammoth agent access assistant person move-email`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_email_move`
- Agent example: `mammoth agent access assistant person move-email 123 --input '{"email": "analyst@example.com"}' --yes`

### `mammoth agent access assistant person preview-block`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_block_preview`
- Agent example: `mammoth agent access assistant person preview-block 123 --input '{"about": "Revenue this week"}'`

### `mammoth agent access assistant person summary-email`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_summary_email_get`
- Agent example: `mammoth agent access assistant person summary-email 123`

### `mammoth agent access assistant person summary-email-test`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_summary_email_test`
- Agent example: `mammoth agent access assistant person summary-email-test 123 --yes`

### `mammoth agent access assistant person undo-change`

**Arguments**

- `PERSON_ID` (int, required) — ID of the person.
- `CHANGE_ID` (str, required) — ID of the change.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.person_change_undo`
- Agent example: `mammoth agent access assistant person undo-change 123 resource-123`

### `mammoth agent access assistant switch`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_switch`
- Agent example: `mammoth agent access assistant switch --input '{"on": true}'`

### `mammoth agent access assistant updates`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.assistant_updates_switch`
- Agent example: `mammoth agent access assistant updates --input '{"on": true}'`

### `mammoth agent access canvas addables`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_addables`
- Agent example: `mammoth agent access canvas addables`

### `mammoth agent access canvas create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_create`
- Agent example: `mammoth agent access canvas create --input '{"name": "Revenue report"}'`

### `mammoth agent access canvas delete`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_delete`
- Agent example: `mammoth agent access canvas delete 123 --yes`

### `mammoth agent access canvas figure-add`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.
- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_figure_add`
- Agent example: `mammoth agent access canvas figure-add 123 456 --input '{"figure": {"name": "Status"}, "title": "Revenue report"}'`

### `mammoth agent access canvas get`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_get`
- Agent example: `mammoth agent access canvas get 123`

### `mammoth agent access canvas list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_list`
- Agent example: `mammoth agent access canvas list`

### `mammoth agent access canvas objects-save`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_objects_save`
- Agent example: `mammoth agent access canvas objects-save 123 --input '{"base_version": 1, "objects": [{"name": "Status"}]}'`

### `mammoth agent access canvas rename`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_rename`
- Agent example: `mammoth agent access canvas rename 123 --input '{"name": "Q3 board"}'`

### `mammoth agent access canvas snippet-add`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.
- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_snippet_add`
- Agent example: `mammoth agent access canvas snippet-add 123 resource-123 --input '{"text": "Quarterly revenue summary"}'`

### `mammoth agent access canvas star`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.
- `FIGURE_ID` (str, required) — ID of the figure.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_star`
- Agent example: `mammoth agent access canvas star 123 resource-123 --input '{"on": true}'`

### `mammoth agent access canvas stars`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_stars`
- Agent example: `mammoth agent access canvas stars`

### `mammoth agent access canvas tile-add`

**Arguments**

- `CANVAS_ID` (int, required) — ID of the canvas.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.canvas_tile_add`
- Agent example: `mammoth agent access canvas tile-add 123 --input '{"kind": "chart", "ref": 1}'`

### `mammoth agent access chart save`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `TURN_ID` (str, required) — ID of the turn.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_chart_save`
- Agent example: `mammoth agent access chart save resource-123 resource-123`

### `mammoth agent access chart-excel`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chart_excel`
- Agent example: `mammoth agent access chart-excel --input '{"title": "Revenue report", "columns": [{"name": "Status"}], "rows": [{"name": "Status"}]}'`

### `mammoth agent access chat chart edit`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_chart_edit`
- Agent example: `mammoth agent access chat chart edit resource-123 --input '{"chart": "msg-1:0", "view_id": 1, "figure": {"name": "Status"}, "title": "Revenue report"}'`

### `mammoth agent access chat chart list`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_chart_edits`
- Agent example: `mammoth agent access chat chart list resource-123`

### `mammoth agent access chat chart undo`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_chart_undo`
- Agent example: `mammoth agent access chat chart undo resource-123 --input '{"chart": "msg-1:0"}' --yes`

### `mammoth agent access chat share get`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_share_get`
- Agent example: `mammoth agent access chat share get resource-123`

### `mammoth agent access chat share refresh`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_share_refresh`
- Agent example: `mammoth agent access chat share refresh resource-123 --yes`

### `mammoth agent access chat share set`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.chat_share_set`
- Agent example: `mammoth agent access chat share set resource-123 --input '{"access": "people"}' --yes`

### `mammoth agent access chat share-people`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.share_people`
- Agent example: `mammoth agent access chat share-people`

### `mammoth agent access explore cards`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_cards`
- Agent example: `mammoth agent access explore cards 123`

### `mammoth agent access explore display`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_display`
- Agent example: `mammoth agent access explore display 123`

### `mammoth agent access explore download`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_download`
- Agent example: `mammoth agent access explore download 123`

### `mammoth agent access explore files`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_files`
- Agent example: `mammoth agent access explore files`

### `mammoth agent access explore highlights`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_highlights`
- Agent example: `mammoth agent access explore highlights 123 --input '{"breakdown": "Region", "number": "Revenue", "groups": [{"name": "Status"}]}'`

### `mammoth agent access explore preview`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_preview`
- Agent example: `mammoth agent access explore preview 123`

### `mammoth agent access explore questions`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_questions`
- Agent example: `mammoth agent access explore questions 123`

### `mammoth agent access explore-list get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_list_get`
- Agent example: `mammoth agent access explore-list get`

### `mammoth agent access explore-list save`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.explore_list_save`
- Agent example: `mammoth agent access explore-list save`

### `mammoth agent access file-reach`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.file_reach`
- Agent example: `mammoth agent access file-reach 123`

### `mammoth agent access first-visit prepare`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.first_visit_prepare`
- Agent example: `mammoth agent access first-visit prepare`

### `mammoth agent access grant give`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_grant_give`
- Agent example: `mammoth agent access grant give --input '{"emails": ["analyst@example.com"], "level": "ask", "items": [{"project_id": 1}]}' --yes`

### `mammoth agent access grant list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_grants_list`
- Agent example: `mammoth agent access grant list`

### `mammoth agent access grant move-room`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.
- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_room_move`
- Agent example: `mammoth agent access grant move-room 123 456 --yes --confirm 123`

### `mammoth agent access grant previous`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_previous`
- Agent example: `mammoth agent access grant previous --input '{"email": "analyst@example.com"}'`

### `mammoth agent access grant remove-room`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.
- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_room_remove`
- Agent example: `mammoth agent access grant remove-room 123 456 --yes`

### `mammoth agent access grant reset-to-preset`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_reset_to_preset`
- Agent example: `mammoth agent access grant reset-to-preset 123 --yes --confirm 123`

### `mammoth agent access grant revoke`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_grant_revoke`
- Agent example: `mammoth agent access grant revoke 123 --yes`

### `mammoth agent access grant send-invite`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_send_invite`
- Agent example: `mammoth agent access grant send-invite 123 --yes`

### `mammoth agent access grant update`

**Arguments**

- `GRANT_ID` (int, required) — ID of the grant.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_grant_update`
- Agent example: `mammoth agent access grant update 123`

### `mammoth agent access grant welcome-draft`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.grant_welcome_draft`
- Agent example: `mammoth agent access grant welcome-draft --input '{"items": [{"name": "Status"}]}'`

### `mammoth agent access invite-preview`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.invite_preview`
- Agent example: `mammoth agent access invite-preview --input '{"email": "analyst@example.com"}'`

### `mammoth agent access main-room get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.main_room_get`
- Agent example: `mammoth agent access main-room get 123 --input '{"email": "analyst@example.com"}'`

### `mammoth agent access main-room pick`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.main_room_pick`
- Agent example: `mammoth agent access main-room pick 123 --input '{"email": "analyst@example.com"}'`

### `mammoth agent access me`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_me`
- Agent example: `mammoth agent access me`

### `mammoth agent access menu get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.menu_get`
- Agent example: `mammoth agent access menu get`

### `mammoth agent access menu save`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.menu_save`
- Agent example: `mammoth agent access menu save --input '{"reset": true}'`

### `mammoth agent access my-agent get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_get`
- Agent example: `mammoth agent access my-agent get`

### `mammoth agent access my-agent guess`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_guess`
- Agent example: `mammoth agent access my-agent guess`

### `mammoth agent access my-agent prepare`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_prepare`
- Agent example: `mammoth agent access my-agent prepare`

### `mammoth agent access my-agent tile add`

**Arguments**

- `PREPARED_ID` (int, required) — ID of the prepared.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_tile_add`
- Agent example: `mammoth agent access my-agent tile add 123`

### `mammoth agent access my-agent tile add-verified`

**Arguments**

- `VERIFIED_ID` (int, required) — ID of the verified.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_tile_add_verified`
- Agent example: `mammoth agent access my-agent tile add-verified 123`

### `mammoth agent access my-agent tile list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_tile_list`
- Agent example: `mammoth agent access my-agent tile list`

### `mammoth agent access my-agent undo`

**Arguments**

- `CHANGE_ID` (str, required) — ID of the change.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_change_undo`
- Agent example: `mammoth agent access my-agent undo resource-123`

### `mammoth agent access my-agent update`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.my_agent_update`
- Agent example: `mammoth agent access my-agent update --input '{"shown_name": "Revenue helper"}'`

### `mammoth agent access offer answer`

**Arguments**

- `FACT_ID` (str, required) — ID of the fact.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.offer_answer`
- Agent example: `mammoth agent access offer answer resource-123 --input '{"keep": true}'`

### `mammoth agent access offer next`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.offer_next`
- Agent example: `mammoth agent access offer next`

### `mammoth agent access people`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_people`
- Agent example: `mammoth agent access people`

### `mammoth agent access pin add`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `TURN_ID` (str, required) — ID of the turn.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.pin_add`
- Agent example: `mammoth agent access pin add resource-123 resource-123 --input '{"title": "Revenue report"}'`

### `mammoth agent access pin list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.pin_list`
- Agent example: `mammoth agent access pin list`

### `mammoth agent access pin remove`

**Arguments**

- `PIN_ID` (int, required) — ID of the pin.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.pin_remove`
- Agent example: `mammoth agent access pin remove 123 --yes`

### `mammoth agent access pin unwatch`

**Arguments**

- `PIN_ID` (int, required) — ID of the pin.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.pin_unwatch`
- Agent example: `mammoth agent access pin unwatch 123`

### `mammoth agent access pin watch`

**Arguments**

- `PIN_ID` (int, required) — ID of the pin.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.pin_watch`
- Agent example: `mammoth agent access pin watch 123`

### `mammoth agent access reach`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_reach`
- Agent example: `mammoth agent access reach`

### `mammoth agent access report act`

**Arguments**

- `REPORT_ID` (str, required) — ID of the report.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.report_act`
- Agent example: `mammoth agent access report act resource-123 --input '{"action": "pause"}' --yes`

### `mammoth agent access report list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_data.AskDataAPI.report_list`
- Agent example: `mammoth agent access report list`

### `mammoth agent access request add-to-context`

**Arguments**

- `REQUEST_ID` (int, required) — ID of the request.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_request_add_to_context`
- Agent example: `mammoth agent access request add-to-context 123`

### `mammoth agent access request create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_request_create`
- Agent example: `mammoth agent access request create --input '{"kind": "access", "text": "Please share the Sales project"}'`

### `mammoth agent access request list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_requests_list`
- Agent example: `mammoth agent access request list`

### `mammoth agent access request mine`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_requests_mine`
- Agent example: `mammoth agent access request mine resource-123`

### `mammoth agent access request resolve`

**Arguments**

- `REQUEST_ID` (int, required) — ID of the request.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_request_resolve`
- Agent example: `mammoth agent access request resolve 123 --input '{"status": "done"}' --yes`

### `mammoth agent access room dashboard-hidden`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_dashboard_hidden`
- Agent example: `mammoth agent access room dashboard-hidden 123 456 --input '{"hidden": true}'`

### `mammoth agent access room dashboards`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_dashboards`
- Agent example: `mammoth agent access room dashboards 123`

### `mammoth agent access room engagement`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_engagement`
- Agent example: `mammoth agent access room engagement 123`

### `mammoth agent access room invite-ask`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_invite_ask`
- Agent example: `mammoth agent access room invite-ask 123 --input '{"email": "analyst@example.com"}' --yes`

### `mammoth agent access room invite-cancel`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `INVITE_ID` (int, required) — ID of the invite.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_invite_cancel`
- Agent example: `mammoth agent access room invite-cancel 123 456 --yes`

### `mammoth agent access room people`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_people`
- Agent example: `mammoth agent access room people 123`

### `mammoth agent access room split get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_split_get`
- Agent example: `mammoth agent access room split get 123`

### `mammoth agent access room split set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_split_set`
- Agent example: `mammoth agent access room split set 123 --input '{"email": "analyst@example.com", "values": {"name": "Status"}}'`

### `mammoth agent access room split values`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_split_values`
- Agent example: `mammoth agent access room split values 123 --input '{"column": "Status"}'`

### `mammoth agent access room-map`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.room_map`
- Agent example: `mammoth agent access room-map`

### `mammoth agent access rules get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.rules_get`
- Agent example: `mammoth agent access rules get`

### `mammoth agent access rules save`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.rules_save`
- Agent example: `mammoth agent access rules save --input '{"rules": ["Show money in EUR."]}'`

### `mammoth agent access settings get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_settings_get`
- Agent example: `mammoth agent access settings get`

### `mammoth agent access settings update`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_settings_update`
- Agent example: `mammoth agent access settings update --input '{"enabled": true}' --yes --confirm 123`

### `mammoth agent access slack disconnect`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.slack_disconnect`
- Agent example: `mammoth agent access slack disconnect --yes`

### `mammoth agent access slack get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.slack_get`
- Agent example: `mammoth agent access slack get`

### `mammoth agent access slack link-code`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.slack_link_code_create`
- Agent example: `mammoth agent access slack link-code`

### `mammoth agent access slack resolve-waiting`

**Arguments**

- `WAITING_ID` (int, required) — ID of the waiting.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.slack_waiting_resolve`
- Agent example: `mammoth agent access slack resolve-waiting 123 --input '{"action": "give"}' --yes`

### `mammoth agent access start-over`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.start_over`
- Agent example: `mammoth agent access start-over --yes`

### `mammoth agent access start-screen chart`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `MESSAGE_ID` (str, required) — ID of the message.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.start_screen_chart`
- Agent example: `mammoth agent access start-screen chart resource-123 'Summarize revenue by region' --input '{"chart_index": 1}'`

### `mammoth agent access today`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_today`
- Agent example: `mammoth agent access today`

### `mammoth agent access today ask`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_ask`
- Agent example: `mammoth agent access today ask --input '{"question": "Summarize revenue by region"}'`

### `mammoth agent access today asks about`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_about`
- Agent example: `mammoth agent access today asks about`

### `mammoth agent access today asks get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_get`
- Agent example: `mammoth agent access today asks get`

### `mammoth agent access today asks ideas`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_ideas`
- Agent example: `mammoth agent access today asks ideas`

### `mammoth agent access today asks request`

**Arguments**

- `ASK_ID` (str, required) — ID of the ask.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_ask_request`
- Agent example: `mammoth agent access today asks request resource-123 --yes`

### `mammoth agent access today asks reset`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_reset`
- Agent example: `mammoth agent access today asks reset --yes`

### `mammoth agent access today asks reword`

**Arguments**

- `ASK_ID` (str, required) — ID of the ask.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_ask_reword`
- Agent example: `mammoth agent access today asks reword resource-123 --input '{"text": "Quarterly revenue summary"}'`

### `mammoth agent access today asks save`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_save`
- Agent example: `mammoth agent access today asks save --input '{"texts": ["Quarterly revenue summary"]}'`

### `mammoth agent access today asks skip`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_asks_skip`
- Agent example: `mammoth agent access today asks skip`

### `mammoth agent access today block check`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_block_check`
- Agent example: `mammoth agent access today block check --input '{"about": "Revenue this month against last month"}'`

### `mammoth agent access today block explore`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_block_explore`
- Agent example: `mammoth agent access today block explore --input '{"block": {"name": "Status"}}'`

### `mammoth agent access today block follow-ups`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_block_follow_ups`
- Agent example: `mammoth agent access today block follow-ups --input '{"about": "Revenue this month against last month"}'`

### `mammoth agent access today block preview`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_block_preview`
- Agent example: `mammoth agent access today block preview --input '{"about": "Revenue this month against last month"}'`

### `mammoth agent access today block suggest`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_block_suggest`
- Agent example: `mammoth agent access today block suggest`

### `mammoth agent access today fact forget`

**Arguments**

- `FACT_ID` (str, required) — ID of the fact.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_fact_forget`
- Agent example: `mammoth agent access today fact forget resource-123`

### `mammoth agent access today issue get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_issue_get`
- Agent example: `mammoth agent access today issue get --input '{"no": 1}'`

### `mammoth agent access today issue list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_issue_list`
- Agent example: `mammoth agent access today issue list`

### `mammoth agent access today seen`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.today_seen`
- Agent example: `mammoth agent access today seen`

### `mammoth agent access tree`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.access_tree`
- Agent example: `mammoth agent access tree`

### `mammoth agent access usage`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_admin.AskAdminAPI.usage_get`
- Agent example: `mammoth agent access usage`

### `mammoth agent access welcome`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.welcome_get`
- Agent example: `mammoth agent access welcome`

### `mammoth agent access your-data`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_home.AskHomeAPI.your_data_get`
- Agent example: `mammoth agent access your-data`

### `mammoth agent action delete`

**Arguments**

- `ACTION_ID` (str, required) — ID of the recorded action (from agent action list).

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.action_delete`
- Agent example: `mammoth agent action delete resource-123 --yes`

### `mammoth agent action list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.action_list`
- Agent example: `mammoth agent action list`

### `mammoth agent chat`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.chat`
- Agent example: `mammoth agent chat --input '{"message": "Summarize revenue by region", "scope": {"type": "workspace", "workspace_id": 123}, "client_context": {"project_id": 456}}'`

### `mammoth agent message set-request-kind`

**Arguments**

- `MESSAGE_ID` (str, required) — ID of the reply message (from agent session messages).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.message_set_request_kind`
- Agent example: `mammoth agent message set-request-kind 'Summarize revenue by region' --input '{"request_kind": "ask"}'`

### `mammoth agent plan approve`

**Arguments**

- `SESSION_ID` (str, required) — ID of the chat session (from agent session list).

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.plan_approve`
- Agent example: `mammoth agent plan approve resource-123 --yes`

### `mammoth agent plan discard`

**Arguments**

- `SESSION_ID` (str, required) — ID of the chat session (from agent session list).

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.plan_discard`
- Agent example: `mammoth agent plan discard resource-123 --yes`

### `mammoth agent plan edit-proposal`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.plan_edit_proposal`
- Agent example: `mammoth agent plan edit-proposal --input '{"plan_id": "resource-123", "action": "rename", "key": "Status"}'`

### `mammoth agent plan skip`

**Arguments**

- `SESSION_ID` (str, required) — ID of the chat session (from agent session list).
- `N` (int, required) — Number of the proposed plan step to skip (from agent session messages).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.plan_skip`
- Agent example: `mammoth agent plan skip resource-123 123`

### `mammoth agent run extend`

**Arguments**

- `RUN_ID` (str, required) — ID of the run, from 'mammoth agent run status --session SESSION_ID' (or agent run list). The command also needs --session SESSION_ID.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_extend`
- Agent example: `mammoth agent run extend resource-123 --session session-123`

### `mammoth agent run instance list`

**Arguments**

- `RUN_ID` (str, required) — ID of the run (from agent run status or agent run list).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_instances_list`
- Agent example: `mammoth agent run instance list resource-123`

### `mammoth agent run instance messages`

**Arguments**

- `RUN_ID` (str, required) — ID of the run (from agent run status or agent run list).
- `INSTANCE_ID` (str, required) — ID of the agent (from agent run instance list).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_instance_messages`
- Agent example: `mammoth agent run instance messages resource-123 resource-123`

### `mammoth agent run instance transcript`

**Arguments**

- `RUN_ID` (str, required) — ID of the run (from agent run status or agent run list).
- `INSTANCE_ID` (str, required) — ID of the agent (from agent run instance list).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_instance_transcript`
- Agent example: `mammoth agent run instance transcript resource-123 resource-123`

### `mammoth agent run list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_list`
- Agent example: `mammoth agent run list`

### `mammoth agent run pause`

**Arguments**

- `RUN_ID` (str, required) — ID of the run, from 'mammoth agent run status --session SESSION_ID' (or agent run list). The command also needs --session SESSION_ID.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_pause`
- Agent example: `mammoth agent run pause resource-123 --session session-123`

### `mammoth agent run resume`

**Arguments**

- `RUN_ID` (str, required) — ID of the run, from 'mammoth agent run status --session SESSION_ID' (or agent run list). The command also needs --session SESSION_ID.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_resume`
- Agent example: `mammoth agent run resume resource-123 --session session-123`

### `mammoth agent run retry`

**Arguments**

- `RUN_ID` (str, required) — ID of the run, from 'mammoth agent run status --session SESSION_ID' (or agent run list). The command also needs --session SESSION_ID.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_retry`
- Agent example: `mammoth agent run retry resource-123 --session session-123 --yes`

### `mammoth agent run status`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_status`
- Agent example: `mammoth agent run status`

### `mammoth agent run stop`

**Arguments**

- `RUN_ID` (str, required) — ID of the run, from 'mammoth agent run status --session SESSION_ID' (or agent run list). The command also needs --session SESSION_ID.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_stop`
- Agent example: `mammoth agent run stop resource-123 --session session-123`

### `mammoth agent run units list`

**Arguments**

- `RUN_ID` (str, required) — ID of the run (from agent run status or agent run list).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_units_list`
- Agent example: `mammoth agent run units list resource-123`

### `mammoth agent run units set`

**Arguments**

- `RUN_ID` (str, required) — ID of the run (from agent run status or agent run list).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.run_units_set`
- Agent example: `mammoth agent run units set resource-123 --input '{"step": 1, "kind": "dataset", "units": [{"id": 12, "name": "Sales", "project_id": 3}]}'`

### `mammoth agent session connector-handoff cancel`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_connector_handoff_cancel`
- Agent example: `mammoth agent session connector-handoff cancel resource-123`

### `mammoth agent session connector-handoff continue`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_connector_handoff_continue`
- Agent example: `mammoth agent session connector-handoff continue resource-123`

### `mammoth agent session connector-handoff create`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `WIDGET_ID` (str, required) — ID of the widget.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_connector_handoff_create`
- Agent example: `mammoth agent session connector-handoff create resource-123 resource-123 --yes`

### `mammoth agent session connector-handoff get`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_connector_handoff_get`
- Agent example: `mammoth agent session connector-handoff get resource-123`

### `mammoth agent session credentials`

**Arguments**

- `SESSION_ID` (str, required) — ID of the agent chat that shows the key card (from agent session list).

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_credential_test`
- Agent example: `mammoth agent session credentials resource-123 --input /private/path/request.json --yes`

### `mammoth agent session delete`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_delete`
- Agent example: `mammoth agent session delete resource-123 --yes`

### `mammoth agent session feedback list`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.turn_feedback_list`
- Agent example: `mammoth agent session feedback list resource-123`

### `mammoth agent session list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_list`
- Agent example: `mammoth agent session list`

### `mammoth agent session messages`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_messages`
- Agent example: `mammoth agent session messages resource-123`

### `mammoth agent session set-visibility`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_set_visibility`
- Agent example: `mammoth agent session set-visibility resource-123 --input '{"visibility": "shared"}'`

### `mammoth agent session workflow keep-tables`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `OFFER_ID` (str, required) — ID of the offer.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_workflow_keep_tables`
- Agent example: `mammoth agent session workflow keep-tables resource-123 resource-123`

### `mammoth agent session workflow list`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_workflow_list`
- Agent example: `mammoth agent session workflow list resource-123`

### `mammoth agent session workflow say`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `OFFER_ID` (str, required) — ID of the offer.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_workflow_say`
- Agent example: `mammoth agent session workflow say resource-123 resource-123 --input '{"text": "Quarterly revenue summary"}'`

### `mammoth agent session workflow set`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `OFFER_ID` (str, required) — ID of the offer.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_workflow_set`
- Agent example: `mammoth agent session workflow set resource-123 resource-123 --input '{"workflow_id": 52}'`

### `mammoth agent turn cancel`

**Arguments**

- `TURN_ID` (str, required) — ID of the turn to stop (from the chat's events or agent session messages).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.turn_cancel`
- Agent example: `mammoth agent turn cancel resource-123`

### `mammoth agent turn need`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `TURN_ID` (str, required) — ID of the turn.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.turn_need`
- Agent example: `mammoth agent turn need resource-123 resource-123 --yes`

### `mammoth agent turn rate`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.
- `TURN_ID` (str, required) — ID of the turn.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.turn_rate`
- Agent example: `mammoth agent turn rate resource-123 resource-123 --input '{"rating": "up"}'`

## ai

### `mammoth ai condition generate`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset to generate a condition for.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.condition_generate`
- Agent example: `mammoth ai condition generate 123 --input '{"intent": "Summarize revenue by region"}'`

### `mammoth ai expression generate`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset to generate an expression for.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.expression_generate`
- Agent example: `mammoth ai expression generate 123 --input '{"intent": "Summarize revenue by region", "mode": "math"}'`

### `mammoth ai retention condition`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.retention_condition`
- Agent example: `mammoth ai retention condition 123 --input '{"mode": "generate", "intent": "completed payments older than 90 days"}' --project 456`

### `mammoth ai sql generate`

**Arguments**

- `INTENT` (str, optional) — Generation intent for the SQL query; or pass it via the 'intent' input field.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.generate_sql`
- Agent example: `mammoth ai sql generate 'Summarize revenue by region' --input '{"dataset_id": 456, "dataview_id": 123}'`

### `mammoth ai suggestion list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.get_suggestions`
- Agent example: `mammoth ai suggestion list --input '{"suggestion_type": "generate_task", "params": {"prompt": "Filter rows where Price > 100"}, "dataset_id": 456, "dataview_id": 123}'`

## annotation

### `mammoth annotation access`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.access`
- Agent example: `mammoth annotation access`

### `mammoth annotation comment add`

**Arguments**

- `ANNOTATION_ID` (int, required) — ID of the annotation.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.comment_add`
- Agent example: `mammoth annotation comment add 123 --input '{"body": "Quarterly revenue summary"}'`

### `mammoth annotation comment delete`

**Arguments**

- `ANNOTATION_ID` (int, required) — ID of the annotation.
- `COMMENT_ID` (int, required) — ID of the comment.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.comment_delete`
- Agent example: `mammoth annotation comment delete 123 456 --yes`

### `mammoth annotation comment edit`

**Arguments**

- `ANNOTATION_ID` (int, required) — ID of the annotation.
- `COMMENT_ID` (int, required) — ID of the comment.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.comment_edit`
- Agent example: `mammoth annotation comment edit 123 456 --input '{"body": "Quarterly revenue summary"}'`

### `mammoth annotation create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.create`
- Agent example: `mammoth annotation create --input '{"target_type": "dataview", "target_id": 1, "body": "Quarterly revenue summary"}'`

### `mammoth annotation delete`

**Arguments**

- `ANNOTATION_ID` (int, required) — ID of the annotation.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.delete`
- Agent example: `mammoth annotation delete 123 --yes`

### `mammoth annotation list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.list`
- Agent example: `mammoth annotation list`

### `mammoth annotation update`

**Arguments**

- `ANNOTATION_ID` (int, required) — ID of the annotation.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.annotations.AnnotationsAPI.update`
- Agent example: `mammoth annotation update 123 --input '{"status": "resolved"}'`

## app

### `mammoth app build`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `PROMPT` (str, optional) — What to build or change, in plain words; or pass it via the 'prompt' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.build`
- Agent example: `mammoth app build 12 'Add a revenue chart' --yes`

### `mammoth app create`

**Arguments**

- `NAME` (str, optional) — Name of the new app; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.create`
- Agent example: `mammoth app create 'Sales board' --project 7`

### `mammoth app delete`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.delete`
- Agent example: `mammoth app delete 123 --yes`

### `mammoth app embed-keys create`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.create_embed_key`
- Agent example: `mammoth app embed-keys create 12 --reveal`

### `mammoth app embed-keys list`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.list_embed_keys`
- Agent example: `mammoth app embed-keys list 123`

### `mammoth app embed-keys revoke`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `KEY_ID` (str, required) — Id of the key, as app embed-keys list shows it.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.revoke_embed_key`
- Agent example: `mammoth app embed-keys revoke 123 k_1a2b3c --yes`

### `mammoth app embed-session create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.create_embed_session`
- Agent example: `mammoth app embed-session create --input session.json --reveal`

### `mammoth app env list`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.env_list`
- Agent example: `mammoth app env list 123`

### `mammoth app env set`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `NAME` (str, required) — Name of the variable, as the manifest names it.
- `VALUE` (str, required) — Value of the variable; '-' reads it from standard input, out of shell history.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.env_set`
- Agent example: `printf %s "$KEY" | mammoth app env set 12 OPENAI_API_KEY -`

### `mammoth app env unset`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `NAME` (str, required) — Name of the variable, as the manifest names it.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.env_unset`
- Agent example: `mammoth app env unset 123 OPENAI_API_KEY --yes`

### `mammoth app get`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.get`
- Agent example: `mammoth app get 123`

### `mammoth app list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.list`
- Agent example: `mammoth app list`

### `mammoth app members add`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `EMAIL` (str, optional) — Email of the person to share with; or pass it via the 'email' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.add_member`
- Agent example: `mammoth app members add 12 ana@example.com`

### `mammoth app members list`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.list_members`
- Agent example: `mammoth app members list 123`

### `mammoth app members remove`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `MEMBER_ID` (int, required) — ID of the member.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.remove_member`
- Agent example: `mammoth app members remove 123 456 --yes`

### `mammoth app open`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.link`
- Agent example: `mammoth app open 123`

### `mammoth app publish`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.publish`
- Agent example: `mammoth app publish 12 --input '{"number": 3}' --yes`

### `mammoth app pull`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `DIRECTORY` (str, required) — Folder to write the app's files and manifest into.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.pull`
- Agent example: `mammoth app pull 123 ./my-app`

### `mammoth app push`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `DIRECTORY` (str, required) — App folder to push; it needs an index.html at its top level.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.push_dir`
- Agent example: `mammoth app push 12 ./my-app`

### `mammoth app rename`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `NAME` (str, optional) — New name for the app; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.rename`
- Agent example: `mammoth app rename 123 'Sales board 2'`

### `mammoth app resume`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.resume`
- Agent example: `mammoth app resume 123`

### `mammoth app row-rules get`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.get_row_rules`
- Agent example: `mammoth app row-rules get 123`

### `mammoth app row-rules set`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.set_row_rules`
- Agent example: `mammoth app row-rules set 12 --input rules.json --yes`

### `mammoth app stop`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.apps.AppsAPI.stop`
- Agent example: `mammoth app stop 12 --input '{"reason": "Wrong numbers"}' --yes`

### `mammoth app templates list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.list_templates`
- Agent example: `mammoth app templates list`

### `mammoth app templates save`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `NAME` (str, optional) — Name of the template; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.save_template`
- Agent example: `mammoth app templates save 12 'Sales board' --input '{"number": 3}'`

### `mammoth app templates use`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.use_template`
- Agent example: `mammoth app templates use builtin:invoice-portal --project 7 --input '{"name": "Sales board", "mapping": {"invoices": 12}}'`

### `mammoth app unpublish`

**Arguments**

- `APP_ID` (int, required) — ID of the app.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.unpublish`
- Agent example: `mammoth app unpublish 123`

### `mammoth app versions files`

**Arguments**

- `APP_ID` (int, required) — ID of the app.
- `NUMBER` (int, required) — Number of the version, as app push returns it.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.apps.AppsAPI.list_files`
- Agent example: `mammoth app versions files 123 456`

## auth

### `mammoth auth connected-apps list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.connected_apps`
- Agent example: `mammoth auth connected-apps list`

### `mammoth auth connected-apps revoke`

**Arguments**

- `OAUTH_GRANT_ID` (int, required) — ID of the oauth grant.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.revoke_connected_app`
- Agent example: `mammoth auth connected-apps revoke 123 --yes --confirm 123`

### `mammoth auth login`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.auth.login`
- Agent example: `mammoth auth login`

### `mammoth auth logout`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.auth.logout`
- Agent example: `mammoth auth logout`

### `mammoth auth status`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.auth.status`
- Agent example: `mammoth auth status`

### `mammoth auth switch`

**Arguments**

- `WORKSPACE_ID` (int, required) — Positive id of the workspace to switch to.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.auth.switch`
- Agent example: `mammoth auth switch 123`

## automation

### `mammoth automation capabilities`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.capabilities`
- Agent example: `mammoth automation capabilities`

### `mammoth automation create`

**Arguments**

- `NAME` (str, optional) — Name of the new automation; or pass it via the 'name' input field.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.create`
- Agent example: `mammoth automation create 'Revenue report' --input '{"tasks": [{"task_type": "run_data_retrieval", "details": {"ds_details": [{"ds_id": 42}]}}], "description": "Quarterly revenue summary"}' --yes`

### `mammoth automation delete`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.delete`
- Agent example: `mammoth automation delete 123 --yes`

### `mammoth automation folders`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.watched_folders`
- Agent example: `mammoth automation folders`

### `mammoth automation get`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.get`
- Agent example: `mammoth automation get 123`

### `mammoth automation list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.list`
- Agent example: `mammoth automation list`

### `mammoth automation receipts email allow`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.
- `EMAIL_ID` (int, required) — ID of the email.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts_email_allow`
- Agent example: `mammoth automation receipts email allow 123 456`

### `mammoth automation receipts email get`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts_email`
- Agent example: `mammoth automation receipts email get 123`

### `mammoth automation receipts email leave-out`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.
- `EMAIL_ID` (int, required) — ID of the email.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts_email_leave_out`
- Agent example: `mammoth automation receipts email leave-out 123 456 --yes`

### `mammoth automation receipts email make`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts_email_make`
- Agent example: `mammoth automation receipts email make 123`

### `mammoth automation receipts list`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts`
- Agent example: `mammoth automation receipts list 123`

### `mammoth automation receipts summary`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.receipts_summary`
- Agent example: `mammoth automation receipts summary 123 --input '{"since": "2026-12-01T00:00:00Z"}'`

### `mammoth automation restore`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.restore`
- Agent example: `mammoth automation restore 123`

### `mammoth automation route order`

**Arguments**

- `FOLDER_RESOURCE_ID` (int, required) — ID of the folder resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.set_route_order`
- Agent example: `mammoth automation route order 123 --input '{"automation_ids": [12, 11]}'`

### `mammoth automation route preview`

**Arguments**

- `FOLDER_RESOURCE_ID` (int, required) — ID of the folder resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.preview_routes`
- Agent example: `mammoth automation route preview 123 --input '{"names": ["sales_2026-10.csv"]}'`

### `mammoth automation run`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.update`
- Agent example: `mammoth automation run 123 --yes`

### `mammoth automation run-file add-anyway`

**Arguments**

- `RUN_FILE_ID` (int, required) — ID of the run file.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.add_run_file_anyway`
- Agent example: `mammoth automation run-file add-anyway 123 --yes`

### `mammoth automation run-file add-checked`

**Arguments**

- `RUN_FILE_ID` (int, required) — ID of the run file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.run_file_add_checked`
- Agent example: `mammoth automation run-file add-checked 123`

### `mammoth automation run-file check`

**Arguments**

- `RUN_FILE_ID` (int, required) — ID of the run file.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.run_file_check`
- Agent example: `mammoth automation run-file check 123`

### `mammoth automation run-file leave-out`

**Arguments**

- `RUN_FILE_ID` (int, required) — ID of the run file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.run_file_leave_out`
- Agent example: `mammoth automation run-file leave-out 123`

### `mammoth automation runs`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.runs`
- Agent example: `mammoth automation runs 123 --input '{"limit": 10}'`

### `mammoth automation schedulable-export list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.schedulable_exports`
- Agent example: `mammoth automation schedulable-export list`

### `mammoth automation schedulable-export set-destination`

**Arguments**

- `TRIGGER_ID` (int, required) — ID of the trigger.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.schedulable_export_set_destination`
- Agent example: `mammoth automation schedulable-export set-destination 123 --input '{"ds_name": "Revenue report"}'`

### `mammoth automation trash`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.trash`
- Agent example: `mammoth automation trash 123`

### `mammoth automation update`

**Arguments**

- `AUTOMATION_ID` (int, required) — ID of the automation.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.automations.AutomationsAPI.update`
- Agent example: `mammoth automation update 123 --input '{"patch": [{"op": "replace", "path": "details", "value": {"name": "Daily revenue export"}}]}' --yes`

## batch

### `mammoth batch bulk-delete`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.batches.BatchesAPI.bulk_delete`
- Agent example: `mammoth batch bulk-delete 123 --input '{"ids": [11, 12]}' --yes`

### `mammoth batch create`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `SOURCE_ID` (int, required) — ID of the source.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.batches.BatchesAPI.create`
- Agent example: `mammoth batch create 123 456 --input '{"mapping": {"column_1": "column_1"}}'`

### `mammoth batch create-spec`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.batches.BatchesAPI.create_spec`
- Agent example: `mammoth batch create-spec 123 --input '{"file_id": 94}'`

### `mammoth batch delete`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `BATCH_ID` (int, required) — ID of the batch.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.batches.BatchesAPI.delete`
- Agent example: `mammoth batch delete 123 456 --yes`

### `mammoth batch get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `BATCH_ID` (int, required) — ID of the batch.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.batches.BatchesAPI.get`
- Agent example: `mammoth batch get 123 456`

### `mammoth batch list`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.batches.BatchesAPI.list`
- Agent example: `mammoth batch list 123`

### `mammoth batch update`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.batches.BatchesAPI.update`
- Agent example: `mammoth batch update 123 --input '{"patch": {"name": "Status"}}'`

## bench

### `mammoth bench`

**Arguments**

- `COMMAND` (str, required) — The read command to bench, as words or one quoted string; the bench flags go after it.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.bench.bench`
- Agent example: `mammoth bench 'project list'`

## billing

### `mammoth billing chargebee-plan`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.chargebee_plan`
- Agent example: `mammoth billing chargebee-plan`

### `mammoth billing hosted-page`

**Arguments**

- `OBJECT_TYPE` (str, optional) — Type of hosted page to generate; or pass it via the 'object_type' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.hosted_page`
- Agent example: `mammoth billing hosted-page change_plan --yes --confirm 123`

### `mammoth billing invoice charge`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.invoice_charge`
- Agent example: `mammoth billing invoice charge --yes`

### `mammoth billing invoice list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.invoice_list`
- Agent example: `mammoth billing invoice list`

### `mammoth billing stripe cancel`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_cancel`
- Agent example: `mammoth billing stripe cancel --yes`

### `mammoth billing stripe checkout-url`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_checkout_url`
- Agent example: `mammoth billing stripe checkout-url --input '{"success_url": "https://example.com/data.csv", "cancel_url": "https://example.com/data.csv"}' --yes`

### `mammoth billing stripe create`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_create`
- Agent example: `mammoth billing stripe create 123 --yes --confirm 456`

### `mammoth billing stripe end-trial`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_end_trial`
- Agent example: `mammoth billing stripe end-trial --yes`

### `mammoth billing stripe get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_get`
- Agent example: `mammoth billing stripe get`

### `mammoth billing stripe held-change cancel`

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_held_change_cancel`
- Agent example: `mammoth billing stripe held-change cancel --yes --confirm 123`

### `mammoth billing stripe held-change get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_held_change_get`
- Agent example: `mammoth billing stripe held-change get`

### `mammoth billing stripe history`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_history`
- Agent example: `mammoth billing stripe history`

### `mammoth billing stripe payment-method delete`

**Arguments**

- `PAYMENT_METHOD_ID` (str, required) — ID of the payment method.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_payment_method_delete`
- Agent example: `mammoth billing stripe payment-method delete resource-123 --yes --confirm resource-123`

### `mammoth billing stripe payment-method list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_payment_method_list`
- Agent example: `mammoth billing stripe payment-method list`

### `mammoth billing stripe payment-method set-default`

**Arguments**

- `PAYMENT_METHOD_ID` (str, required) — ID of the payment method.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_payment_method_set_default`
- Agent example: `mammoth billing stripe payment-method set-default resource-123 --yes --confirm resource-123`

### `mammoth billing stripe portal-url`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_portal_url`
- Agent example: `mammoth billing stripe portal-url --yes`

### `mammoth billing stripe preview-invoice`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_preview_invoice`
- Agent example: `mammoth billing stripe preview-invoice`

### `mammoth billing stripe recheck-limits`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_recheck_limits`
- Agent example: `mammoth billing stripe recheck-limits`

### `mammoth billing stripe resume`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_resume`
- Agent example: `mammoth billing stripe resume --yes`

### `mammoth billing stripe retry-payment`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_retry_payment`
- Agent example: `mammoth billing stripe retry-payment --yes`

### `mammoth billing stripe status`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_status`
- Agent example: `mammoth billing stripe status`

### `mammoth billing stripe storage set`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_storage_update`
- Agent example: `mammoth billing stripe storage set --input '{"storage_gb": 1}' --yes`

### `mammoth billing stripe sync`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_sync`
- Agent example: `mammoth billing stripe sync --yes`

### `mammoth billing stripe upcoming-invoice`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_upcoming_invoice`
- Agent example: `mammoth billing stripe upcoming-invoice`

### `mammoth billing stripe usage`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.stripe_usage`
- Agent example: `mammoth billing stripe usage`

### `mammoth billing subscription get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.billing.BillingAPI.subscription_get`
- Agent example: `mammoth billing subscription get`

### `mammoth billing subscription update`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.billing.BillingAPI.subscription_update`
- Agent example: `mammoth billing subscription update --input '{"patch": [{"name": "Status"}]}' --yes`

## browse

### `mammoth browse ancestors`

**Arguments**

- `RESOURCE_ID` (int, required) — The folder's id, as folder list and browse return it.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.resource_ancestors`
- Agent example: `mammoth browse ancestors 123`

### `mammoth browse folder`

**Arguments**

- `FOLDER_ID` (int, required) — ID of the folder.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.folder_resources`
- Agent example: `mammoth browse folder 123`

### `mammoth browse project`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.browse`
- Agent example: `mammoth browse project`

### `mammoth browse resource`

**Arguments**

- `RESOURCE_TYPE` (str, required) — Resource type, for example dataset or dataview.
- `OBJECT_ID` (int, required) — ID of the resource within its type.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.resource_get`
- Agent example: `mammoth browse resource dataset 123`

### `mammoth browse resources`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.resources_list`
- Agent example: `mammoth browse resources`

### `mammoth browse resources bulk`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.resources_bulk`
- Agent example: `mammoth browse resources bulk --input '{"items": [["dataview", 42]]}'`

### `mammoth browse root`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.root`
- Agent example: `mammoth browse root`

### `mammoth browse search`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.resources_search`
- Agent example: `mammoth browse search`

### `mammoth browse workspace`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.browse.BrowseAPI.workspace_resources`
- Agent example: `mammoth browse workspace`

## calc

### `mammoth calc`

**Arguments**

- `EXPRESSION` (str, required) — Arithmetic expression: + - * / and parentheses, unary +/-, a trailing %% (divides by 100), and round(x[, ndigits]).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.calc.calc`
- Agent example: `mammoth calc '2063664 - 1917815'`

## capabilities

### `mammoth capabilities`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.capabilities.capabilities`
- Agent example: `mammoth capabilities`

## capability

### `mammoth capability find`

**Arguments**

- `QUERY` (str, required) — Match operation names, commands, examples, or purpose.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.capability.find_capabilities`
- Agent example: `mammoth capability find 'show projects'`

### `mammoth capability get`

**Arguments**

- `OPERATION_ID` (str, required) — Operation id to fetch the capability record for (e.g. AddTask).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.capability.get`
- Agent example: `mammoth capability get AddTask`

### `mammoth capability list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.capability.list_`
- Agent example: `mammoth capability list`

## client-app

### `mammoth client-app create`

**Arguments**

- `APP_NAME` (str, optional) — Name of the new client app; or pass it via the 'app_name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.create`
- Agent example: `mammoth client-app create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth client-app delete`

**Arguments**

- `CLIENT_KEY` (str, required) — Key identifying the client.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.delete`
- Agent example: `mammoth client-app delete web-client --yes`

### `mammoth client-app get`

**Arguments**

- `CLIENT_KEY` (str, required) — Key identifying the client.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.get`
- Agent example: `mammoth client-app get web-client`

### `mammoth client-app list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.list`
- Agent example: `mammoth client-app list`

### `mammoth client-app update`

**Arguments**

- `CLIENT_KEY` (str, required) — Key identifying the client.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.update`
- Agent example: `mammoth client-app update web-client --input '{"patch_request": {"patch": [{"op": "replace", "path": "role"}]}}' --yes --confirm web-client`

## collection

### `mammoth collection active-job`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.active_job`
- Agent example: `mammoth collection active-job 123`

### `mammoth collection activity`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.activity`
- Agent example: `mammoth collection activity 123`

### `mammoth collection create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.create`
- Agent example: `mammoth collection create --input '{"name": "Revenue report"}'`

### `mammoth collection dashboards add`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.add_dashboards`
- Agent example: `mammoth collection dashboards add 123 --input '{"dashboard_ids": [1]}' --yes`

### `mammoth collection dashboards remove`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.remove_dashboard`
- Agent example: `mammoth collection dashboards remove 123 456 --yes`

### `mammoth collection delete`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.delete`
- Agent example: `mammoth collection delete 123 --yes`

### `mammoth collection email-updates get`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.email_updates`
- Agent example: `mammoth collection email-updates get 123`

### `mammoth collection email-updates me get`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.my_email_updates`
- Agent example: `mammoth collection email-updates me get 123`

### `mammoth collection email-updates me set`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.set_my_email_updates`
- Agent example: `mammoth collection email-updates me set 123 --input '{"subscribed": true}'`

### `mammoth collection email-updates set`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.set_email_updates`
- Agent example: `mammoth collection email-updates set 123 --input '{"enabled": true, "timezone": "UTC"}' --yes`

### `mammoth collection email-updates test`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.send_test_email_update`
- Agent example: `mammoth collection email-updates test 123 --yes`

### `mammoth collection files upload`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.upload_files`
- Agent example: `mammoth collection files upload 123 --input '{"files": ["./sales.csv"]}'`

### `mammoth collection for-dashboard`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.for_dashboard`
- Agent example: `mammoth collection for-dashboard 123`

### `mammoth collection get`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.get`
- Agent example: `mammoth collection get 123`

### `mammoth collection get-by-url`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.get_by_url`
- Agent example: `mammoth collection get-by-url https://example.com/data.csv`

### `mammoth collection job`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.
- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.job`
- Agent example: `mammoth collection job 123 456`

### `mammoth collection list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.list`
- Agent example: `mammoth collection list`

### `mammoth collection members remove`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.remove_member`
- Agent example: `mammoth collection members remove 123 --input '{"email": "analyst@example.com"}' --yes`

### `mammoth collection pipeline-changes`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.pipeline_changes`
- Agent example: `mammoth collection pipeline-changes 123`

### `mammoth collection share`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.share`
- Agent example: `mammoth collection share 123 --input '{"emails": ["analyst@example.com"]}' --yes`

### `mammoth collection update`

**Arguments**

- `COLLECTION_ID` (int, required) — ID of the collection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.collections.CollectionsAPI.update`
- Agent example: `mammoth collection update 123 --input '{"name": "Q3 pack"}'`

## completion

### `mammoth completion install`

**Arguments**

- `SHELL` (str, optional) — Shell to target (bash/zsh/fish); or pass it via the 'shell' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.completion.install`
- Agent example: `mammoth completion install bash`

### `mammoth completion show`

**Arguments**

- `SHELL` (str, optional) — Shell to target (bash/zsh/fish); or pass it via the 'shell' input field.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.completion.show`
- Agent example: `mammoth completion show bash`

## config

### `mammoth config get`

**Arguments**

- `KEY` (str, required) — Configuration key to read (e.g. output, timeout).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.config.get`
- Agent example: `mammoth config get output`

### `mammoth config list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.config.list`
- Agent example: `mammoth config list`

### `mammoth config path`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.config.path`
- Agent example: `mammoth config path`

### `mammoth config set`

**Arguments**

- `KEY` (str, required) — Configuration key to set (e.g. output, timeout).
- `VALUE` (str, required) — New value for the configuration key.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.config.set`
- Agent example: `mammoth config set output text`

## connector

### `mammoth connector active`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.active_connectors`
- Agent example: `mammoth connector active`

### `mammoth connector ai chat`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.chat`
- Agent example: `mammoth connector ai chat --input '{"body": {"messages": [{"content": "Quarterly revenue summary", "role": "user"}]}}'`

### `mammoth connector ai history`

**Arguments**

- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.history`
- Agent example: `mammoth connector ai history prod-warehouse`

### `mammoth connector ai session list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.session_list`
- Agent example: `mammoth connector ai session list`

### `mammoth connector ai session messages`

**Arguments**

- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.session_messages`
- Agent example: `mammoth connector ai session messages 123`

### `mammoth connector ai submit-column-selection`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.submit_column_selection`
- Agent example: `mammoth connector ai submit-column-selection --input '{"body": {"selected_columns": ["Status"], "session_id": "resource-123"}}'`

### `mammoth connector ai submit-credentials`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_ai.ConnectorAIAPI.submit_credentials`
- Agent example: `mammoth connector ai submit-credentials --input '{"body": {"credentials": {}, "session_id": "resource-123"}}'`

### `mammoth connector connection create`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.create_connection`
- Agent example: `mammoth connector connection create postgres --input /private/path/request.json --yes`

### `mammoth connector connection delete`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.delete_connection`
- Agent example: `mammoth connector connection delete postgres prod-warehouse --yes`

### `mammoth connector connection get`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.get_connection`
- Agent example: `mammoth connector connection get postgres prod-warehouse`

### `mammoth connector connection list`

**Arguments**

- `CONNECTOR_KEY` (str, optional) — Key identifying the connector. Leave it out to list the connections of every connector that has one.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.list_connections`
- Agent example: `mammoth connector connection list postgres`

### `mammoth connector connection list-all`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.list_all_connections`
- Agent example: `mammoth connector connection list-all`

### `mammoth connector connection pick-table`

**Arguments**

- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.pick_connection_table`
- Agent example: `mammoth connector connection pick-table prod-warehouse --input '{"path": "./sales.csv"}'`

### `mammoth connector connection query`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.query_connection`
- Agent example: `mammoth connector connection query postgres prod-warehouse --input '{"query": "SELECT region, SUM(revenue) FROM data GROUP BY region"}'`

### `mammoth connector connection tables`

**Arguments**

- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.connection_tables`
- Agent example: `mammoth connector connection tables prod-warehouse`

### `mammoth connector connection test`

**Arguments**

- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.test_connection`
- Agent example: `mammoth connector connection test prod-warehouse`

### `mammoth connector connection update`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.update_connection`
- Agent example: `mammoth connector connection update postgres prod-warehouse --input /private/path/request.json --yes`

### `mammoth connector draft browse`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.browse`
- Agent example: `mammoth connector draft browse 123`

### `mammoth connector draft create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.create`
- Agent example: `mammoth connector draft create --input '{"origin": "connections", "connector_key": "hubspot"}'`

### `mammoth connector draft credentials`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the connector draft whose chat shows the key card.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.session_credential_test`
- Agent example: `mammoth connector draft credentials 123 --input /private/path/request.json --yes`

### `mammoth connector draft discard`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.discard`
- Agent example: `mammoth connector draft discard 123 --yes`

### `mammoth connector draft fill`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.fill`
- Agent example: `mammoth connector draft fill 123 --input '{"column": "region", "file_object_id": 77}'`

### `mammoth connector draft get`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.get`
- Agent example: `mammoth connector draft get 123`

### `mammoth connector draft known-sources`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.known_sources`
- Agent example: `mammoth connector draft known-sources`

### `mammoth connector draft list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.list`
- Agent example: `mammoth connector draft list --input '{"status": "all"}'`

### `mammoth connector draft open`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.open`
- Agent example: `mammoth connector draft open 123 --input '{"ref": "sheet-ref", "name": "Sales 2026"}'`

### `mammoth connector draft read-tables`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.read_tables`
- Agent example: `mammoth connector draft read-tables 123`

### `mammoth connector draft sample`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the connector draft.
- `PATH` (str, required) — Path to a local CSV, TSV or Excel file shaped like the table wanted.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.sample`
- Agent example: `mammoth connector draft sample 123 deals_2026-10.csv`

### `mammoth connector draft save`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.save`
- Agent example: `mammoth connector draft save 123 --input '{"refresh": "daily", "dataset_name": "HubSpot deals"}'`

### `mammoth connector draft script-handoff cancel`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.script_handoff_cancel`
- Agent example: `mammoth connector draft script-handoff cancel 123 --yes`

### `mammoth connector draft script-handoff create`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.script_handoff_create`
- Agent example: `mammoth connector draft script-handoff create 123 --yes`

### `mammoth connector draft script-handoff get`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.script_handoff_get`
- Agent example: `mammoth connector draft script-handoff get 123`

### `mammoth connector draft source first-rows`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_first_rows`
- Agent example: `mammoth connector draft source first-rows 123 resource-123`

### `mammoth connector draft source interpret`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_interpret`
- Agent example: `mammoth connector draft source interpret 123 resource-123`

### `mammoth connector draft source interpretation-preview`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_interpretation_preview`
- Agent example: `mammoth connector draft source interpretation-preview 123 resource-123 --input '{"user_instruction": "The header is on row 3; ignore the totals row"}'`

### `mammoth connector draft source join-candidates`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.join_candidates`
- Agent example: `mammoth connector draft source join-candidates 123 resource-123`

### `mammoth connector draft source list`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.sources`
- Agent example: `mammoth connector draft source list 123`

### `mammoth connector draft source preview`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.preview_source`
- Agent example: `mammoth connector draft source preview 123 resource-123 --input '{"limit": 20}'`

### `mammoth connector draft source stack add`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_stack_add`
- Agent example: `mammoth connector draft source stack add 123 resource-123`

### `mammoth connector draft source stack list`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_stack_list`
- Agent example: `mammoth connector draft source stack list 123 resource-123`

### `mammoth connector draft source stack remove`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.
- `SOURCE_ID` (str, required) — ID of the source.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.source_stack_remove`
- Agent example: `mammoth connector draft source stack remove 123 resource-123`

### `mammoth connector draft spec get`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.spec`
- Agent example: `mammoth connector draft spec get 123`

### `mammoth connector draft update`

**Arguments**

- `DRAFT_ID` (int, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.update`
- Agent example: `mammoth connector draft update 123 --input '{"title": "HubSpot deals"}'`

### `mammoth connector ds-config augment`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.augment_ds_config`
- Agent example: `mammoth connector ds-config augment postgres prod-warehouse --input '{"spec": {"name": "Status"}}'`

### `mammoth connector ds-config create`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.create_ds_config`
- Agent example: `mammoth connector ds-config create postgres prod-warehouse --yes`

### `mammoth connector ds-config delete`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.
- `DS_CONFIG_KEY` (str, required) — Key identifying the ds config.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.delete_ds_config`
- Agent example: `mammoth connector ds-config delete postgres prod-warehouse orders-config --yes`

### `mammoth connector ds-config delete-all`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.ds_config_delete_all`
- Agent example: `mammoth connector ds-config delete-all postgres prod-warehouse --input '{"config_ids": ["resource-123"]}' --yes`

### `mammoth connector ds-config get`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.
- `DS_CONFIG_KEY` (str, required) — Key identifying the ds config.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.get_ds_config`
- Agent example: `mammoth connector ds-config get postgres prod-warehouse orders-config`

### `mammoth connector ds-config list`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.list_ds_configs`
- Agent example: `mammoth connector ds-config list postgres prod-warehouse`

### `mammoth connector ds-config update`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.
- `DS_CONFIG_KEY` (str, required) — Key identifying the ds config.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.update_ds_config`
- Agent example: `mammoth connector ds-config update postgres prod-warehouse orders-config --input '{"patch": [{"op": "replace", "path": "query", "value": {"query": "SELECT * FROM orders", "ds_id": 123}}]}' --yes`

### `mammoth connector get`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.get`
- Agent example: `mammoth connector get postgres`

### `mammoth connector list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connectors.ConnectorsAPI.list`
- Agent example: `mammoth connector list`

### `mammoth connector query generate`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.query_gen`
- Agent example: `mammoth connector query generate postgres prod-warehouse --input '{"query": "Total sales for January"}'`

### `mammoth connector query status`

**Arguments**

- `CONNECTOR_KEY` (str, required) — Key identifying the connector.
- `CONNECTION_KEY` (str, required) — Key identifying the connection.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.status`
- Agent example: `mammoth connector query status postgres prod-warehouse`

### `mammoth connector version by-code`

**Arguments**

- `CODE_ID` (int, required) — ID of the code.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.version_by_code`
- Agent example: `mammoth connector version by-code 123`

### `mammoth connector version delete`

**Arguments**

- `CONNECTOR_SLUG` (str, required) — The connector's slug, as 'connector draft spec get' shows it.
- `VERSION` (int, required) — The version number to delete.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.version_delete`
- Agent example: `mammoth connector version delete isams_ab12cd34 123 --yes`

### `mammoth connector version list`

**Arguments**

- `CONNECTOR_SLUG` (str, required) — The connector's slug, as 'connector draft spec get' shows it.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.version_list`
- Agent example: `mammoth connector version list isams_ab12cd34`

### `mammoth connector version spec get`

**Arguments**

- `CONNECTOR_SLUG` (str, required) — The connector's slug, as 'connector draft spec get' shows it.
- `VERSION` (int, required) — The version number, from 1.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.version_spec`
- Agent example: `mammoth connector version spec get isams_ab12cd34 123`

## context

### `mammoth context project clear`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.project.clear`
- Agent example: `mammoth context project clear`

### `mammoth context project status`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.project.status`
- Agent example: `mammoth context project status`

### `mammoth context project use`

**Arguments**

- `PROJECT_ID` (int, required) — Positive project id to make active.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.project.use`
- Agent example: `mammoth context project use 123`

### `mammoth context show`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.context.show`
- Agent example: `mammoth context show`

## dashboard

### `mammoth dashboard action`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.action`
- Agent example: `mammoth dashboard action 123 --input '{"action": "sync"}' --yes`

### `mammoth dashboard analytics`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get_analytics`
- Agent example: `mammoth dashboard analytics 123`

### `mammoth dashboard archive`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.archive`
- Agent example: `mammoth dashboard archive 123 --input '{"archived": true}' --yes --confirm 123`

### `mammoth dashboard assess-pbix`

**Arguments**

- `FILE` (str, required) — Path to a local workbook.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.assess_pbix`
- Agent example: `mammoth dashboard assess-pbix Sales.pbix`

### `mammoth dashboard assess-twb`

**Arguments**

- `FILE` (str, required) — Path to a local workbook.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.assess_twb`
- Agent example: `mammoth dashboard assess-twb Sales.twb`

### `mammoth dashboard attachment-create`

**Arguments**

- `FILE` (str, required) — Path to a local workbook.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.attachment_create`
- Agent example: `mammoth dashboard attachment-create Sales.pbix`

### `mammoth dashboard audience digest get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.audience_digest_get`
- Agent example: `mammoth dashboard audience digest get 123`

### `mammoth dashboard audience digest set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.audience_digest_set`
- Agent example: `mammoth dashboard audience digest set 123 --input '{"enabled": true}'`

### `mammoth dashboard audience get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.audience`
- Agent example: `mammoth dashboard audience get 123`

### `mammoth dashboard audience summary`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.audience_summary`
- Agent example: `mammoth dashboard audience summary --input '{"dashboard_ids": [1]}'`

### `mammoth dashboard bi-export`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.export_powerbi`
- Agent example: `mammoth dashboard bi-export 123 --input '{"target": "powerbi"}'`

### `mammoth dashboard bi-preflight`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.powerbi_preflight`
- Agent example: `mammoth dashboard bi-preflight 123 --input '{"target": "powerbi"}'`

### `mammoth dashboard cancel-generation`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.cancel_generation`
- Agent example: `mammoth dashboard cancel-generation 123`

### `mammoth dashboard canvas get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_get`
- Agent example: `mammoth dashboard canvas get 123`

### `mammoth dashboard canvas restore`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_restore`
- Agent example: `mammoth dashboard canvas restore 123 --input '{"body": {"params": {"target_sequence": 1}}}'`

### `mammoth dashboard canvas save`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_save`
- Agent example: `mammoth dashboard canvas save 123 --input '{"body": {"params": {"canvas": {}}}}'`

### `mammoth dashboard chart-type create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chart_type_create`
- Agent example: `mammoth dashboard chart-type create --input '{"body": {"params": {"name": "Lollipop", "recipe": {"version": 1, "layout": "rows", "names": {"field": "region", "position": "before"}, "order": {"field": "sales", "dir": "desc"}, "marks": [{"mark": "segment", "colour": "muted", "size": {"field": "sales"}}, {"mark": "circle", "colour": "primary", "size": {"field": "sales"}}]}, "needs": [{"field": "region", "type": "text", "role": "dim", "label": "Category"}, {"field": "sales", "type": "number", "role": "measure", "label": "Value"}], "binding_template": {"agg": "sum"}}}}'`

### `mammoth dashboard chart-type delete`

**Arguments**

- `CHART_TYPE_ID` (str, required) — ID of the chart type.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chart_type_delete`
- Agent example: `mammoth dashboard chart-type delete resource-123 --yes`

### `mammoth dashboard chart-type list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chart_type_list`
- Agent example: `mammoth dashboard chart-type list`

### `mammoth dashboard chat attachment upload`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `FILE` (str, required) — Path to a local file to attach to the dashboard chat.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chat_attachment_upload`
- Agent example: `mammoth dashboard chat attachment upload 123 notes.pdf`

### `mammoth dashboard chat edit`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chat_edit`
- Agent example: `mammoth dashboard chat edit 123 --input '{"body": {"params": {"prompt": "Summarize revenue by region"}}}'`

### `mammoth dashboard chat history`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.chat_history`
- Agent example: `mammoth dashboard chat history 123`

### `mammoth dashboard columns`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.column_roster`
- Agent example: `mammoth dashboard columns 123`

### `mammoth dashboard context apply`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `REVIEW_ID` (str, required) — ID of the review.

- Mutation class: `benign_mutation`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_apply`
- Agent example: `mammoth dashboard context apply 123 resource-123 --yes --confirm 123`

### `mammoth dashboard context create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_create`
- Agent example: `mammoth dashboard context create --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard context delete`

**Arguments**

- `CONTEXT_ID` (str, required) — ID of the context.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_delete`
- Agent example: `mammoth dashboard context delete resource-123 --yes`

### `mammoth dashboard context extract`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.extract_context`
- Agent example: `mammoth dashboard context extract --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard context list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_list`
- Agent example: `mammoth dashboard context list`

### `mammoth dashboard context review`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_review`
- Agent example: `mammoth dashboard context review 123`

### `mammoth dashboard context update`

**Arguments**

- `CONTEXT_ID` (str, required) — ID of the context.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.context_update`
- Agent example: `mammoth dashboard context update resource-123 --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard create-blank`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.create_blank`
- Agent example: `mammoth dashboard create-blank --input '{"params": {"dataview_id": 1}}' --yes`

### `mammoth dashboard data draft`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get_draft_data`
- Agent example: `mammoth dashboard data draft 123 --input '{"widget_id": "550e8400-e29b-41d4-a716-446655440000"}'`

### `mammoth dashboard data published`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get_publish_data`
- Agent example: `mammoth dashboard data published 123 --input '{"widget_id": "550e8400-e29b-41d4-a716-446655440000"}'`

### `mammoth dashboard delete`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.delete`
- Agent example: `mammoth dashboard delete 123 --yes`

### `mammoth dashboard descriptor-data`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.descriptor_data`
- Agent example: `mammoth dashboard descriptor-data 123 --input '{"body": {"params": {"descriptor_ids": ["ef28f9bcc263c0f7"], "filter_state": {"Month": ["2025-01-01", "2025-03-31"]}}}}'`

### `mammoth dashboard duplicate`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.duplicate`
- Agent example: `mammoth dashboard duplicate 123`

### `mammoth dashboard email-updates get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_get`
- Agent example: `mammoth dashboard email-updates get 123`

### `mammoth dashboard email-updates list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_list`
- Agent example: `mammoth dashboard email-updates list`

### `mammoth dashboard email-updates me get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_me_get`
- Agent example: `mammoth dashboard email-updates me get 123`

### `mammoth dashboard email-updates me set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_me_set`
- Agent example: `mammoth dashboard email-updates me set 123 --input '{"body": {"subscribed": true}}'`

### `mammoth dashboard email-updates set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_set`
- Agent example: `mammoth dashboard email-updates set 123 --input '{"body": {"enabled": true, "timezone": "UTC"}}' --yes`

### `mammoth dashboard email-updates test`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.email_updates_test`
- Agent example: `mammoth dashboard email-updates test 123 --yes`

### `mammoth dashboard embed config get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_config_get`
- Agent example: `mammoth dashboard embed config get 123`

### `mammoth dashboard embed config set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_config_set`
- Agent example: `mammoth dashboard embed config set 123 --yes --confirm 123`

### `mammoth dashboard embed key rotate`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_key_rotate`
- Agent example: `mammoth dashboard embed key rotate 123 --yes --confirm 123`

### `mammoth dashboard embed lifetime set`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_lifetime_set`
- Agent example: `mammoth dashboard embed lifetime set 123 --input '{"token_ttl": 900}'`

### `mammoth dashboard embed origin revoke`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_origin_revoke`
- Agent example: `mammoth dashboard embed origin revoke 123 --input '{"origin": "https://example.com"}' --yes --confirm 123`

### `mammoth dashboard embed preview-token create`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_preview_token_create`
- Agent example: `mammoth dashboard embed preview-token create 123`

### `mammoth dashboard embed secret rotate`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_secret_rotate`
- Agent example: `mammoth dashboard embed secret rotate 123 --yes --confirm 123`

### `mammoth dashboard embed usage get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_usage_get`
- Agent example: `mammoth dashboard embed usage get 123`

### `mammoth dashboard embed usage summary`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.embed_usage_summary`
- Agent example: `mammoth dashboard embed usage summary --input '{"dashboard_ids": [1]}'`

### `mammoth dashboard engagement get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.engagement`
- Agent example: `mammoth dashboard engagement get 123`

### `mammoth dashboard engagement person`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.engagement_person`
- Agent example: `mammoth dashboard engagement person 123 456`

### `mammoth dashboard engagement remind`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.engagement_remind`
- Agent example: `mammoth dashboard engagement remind 123 --input '{"user_ids": [1]}' --yes`

### `mammoth dashboard exemplar extract`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.extract_exemplar`
- Agent example: `mammoth dashboard exemplar extract --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard figure add`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.append_figure`
- Agent example: `mammoth dashboard figure add 123 --input '{"dataview_id": 1, "figure": {"kind": "hbar", "title": "Revenue by region", "dim": "Region", "measure": "Revenue", "agg": "sum"}}'`

### `mammoth dashboard figure drill`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.figure_drill`
- Agent example: `mammoth dashboard figure drill 123 --input '{"body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "path": [{"key": "West"}]}}}'`

### `mammoth dashboard figure recipe`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.figure_recipe`
- Agent example: `mammoth dashboard figure recipe 123 --input '{"body": {"params": {"describe": "Revenue by region as bars"}}}'`

### `mammoth dashboard figure rows`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.figure_rows`
- Agent example: `mammoth dashboard figure rows 123 --input '{"body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "key": "West"}}}'`

### `mammoth dashboard figure-intent`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.figure_intent`
- Agent example: `mammoth dashboard figure-intent 123 --input '{"body": {"params": {"intent": "Summarize revenue by region"}}}'`

### `mammoth dashboard filter add`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_save`
- Agent example: `mammoth dashboard filter add 123 --input '{"field": "Status"}'`

### `mammoth dashboard filter list`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_get`
- Agent example: `mammoth dashboard filter list 123`

### `mammoth dashboard filter remove`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.canvas_save`
- Agent example: `mammoth dashboard filter remove 123 --input '{"field": "Status"}'`

### `mammoth dashboard format-preview`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.format_preview`
- Agent example: `mammoth dashboard format-preview 123 --input '{"style": "presentation"}'`

### `mammoth dashboard gallery get`

**Arguments**

- `SLUG` (str, required) — Template slug.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.gallery_get`
- Agent example: `mammoth dashboard gallery get revenue-overview`

### `mammoth dashboard gallery list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.gallery_list`
- Agent example: `mammoth dashboard gallery list`

### `mammoth dashboard generate`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.generate_v3`
- Agent example: `mammoth dashboard generate --input '{"params": {"intent": "Weekly sales by region", "dataview_id": 1}}'`

### `mammoth dashboard get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get`
- Agent example: `mammoth dashboard get 123`

### `mammoth dashboard get-by-url`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get_by_url`
- Agent example: `mammoth dashboard get-by-url https://example.com/data.csv`

### `mammoth dashboard import-workbook`

**Arguments**

- `FILE` (str, required) — Path to a local workbook.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.import_workbook`
- Agent example: `mammoth dashboard import-workbook Sales.twbx --project 456 --yes --confirm 456`

### `mammoth dashboard job-by-url`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.job_by_url`
- Agent example: `mammoth dashboard job-by-url https://example.com/data.csv 123`

### `mammoth dashboard list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.list`
- Agent example: `mammoth dashboard list`

### `mammoth dashboard live-chart audience`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_audience`
- Agent example: `mammoth dashboard live-chart audience 123 --input '{"body": {"params": {"audience": "workspace"}}}' --yes --confirm 123`

### `mammoth dashboard live-chart create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_create`
- Agent example: `mammoth dashboard live-chart create --input '{"body": {"params": {"view_id": 1, "figure": {}, "title": "Revenue report"}}}'`

### `mammoth dashboard live-chart get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_get`
- Agent example: `mammoth dashboard live-chart get 123`

### `mammoth dashboard live-chart list`

**Arguments**

- `SESSION_ID` (str, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_list`
- Agent example: `mammoth dashboard live-chart list resource-123`

### `mammoth dashboard live-chart placement`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_placement`
- Agent example: `mammoth dashboard live-chart placement 123 --input '{"body": {"params": {"dashboard_id": 1, "figure_id": "resource-123"}}}'`

### `mammoth dashboard live-chart saved`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_saved_list`
- Agent example: `mammoth dashboard live-chart saved`

### `mammoth dashboard live-chart start-screen add`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_start_screen_add`
- Agent example: `mammoth dashboard live-chart start-screen add 123`

### `mammoth dashboard live-chart start-screen arrange`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_start_screen_arrange`
- Agent example: `mammoth dashboard live-chart start-screen arrange --input '{"dashboard_ids": [1]}'`

### `mammoth dashboard live-chart start-screen get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_start_screen_get`
- Agent example: `mammoth dashboard live-chart start-screen get`

### `mammoth dashboard live-chart start-screen remove`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_start_screen_remove`
- Agent example: `mammoth dashboard live-chart start-screen remove 123`

### `mammoth dashboard live-chart usage`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.live_chart_usage`
- Agent example: `mammoth dashboard live-chart usage 123`

### `mammoth dashboard oembed`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.oembed`
- Agent example: `mammoth dashboard oembed`

### `mammoth dashboard og-card`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.og_card`
- Agent example: `mammoth dashboard og-card 123`

### `mammoth dashboard own-data accept`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_accept`
- Agent example: `mammoth dashboard own-data accept 123 --yes --confirm 123`

### `mammoth dashboard own-data dismiss`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_dismiss`
- Agent example: `mammoth dashboard own-data dismiss 123`

### `mammoth dashboard own-data preview`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_preview`
- Agent example: `mammoth dashboard own-data preview 123`

### `mammoth dashboard own-data sheet`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_sheet_choose`
- Agent example: `mammoth dashboard own-data sheet 123 --input '{"sheet": "Sheet1"}'`

### `mammoth dashboard own-data start`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_start`
- Agent example: `mammoth dashboard own-data start 123 --input '{"dataview_id": 1}'`

### `mammoth dashboard own-data status`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.own_data_status`
- Agent example: `mammoth dashboard own-data status 123`

### `mammoth dashboard page plan`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.page_plan`
- Agent example: `mammoth dashboard page plan 123 --input '{"body": {"params": {"intent": "Summarize revenue by region"}}}'`

### `mammoth dashboard pages add`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.add_pages`
- Agent example: `mammoth dashboard pages add 123 --input '{"body": {"params": {"pages": [{"title": "By region", "focus": {"measure": "Revenue", "dim": "Region", "kpis": [{"field": "Revenue", "agg": "sum", "label": "Revenue"}]}, "charts": [{"kind": "hbar", "title": "Revenue by region", "dim": "Region", "measure": "Revenue", "agg": "sum"}]}]}}}' --yes --confirm 123`

### `mammoth dashboard pbix-assess`

**Arguments**

- `ATTACHMENT_ID` (int, required) — ID of the attachment.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.attachment_assess`
- Agent example: `mammoth dashboard pbix-assess 123`

### `mammoth dashboard pbix-intent`

**Arguments**

- `ATTACHMENT_ID` (int, required) — ID of the attachment.
- `TARGET_DATAVIEW_ID` (int, required) — ID of the target dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.attachment_intent`
- Agent example: `mammoth dashboard pbix-intent 123 456`

### `mammoth dashboard pdf export`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.pdf_export`
- Agent example: `mammoth dashboard pdf export 123 --input '{"body": {"params": {"data": {}}}}'`

### `mammoth dashboard pdf-artifact`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.pdf_artifact`
- Agent example: `mammoth dashboard pdf-artifact 123 456`

### `mammoth dashboard published canvas`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_canvas`
- Agent example: `mammoth dashboard published canvas https://example.com/data.csv`

### `mammoth dashboard published data`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_data`
- Agent example: `mammoth dashboard published data https://example.com/data.csv --input '{"body": {"params": {"descriptor_ids": ["resource-123"]}}}'`

### `mammoth dashboard published drill`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_drill`
- Agent example: `mammoth dashboard published drill https://example.com/data.csv --input '{"body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "path": [{"key": "West"}]}}}'`

### `mammoth dashboard published explore cards`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_cards`
- Agent example: `mammoth dashboard published explore cards https://example.com/data.csv Status`

### `mammoth dashboard published explore data`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_data`
- Agent example: `mammoth dashboard published explore data https://example.com/data.csv Status`

### `mammoth dashboard published explore download`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_download`
- Agent example: `mammoth dashboard published explore download https://example.com/data.csv Status`

### `mammoth dashboard published explore get`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_get`
- Agent example: `mammoth dashboard published explore get https://example.com/data.csv`

### `mammoth dashboard published explore highlights`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_highlights`
- Agent example: `mammoth dashboard published explore highlights https://example.com/data.csv Status --input '{"breakdown": "Region", "groups": [{"name": "Status"}], "number": "Amount"}'`

### `mammoth dashboard published explore metric`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.
- `METRIC_ID` (int, required) — ID of the metric.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_metric`
- Agent example: `mammoth dashboard published explore metric https://example.com/data.csv Status 123`

### `mammoth dashboard published explore metrics`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_metrics`
- Agent example: `mammoth dashboard published explore metrics https://example.com/data.csv Status`

### `mammoth dashboard published explore panel set`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_panel_set`
- Agent example: `mammoth dashboard published explore panel set https://example.com/data.csv Status --input '{"cards": [{"name": "Status"}]}'`

### `mammoth dashboard published explore query`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_explore_query`
- Agent example: `mammoth dashboard published explore query https://example.com/data.csv Status --input '{"param": {"name": "Status"}}'`

### `mammoth dashboard published og-card`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_og_card`
- Agent example: `mammoth dashboard published og-card https://example.com/data.csv`

### `mammoth dashboard published pdf export`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_pdf_export`
- Agent example: `mammoth dashboard published pdf export https://example.com/data.csv --input '{"body": {"params": {"data": {}}}}'`

### `mammoth dashboard published pdf-artifact`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.
- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_pdf_artifact`
- Agent example: `mammoth dashboard published pdf-artifact https://example.com/data.csv 123`

### `mammoth dashboard published rows`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_rows`
- Agent example: `mammoth dashboard published rows https://example.com/data.csv --input '{"body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "key": "West"}}}'`

### `mammoth dashboard published share-page`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_share_page`
- Agent example: `mammoth dashboard published share-page https://example.com/data.csv`

### `mammoth dashboard published video export`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_video_export`
- Agent example: `mammoth dashboard published video export https://example.com/data.csv`

### `mammoth dashboard published video-artifact`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_video_artifact`
- Agent example: `mammoth dashboard published video-artifact https://example.com/data.csv`

### `mammoth dashboard published-data-by-url`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.published_data_by_url`
- Agent example: `mammoth dashboard published-data-by-url https://example.com/data.csv --input '{"body": {"params": {"widget_id": "00000000-0000-4000-8000-000000000001"}}}'`

### `mammoth dashboard qa ask`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_ask`
- Agent example: `mammoth dashboard qa ask 123 456 --input '{"body": {"params": {"question": "Summarize revenue by region"}}}'`

### `mammoth dashboard qa comment create`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_comment_create`
- Agent example: `mammoth dashboard qa comment create 123 456 --input '{"body": {"params": {"body": "Quarterly revenue summary"}}}'`

### `mammoth dashboard qa comment delete`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.
- `COMMENT_ID` (int, required) — ID of the comment.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_comment_delete`
- Agent example: `mammoth dashboard qa comment delete 123 456 789 --yes`

### `mammoth dashboard qa feedback`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.
- `MESSAGE_ID` (int, required) — ID of the message.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_feedback`
- Agent example: `mammoth dashboard qa feedback 123 456 789 --input '{"body": {"params": {"rating": "up"}}}'`

### `mammoth dashboard qa insights`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_insights`
- Agent example: `mammoth dashboard qa insights 123`

### `mammoth dashboard qa session create`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_create`
- Agent example: `mammoth dashboard qa session create 123 --input '{"body": {"params": {"title": "Revenue report"}}}'`

### `mammoth dashboard qa session delete`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_delete`
- Agent example: `mammoth dashboard qa session delete 123 456 --yes`

### `mammoth dashboard qa session fork`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_fork`
- Agent example: `mammoth dashboard qa session fork 123 456`

### `mammoth dashboard qa session get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_get`
- Agent example: `mammoth dashboard qa session get 123 456`

### `mammoth dashboard qa session list`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_list`
- Agent example: `mammoth dashboard qa session list 123`

### `mammoth dashboard qa session rename`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_rename`
- Agent example: `mammoth dashboard qa session rename 123 456 --input '{"body": {"params": {"title": "Revenue report"}}}'`

### `mammoth dashboard qa session set-visibility`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `SESSION_ID` (int, required) — ID of the session.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_session_set_visibility`
- Agent example: `mammoth dashboard qa session set-visibility 123 456 --input '{"body": {"params": {"visibility": "shared"}}}'`

### `mammoth dashboard qa settings get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_settings_get`
- Agent example: `mammoth dashboard qa settings get 123`

### `mammoth dashboard qa settings set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.qa_settings_set`
- Agent example: `mammoth dashboard qa settings set 123 --input '{"body": {"params": {"allow_viewer_qa": true}}}'`

### `mammoth dashboard query`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.query`
- Agent example: `mammoth dashboard query 123 --input '{"body": {"params": {"descriptor": {"kind": "scalar", "agg": "count"}}}}'`

### `mammoth dashboard restore`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.restore`
- Agent example: `mammoth dashboard restore 123`

### `mammoth dashboard rls assignment list`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.rls_assignment_list`
- Agent example: `mammoth dashboard rls assignment list 123`

### `mammoth dashboard rls assignment set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.rls_assignment_set`
- Agent example: `mammoth dashboard rls assignment set 123 --input '{"body": {"params": {"assignments": [{"email": "analyst@example.com"}]}}}'`

### `mammoth dashboard rls column list`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.rls_column_list`
- Agent example: `mammoth dashboard rls column list 123`

### `mammoth dashboard rls value list`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.rls_value_list`
- Agent example: `mammoth dashboard rls value list 123 --input '{"column": "Status"}'`

### `mammoth dashboard share`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.share`
- Agent example: `mammoth dashboard share 123 --input '{"type_of_auth": "mammoth"}' --yes`

### `mammoth dashboard signature create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.signature_create`
- Agent example: `mammoth dashboard signature create --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard signature delete`

**Arguments**

- `SIGNATURE_ID` (str, required) — ID of the signature.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.signature_delete`
- Agent example: `mammoth dashboard signature delete resource-123 --yes`

### `mammoth dashboard signature list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.signature_list`
- Agent example: `mammoth dashboard signature list`

### `mammoth dashboard signature update`

**Arguments**

- `SIGNATURE_ID` (str, required) — ID of the signature.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.signature_update`
- Agent example: `mammoth dashboard signature update resource-123 --input '{"body": {"params": {"name": "Revenue report"}}}'`

### `mammoth dashboard source list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.get_sources`
- Agent example: `mammoth dashboard source list`

### `mammoth dashboard source-connect choose`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `CHOICE_ID` (str, required) — ID of the choice.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.source_connect_choose`
- Agent example: `mammoth dashboard source-connect choose 123 resource-123`

### `mammoth dashboard source-connect dismiss`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.source_connect_dismiss`
- Agent example: `mammoth dashboard source-connect dismiss 123`

### `mammoth dashboard source-connect get`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.source_connect_get`
- Agent example: `mammoth dashboard source-connect get 123`

### `mammoth dashboard source-connect retry`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.source_connect_retry`
- Agent example: `mammoth dashboard source-connect retry 123`

### `mammoth dashboard source-connect sign-in`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.source_connect_sign_in`
- Agent example: `mammoth dashboard source-connect sign-in 123`

### `mammoth dashboard style custom create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_custom_create`
- Agent example: `mammoth dashboard style custom create --input '{"body": {"params": {"signals": {}}}}'`

### `mammoth dashboard style custom delete`

**Arguments**

- `STYLE_ID` (str, required) — ID of the style.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_custom_delete`
- Agent example: `mammoth dashboard style custom delete resource-123 --yes`

### `mammoth dashboard style custom list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_custom_list`
- Agent example: `mammoth dashboard style custom list`

### `mammoth dashboard style custom update`

**Arguments**

- `STYLE_ID` (str, required) — ID of the style.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_custom_update`
- Agent example: `mammoth dashboard style custom update resource-123 --input '{"body": {"params": {"signals": {}}}}'`

### `mammoth dashboard style default get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_default_get`
- Agent example: `mammoth dashboard style default get`

### `mammoth dashboard style default set`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_default_set`
- Agent example: `mammoth dashboard style default set --input '{"body": {"params": {"styleId": "default"}}}'`

### `mammoth dashboard style derive`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_derive`
- Agent example: `mammoth dashboard style derive --input '{"body": {"params": {"signals": {}}}}'`

### `mammoth dashboard style extract-brand`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_extract_brand`
- Agent example: `mammoth dashboard style extract-brand --input '{"body": {"params": {"url": "https://example.com/data.csv"}}}'`

### `mammoth dashboard style preset list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_preset_list`
- Agent example: `mammoth dashboard style preset list`

### `mammoth dashboard style token list`

**Arguments**

- `ID` (str, required) — Identifier of the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.style_token_list`
- Agent example: `mammoth dashboard style token list resource-123`

### `mammoth dashboard suggestion list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.suggestion_list`
- Agent example: `mammoth dashboard suggestion list 123`

### `mammoth dashboard swap-data`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.swap_data`
- Agent example: `mammoth dashboard swap-data 123 --input '{"body": {"params": {"dataview_id": 1}}}' --yes --confirm 123`

### `mammoth dashboard swap-fit`

**Arguments**

- `SOURCE_DASHBOARD_ID` (int, required) — ID of the source dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.swap_fit`
- Agent example: `mammoth dashboard swap-fit 123 --input '{"target_dataview_ids": [1]}'`

### `mammoth dashboard tags delete`

**Arguments**

- `TAG_ID` (int, required) — ID of the tag.

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.delete_tag`
- Agent example: `mammoth dashboard tags delete 123 --yes --confirm 123`

### `mammoth dashboard tags list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.list_tags`
- Agent example: `mammoth dashboard tags list`

### `mammoth dashboard tags merge`

**Arguments**

- `TAG_ID` (int, required) — ID of the source tag.

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.merge_tag`
- Agent example: `mammoth dashboard tags merge 123 --input '{"target_id": 456}' --yes --confirm 123`

### `mammoth dashboard tags rename`

**Arguments**

- `TAG_ID` (int, required) — ID of the tag.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.rename_tag`
- Agent example: `mammoth dashboard tags rename 123 --input '{"name": "Revenue"}'`

### `mammoth dashboard tags set`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.set_tags`
- Agent example: `mammoth dashboard tags set 123 --input '{"tags": ["Revenue"]}' --yes --confirm 123`

### `mammoth dashboard template apply`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_apply`
- Agent example: `mammoth dashboard template apply --input '{"body": {"params": {"source_dashboard_id": 1, "target_dataview_id": 1}}}'`

### `mammoth dashboard template create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_create`
- Agent example: `mammoth dashboard template create --input '{"body": {"params": {"dashboard_id": 1, "title": "Revenue report"}}}'`

### `mammoth dashboard template delete`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_delete`
- Agent example: `mammoth dashboard template delete resource-123 --yes`

### `mammoth dashboard template fit`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_fit`
- Agent example: `mammoth dashboard template fit 123`

### `mammoth dashboard template get`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_get`
- Agent example: `mammoth dashboard template get resource-123`

### `mammoth dashboard template list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_list`
- Agent example: `mammoth dashboard template list`

### `mammoth dashboard template preview`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_preview`
- Agent example: `mammoth dashboard template preview --input '{"body": {"params": {"source_dashboard_id": 1}}}'`

### `mammoth dashboard template rename`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_rename`
- Agent example: `mammoth dashboard template rename resource-123 --input '{"body": {"params": {"title": "Revenue report"}}}'`

### `mammoth dashboard template resolve-mapping`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_resolve_mapping`
- Agent example: `mammoth dashboard template resolve-mapping --input '{"body": {"params": {"source_dashboard_id": 1}}}'`

### `mammoth dashboard template thumbnail clear`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_thumbnail_clear`
- Agent example: `mammoth dashboard template thumbnail clear resource-123 --yes`

### `mammoth dashboard template thumbnail get`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_thumbnail_get`
- Agent example: `mammoth dashboard template thumbnail get resource-123`

### `mammoth dashboard template thumbnail set`

**Arguments**

- `TEMPLATE_ID` (str, required) — ID of the template.
- `FILE` (str, required) — Path to a local PNG, JPEG or WebP image (1 MB at most).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.template_thumbnail_set`
- Agent example: `mammoth dashboard template thumbnail set resource-123 card.png`

### `mammoth dashboard templates pending`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.take_pending_template`
- Agent example: `mammoth dashboard templates pending`

### `mammoth dashboard templates use`

**Arguments**

- `SLUG` (str, required) — Template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.use_template`
- Agent example: `mammoth dashboard templates use revenue-overview --input '{"body": {"params": {"project_id": 1}}}' --yes --confirm revenue-overview`

### `mammoth dashboard text-block add`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.text_block_add`
- Agent example: `mammoth dashboard text-block add 123 --input '{"tile": "t-Eh6h-ImH", "text": "Quarterly revenue summary"}'`

### `mammoth dashboard trash`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.trash`
- Agent example: `mammoth dashboard trash 123`

### `mammoth dashboard unpublished`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.unpublished`
- Agent example: `mammoth dashboard unpublished 123`

### `mammoth dashboard update`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.update`
- Agent example: `mammoth dashboard update 123 --input '{"patch": [{"op": "replace", "path": "title", "value": "Renamed dashboard"}]}'`

### `mammoth dashboard v3 generate`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.v3_generate`
- Agent example: `mammoth dashboard v3 generate --input '{"body": {"params": {"intent": "Weekly sales by region", "dataview_id": 1}}}'`

### `mammoth dashboard video export`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.video_export`
- Agent example: `mammoth dashboard video export 123`

### `mammoth dashboard video-state`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.video_state`
- Agent example: `mammoth dashboard video-state 123`

### `mammoth dashboard view-as people`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.view_as_people`
- Agent example: `mammoth dashboard view-as people 123`

### `mammoth dashboard widget-data`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.widget_data`
- Agent example: `mammoth dashboard widget-data 123 --input '{"body": {"params": {"widgets": [{"widget_id": "00000000-0000-4000-8000-000000000001"}]}}}'`

### `mammoth dashboard widget-data-by-url`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.widget_data_by_url`
- Agent example: `mammoth dashboard widget-data-by-url https://example.com/data.csv --input '{"body": {"params": {"widgets": [{"widget_id": "00000000-0000-4000-8000-000000000001"}]}}}'`

### `mammoth dashboard writing start`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.writing_start`
- Agent example: `mammoth dashboard writing start 123`

## dataset

### `mammoth dataset accounts get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.accounts_get`
- Agent example: `mammoth dataset accounts get 123`

### `mammoth dataset accounts set`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.accounts_set`
- Agent example: `mammoth dataset accounts set 123 --input '{"mode": "picked"}'`

### `mammoth dataset batch-data`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `BATCH_ID` (int, required) — ID of the batch.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get_batch_data`
- Agent example: `mammoth dataset batch-data 123 456`

### `mammoth dataset broken-rows list`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get_unstructured_rows`
- Agent example: `mammoth dataset broken-rows list 123`

### `mammoth dataset broken-rows resolve`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.resolve_unstructured_rows`
- Agent example: `mammoth dataset broken-rows resolve 123 --input '{"op": "add", "batch_id": 1, "rows": [{"line_num": 2, "line": "corrected,line,here"}]}' --yes`

### `mammoth dataset bulk-delete`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.bulk_delete`
- Agent example: `mammoth dataset bulk-delete --input '{"dataset_ids": [456, 457]}' --yes`

### `mammoth dataset bulk-update`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.bulk_update`
- Agent example: `mammoth dataset bulk-update --input '{"patch_data": {"name": "Status"}}' --yes`

### `mammoth dataset check answer`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.check_answer`
- Agent example: `mammoth dataset check answer 123 --input '{"action": "leave", "fingerprint": "a1b2c3d4e5f6"}'`

### `mammoth dataset check get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.check_get`
- Agent example: `mammoth dataset check get 123`

### `mammoth dataset check list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.checks_get`
- Agent example: `mammoth dataset check list`

### `mammoth dataset check rows`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.check_rows`
- Agent example: `mammoth dataset check rows 123 --input '{"fingerprint": "a1b2c3d4e5f6"}'`

### `mammoth dataset check run`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.check_run`
- Agent example: `mammoth dataset check run 123`

### `mammoth dataset check switch`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.check_switch`
- Agent example: `mammoth dataset check switch 123 --input '{"on": true}'`

### `mammoth dataset check switch-many`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.checks_switch`
- Agent example: `mammoth dataset check switch-many --input '{"dataset_ids": [1], "on": true}'`

### `mammoth dataset column-stats`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.dataset.column_stats`
- Agent example: `mammoth dataset column-stats`

### `mammoth dataset columns`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.dataset.columns`
- Agent example: `mammoth dataset columns 10`

### `mammoth dataset create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.create`
- Agent example: `mammoth dataset create --input '{"dataset_spec": {"url": "https://sampledata.mammoth.io/Multi-Store_Retail_Sales.csv"}, "ds_creation_type": "weburl"}'`

### `mammoth dataset create-from-pdf`

**Arguments**

- `FILE_OBJECT_ID` (int, required) — ID of the file object.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.create_from_pdf`
- Agent example: `mammoth dataset create-from-pdf 123 --input '{"file_name": "./sales.csv"}'`

### `mammoth dataset data`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get_data`
- Agent example: `mammoth dataset data 123`

### `mammoth dataset definition add`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.add_definition`
- Agent example: `mammoth dataset definition add 123 --input '{"term": "late", "definition": "delivered more than 5 days after shipped_date"}' --yes --confirm 123`

### `mammoth dataset definition list`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.list_definitions`
- Agent example: `mammoth dataset definition list 123`

### `mammoth dataset definition remove`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DEFINITION_ID` (str, required) — ID of the definition.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.remove_definition`
- Agent example: `mammoth dataset definition remove 123 a1b2c3d4 --yes`

### `mammoth dataset delete`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.delete`
- Agent example: `mammoth dataset delete 123 --yes`

### `mammoth dataset download`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.bulk_download`
- Agent example: `mammoth dataset download --input '{"resource_ids": [12, 13], "name": "sales", "file_type": "csv"}'`

### `mammoth dataset download-plan`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.bulk_download_plan`
- Agent example: `mammoth dataset download-plan --input '{"resource_ids": [12, 13]}'`

### `mammoth dataset file-settings get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get_file_settings`
- Agent example: `mammoth dataset file-settings get 123`

### `mammoth dataset file-settings undo`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.file_settings_undo`
- Agent example: `mammoth dataset file-settings undo 123 --yes`

### `mammoth dataset file-settings update`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.file_settings_update`
- Agent example: `mammoth dataset file-settings update 123 --input '{"initial_skip_count": 2}'`

### `mammoth dataset find`

**Arguments**

- `NAME_SUBSTRING` (str, optional) — Case-insensitive substring to match against dataset names; optional when --input gives 'columns'. Matches in other projects are listed too, marked in_project when --project is given.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.dataset.find`
- Agent example: `mammoth dataset find sales`

### `mammoth dataset from-url follow`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.follow_link`
- Agent example: `mammoth dataset from-url follow 123 --input '{"follow": false}'`

### `mammoth dataset from-url links`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.links`
- Agent example: `mammoth dataset from-url links`

### `mammoth dataset from-url preview`

**Arguments**

- `URL` (str, required) — URL slug identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.connector_drafts.ConnectorDraftsAPI.link_preview`
- Agent example: `mammoth dataset from-url preview https://example.com/data.csv`

### `mammoth dataset get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get`
- Agent example: `mammoth dataset get 123`

### `mammoth dataset interpretation confirm`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.interpretation_confirm`
- Agent example: `mammoth dataset interpretation confirm 123`

### `mammoth dataset interpretation preview`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.interpretation_preview`
- Agent example: `mammoth dataset interpretation preview 123`

### `mammoth dataset list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.list`
- Agent example: `mammoth dataset list`

### `mammoth dataset refresh`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.refresh_from_url`
- Agent example: `mammoth dataset refresh 123 --yes`

### `mammoth dataset rename`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `NAME` (str, optional) — New name for the dataset; or pass --name or the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.rename`
- Agent example: `mammoth dataset rename 123 'Sales 2026'`

### `mammoth dataset restore`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.restore`
- Agent example: `mammoth dataset restore 123`

### `mammoth dataset schema-diff`

**Arguments**

- `DESTINATION_ID` (int, required) — Dataset the rows would be appended into (the DATASET_ID of batch create).
- `SOURCE_ID` (int, required) — Dataset whose rows would be appended (the SOURCE_ID of batch create).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.dataset.schema_diff`
- Agent example: `mammoth dataset schema-diff 10 11`

### `mammoth dataset search`

**Arguments**

- `TERM` (str, required) — Text to find in dataset names, column names or sampled column values (case-insensitive, at least 2 characters).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.dataset.search`
- Agent example: `mammoth dataset search 'New Year Sale'`

### `mammoth dataset tool-claim get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.tool_claim_get`
- Agent example: `mammoth dataset tool-claim get --input '{"token": "replace-with-secret"}'`

### `mammoth dataset tool-claim redeem`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.tool_claim_redeem`
- Agent example: `mammoth dataset tool-claim redeem --input '{"token": "replace-with-secret"}'`

### `mammoth dataset trash`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.trash`
- Agent example: `mammoth dataset trash 123`

### `mammoth dataset update`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.update`
- Agent example: `mammoth dataset update --input '{"patch_data": [{"name": "Status"}]}' --yes`

  **Agent note:** raw patch input is intentionally blocked because its
  backend grammar is not a typed CLI contract. Do not infer an `op`,
  `path`, or `value` from examples; use a separately typed command or
  stop with the structured unsupported-contract result.

### `mammoth dataset update-method get`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.get_update_method`
- Agent example: `mammoth dataset update-method get 123`

### `mammoth dataset update-method set`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.datasets.DatasetsAPI.set_update_method`
- Agent example: `mammoth dataset update-method set 123 --input '{"mode": "replace"}'`

## doctor

### `mammoth doctor`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.doctor.run`
- Agent example: `mammoth doctor`

## external-key

### `mammoth external-key create`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.external_keys.ExternalKeysAPI.create`
- Agent example: `mammoth external-key create --input /private/path/request.json --yes`

### `mammoth external-key delete`

**Arguments**

- `KEY_ID` (int, required) — ID of the key.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.external_keys.ExternalKeysAPI.delete`
- Agent example: `mammoth external-key delete 123 --yes`

### `mammoth external-key get`

**Arguments**

- `KEY_ID` (int, required) — ID of the key.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.external_keys.ExternalKeysAPI.get`
- Agent example: `mammoth external-key get 123`

### `mammoth external-key list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.external_keys.ExternalKeysAPI.list`
- Agent example: `mammoth external-key list`

## file

### `mammoth file apply-formula-drafts`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.apply_formula_drafts`
- Agent example: `mammoth file apply-formula-drafts 123`

### `mammoth file bulk-delete`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.files.FilesAPI.bulk_delete`
- Agent example: `mammoth file bulk-delete --input '{"file_ids": [1]}' --yes`

### `mammoth file delete`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.files.FilesAPI.delete`
- Agent example: `mammoth file delete 123 --yes`

### `mammoth file extract-sheets`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.extract_sheets`
- Agent example: `mammoth file extract-sheets 123 --input '{"sheets": ["Sheet1"]}'`

### `mammoth file get`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.get`
- Agent example: `mammoth file get 123`

### `mammoth file list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.list`
- Agent example: `mammoth file list`

### `mammoth file multi-sheet-extract`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.create_datasets_from_multi_sheet`
- Agent example: `mammoth file multi-sheet-extract 123 --input '{"tables": [{"name": "Status"}]}'`

### `mammoth file multi-sheet-preview`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.preview_multi_sheet`
- Agent example: `mammoth file multi-sheet-preview 123 --input '{"sheet_name": "Revenue report"}'`

### `mammoth file read-same-way start`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.read_same_way_start`
- Agent example: `mammoth file read-same-way start --input '{"file_ids": [1], "destination_dataset_ids": [1]}'`

### `mammoth file read-same-way stop`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.read_same_way_stop`
- Agent example: `mammoth file read-same-way stop 123`

### `mammoth file set-password`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.files.FilesAPI.set_password`
- Agent example: `mammoth file set-password 123 --input /private/path/request.json --yes --confirm 123`

### `mammoth file update`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.update`
- Agent example: `mammoth file update 123 --input '{"patch_request": {"patch": [{"op": "replace", "path": "extract_sheets", "value": "Sheet1"}]}}'`

### `mammoth file upload`

**Arguments**

- `FILES` (str, optional) — Path to a local file to upload; or pass one or more via the 'files' field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.upload`
- Agent example: `mammoth file upload ./sales.csv`

### `mammoth file upload-folder`

**Arguments**

- `FOLDER_PATH` (str, optional) — Path to a local folder to upload; or pass it via the 'folder_path' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.files.FilesAPI.upload_folder`
- Agent example: `mammoth file upload-folder ./sales.csv`

## folder

### `mammoth folder bulk-delete`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.folders.FoldersAPI.bulk_delete`
- Agent example: `mammoth folder bulk-delete --input '{"folder_ids": [1]}' --yes`

### `mammoth folder create`

**Arguments**

- `NAME` (str, optional) — Name of the new folder; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.create`
- Agent example: `mammoth folder create 'Revenue report'`

### `mammoth folder delete`

**Arguments**

- `FOLDER_ID` (int, required) — ID of the folder to delete.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.folders.FoldersAPI.delete`
- Agent example: `mammoth folder delete 123 --yes`

### `mammoth folder find`

**Arguments**

- `NAME_SUBSTRING` (str, required) — Case-insensitive substring to match against folder names.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.folder.find`
- Agent example: `mammoth folder find reports`

### `mammoth folder get`

**Arguments**

- `FOLDER_ID` (int, required) — ID of the folder.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.get`
- Agent example: `mammoth folder get 123`

### `mammoth folder list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.list`
- Agent example: `mammoth folder list`

### `mammoth folder move`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.move`
- Agent example: `mammoth folder move --input '{"resource_ids": [8024], "target_folder_resource_id": "root"}'`

### `mammoth folder root`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.get_project_root`
- Agent example: `mammoth folder root`

### `mammoth folder trash`

**Arguments**

- `FOLDER_ID` (int, required) — ID of the folder.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.trash`
- Agent example: `mammoth folder trash 123`

### `mammoth folder update`

**Arguments**

- `FOLDER_ID` (int, required) — ID of the folder.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.folders.FoldersAPI.update`
- Agent example: `mammoth folder update 123 --input '{"name": "Revenue report"}'`

## history

### `mammoth history list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.history.history_list`
- Agent example: `mammoth history list --input '{"undoable_only": true}'`

### `mammoth history resume`

**Arguments**

- `ID` (str, required) — The group of the mammoth run or recipe run that stopped (from 'history list').

- Mutation class: `high_impact`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth_cli.commands.history.history_resume`
- Agent example: `mammoth history resume 97b9ee41d15d --yes`

### `mammoth history show`

**Arguments**

- `ID` (str, required) — The write's inv, or the group of a whole mammoth run (from 'history list').

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.history.history_show`
- Agent example: `mammoth history show 97b9ee41d15d`

### `mammoth history undo`

**Arguments**

- `ID` (str, required) — The write's inv, or the group of a whole mammoth run (from 'history list').

- Mutation class: `high_impact`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth_cli.commands.history.history_undo`
- Agent example: `mammoth history undo 97b9ee41d15d --yes`

## how

### `mammoth how`

**Arguments**

- `GOAL` (str, required) — The goal in plain words, for example "refresh a dataset daily" or "blend two files by day".

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.how.how`
- Agent example: `mammoth how 'refresh a dataset daily'`

## job

### `mammoth job get`

**Arguments**

- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.jobs.JobsAPI.get_job`
- Agent example: `mammoth job get 123`

### `mammoth job get-many`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.jobs.JobsAPI.get_jobs`
- Agent example: `mammoth job get-many --input '{"job_ids": [1]}'`

### `mammoth job wait`

**Arguments**

- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.jobs.JobsAPI.wait_for_job`
- Agent example: `mammoth job wait 123`

### `mammoth job wait-many`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.jobs.JobsAPI.wait_for_jobs`
- Agent example: `mammoth job wait-many --input '{"job_ids": [1]}'`

## link

### `mammoth link`

**Arguments**

- `URL` (str, required) — A Mammoth web app address pasted by the user.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.link.link`
- Agent example: `mammoth link https://app.mammoth.io/workspaces/1/projects/2/data/datasets`

## log

### `mammoth log path`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.runtime.runlog.log_path`
- Agent example: `mammoth log path`

### `mammoth log tail`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.runtime.runlog.read_records`
- Agent example: `mammoth log tail --input '{"errors_only": true, "limit": 20}'`

## notification

### `mammoth notification delete`

**Arguments**

- `NOTIFICATION_ID` (int, required) — ID of the notification.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.notifications.NotificationsAPI.delete`
- Agent example: `mammoth notification delete 123 --yes`

### `mammoth notification delete-batch`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.notifications.NotificationsAPI.delete_batch`
- Agent example: `mammoth notification delete-batch --yes`

### `mammoth notification list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.notifications.NotificationsAPI.list`
- Agent example: `mammoth notification list`

### `mammoth notification update`

**Arguments**

- `NOTIFICATION_ID` (int, required) — ID of the notification.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.notifications.NotificationsAPI.update`
- Agent example: `mammoth notification update 123 --input '{"patch": [{"name": "Status"}]}'`

### `mammoth notification update-batch`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.notifications.NotificationsAPI.update_batch`
- Agent example: `mammoth notification update-batch --input '{"patch": [{"name": "Status"}]}'`

## parameter

### `mammoth parameter create`

**Arguments**

- `NAME` (str, optional) — Name of the new parameter; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.create`
- Agent example: `mammoth parameter create revenue_report --input '{"param_type": "TEXT", "value": "Q3"}'`

### `mammoth parameter delete`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.delete`
- Agent example: `mammoth parameter delete 123 --yes`

### `mammoth parameter dependencies`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.dependencies`
- Agent example: `mammoth parameter dependencies 123`

### `mammoth parameter duplicate`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.duplicate`
- Agent example: `mammoth parameter duplicate 123`

### `mammoth parameter get`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.get`
- Agent example: `mammoth parameter get 123`

### `mammoth parameter group create`

**Arguments**

- `NAME` (str, optional) — Name of the new parameter group; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.group_create`
- Agent example: `mammoth parameter group create 'Revenue report'`

### `mammoth parameter group delete`

**Arguments**

- `GROUP_ID` (int, required) — ID of the group.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.group_delete`
- Agent example: `mammoth parameter group delete 123 --yes`

### `mammoth parameter group list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.group_list`
- Agent example: `mammoth parameter group list`

### `mammoth parameter group reorder`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.group_reorder`
- Agent example: `mammoth parameter group reorder --input '{"order": [1]}'`

### `mammoth parameter group update`

**Arguments**

- `GROUP_ID` (int, required) — ID of the group.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.group_update`
- Agent example: `mammoth parameter group update 123`

### `mammoth parameter list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.list`
- Agent example: `mammoth parameter list`

### `mammoth parameter rerun`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.rerun`
- Agent example: `mammoth parameter rerun 123`

### `mammoth parameter rerun-all-stale`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.rerun_all_stale`
- Agent example: `mammoth parameter rerun-all-stale`

### `mammoth parameter update`

**Arguments**

- `PARAMETER_ID` (int, required) — ID of the parameter.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.parameters.ParametersAPI.update`
- Agent example: `mammoth parameter update 123`

## project

### `mammoth project bulk-delete`

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.bulk_delete_and_verify`
- Agent example: `mammoth project bulk-delete --input '{"project_ids": [1]}' --yes`

### `mammoth project bulk-update`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.bulk_update`
- Agent example: `mammoth project bulk-update --input '{"patch_data": {"patches": [{"op": "add", "path": "role", "value": [{"project_id": 456, "user_roles": [{"user_id": 123, "role": "project_analyst"}]}]}]}}' --yes`

### `mammoth project check`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.
- `DATASET_ID` (int, optional) — Check only this dataset (its first view unless VIEW_ID is given); no other dataset or dashboard is read.
- `VIEW_ID` (int, optional) — Check this view of DATASET_ID instead of its first (most recent) one.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.project.project_check`
- Agent example: `mammoth project check 123 456`

### `mammoth project checkpoint list`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.checkpoint_list`
- Agent example: `mammoth project checkpoint list 123`

### `mammoth project copy`

**Arguments**

- `PROJECT_ID` (int, required) — ID of the project to copy.
- `NAME` (str, required) — Name of the new project. If it is already taken, the copy is named with the next free suffix ("NAME 2", "NAME 3", ...); no need to check the name first.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.copy`
- Agent example: `mammoth project copy 123 'Revenue report'`

### `mammoth project create`

**Arguments**

- `NAME` (str, optional) — Name of the new project; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.create`
- Agent example: `mammoth project create 'Revenue report'`

### `mammoth project data-check list`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.data_check_list`
- Agent example: `mammoth project data-check list 123`

### `mammoth project delete`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.delete_and_verify`
- Agent example: `mammoth project delete 123 --yes --confirm 123`

### `mammoth project ensure`

**Arguments**

- `NAME` (str, optional) — Exact project name to find or create; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.project.project_ensure`
- Agent example: `mammoth project ensure 'Revenue report'`

### `mammoth project get`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.get`
- Agent example: `mammoth project get 123`

### `mammoth project list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.list`
- Agent example: `mammoth project list`

### `mammoth project memory add`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.add_agent_memory`
- Agent example: `mammoth project memory add 123 --input '{"text": "Quarterly revenue summary"}'`

### `mammoth project memory list`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.list_agent_memory`
- Agent example: `mammoth project memory list 123`

### `mammoth project memory remove`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.remove_agent_memory`
- Agent example: `mammoth project memory remove 123 --input '{"index": 1}' --yes`

### `mammoth project needs-attention`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.needs_attention`
- Agent example: `mammoth project needs-attention 123`

### `mammoth project pending-changes`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.pending_changes`
- Agent example: `mammoth project pending-changes 123`

### `mammoth project publish-credentials`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.publish_credentials`
- Agent example: `mammoth project publish-credentials 123 --input '{"odbc_type": "postgres"}'`

### `mammoth project resource-dependencies`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.resource_dependencies`
- Agent example: `mammoth project resource-dependencies 123 --input '{"resource_ids": [456]}'`

### `mammoth project resource-dependencies update`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.resource_dependencies_update`
- Agent example: `mammoth project resource-dependencies update 123 --input '{"patches": [{"op": "replace", "path": "data_sync", "value": {"context_type": "dataview", "context_id": 1}}]}' --yes --confirm 123`

### `mammoth project resource-status`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.resource_status`
- Agent example: `mammoth project resource-status 123`

### `mammoth project sample-flow`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.sample_flow`
- Agent example: `mammoth project sample-flow 123`

### `mammoth project update`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.update`
- Agent example: `mammoth project update 123 --input '{"name": "Renamed project"}'`

### `mammoth project user add`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.add_users`
- Agent example: `mammoth project user add 123 --input '{"user_ids": [123], "role": "project_analyst"}' --yes --confirm 123`

### `mammoth project user remove`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.remove_users`
- Agent example: `mammoth project user remove 123 --input '{"user_ids": ["resource-123"]}' --yes --confirm 123`

### `mammoth project user update`

**Arguments**

- `PROJECT_ID` (int, optional) — ID of the project to act on; defaults to the active project.

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.projects.ProjectsAPI.user_update`
- Agent example: `mammoth project user update 123 --input '{"role": "project_admin", "user_id": 123}' --yes`

## recipe

### `mammoth recipe list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.recipe.recipe_list`
- Agent example: `mammoth recipe list`

### `mammoth recipe run`

**Arguments**

- `ID` (str, required) — The recipe to run (from 'recipe list').

- Mutation class: `high_impact`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth_cli.commands.recipe.recipe_run`
- Agent example: `mammoth recipe run export-csv --input '{"inputs": {"view_id": 1, "dataset_id": 2}}' --yes`

## report

### `mammoth report list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.reports.ReportsAPI.list`
- Agent example: `mammoth report list`

## resolve

### `mammoth resolve`

**Arguments**

- `NAME` (str, required) — Case-insensitive name, or part of one, to look up as a dataset, view or project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.resolve.resolve`
- Agent example: `mammoth resolve uqa-w29-ren`

## room

### `mammoth room agent-settings get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_agent_settings_get`
- Agent example: `mammoth room agent-settings get 123`

### `mammoth room agent-settings set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_agent_settings_set`
- Agent example: `mammoth room agent-settings set 123 --input '{"members_ask_by_email": true}' --yes`

### `mammoth room asks count`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_asks_count`
- Agent example: `mammoth room asks count 123`

### `mammoth room asks reset`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_asks_reset`
- Agent example: `mammoth room asks reset 123 --yes --confirm 123`

### `mammoth room avatar set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_avatar_set`
- Agent example: `mammoth room avatar set 123`

### `mammoth room block`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_block`
- Agent example: `mammoth room block --input '{"items": [{"name": "Status"}], "block": {"name": "Status"}}'`

### `mammoth room boards`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_boards`
- Agent example: `mammoth room boards 123`

### `mammoth room builders get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_builders_get`
- Agent example: `mammoth room builders get 123`

### `mammoth room builders set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_builders_set`
- Agent example: `mammoth room builders set 123 --input '{"everyone": true}'`

### `mammoth room copies get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_copies_get`
- Agent example: `mammoth room copies get 123`

### `mammoth room copies update`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_copies_update`
- Agent example: `mammoth room copies update 123 --yes --confirm 123`

### `mammoth room create`

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_create`
- Agent example: `mammoth room create --input '{"name": "Revenue report"}' --yes`

### `mammoth room dashboard add`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_add`
- Agent example: `mammoth room dashboard add 123 456`

### `mammoth room dashboard candidates`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_candidates`
- Agent example: `mammoth room dashboard candidates 123`

### `mammoth room dashboard order`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_order`
- Agent example: `mammoth room dashboard order 123 --input '{"dashboard_ids": [1]}'`

### `mammoth room dashboard remove`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_remove`
- Agent example: `mammoth room dashboard remove 123 456 --yes`

### `mammoth room dashboard rooms`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_rooms`
- Agent example: `mammoth room dashboard rooms 123`

### `mammoth room dashboard to-check`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboards_to_check`
- Agent example: `mammoth room dashboard to-check`

### `mammoth room dashboard topics`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_dashboard_topics`
- Agent example: `mammoth room dashboard topics 123`

### `mammoth room delete`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_delete`
- Agent example: `mammoth room delete 123 --yes`

### `mammoth room discovery`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_discovery_get`
- Agent example: `mammoth room discovery 123`

### `mammoth room duplicate`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_duplicate`
- Agent example: `mammoth room duplicate 123 --input '{"name": "Revenue report"}'`

### `mammoth room file-columns`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_file_columns`
- Agent example: `mammoth room file-columns --input '{"items": [{"name": "Status"}], "file_id": 1}'`

### `mammoth room files`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_files`
- Agent example: `mammoth room files --input '{"items": [{"name": "Status"}]}'`

### `mammoth room get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_get`
- Agent example: `mammoth room get 123`

### `mammoth room invite answer`

**Arguments**

- `INVITE_ID` (int, required) — ID of the invite.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_invite_answer`
- Agent example: `mammoth room invite answer 123 --input '{"add": true}' --yes`

### `mammoth room invite get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_invites_get`
- Agent example: `mammoth room invite get 123`

### `mammoth room invite set-mode`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_invite_mode_set`
- Agent example: `mammoth room invite set-mode 123 --input '{"mode": "ask"}'`

### `mammoth room invite waiting`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_invites_waiting`
- Agent example: `mammoth room invite waiting`

### `mammoth room join`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_join`
- Agent example: `mammoth room join 123`

### `mammoth room keep-value`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_keep_value`
- Agent example: `mammoth room keep-value 123`

### `mammoth room leave`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_leave`
- Agent example: `mammoth room leave 123`

### `mammoth room list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_list`
- Agent example: `mammoth room list`

### `mammoth room map`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_map`
- Agent example: `mammoth room map 123`

### `mammoth room menu get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_menu_get`
- Agent example: `mammoth room menu get 123`

### `mammoth room menu set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_menu_set`
- Agent example: `mammoth room menu set 123 --input '{"today": true}'`

### `mammoth room person-alert change`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `USER_ID` (int, required) — ID of the user.
- `ALERT_ID` (str, required) — ID of the alert.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_person_alert_change`
- Agent example: `mammoth room person-alert change 123 456 resource-123 --input '{"when": "Revenue falls by 20% in a week", "condition": {"name": "Status"}}'`

### `mammoth room person-alert list`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_person_alerts_get`
- Agent example: `mammoth room person-alert list 123`

### `mammoth room person-alert remove`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `USER_ID` (int, required) — ID of the user.
- `ALERT_ID` (str, required) — ID of the alert.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_person_alert_remove`
- Agent example: `mammoth room person-alert remove 123 456 resource-123 --yes`

### `mammoth room person-alert set-up`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_person_alerts_set_up`
- Agent example: `mammoth room person-alert set-up 123 --input '{"user_ids": [1], "alert": {"name": "Status"}}'`

### `mammoth room publish`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_publish`
- Agent example: `mammoth room publish 123 --yes`

### `mammoth room read-too set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_read_too_set`
- Agent example: `mammoth room read-too set 123 456 --input '{"read": true}'`

### `mammoth room reset-mine`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_reset_mine`
- Agent example: `mammoth room reset-mine --yes`

### `mammoth room retest`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_retest`
- Agent example: `mammoth room retest 123 --yes`

### `mammoth room rules add`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_rule_add`
- Agent example: `mammoth room rules add 123 --input '{"text": "Show money in EUR."}' --yes`

### `mammoth room rules groups`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_rule_groups`
- Agent example: `mammoth room rules groups 123`

### `mammoth room rules list`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_rules`
- Agent example: `mammoth room rules list 123`

### `mammoth room rules move`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `RULE_ID` (str, required) — ID of the rule.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_rule_move`
- Agent example: `mammoth room rules move 123 resource-123 --input '{"to": "every"}' --yes --confirm 123`

### `mammoth room rules set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_rules_set`
- Agent example: `mammoth room rules set 123 --input '{"rules": ["Show money in EUR.", "Answer in plain words."]}' --yes`

### `mammoth room rules set-every`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_every_rules_set`
- Agent example: `mammoth room rules set-every 123 --input '{"rules": ["Show money in EUR."]}' --yes --confirm 123`

### `mammoth room split`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `FOLDER_ID` (int, required) — ID of the folder.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_split`
- Agent example: `mammoth room split 123 456 --yes --confirm 123`

### `mammoth room split-folders`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_split_folders`
- Agent example: `mammoth room split-folders`

### `mammoth room suggested-blocks`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_suggested_blocks`
- Agent example: `mammoth room suggested-blocks --input '{"items": [{"name": "Status"}]}'`

### `mammoth room suggestions`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_suggestions`
- Agent example: `mammoth room suggestions --input '{"items": [{"name": "Status"}]}'`

### `mammoth room table change`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_table_change`
- Agent example: `mammoth room table change 123 456 --input '{"use": true}'`

### `mammoth room table confirm`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_table_confirm`
- Agent example: `mammoth room table confirm 123 --yes --confirm 123`

### `mammoth room table history`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_table_history`
- Agent example: `mammoth room table history 123`

### `mammoth room tables`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_tables`
- Agent example: `mammoth room tables 123`

### `mammoth room test`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_test`
- Agent example: `mammoth room test 123`

### `mammoth room test-add-table`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_test_add_table`
- Agent example: `mammoth room test-add-table 123 456`

### `mammoth room test-set-questions`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_test_questions_set`
- Agent example: `mammoth room test-set-questions 123 --input '{"questions": ["Summarize revenue by region"]}'`

### `mammoth room test-use-table`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_test_use_table`
- Agent example: `mammoth room test-use-table 123 456 --input '{"question": "Summarize revenue by region"}'`

### `mammoth room today pick`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_today_pick`
- Agent example: `mammoth room today pick 123`

### `mammoth room topics set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_topics_set`
- Agent example: `mammoth room topics set 123 --input '{"topic_ids": [1]}'`

### `mammoth room try-block`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_try_block`
- Agent example: `mammoth room try-block --input '{"items": [{"name": "Status"}], "block": {"name": "Status"}}'`

### `mammoth room unpublish`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_unpublish`
- Agent example: `mammoth room unpublish 123 --yes`

### `mammoth room update`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.room_update`
- Agent example: `mammoth room update 123 --yes`

### `mammoth room updates get`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_updates_get`
- Agent example: `mammoth room updates get 123`

### `mammoth room updates set`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_rooms.AskRoomsAPI.room_updates_set`
- Agent example: `mammoth room updates set 123 --input '{"email": true}'`

## run

### `mammoth run`

**Arguments**

- `FILE` (str, optional) — JSON Lines file with one command per line, or '-' (the default) for stdin.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.run.run`
- Agent example: `mammoth run commands.jsonl`

## schedule

### `mammoth schedule create`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.schedules.SchedulesAPI.create`
- Agent example: `mammoth schedule create --input '{"spec": {"rrule": {"frequency": "minutely", "start": "2026-01-01T00:00:00Z"}}}' --yes`

### `mammoth schedule delete`

**Arguments**

- `SCHEDULE_ID` (int, required) — ID of the schedule.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.schedules.SchedulesAPI.delete`
- Agent example: `mammoth schedule delete 123 --yes`

### `mammoth schedule get`

**Arguments**

- `SCHEDULE_ID` (int, required) — ID of the schedule.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.schedules.SchedulesAPI.get`
- Agent example: `mammoth schedule get 123`

### `mammoth schedule list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.schedules.SchedulesAPI.list`
- Agent example: `mammoth schedule list`

### `mammoth schedule update`

**Arguments**

- `SCHEDULE_ID` (int, required) — ID of the schedule.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.schedules.SchedulesAPI.update`
- Agent example: `mammoth schedule update 123 --input '{"patch": [{"op": "replace", "path": "rrule", "value": {"rrule": {"frequency": "minutely", "start": "2026-01-01T00:00:00Z"}, "work_items": [{"name": "pull_cloud_data", "execution_params": {"schedule_type": "moment", "first_pull_at": "now", "on_refresh_action": "replace"}, "args": [1]}]}}]}' --yes`

## schema

### `mammoth schema find`

**Arguments**

- `QUERY` (str, required) — Match command names, examples, or purpose (e.g. view transform).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.schema.find`
- Agent example: `mammoth schema find 'view transform'`

### `mammoth schema get`

**Arguments**

- `COMMAND_ID` (str, required) — Command id to fetch the schema for (e.g. view.transform.bulk-replace); join several with commas (view.list,view.analyze) for one result with all of them.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.schema.get`
- Agent example: `mammoth schema get view.transform.bulk-replace`

### `mammoth schema list`

**Arguments**

- `FAMILY` (str, optional) — Command family to list (e.g. view); omit for the family index.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.schema.list_`
- Agent example: `mammoth schema list view`

## skill

### `mammoth skill agents-md install`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.steering.install_steering`
- Agent example: `mammoth skill agents-md install`

### `mammoth skill install`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.installer.install`
- Agent example: `mammoth skill install`

### `mammoth skill list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.installer.list_`
- Agent example: `mammoth skill list`

### `mammoth skill path`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.installer.path`
- Agent example: `mammoth skill path`

### `mammoth skill show`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.steering.show`
- Agent example: `mammoth skill show`

### `mammoth skill uninstall`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.installer.uninstall`
- Agent example: `mammoth skill uninstall`

### `mammoth skill update`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.skills.installer.update`
- Agent example: `mammoth skill update`

## snippet

### `mammoth snippet create`

**Arguments**

- `NAME` (str, optional) — Name of the new snippet; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.create`
- Agent example: `mammoth snippet create 'Revenue report' --input '{"code": "SELECT * FROM orders", "language": "sql"}'`

### `mammoth snippet delete`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.delete`
- Agent example: `mammoth snippet delete 123 --yes`

### `mammoth snippet dependencies`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.dependencies`
- Agent example: `mammoth snippet dependencies 123`

### `mammoth snippet duplicate`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.duplicate`
- Agent example: `mammoth snippet duplicate 123`

### `mammoth snippet get`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.get`
- Agent example: `mammoth snippet get 123`

### `mammoth snippet list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.list`
- Agent example: `mammoth snippet list`

### `mammoth snippet rerun`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.rerun`
- Agent example: `mammoth snippet rerun 123`

### `mammoth snippet update`

**Arguments**

- `SNIPPET_ID` (int, required) — ID of the snippet.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.snippets.SnippetsAPI.update`
- Agent example: `mammoth snippet update 123`

## support

### `mammoth support beta feature set`

**Arguments**

- `FEATURE_ID` (int, required) — ID of the feature.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.beta_feature_set`
- Agent example: `mammoth support beta feature set 123 --input '{"is_beta": true}' --yes --confirm 123`

### `mammoth support beta list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.beta_list`
- Agent example: `mammoth support beta list`

### `mammoth support beta workspace add`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.beta_workspace_add`
- Agent example: `mammoth support beta workspace add --input '{"workspace_ids": [1]}'`

### `mammoth support beta workspace remove`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.support.SupportAPI.beta_workspace_remove`
- Agent example: `mammoth support beta workspace remove 123 --yes`

### `mammoth support billing cancel-subscription`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_cancel_subscription`
- Agent example: `mammoth support billing cancel-subscription 123 --input '{"when": "period_end"}' --yes --confirm 123`

### `mammoth support billing change-plan`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `NEW_PLAN_ID` (int, required) — ID of the new plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_change_plan`
- Agent example: `mammoth support billing change-plan 123 456 --yes --confirm 123`

### `mammoth support billing end-trial`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_end_trial`
- Agent example: `mammoth support billing end-trial 123 --yes --confirm 123`

### `mammoth support billing refund`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_refund`
- Agent example: `mammoth support billing refund 123 --input '{"amount": 500}' --yes --confirm 123`

### `mammoth support billing retry-payment`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_retry_payment`
- Agent example: `mammoth support billing retry-payment 123 --yes --confirm 123`

### `mammoth support billing start-trial`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.billing_start_trial`
- Agent example: `mammoth support billing start-trial 123 --input '{"days": 14}' --yes --confirm 123`

### `mammoth support connector bucket-impact`

**Arguments**

- `CONNECTOR_ID` (int, required) — ID of the connector.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_bucket_impact`
- Agent example: `mammoth support connector bucket-impact 123`

### `mammoth support connector create`

**Arguments**

- `NAME` (str, optional) — Name of the new connector; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_create`
- Agent example: `mammoth support connector create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth support connector delete`

**Arguments**

- `CONNECTOR_ID` (int, required) — ID of the connector.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_delete`
- Agent example: `mammoth support connector delete 123 --yes --confirm 123`

### `mammoth support connector list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_list`
- Agent example: `mammoth support connector list`

### `mammoth support connector update`

**Arguments**

- `CONNECTOR_ID` (int, required) — ID of the connector.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_update`
- Agent example: `mammoth support connector update 123 --yes --confirm 123`

### `mammoth support connector-profile add-connector`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.
- `CONNECTOR_ID` (int, required) — ID of the connector.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_profile_add_connector`
- Agent example: `mammoth support connector-profile add-connector 123 456 --yes --confirm 123`

### `mammoth support connector-profile create`

**Arguments**

- `NAME` (str, optional) — Name of the new connector profile; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_profile_create`
- Agent example: `mammoth support connector-profile create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth support connector-profile delete`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_profile_delete`
- Agent example: `mammoth support connector-profile delete 123 --yes --confirm 123`

### `mammoth support connector-profile list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_profile_list`
- Agent example: `mammoth support connector-profile list`

### `mammoth support connector-profile update`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.connector_profile_update`
- Agent example: `mammoth support connector-profile update 123 --yes --confirm 123`

### `mammoth support deal activity`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_activity`
- Agent example: `mammoth support deal activity 123`

### `mammoth support deal cancel-move-to-partner`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_cancel_move_to_partner`
- Agent example: `mammoth support deal cancel-move-to-partner 123 --yes --confirm 123`

### `mammoth support deal create`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to put the deal on; omit it and pass 'workspace_create'.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_create`
- Agent example: `mammoth support deal create 123 --input '{"base_plan_id": 3, "price": 1200.0}' --yes --confirm 123`

### `mammoth support deal get`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_get`
- Agent example: `mammoth support deal get 123`

### `mammoth support deal list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_list`
- Agent example: `mammoth support deal list`

### `mammoth support deal move-to-partner`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.
- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_move_to_partner`
- Agent example: `mammoth support deal move-to-partner 123 456 --input '{"price": 900.0, "billing_interval": "monthly"}' --yes --confirm 123`

### `mammoth support deal opt-in`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_opt_in`
- Agent example: `mammoth support deal opt-in 123 --input '{"everything": true}' --yes --confirm 123`

### `mammoth support deal preview-entitlement`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_preview_entitlement`
- Agent example: `mammoth support deal preview-entitlement 123`

### `mammoth support deal update`

**Arguments**

- `DEAL_ID` (int, required) — ID of the deal.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.deal_update`
- Agent example: `mammoth support deal update 123 --input '{"notes": "Renewal agreed"}' --yes --confirm 123`

### `mammoth support entitlement registry`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.entitlement_registry`
- Agent example: `mammoth support entitlement registry`

### `mammoth support feature create`

**Arguments**

- `NAME` (str, optional) — Name of the new feature; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_create`
- Agent example: `mammoth support feature create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth support feature delete`

**Arguments**

- `FEATURE_ID` (int, required) — ID of the feature.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_delete`
- Agent example: `mammoth support feature delete 123 --yes --confirm 123`

### `mammoth support feature list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_list`
- Agent example: `mammoth support feature list`

### `mammoth support feature update`

**Arguments**

- `FEATURE_ID` (int, required) — ID of the feature.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_update`
- Agent example: `mammoth support feature update 123 --yes --confirm 123`

### `mammoth support feature-profile add-feature`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.
- `FEATURE_ID` (int, required) — ID of the feature.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_profile_add_feature`
- Agent example: `mammoth support feature-profile add-feature 123 456 --yes --confirm 123`

### `mammoth support feature-profile create`

**Arguments**

- `NAME` (str, optional) — Name of the new feature profile; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_profile_create`
- Agent example: `mammoth support feature-profile create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth support feature-profile delete`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_profile_delete`
- Agent example: `mammoth support feature-profile delete 123 --yes --confirm 123`

### `mammoth support feature-profile list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_profile_list`
- Agent example: `mammoth support feature-profile list`

### `mammoth support feature-profile update`

**Arguments**

- `PROFILE_ID` (int, required) — ID of the profile.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.feature_profile_update`
- Agent example: `mammoth support feature-profile update 123 --yes --confirm 123`

### `mammoth support identity get`

**Arguments**

- `USER_ID` (int, required) — ID of the user.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.identity_get`
- Agent example: `mammoth support identity get 123`

### `mammoth support identity list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.identity_list`
- Agent example: `mammoth support identity list`

### `mammoth support notification editors set`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_editors_set`
- Agent example: `mammoth support notification editors set --input '{"emails": ["analyst@example.com"]}' --yes`

### `mammoth support notification list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_list`
- Agent example: `mammoth support notification list`

### `mammoth support notification posthog-key remove`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_posthog_key_remove`
- Agent example: `mammoth support notification posthog-key remove --yes`

### `mammoth support notification posthog-key set`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_posthog_key_set`
- Agent example: `mammoth support notification posthog-key set --input /private/path/request.json --yes`

### `mammoth support notification route save`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_route_save`
- Agent example: `mammoth support notification route save Status --input '{"enabled": true, "detail": "full"}'`

### `mammoth support notification sends`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_sends`
- Agent example: `mammoth support notification sends`

### `mammoth support notification slack-token remove`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_slack_token_remove`
- Agent example: `mammoth support notification slack-token remove --yes`

### `mammoth support notification slack-token set`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_slack_token_set`
- Agent example: `mammoth support notification slack-token set --input /private/path/request.json --yes`

### `mammoth support notification test`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_test`
- Agent example: `mammoth support notification test Status --yes`

### `mammoth support notification tools-key create`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.notification_tools_key_create`
- Agent example: `mammoth support notification tools-key create --yes --reveal`

### `mammoth support ownership transfer`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.ownership_transfer`
- Agent example: `mammoth support ownership transfer 123 456 --yes --confirm 123`

### `mammoth support partner activity`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_activity`
- Agent example: `mammoth support partner activity 123`

### `mammoth support partner billing`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_billing`
- Agent example: `mammoth support partner billing 123`

### `mammoth support partner charge-invoices`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_charge_invoices`
- Agent example: `mammoth support partner charge-invoices 123 --yes --confirm 123`

### `mammoth support partner client cancel-detach`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.
- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_client_cancel_detach`
- Agent example: `mammoth support partner client cancel-detach 123 456 --yes --confirm 456`

### `mammoth support partner client delete`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.
- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_client_delete`
- Agent example: `mammoth support partner client delete 123 456 --yes --confirm 456`

### `mammoth support partner client detach`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.
- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_client_detach`
- Agent example: `mammoth support partner client detach 123 456 --input '{"price": 900.0, "contact_email": "owner@example.com"}' --yes --confirm 456`

### `mammoth support partner client list`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_client_list`
- Agent example: `mammoth support partner client list 123`

### `mammoth support partner create`

**Arguments**

- `NAME` (str, optional) — Name of the new partner; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_create`
- Agent example: `mammoth support partner create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth support partner get`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_get`
- Agent example: `mammoth support partner get 123`

### `mammoth support partner invoices`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_invoices`
- Agent example: `mammoth support partner invoices 123`

### `mammoth support partner list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_list`
- Agent example: `mammoth support partner list`

### `mammoth support partner send-payment-link`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_send_payment_link`
- Agent example: `mammoth support partner send-payment-link 123 --yes --confirm 123`

### `mammoth support partner update`

**Arguments**

- `PARTNER_ID` (int, required) — ID of the partner.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.partner_update`
- Agent example: `mammoth support partner update 123 --input '{"notes": "Prefers invoices"}' --yes --confirm 123`

### `mammoth support plan archive`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_archive`
- Agent example: `mammoth support plan archive 123 --yes --confirm 123`

### `mammoth support plan catalog`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_catalog`
- Agent example: `mammoth support plan catalog`

### `mammoth support plan chargebee-list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_chargebee_list`
- Agent example: `mammoth support plan chargebee-list`

### `mammoth support plan create`

**Arguments**

- `NAME` (str, optional) — Name of the new plan; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_create`
- Agent example: `mammoth support plan create 'Revenue report' --input '{"monthly_price": 1.0, "is_self_serve": true}' --yes --confirm 'Revenue report'`

### `mammoth support plan delete`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_delete`
- Agent example: `mammoth support plan delete 123 --yes --confirm 123`

### `mammoth support plan get`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_get`
- Agent example: `mammoth support plan get 123`

### `mammoth support plan list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_list`
- Agent example: `mammoth support plan list`

### `mammoth support plan self-serve-list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_self_serve_list`
- Agent example: `mammoth support plan self-serve-list`

### `mammoth support plan storage-option archive`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.
- `OPTION_ID` (int, required) — ID of the option.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_storage_option_archive`
- Agent example: `mammoth support plan storage-option archive 123 456 --yes --confirm 456`

### `mammoth support plan storage-option create`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_storage_option_create`
- Agent example: `mammoth support plan storage-option create 123 --input '{"storage_gb": 1, "monthly_price": 1.0, "annual_price": 1.0}' --yes --confirm 123`

### `mammoth support plan storage-option list`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_storage_option_list`
- Agent example: `mammoth support plan storage-option list 123`

### `mammoth support plan storage-option update`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.
- `OPTION_ID` (int, required) — ID of the option.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_storage_option_update`
- Agent example: `mammoth support plan storage-option update 123 456 --yes --confirm 456`

### `mammoth support plan unarchive`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_unarchive`
- Agent example: `mammoth support plan unarchive 123 --yes --confirm 123`

### `mammoth support plan update`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_update`
- Agent example: `mammoth support plan update 123 --yes --confirm 123`

### `mammoth support plan update-entitlements`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_update_entitlements`
- Agent example: `mammoth support plan update-entitlements 123 --input '{"values": {"dashboardBranding": "no_branding"}}' --yes --confirm 123`

### `mammoth support plan update-storage-tiers`

**Arguments**

- `PLAN_ID` (int, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.plan_update_storage_tiers`
- Agent example: `mammoth support plan update-storage-tiers 123 --input '{"storage_tiers": [{"name": "Status"}]}' --yes --confirm 123`

### `mammoth support project-move get`

**Arguments**

- `MOVE_ID` (int, required) — ID of the move.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.project_move_get`
- Agent example: `mammoth support project-move get 123`

### `mammoth support project-move purge`

**Arguments**

- `MOVE_ID` (int, required) — ID of the move.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.project_move_purge`
- Agent example: `mammoth support project-move purge 123 --yes --confirm 123`

### `mammoth support search`

**Arguments**

- `Q` (str, optional) — Text to search for (a workspace, user, deal or partner); or the 'q' field.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.search`
- Agent example: `mammoth support search acme`

### `mammoth support subscription create`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `PLAN_ID` (str, required) — ID of the plan.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.subscription_create`
- Agent example: `mammoth support subscription create 123 resource-123 --yes --confirm 123`

### `mammoth support subscription get`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.subscription_get`
- Agent example: `mammoth support subscription get 123`

### `mammoth support subscription update`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `SUBSCRIPTION_ID` (str, required) — ID of the subscription.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.subscription_update`
- Agent example: `mammoth support subscription update 123 resource-123 --yes --confirm 123`

### `mammoth support template audit`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_audit`
- Agent example: `mammoth support template audit`

### `mammoth support template canvas`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_canvas`
- Agent example: `mammoth support template canvas revenue-overview`

### `mammoth support template data-preview`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_data_preview`
- Agent example: `mammoth support template data-preview revenue-overview`

### `mammoth support template discard`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `destructive`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_discard`
- Agent example: `mammoth support template discard revenue-overview --yes --confirm revenue-overview`

### `mammoth support template edit`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_edit`
- Agent example: `mammoth support template edit revenue-overview --input '{"changes": {"name": "Status"}}' --yes --confirm revenue-overview`

### `mammoth support template export`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_export`
- Agent example: `mammoth support template export revenue-overview`

### `mammoth support template export-dashboard`

**Arguments**

- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_export_dashboard`
- Agent example: `mammoth support template export-dashboard 123 --input '{"slug": "revenue-overview"}'`

### `mammoth support template import`

**Arguments**

- `FILE` (str, required) — Path to a local template file (.zip).

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.support.SupportAPI.template_import`
- Agent example: `mammoth support template import template.zip --yes`

### `mammoth support template inspect`

**Arguments**

- `FILE` (str, required) — Path to a local template file (.zip).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_inspect`
- Agent example: `mammoth support template inspect template.zip`

### `mammoth support template list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_list`
- Agent example: `mammoth support template list`

### `mammoth support template publish`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_publish`
- Agent example: `mammoth support template publish revenue-overview --yes --confirm revenue-overview`

### `mammoth support template retire`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_retire`
- Agent example: `mammoth support template retire revenue-overview --yes --confirm revenue-overview`

### `mammoth support template snapshots`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.template_snapshots`
- Agent example: `mammoth support template snapshots`

### `mammoth support template thumbnail clear`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_thumbnail_clear`
- Agent example: `mammoth support template thumbnail clear revenue-overview --yes --confirm revenue-overview`

### `mammoth support template thumbnail set`

**Arguments**

- `SLUG` (str, required) — Curated template slug.
- `FILE` (str, required) — Path to a local PNG, JPEG or WebP image (1 MB at most).

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_thumbnail_set`
- Agent example: `mammoth support template thumbnail set revenue-overview card.png --yes --confirm revenue-overview`

### `mammoth support template unpublish`

**Arguments**

- `SLUG` (str, required) — Curated template slug.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.template_unpublish`
- Agent example: `mammoth support template unpublish revenue-overview --yes --confirm revenue-overview`

### `mammoth support triage`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.triage`
- Agent example: `mammoth support triage`

### `mammoth support usage-tiles`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.usage_tiles`
- Agent example: `mammoth support usage-tiles`

### `mammoth support user list-all`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.user_list_all`
- Agent example: `mammoth support user list-all`

### `mammoth support user register`

**Arguments**

- `EMAIL` (str, optional) — Email of the user to register; or pass it via the 'email' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.user_register`
- Agent example: `mammoth support user register analyst@example.com --input '{"first_name": "Revenue report", "last_name": "Revenue report", "verified": true}' --yes --confirm analyst@example.com`

### `mammoth support user update`

**Arguments**

- `EMAIL` (str, optional) — Email of the user to update; or pass it via the 'email' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.user_update`
- Agent example: `mammoth support user update analyst@example.com --input '{"verified": true}' --yes --confirm analyst@example.com`

### `mammoth support workflow-template review`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workflow_template_review`
- Agent example: `mammoth support workflow-template review 123 --input '{"decision": "approved"}' --yes --confirm 123`

### `mammoth support workflow-template review-list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workflow_template_review_list`
- Agent example: `mammoth support workflow-template review-list`

### `mammoth support workspace activity`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_activity`
- Agent example: `mammoth support workspace activity 123`

### `mammoth support workspace ai get`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_ai_get`
- Agent example: `mammoth support workspace ai get 123`

### `mammoth support workspace ai report`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_ai_report`
- Agent example: `mammoth support workspace ai report 123`

### `mammoth support workspace ai set`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_ai_set`
- Agent example: `mammoth support workspace ai set 123 --input '{"mode": "off"}' --yes --confirm 123`

### `mammoth support workspace archive`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_archive`
- Agent example: `mammoth support workspace archive 123 --input '{"storage_class": "GLACIER_IR", "confirm_name": "Revenue report", "reason": "Customer left"}' --yes --confirm 123`

### `mammoth support workspace archive-info`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_archive_info`
- Agent example: `mammoth support workspace archive-info 123`

### `mammoth support workspace cancel-deletion`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_cancel_deletion`
- Agent example: `mammoth support workspace cancel-deletion 123 --yes --confirm 123`

### `mammoth support workspace chargebee-cancelled`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_chargebee_cancelled`
- Agent example: `mammoth support workspace chargebee-cancelled 123 --yes --confirm 123`

### `mammoth support workspace create`

**Arguments**

- `NAME` (str, optional) — Name of the new workspace; or pass it via the 'name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_create`
- Agent example: `mammoth support workspace create 'Revenue report' --input '{"user_email": "analyst@example.com", "payment_frequency": "monthly"}' --yes --confirm 'Revenue report'`

### `mammoth support workspace deal-seed`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_deal_seed`
- Agent example: `mammoth support workspace deal-seed 123`

### `mammoth support workspace delete`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_delete`
- Agent example: `mammoth support workspace delete 123 --yes --confirm 123`

### `mammoth support workspace delete-now`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_delete_now`
- Agent example: `mammoth support workspace delete-now 123 --yes --confirm 123`

### `mammoth support workspace entitlement`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_entitlement`
- Agent example: `mammoth support workspace entitlement 123`

### `mammoth support workspace get`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_get`
- Agent example: `mammoth support workspace get 123`

### `mammoth support workspace invite cancel`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `INVITE_ID` (int, required) — ID of the invite.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_invite_cancel`
- Agent example: `mammoth support workspace invite cancel 123 456 --yes --confirm 123`

### `mammoth support workspace invite resend`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `INVITE_ID` (int, required) — ID of the invite.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_invite_resend`
- Agent example: `mammoth support workspace invite resend 123 456 --yes --confirm 123`

### `mammoth support workspace list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_list`
- Agent example: `mammoth support workspace list`

### `mammoth support workspace project list`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_project_list`
- Agent example: `mammoth support workspace project list 123`

### `mammoth support workspace project move-check`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `PROJECT_ID` (int, required) — ID of the project.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.project_move_check`
- Agent example: `mammoth support workspace project move-check 123 456 --input '{"target_workspace_id": 1}'`

### `mammoth support workspace project move-start`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `PROJECT_ID` (int, required) — ID of the project.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.project_move_start`
- Agent example: `mammoth support workspace project move-start 123 456 --input '{"target_workspace_id": 1}' --yes --confirm 123`

### `mammoth support workspace restore-access`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_restore_access`
- Agent example: `mammoth support workspace restore-access 123 --yes --confirm 123`

### `mammoth support workspace restore-archive`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_restore_archive`
- Agent example: `mammoth support workspace restore-archive 123 --yes --confirm 123`

### `mammoth support workspace suspend-access`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_suspend_access`
- Agent example: `mammoth support workspace suspend-access 123 --yes --confirm 123`

### `mammoth support workspace update`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_update`
- Agent example: `mammoth support workspace update 123 --input '{"name": "Revenue report", "payment_frequency": "monthly", "plan_id": 1}' --yes --confirm 123`

### `mammoth support workspace user add`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_user_add`
- Agent example: `mammoth support workspace user add 123 --input '{"email": "analyst@example.com", "role": "workspace_member"}' --yes --confirm 123`

### `mammoth support workspace user list`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_user_list`
- Agent example: `mammoth support workspace user list 123`

### `mammoth support workspace user remove`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_user_remove`
- Agent example: `mammoth support workspace user remove 123 456 --yes --confirm 123`

### `mammoth support workspace user transfer`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_user_transfer`
- Agent example: `mammoth support workspace user transfer 123 456 --input '{"role": "workspace_admin"}' --yes --confirm 123`

### `mammoth support workspace user-activity`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.support.SupportAPI.workspace_user_activity`
- Agent example: `mammoth support workspace user-activity 123`

## template

### `mammoth template create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.templates.TemplatesAPI.create`
- Agent example: `mammoth template create --input '{"body": {"name": "Revenue report"}}'`

### `mammoth template delete`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.templates.TemplatesAPI.delete`
- Agent example: `mammoth template delete 123 --yes`

### `mammoth template get`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.templates.TemplatesAPI.get`
- Agent example: `mammoth template get 123`

### `mammoth template list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.templates.TemplatesAPI.list`
- Agent example: `mammoth template list`

### `mammoth template update`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.templates.TemplatesAPI.update`
- Agent example: `mammoth template update 123 --input '{"body": {"name": "Revenue report"}}'`

## token

### `mammoth token create`

**Arguments**

- `APP_NAME` (str, optional) — Name of the new API key; or pass it via the 'app_name' input field.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.create`
- Agent example: `mammoth token create 'Revenue report' --yes --confirm 'Revenue report'`

### `mammoth token list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.list`
- Agent example: `mammoth token list`

### `mammoth token revoke`

**Arguments**

- `CLIENT_KEY` (str, required) — Key identifying the client.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.clientapps.ClientAppsAPI.delete`
- Agent example: `mammoth token revoke web-client --yes`

## topic

### `mammoth topic add-board`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_add_board`
- Agent example: `mammoth topic add-board 123 456 --yes`

### `mammoth topic add-table`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_add_table`
- Agent example: `mammoth topic add-table 123 456 --yes`

### `mammoth topic board-choices`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.topic_board_choices`
- Agent example: `mammoth topic board-choices 123`

### `mammoth topic confirm`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_confirm`
- Agent example: `mammoth topic confirm 123 --yes`

### `mammoth topic create`

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_create`
- Agent example: `mammoth topic create --input '{"name": "Revenue report", "file_ids": [1]}' --yes`

### `mammoth topic delete`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_delete`
- Agent example: `mammoth topic delete 123 --yes`

### `mammoth topic draft`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.topic_draft`
- Agent example: `mammoth topic draft --input '{"file_ids": [1]}'`

### `mammoth topic get`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_get`
- Agent example: `mammoth topic get 123`

### `mammoth topic history`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.topic_history`
- Agent example: `mammoth topic history 123`

### `mammoth topic list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_list`
- Agent example: `mammoth topic list`

### `mammoth topic map`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.topic_map`
- Agent example: `mammoth topic map 123`

### `mammoth topic remove-board`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_remove_board`
- Agent example: `mammoth topic remove-board 123 456 --yes`

### `mammoth topic remove-table`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_remove_table`
- Agent example: `mammoth topic remove-table 123 456 --yes`

### `mammoth topic room add`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_room_add`
- Agent example: `mammoth topic room add 123 456 --yes`

### `mammoth topic room list`

**Arguments**

- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_room_list`
- Agent example: `mammoth topic room list 123`

### `mammoth topic room remove`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.
- `ROOM_ID` (int, required) — ID of the room.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_room_remove`
- Agent example: `mammoth topic room remove 123 456 --yes`

### `mammoth topic split`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ask_people.AskPeopleAPI.topic_split`
- Agent example: `mammoth topic split 123`

### `mammoth topic tables`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_tables`
- Agent example: `mammoth topic tables 123`

### `mammoth topic update`

**Arguments**

- `TOPIC_ID` (int, required) — ID of the topic.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.agents.AgentsAPI.topic_update`
- Agent example: `mammoth topic update 123 --input '{"name": "Sales EU"}' --yes`

## trash

### `mammoth trash add`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.trash.TrashAPI.add`
- Agent example: `mammoth trash add --input '{"items": [{"name": "Status"}]}'`

### `mammoth trash list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.trash.TrashAPI.list`
- Agent example: `mammoth trash list`

### `mammoth trash restore`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.trash.TrashAPI.restore`
- Agent example: `mammoth trash restore --input '{"items": [{"name": "Status"}]}'`

## upgrade

### `mammoth upgrade`

- Mutation class: `external_effect`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth_cli.commands.upgrade.run`
- Agent example: `mammoth upgrade --yes`

## user

### `mammoth user agent-email ask get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.agent_email_ask_get`
- Agent example: `mammoth user agent-email ask get`

### `mammoth user agent-email ask set`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.agent_email_ask_set`
- Agent example: `mammoth user agent-email ask set 123`

### `mammoth user agent-email get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.agent_email_get`
- Agent example: `mammoth user agent-email get`

### `mammoth user agent-email set-workspace`

**Arguments**

- `WORKSPACE_ID` (int, required) — ID of the workspace.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.agent_email_workspace_set`
- Agent example: `mammoth user agent-email set-workspace 123`

### `mammoth user avatar delete`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.users.UsersAPI.avatar_delete`
- Agent example: `mammoth user avatar delete --yes`

### `mammoth user avatar upload`

**Arguments**

- `FILE` (str, optional) — Path to a local image to upload; or pass it via the 'file' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.users.UsersAPI.avatar_upload`
- Agent example: `mammoth user avatar upload ./sales.csv`

### `mammoth user delete-account`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.users.UsersAPI.delete_account`
- Agent example: `mammoth user delete-account --yes`

### `mammoth user get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.get`
- Agent example: `mammoth user get`

### `mammoth user join-request create`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.join_request_create`
- Agent example: `mammoth user join-request create --yes`

### `mammoth user join-suggestion get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.join_suggestion_get`
- Agent example: `mammoth user join-suggestion get`

### `mammoth user preference get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.get_preferences`
- Agent example: `mammoth user preference get`

### `mammoth user preference update`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.update_preferences`
- Agent example: `mammoth user preference update --input '{"patch": [{"op": "replace", "path": "GLOBAL.PREFERENCES.TOP_TABS", "value": []}]}'`

### `mammoth user update`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.update`
- Agent example: `mammoth user update --input '{"first_name": "Jane"}'`

### `mammoth user verification-email send`

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.user_profile.UserProfileAPI.verification_email_send`
- Agent example: `mammoth user verification-email send --yes`

## version

### `mammoth version`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.meta.version`
- Agent example: `mammoth version`

## view

### `mammoth view active-user list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.active_users`
- Agent example: `mammoth view active-user list 123 456`

### `mammoth view active-user mark`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.mark_active`
- Agent example: `mammoth view active-user mark 123 456`

### `mammoth view ai generate-data`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.generate_data`
- Agent example: `mammoth view ai generate-data 123 --input '{"prompt": "Summarize revenue by region"}'`

### `mammoth view ai generation-info`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.get_data_gen_info`
- Agent example: `mammoth view ai generation-info 123`

### `mammoth view ai profile`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.ai.AIAPI.generate_profile`
- Agent example: `mammoth view ai profile 123 --input '{"dataset_id": 456, "action": "insights"}'`

### `mammoth view analyze`

**Arguments**

- `VIEW_ID` (str, required) — ID of the view to analyze; join several with commas (5000,5001) for one result with all of them.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.analysis`
- Agent example: `mammoth view analyze 123 456`

### `mammoth view bulk-delete`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.bulk_delete`
- Agent example: `mammoth view bulk-delete 123 --input '{"dataview_ids": [1]}' --yes`

### `mammoth view checkpoint create`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.checkpoints.CheckpointsAPI.create`
- Agent example: `mammoth view checkpoint create 123 456 --input '{"body": {"checkpoint_name": "Revenue report", "checkpoint_type": "alert", "pinned_to_end": true}}'`

### `mammoth view checkpoint delete`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `CHECKPOINT_ID` (int, required) — ID of the checkpoint.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.checkpoints.CheckpointsAPI.delete`
- Agent example: `mammoth view checkpoint delete 123 456 789 --yes`

### `mammoth view checkpoint get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `CHECKPOINT_ID` (int, required) — ID of the checkpoint.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.checkpoints.CheckpointsAPI.get`
- Agent example: `mammoth view checkpoint get 123 456 789`

### `mammoth view checkpoint list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.checkpoints.CheckpointsAPI.list`
- Agent example: `mammoth view checkpoint list 123 456`

### `mammoth view checkpoint update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `CHECKPOINT_ID` (int, required) — ID of the checkpoint.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.checkpoints.CheckpointsAPI.update`
- Agent example: `mammoth view checkpoint update 123 456 789 --input '{"body": {"patches": [{"op": "command", "path": "approve", "value": null}]}}'`

### `mammoth view column format set`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.View.set_column_format`
- Agent example: `mammoth view column format set 123 --input '{"formats": {"Admitted": {"date_format": "%d-%b-%Y"}, "Revenue": {"decimal_spec": 2}}, "dataset_id": 456}'`

### `mammoth view compare`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.compare`
- Agent example: `mammoth view compare --input '{"pairs": [[1, 2]]}'`

### `mammoth view conditional-format create`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.conditional_format_create`
- Agent example: `mammoth view conditional-format create 123 456 --input '{"columns": ["Q1", "Q2", "Q3"], "operator": "<", "value": 55, "color": "red"}'`

### `mammoth view conditional-format delete-all`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.conditional_format_delete`
- Agent example: `mammoth view conditional-format delete-all 123 456 --input '{"rule_id": "bca0ff33bd6f8ed1"}' --yes`

### `mammoth view conditional-format list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.conditional_format_list`
- Agent example: `mammoth view conditional-format list 123 456`

### `mammoth view conditional-format replace`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.conditional_format_replace`
- Agent example: `mammoth view conditional-format replace 123 456 --input '{"columns": ["Q1", "Q2", "Q3"], "operator": "<", "value": 55, "color": "red"}' --yes`

### `mammoth view conditional-format update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.conditional_format_update`
- Agent example: `mammoth view conditional-format update 123 456 --input '{"rule": {"name": "Status"}}'`

### `mammoth view create`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.client.ViewsResource.create`
- Agent example: `mammoth view create 123`

### `mammoth view data aggregate`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.aggregate`
- Agent example: `mammoth view data aggregate 123 456 --input '{"group_by": ["Channel"], "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Total Spend"}], "order_by": [["Total Spend", "desc"]]}'`

### `mammoth view data compare`

**Arguments**

- `VIEW_ID_A` (int, required) — ID of the first view to compare.
- `VIEW_ID_B` (int, required) — ID of the second view to compare.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.aggregate`
- Agent example: `mammoth view data compare 111 222 --input '{"group_by": ["Campaign"], "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Spend"}]}'`

### `mammoth view data drivers`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view whose figures rose or dropped: the change to explain.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.view_drivers.view_data_drivers`
- Agent example: `mammoth view data drivers 123 --input '{"measure": {"column": "revenue", "function": "SUM"}, "date_column": "sale_date", "compare": ["2026-07", "2026-08"], "by": ["store", "category"]}'`

### `mammoth view data explore`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `COLUMN` (str, required) — Display name of the column to explore.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.explore`
- Agent example: `mammoth view data explore 123 Status 456`

### `mammoth view data forecast`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to forecast from, e.g. to estimate what revenue will be next month or in October.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.view_forecast.view_data_forecast`
- Agent example: `mammoth view data forecast 123 --input '{"measure": {"column": "revenue", "function": "SUM"}, "date_column": "sale_date", "unit": "month", "periods": 2}'`

### `mammoth view data get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.get_data`
- Agent example: `mammoth view data get 123 456`

### `mammoth view data profile`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.aggregate`
- Agent example: `mammoth view data profile 123 --input '{"target": "Churn"}'`

### `mammoth view data query`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.query_data`
- Agent example: `mammoth view data query 123 456`

### `mammoth view data-check create`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.create`
- Agent example: `mammoth view data-check create 123 456 --input '{"body": {"checks": [{"check_type": "null_percentage", "config": {"column": "Status", "condition": "lt"}}], "name": "Revenue report", "pinned_to_end": true}}'`

### `mammoth view data-check delete`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATA_CHECK_ID` (int, required) — ID of the data check.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.delete`
- Agent example: `mammoth view data-check delete 123 456 789 --yes`

### `mammoth view data-check failing-condition`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `DATA_CHECK_ID` (int, required) — ID of the data check.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.failing_condition`
- Agent example: `mammoth view data-check failing-condition 123 456 789`

### `mammoth view data-check get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATA_CHECK_ID` (int, required) — ID of the data check.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.get`
- Agent example: `mammoth view data-check get 123 456 789`

### `mammoth view data-check list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.list`
- Agent example: `mammoth view data-check list 123 456`

### `mammoth view data-check update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATA_CHECK_ID` (int, required) — ID of the data check.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.data_checks.DataChecksAPI.update`
- Agent example: `mammoth view data-check update 123 456 789 --input '{"body": {"patches": [{"op": "command", "path": "disable", "value": null}]}}'`

### `mammoth view delete`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.client.ViewsResource.delete`
- Agent example: `mammoth view delete 123 456 --yes`

### `mammoth view derivative create`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.derivatives.DerivativesAPI.create`
- Agent example: `mammoth view derivative create 123 456 --input '{"body": {"param": {"METRIC": {"AS": "total", "EXPRESSION": [{"TYPE": "FUNCTION", "VALUE": {"ARGUMENT": "column_1", "FUNCTION": "SUM"}}]}}}}'`

### `mammoth view derivative data`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DERIVATIVE_ID` (int, required) — ID of the derivative.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.derivatives.DerivativesAPI.data`
- Agent example: `mammoth view derivative data 123 456 789 --input '{"body": {"limit": null}}'`

### `mammoth view derivative delete`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DERIVATIVE_ID` (int, required) — ID of the derivative.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.derivatives.DerivativesAPI.delete`
- Agent example: `mammoth view derivative delete 123 456 789 --yes`

### `mammoth view derivative list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.derivatives.DerivativesAPI.list`
- Agent example: `mammoth view derivative list 123 456`

### `mammoth view derivative update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DERIVATIVE_ID` (int, required) — ID of the derivative.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.derivatives.DerivativesAPI.update`
- Agent example: `mammoth view derivative update 123 456 789 --input '{"body": {"patches": [{"op": "replace", "path": "param", "value": {"METRIC": {"AS": "Total revenue", "EXPRESSION": [{"TYPE": "FUNCTION", "VALUE": {"FUNCTION": "SUM"}}]}}}]}}'`

### `mammoth view draft auto-run`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.view.View.set_auto_run`
- Agent example: `mammoth view draft auto-run 123 --input '{"enabled": true, "dataset_id": 456}'`

### `mammoth view draft command`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.command`
- Agent example: `mammoth view draft command 123 --input '{"command": "enter", "dataset_id": 456}'`

### `mammoth view draft discard`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.view.View.discard_draft`
- Agent example: `mammoth view draft discard 123 --input '{"dataset_id": 456}' --yes`

### `mammoth view draft enter`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.view.View.enter_draft_mode`
- Agent example: `mammoth view draft enter 123 --input '{"dataset_id": 456}'`

### `mammoth view draft status`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.get_draft_status`
- Agent example: `mammoth view draft status 123`

### `mammoth view draft submit`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.view.View.submit_draft`
- Agent example: `mammoth view draft submit 123 --input '{"dataset_id": 456}'`

### `mammoth view explore-panel add-to-dashboard`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Optional parent dataset ID. Leave it out and the CLI looks up the view's dataset. A value that is not the view's dataset is refused before the write.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.append_figure`
- Agent example: `mammoth view explore-panel add-to-dashboard 123 --input '{"card": "Region", "new_dashboard_title": "Regions"}'`

### `mammoth view explore-panel edit`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Optional parent dataset ID. Leave it out and the CLI looks up the view's dataset. A value that is not the view's dataset is refused before the write.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.set_explore_panel`
- Agent example: `mammoth view explore-panel edit 123 456 --input '{"edits": [{"op": "metric", "card": "Region", "agg": "SUM", "of": "Amount"}]}'`

### `mammoth view explore-panel export-image`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.render_figure_svg`
- Agent example: `mammoth view explore-panel export-image 123 --input '{"card": "Region", "output_path": "card.svg", "style_id": null}'`

### `mammoth view explore-panel get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.explore_panel`
- Agent example: `mammoth view explore-panel get 123 456`

### `mammoth view explore-panel set`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Optional parent dataset ID. Leave it out and the CLI looks up the view's dataset. A value that is not the view's dataset is refused before the write.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.set_explore_panel`
- Agent example: `mammoth view explore-panel set 123 456 --input '{"panel": {"columns": "all"}}'`

### `mammoth view export azure-blob`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_azure_blob`
- Agent example: `mammoth view export azure-blob 123 456 --input /private/path/request.json --yes`

### `mammoth view export bigquery`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_bigquery`
- Agent example: `mammoth view export bigquery 123 456 --input '{"selected_profile": {}, "selected_identity": {}, "table": "exports"}' --yes`

### `mammoth view export branch-view`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.exports.ExportsAPI.to_view`
- Agent example: `mammoth view export branch-view 123 --input '{"target_dataview_id": 456, "selected_columns": ["column_ab12"]}' --yes`

### `mammoth view export branch-view-preview`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TARGET_DATAVIEW_ID` (int, required) — ID of the target dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.branch_view_preview`
- Agent example: `mammoth view export branch-view-preview 123 456`

### `mammoth view export branch-view-update`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.exports.ExportsAPI.to_view_update`
- Agent example: `mammoth view export branch-view-update 123 456 --input '{"selected_columns": ["column_ab12"]}' --yes`

### `mammoth view export create`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.create`
- Agent example: `mammoth view export create 123 --input '{"export_spec": {"DATAVIEW_ID": 1, "handler_type": "postgres", "trigger_type": "none", "run_immediately": true}}' --yes`

### `mammoth view export csv`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.to_csv`
- Agent example: `mammoth view export csv 123`

### `mammoth view export dataset`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID of the SOURCE view being exported -- not the destination. Required for this command: pass it here or as the 'dataset_id' input field. To write into an existing destination dataset instead of creating one, use the 'target_ds_id' input field, not this positional.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.view.ViewExport.to_dataset`
- Agent example: `mammoth view export dataset 123 456`

### `mammoth view export delete`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.delete`
- Agent example: `mammoth view export delete 123 456 --yes`

### `mammoth view export download`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.to_file`
- Agent example: `mammoth view export download 123 --input '{"file_type": "xml"}'`

### `mammoth view export elasticsearch`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_elasticsearch`
- Agent example: `mammoth view export elasticsearch 123 456 --input /private/path/request.json --yes`

### `mammoth view export email`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_email`
- Agent example: `mammoth view export email 123 456 --input '{"emails": ["recipient@example.com"]}' --yes`

### `mammoth view export ftp`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_ftp`
- Agent example: `mammoth view export ftp 123 456 --input /private/path/request.json --yes`

### `mammoth view export get`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.get`
- Agent example: `mammoth view export get 123 456`

### `mammoth view export list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Optional parent dataset ID; avoids parent discovery when supplied.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.list`
- Agent example: `mammoth view export list 123 456`

### `mammoth view export live-link`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_live_link`
- Agent example: `mammoth view export live-link 123 456 --input '{"file_name": "report_share.csv"}' --yes`

### `mammoth view export live-link fetches`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.live_link_fetches`
- Agent example: `mammoth view export live-link fetches 123 456`

### `mammoth view export live-link get`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.live_link_get`
- Agent example: `mammoth view export live-link get 123 456`

### `mammoth view export live-link key`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.live_link_key`
- Agent example: `mammoth view export live-link key 123 456`

### `mammoth view export live-link rotate`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.exports.ExportsAPI.live_link_rotate`
- Agent example: `mammoth view export live-link rotate 123 456 --yes --confirm 123`

### `mammoth view export live-link update`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.exports.ExportsAPI.live_link_update`
- Agent example: `mammoth view export live-link update 123 456 --yes --confirm 123`

### `mammoth view export managed-s3`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_s3`
- Agent example: `mammoth view export managed-s3 123 456 --input '{"file_name": "report.csv"}' --yes`

### `mammoth view export mssql`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_mssql`
- Agent example: `mammoth view export mssql 123 456 --input /private/path/request.json --yes`

### `mammoth view export mysql`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_mysql`
- Agent example: `mammoth view export mysql 123 456 --input /private/path/request.json --yes`

### `mammoth view export onedrive`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_onedrive`
- Agent example: `mammoth view export onedrive 123 456 --input /private/path/request.json --yes`

### `mammoth view export postgres`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_postgres`
- Agent example: `mammoth view export postgres 123 456 --input /private/path/request.json --yes`

### `mammoth view export powerbi`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_powerbi`
- Agent example: `mammoth view export powerbi 123 456 --input /private/path/request.json --yes`

### `mammoth view export publish-db`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.publish_db`
- Agent example: `mammoth view export publish-db 123 --input '{"odbc_type": "postgres", "target_properties": {"name": "Status"}}' --yes`

### `mammoth view export publish-db-update`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.publish_db_update`
- Agent example: `mammoth view export publish-db-update 123 --input '{"patch": [{"op": "replace", "path": "credentials", "value": {"odbc_type": "postgres"}}]}' --yes`

### `mammoth view export published-table drop`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.exports.ExportsAPI.published_table_drop`
- Agent example: `mammoth view export published-table drop 123 --input '{"published_table": "sales_2026"}' --yes`

### `mammoth view export published-table list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.published_tables_list`
- Agent example: `mammoth view export published-table list 123`

### `mammoth view export redshift`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_redshift`
- Agent example: `mammoth view export redshift 123 456 --input /private/path/request.json --yes`

### `mammoth view export rest`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_rest_api`
- Agent example: `mammoth view export rest 123 456 --input '{"base_url": "https://api.example", "endpoint_path": "/records"}' --yes`

### `mammoth view export rest-fill`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.rest_fill`
- Agent example: `mammoth view export rest-fill 123 456 --input '{"docs_url": "https://example.com/data.csv"}' --yes`

### `mammoth view export runs`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.
- `DATASET_ID` (int, optional) — Optional parent dataset ID; avoids parent discovery when supplied.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.runs`
- Agent example: `mammoth view export runs 123 456 789`

### `mammoth view export sftp`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_sftp`
- Agent example: `mammoth view export sftp 123 456 --input '{"host": "sftp.example", "username": "agent"}' --yes`

### `mammoth view export sharepoint`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_sharepoint`
- Agent example: `mammoth view export sharepoint 123 456 --input /private/path/request.json --yes`

### `mammoth view export tableau`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to export.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.view.ViewExport.to_tableau`
- Agent example: `mammoth view export tableau 123 456 --input /private/path/request.json --yes`

### `mammoth view export timing`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.timing`
- Agent example: `mammoth view export timing 123`

### `mammoth view export update`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `EXPORT_ID` (int, required) — ID of the export.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.update`
- Agent example: `mammoth view export update 123 456 --input '{"save_as_mode": "APPEND_TO_DS"}' --yes`

### `mammoth view exportable-config apply`

**Arguments**

- `VIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `reversible_pipeline`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.apply_exportable_config`
- Agent example: `mammoth view exportable-config apply 123 456 --input-format json --input '{"config": {"tasks": []}}' --yes --confirm 123`

### `mammoth view exportable-config get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Optional parent dataset ID; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.get_exportable_config`
- Agent example: `mammoth view exportable-config get 123 456`

### `mammoth view get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.
- `DATASET_ID` (int, optional) — Optional exact parent dataset ID; omit to retain legacy discovery.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.client.ViewsResource.get`
- Agent example: `mammoth view get 123 456`

### `mammoth view impact`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.delete_impact`
- Agent example: `mammoth view impact 123 456 --input '{"scope": "view"}'`

### `mammoth view list`

**Arguments**

- `DATASET_ID` (int, optional) — ID of the dataset. Omit it to list dataviews across every dataset in the active project instead (paged; see the 'dataset_offset' input field and the 'next_dataset_offset' result field).

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.list`
- Agent example: `mammoth view list 123`

### `mammoth view my-display update`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.my_display_update`
- Agent example: `mammoth view my-display update 123 456 --input '{"display_properties": {"name": "Status"}}'`

### `mammoth view optimize`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Optional parent dataset ID. Leave it out and the CLI looks up the view's dataset. A value that is not the view's dataset is refused before the write.

- Mutation class: `reversible_pipeline`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.optimize`
- Agent example: `mammoth view optimize 123 456 --yes`

### `mammoth view parameter-context`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.parameter_context`
- Agent example: `mammoth view parameter-context 123 456`

### `mammoth view pipeline edit`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.edit_pipeline`
- Agent example: `mammoth view pipeline edit 123 --input '{"patches": [{"op": "replace", "path": "auto_run", "value": true}]}'`

### `mammoth view pipeline get`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.get_pipeline`
- Agent example: `mammoth view pipeline get 123`

### `mammoth view pipeline items`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.items`
- Agent example: `mammoth view pipeline items 123`

### `mammoth view pipeline items-all`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Exact parent dataset ID; pass it via the 'dataset_id' input field.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.items_all`
- Agent example: `mammoth view pipeline items-all 123 456`

### `mammoth view pipeline join-key dismiss`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TASK_ID` (int, required) — ID of the task.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.join_keys_dismiss`
- Agent example: `mammoth view pipeline join-key dismiss 123 456`

### `mammoth view pipeline join-key list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.join_keys_list`
- Agent example: `mammoth view pipeline join-key list 123`

### `mammoth view pipeline rerun`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.rerun`
- Agent example: `mammoth view pipeline rerun 123`

### `mammoth view pipeline run`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.edit_pipeline`
- Agent example: `mammoth view pipeline run 123`

### `mammoth view pipeline trigger list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.triggers_list`
- Agent example: `mammoth view pipeline trigger list 123`

### `mammoth view pipeline trigger split`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TRIGGER_ID` (int, required) — ID of the trigger.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.trigger_split`
- Agent example: `mammoth view pipeline trigger split 123 456`

### `mammoth view pipeline trigger split-column-values`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.split_column_values`
- Agent example: `mammoth view pipeline trigger split-column-values 123 --input '{"internal_name": "Revenue report"}'`

### `mammoth view pipeline trigger split-columns`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.split_columns`
- Agent example: `mammoth view pipeline trigger split-columns 123`

### `mammoth view pipeline wait`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.wait_for_pipeline`
- Agent example: `mammoth view pipeline wait 123`

### `mammoth view preview`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.preview`
- Agent example: `mammoth view preview 123 456`

### `mammoth view restore`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.restore`
- Agent example: `mammoth view restore 123 456`

### `mammoth view rooms-reached`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.rooms_reached`
- Agent example: `mammoth view rooms-reached 123 456 --input '{"reads": [1]}'`

### `mammoth view share`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `external_effect`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.view_link_create`
- Agent example: `mammoth view share 123 --yes`

### `mammoth view share settings get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.view_link_get`
- Agent example: `mammoth view share settings get 123`

### `mammoth view share settings set`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `external_effect`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.dashboards.DashboardsAPI.view_link_settings_set`
- Agent example: `mammoth view share settings set 123 --yes`

### `mammoth view source get`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.view_source`
- Agent example: `mammoth view source get 123`

### `mammoth view source unlink`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.exports.ExportsAPI.view_source_unlink`
- Agent example: `mammoth view source unlink 123 --yes`

### `mammoth view step-left-out`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.step_left_out`
- Agent example: `mammoth view step-left-out 123 456 --input '{"sequence": 1, "columns": "Status"}'`

### `mammoth view step-row-counts`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.step_row_counts`
- Agent example: `mammoth view step-row-counts 123 456`

### `mammoth view summary`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `DATASET_ID` (int, optional) — Optional parent dataset ID; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.summary`
- Agent example: `mammoth view summary 123 456`

### `mammoth view tally-check`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.
- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.tally_check`
- Agent example: `mammoth view tally-check 123 456 --input '{"map": {"name": "Status"}}'`

### `mammoth view task add`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.add_task`
- Agent example: `mammoth view task add 123 --input '{"task_spec": {"DATAVIEW_ID": 123, "SEQUENCE_NUMBER": 1, "COPY": [{"SOURCE": "column_1", "AS": {"COLUMN": "Copy of column 1", "TYPE": "TEXT", "INTERNAL_NAME": "column_9"}}], "VERSION": 2}}'`

  **Agent note:** this is an illustrative low-level expert envelope, not
  a guaranteed executable task. `task_spec` is opaque here and its
  task-specific union is not fully discoverable from this contract.
  Prefer typed view transform commands (for example
  `view.transform.filter`, `view.transform.math`, or
  `view.transform.substring`), and inspect one with
  `mammoth schema get view.transform.filter` before composing a
  transformation.

### `mammoth view task delete`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TASK_ID` (int, required) — ID of the task.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.delete_task`
- Agent example: `mammoth view task delete 123 456 --yes`

### `mammoth view task get`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TASK_ID` (int, required) — ID of the task.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.get_task`
- Agent example: `mammoth view task get 123 456`

### `mammoth view task list`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.list_tasks`
- Agent example: `mammoth view task list 123`

### `mammoth view task preview`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.preview_task`
- Agent example: `mammoth view task preview 123 --input '{"task_spec": {"DATAVIEW_ID": 123, "SEQUENCE_NUMBER": 1, "COPY": [{"SOURCE": "column_1", "AS": {"COLUMN": "Copy of column 1", "TYPE": "TEXT", "INTERNAL_NAME": "column_9"}}], "VERSION": 2}}'`

  **Agent note:** this is an illustrative low-level expert envelope, not
  a guaranteed executable task. `task_spec` is opaque here and its
  task-specific union is not fully discoverable from this contract.
  Prefer typed view transform commands (for example
  `view.transform.filter`, `view.transform.math`, or
  `view.transform.substring`), and inspect one with
  `mammoth schema get view.transform.filter` before composing a
  transformation.

### `mammoth view task preview-cancel`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `JOB_ID` (int, required) — ID of the job.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.preview_cancel`
- Agent example: `mammoth view task preview-cancel 123 456`

### `mammoth view task update`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.
- `TASK_ID` (int, required) — ID of the task.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline.PipelineAPI.update_task`
- Agent example: `mammoth view task update 123 456 --input '{"task_spec": {"DATAVIEW_ID": 123, "SEQUENCE_NUMBER": 1, "COPY": [{"SOURCE": "column_1", "AS": {"COLUMN": "Copy of column 1", "TYPE": "TEXT", "INTERNAL_NAME": "column_9"}}], "VERSION": 2}, "dataset_id": 456}'`

  **Agent note:** this is an illustrative low-level expert envelope, not
  a guaranteed executable task. `task_spec` is opaque here and its
  task-specific union is not fully discoverable from this contract.
  Prefer typed view transform commands (for example
  `view.transform.filter`, `view.transform.math`, or
  `view.transform.substring`), and inspect one with
  `mammoth schema get view.transform.filter` before composing a
  transformation.

### `mammoth view transform add-column`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.add_column`
- Agent example: `mammoth view transform add-column 123 --input '{"name": "Revenue report", "dataset_id": 456}'`

### `mammoth view transform add-sql`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.add_sql`
- Agent example: `mammoth view transform add-sql 123 --input '{"query": "SELECT region, SUM(revenue) AS revenue FROM \"view:123\" GROUP BY region", "dataset_id": 456}'`

### `mammoth view transform ai`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.gen_ai`
- Agent example: `mammoth view transform ai 123 --input '{"prompt": "Summarize revenue by region", "context_columns": ["Status"], "dataset_id": 456}'`

### `mammoth view transform batch`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.view.View.add_tasks`
- Agent example: `mammoth view transform batch 123 --input '{"steps": [{"op": "filter", "input": {"condition": {"column": "Cost", "operator": "GTE", "value": 20}}}, {"op": "sort", "input": {"order_by": [["Cost", "DESC"]]}}, {"op": "limit-rows", "input": {"n": 2}}], "dataset_id": 456}'`

### `mammoth view transform bulk-replace`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.bulk_replace`
- Agent example: `mammoth view transform bulk-replace 123 --input '{"columns": ["Status"], "mapping": [{"search": ["N/A"], "replace": "Unknown"}], "dataset_id": 456}'`

### `mammoth view transform combine-columns`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.combine_columns`
- Agent example: `mammoth view transform combine-columns 123 --input '{"sources": ["Status"], "dataset_id": 456}'`

### `mammoth view transform convert-type`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.convert_type`
- Agent example: `mammoth view transform convert-type 123 --input '{"conversions": [{"column": "Status", "to": "TEXT"}], "dataset_id": 456}'`

### `mammoth view transform copy-columns`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.copy_columns`
- Agent example: `mammoth view transform copy-columns 123 --input '{"copies": [{"source": "Status"}], "dataset_id": 456}'`

### `mammoth view transform crosstab`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.crosstab`
- Agent example: `mammoth view transform crosstab 123 --input '{"rows": ["Region"], "pivot_column": "Product", "select": {"column": "Revenue", "function": "SUM"}, "dataset_name": "Revenue by region", "dataset_id": 456}'`

### `mammoth view transform date-diff`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.date_diff`
- Agent example: `mammoth view transform date-diff 123 --input '{"component": "YEAR", "start": "Order Date", "end": "Ship Date", "dataset_id": 456}'`

### `mammoth view transform delete-columns`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.View.delete_columns`
- Agent example: `mammoth view transform delete-columns 123 --input '{"columns": ["Status"], "dataset_id": 456}' --yes`

### `mammoth view transform discard-duplicates`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.discard_duplicates`
- Agent example: `mammoth view transform discard-duplicates 123 --input '{"dataset_id": 456}'`

### `mammoth view transform extract-date`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.extract_date`
- Agent example: `mammoth view transform extract-date 123 --input '{"column": "Status", "component": "year", "dataset_id": 456}'`

### `mammoth view transform fill-missing`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.fill_missing`
- Agent example: `mammoth view transform fill-missing 123 --input '{"column": "Status", "direction": "FIRST_VALUE", "dataset_id": 456}'`

### `mammoth view transform filter`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.filter_rows`
- Agent example: `mammoth view transform filter 123 --input '{"condition": {"column": "Status", "operator": "EQ", "value": "Active"}, "dataset_id": 456}'`

### `mammoth view transform first-name`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.substring`
- Agent example: `mammoth view transform first-name 123 --input '{"column": "Name", "new_column": "First name", "dataset_id": 456}'`

### `mammoth view transform generate-sql`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.generate_sql`
- Agent example: `mammoth view transform generate-sql 123 --input '{"intent": "Summarize revenue by region", "dataset_id": 456}'`

### `mammoth view transform increment-date`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.increment_date`
- Agent example: `mammoth view transform increment-date 123 --input '{"column": "Status", "delta": {}, "dataset_id": 456}'`

### `mammoth view transform join`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.join`
- Agent example: `mammoth view transform join 123 --input '{"foreign_view": 1, "join_type": "INNER", "on": [{"left": "Customer ID", "right": "Customer ID"}], "select": ["Region"], "dataset_id": 456, "foreign_dataset_id": 457}'`

### `mammoth view transform json-extract`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.json_extract`
- Agent example: `mammoth view transform json-extract 123 --input '{"column": "Status", "dataset_id": 456}'`

### `mammoth view transform limit-rows`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.limit_rows`
- Agent example: `mammoth view transform limit-rows 123 --input '{"n": 1, "dataset_id": 456}'`

### `mammoth view transform lookup`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.lookup`
- Agent example: `mammoth view transform lookup 123 --input '{"source": "Customer ID", "lookup_view_id": 1, "key": "Customer ID", "value": "Region", "new_column": "Region", "dataset_id": 456, "lookup_dataset_id": 457}'`

### `mammoth view transform math`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.math`
- Agent example: `mammoth view transform math 123 --input '{"expression": "price * quantity", "dataset_id": 456}'`

### `mammoth view transform pivot`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.pivot`
- Agent example: `mammoth view transform pivot 123 --input '{"group_by": ["Region"], "aggregations": [{"column": "Revenue", "function": "SUM"}], "dataset_id": 456}'`

### `mammoth view transform rename-columns`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.View.rename_columns`
- Agent example: `mammoth view transform rename-columns 123 --input '{"renames": {"cust_id": "Customer ID"}, "dataset_id": 456}'`

### `mammoth view transform repeat-rows`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.repeat_rows`
- Agent example: `mammoth view transform repeat-rows 123 --input '{"dataset_id": 456}'`

### `mammoth view transform replace`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.replace_values`
- Agent example: `mammoth view transform replace 123 --input '{"columns": ["Status"], "find": "N/A", "replace": "Unknown", "dataset_id": 456}'`

### `mammoth view transform set-values`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.set_values`
- Agent example: `mammoth view transform set-values 123 --input '{"values": [{"value": "Unknown"}], "existing_column": "Status", "condition": {"column": "Status", "operator": "IS_EMPTY"}, "dataset_id": 456}'`

### `mammoth view transform small-large`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.small_large`
- Agent example: `mammoth view transform small-large 123 --input '{"function": "SMALL", "columns": ["Status"], "dataset_id": 456}'`

### `mammoth view transform sort`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.View.sort_rows`
- Agent example: `mammoth view transform sort 123 --input '{"order_by": [["Revenue", "DESC"]], "dataset_id": 456}'`

### `mammoth view transform split`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.split_column`
- Agent example: `mammoth view transform split 123 --input '{"column": "Status", "delimiter": ",", "new_columns": [{"name": "Revenue report"}], "dataset_id": 456}'`

### `mammoth view transform substring`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.substring`
- Agent example: `mammoth view transform substring 123 --input '{"column": "Status", "dataset_id": 456}'`

### `mammoth view transform text`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.text_transform`
- Agent example: `mammoth view transform text 123 --input '{"columns": ["Status"], "dataset_id": 456}'`

### `mammoth view transform unnest`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.unnest`
- Agent example: `mammoth view transform unnest 123 --input '{"columns": ["Status"], "dataset_id": 456}'`

### `mammoth view transform update-column`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.math`
- Agent example: `mammoth view transform update-column 123 --input '{"column": "Cost", "expression": "Cost + 5", "dataset_id": 456}'`

### `mammoth view transform window`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.View.window`
- Agent example: `mammoth view transform window 123 --input '{"function": "ROW_NUMBER", "dataset_id": 456}'`

### `mammoth view trash`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.trash`
- Agent example: `mammoth view trash 123 456`

### `mammoth view update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.dataviews.DataviewsAPI.update`
- Agent example: `mammoth view update 123 456 --input '{"name": "Revenue report"}'`

### `mammoth view variants create`

**Arguments**

- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.client.ViewsResource.create`
- Agent example: `mammoth view variants create 123 --input '{"from_view": 456, "column": "Region", "values": ["East", "West"]}'`

### `mammoth view version apply`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `VERSION_ID` (int, required) — ID of the pipeline version.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline_versions.PipelineVersionsAPI.apply`
- Agent example: `mammoth view version apply 123 456 789`

### `mammoth view version delete`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `VERSION_ID` (int, required) — ID of the pipeline version.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.pipeline_versions.PipelineVersionsAPI.delete`
- Agent example: `mammoth view version delete 123 456 789 --yes`

### `mammoth view version get`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `VERSION_ID` (int, required) — ID of the pipeline version.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline_versions.PipelineVersionsAPI.get`
- Agent example: `mammoth view version get 123 456 789`

### `mammoth view version list`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `DATASET_ID` (int, optional) — ID of the dataset the view belongs to; resolved from the view when omitted.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline_versions.PipelineVersionsAPI.list`
- Agent example: `mammoth view version list 123 456`

### `mammoth view version update`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view to act on.
- `VERSION_ID` (int, required) — ID of the pipeline version.
- `DATASET_ID` (int, optional) — Exact parent dataset ID. Required for this command: pass it here or as the 'dataset_id' input field; only read commands may omit it and discover the parent.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.pipeline_versions.PipelineVersionsAPI.update`
- Agent example: `mammoth view version update 123 456 789 --input '{"body": {"patches": [{"op": "replace", "path": "name"}]}}'`

## webhook

### `mammoth webhook create`

**Arguments**

- `NAME` (str, optional) — Name of the new webhook; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.create`
- Agent example: `mammoth webhook create 'Revenue report'`

### `mammoth webhook delete`

**Arguments**

- `WEBHOOK_ID` (int, required) — ID of the webhook.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.delete`
- Agent example: `mammoth webhook delete 123 --yes`

### `mammoth webhook deliveries`

**Arguments**

- `WEBHOOK_ID` (int, required) — ID of the webhook.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.deliveries`
- Agent example: `mammoth webhook deliveries 123`

### `mammoth webhook get`

**Arguments**

- `WEBHOOK_ID` (int, required) — ID of the webhook.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.get`
- Agent example: `mammoth webhook get 123`

### `mammoth webhook list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.list`
- Agent example: `mammoth webhook list`

### `mammoth webhook send`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.send_data`
- Agent example: `mammoth webhook send --input '{"webhook_uri": "https://example.com/data.csv", "data": {"name": "Status"}}'`

### `mammoth webhook send-get`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.send_data_get`
- Agent example: `mammoth webhook send-get --input '{"webhook_uri": "https://example.com/data.csv"}'`

### `mammoth webhook test-row`

**Arguments**

- `WEBHOOK_ID` (int, required) — ID of the webhook.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.test_row`
- Agent example: `mammoth webhook test-row 123 --yes`

### `mammoth webhook update`

**Arguments**

- `WEBHOOK_ID` (int, required) — ID of the webhook.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.webhooks.WebhooksAPI.update`
- Agent example: `mammoth webhook update 123`

## workflow

### `mammoth workflow after loops`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.after_loops`
- Agent example: `mammoth workflow after loops 123`

### `mammoth workflow after set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `SOURCE_WORKFLOW_ID` (int, required) — ID of the source workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.after_set`
- Agent example: `mammoth workflow after set 123 456`

### `mammoth workflow after unset`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.after_unset`
- Agent example: `mammoth workflow after unset 123 --yes`

### `mammoth workflow approval answer`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `CHECKPOINT_ID` (int, required) — ID of the checkpoint.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.approval_answer`
- Agent example: `mammoth workflow approval answer 123 456 --input '{"decision": "approve"}' --yes --confirm 123`

### `mammoth workflow approval list`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.approval_list`
- Agent example: `mammoth workflow approval list 123`

### `mammoth workflow archive`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.set_archived`
- Agent example: `mammoth workflow archive 123 --input '{"archived": true}'`

### `mammoth workflow attach-dataset`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `DATASOURCE_ID` (int, required) — ID of the datasource.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.attach_dataset`
- Agent example: `mammoth workflow attach-dataset 123 456`

### `mammoth workflow audit`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.audit`
- Agent example: `mammoth workflow audit 123`

### `mammoth workflow audit-csv`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.audit_csv`
- Agent example: `mammoth workflow audit-csv 123`

### `mammoth workflow audit-csv-all`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.audit_csv_all`
- Agent example: `mammoth workflow audit-csv-all`

### `mammoth workflow before-after`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.before_after`
- Agent example: `mammoth workflow before-after 123 --input '{"keys": ["Status"]}'`

### `mammoth workflow block add`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.block_add`
- Agent example: `mammoth workflow block add 123 --input '{"block_type": "source"}'`

### `mammoth workflow block auth`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `BLOCK_ID` (int, required) — ID of the block.

- Mutation class: `benign_mutation`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.block_auth`
- Agent example: `mammoth workflow block auth 123 456 --input '{"auth_data": {"name": "Status"}}' --yes --confirm 123`

### `mammoth workflow block config`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `BLOCK_ID` (int, required) — ID of the block.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.block_config`
- Agent example: `mammoth workflow block config 123 456`

### `mammoth workflow block type`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `BLOCK_ID` (int, required) — ID of the block.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.block_type`
- Agent example: `mammoth workflow block type 123 456 --input '{"connection_type": "postgres"}'`

### `mammoth workflow canvas`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.canvas`
- Agent example: `mammoth workflow canvas 12 --input '{"canvas_state": {"proposed_changes": [{"op": "add_view", "dataset_id": 415, "name": "Urgent tickets", "ref": "urgent"}, {"op": "add_step", "view_ref": "urgent", "transform": "filter", "params": {"condition": {"column": "Priority", "operator": "EQ", "value": "Urgent"}}, "label": "Keep urgent tickets"}, {"op": "send_to_new_dataset", "dataset_id": 415, "view_ref": "urgent", "name": "Urgent tickets by team"}]}}'`

### `mammoth workflow cleanup`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.cleanup`
- Agent example: `mammoth workflow cleanup --yes`

### `mammoth workflow create`

**Arguments**

- `NAME` (str, optional) — Name of the new workflow; or pass it via the 'name' input field.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.create`
- Agent example: `mammoth workflow create 'Revenue report'`

### `mammoth workflow delete`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.delete`
- Agent example: `mammoth workflow delete 123 --yes`

### `mammoth workflow delete-plan`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.delete_plan`
- Agent example: `mammoth workflow delete-plan 123`

### `mammoth workflow describe build`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.build`
- Agent example: `mammoth workflow describe build --input '{"spec": {"name": "Status"}, "destination_name": "Revenue report"}'`

### `mammoth workflow describe check`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.check`
- Agent example: `mammoth workflow describe check --input '{"spec": {"name": "Status"}}'`

### `mammoth workflow describe fed-by`

**Arguments**

- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.fed_by`
- Agent example: `mammoth workflow describe fed-by 123`

### `mammoth workflow describe get`

**Arguments**

- `DRAFT` (str, required) — Draft id, from 'workflow describe start'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.draft`
- Agent example: `mammoth workflow describe get d-3f2a`

### `mammoth workflow describe kept`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.kept_state`
- Agent example: `mammoth workflow describe kept --input '{"keep": "k-1"}'`

### `mammoth workflow describe merge`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.merge`
- Agent example: `mammoth workflow describe merge --input '{"dataset_ids": [1], "name": "Revenue report"}'`

### `mammoth workflow describe merge-result`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.merge_result`
- Agent example: `mammoth workflow describe merge-result --input '{"dataset_ids": [101, 102], "name": "All regions"}'`

### `mammoth workflow describe report-build`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.report_build`
- Agent example: `mammoth workflow describe report-build --input '{"name": "Revenue report", "folder": "Sales reports"}'`

### `mammoth workflow describe report-propose`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.report_propose`
- Agent example: `mammoth workflow describe report-propose --input '{"samples": ["s-1"]}'`

### `mammoth workflow describe sample`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.keep_sample`
- Agent example: `mammoth workflow describe sample --input '{"file": "./sales.csv"}'`

### `mammoth workflow describe sample-from-file`

**Arguments**

- `FILE_ID` (int, required) — ID of the file.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.sample_from_file`
- Agent example: `mammoth workflow describe sample-from-file 123`

### `mammoth workflow describe start`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.start`
- Agent example: `mammoth workflow describe start --input '{"text": "Quarterly revenue summary"}'`

### `mammoth workflow describe wait`

**Arguments**

- `DRAFT` (str, required) — Draft id, from 'workflow describe start'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_describe.WorkflowDescribeAPI.wait`
- Agent example: `mammoth workflow describe wait d-3f2a`

### `mammoth workflow draft delete`

**Arguments**

- `DRAFT_ID` (str, required) — ID of the draft.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.draft_delete`
- Agent example: `mammoth workflow draft delete resource-123 --yes`

### `mammoth workflow draft get`

**Arguments**

- `DRAFT_ID` (str, required) — ID of the draft.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.draft_get`
- Agent example: `mammoth workflow draft get resource-123`

### `mammoth workflow draft list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.draft_list`
- Agent example: `mammoth workflow draft list`

### `mammoth workflow draft save`

**Arguments**

- `DRAFT_ID` (str, required) — ID of the draft.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.draft_save`
- Agent example: `mammoth workflow draft save resource-123 --input '{"state": {"name": "Status"}}'`

### `mammoth workflow drop-start get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.drop_start_get`
- Agent example: `mammoth workflow drop-start get 123`

### `mammoth workflow drop-start set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.drop_start_set`
- Agent example: `mammoth workflow drop-start set 123 --input '{"paused": true}'`

### `mammoth workflow duplicate`

**Arguments**

- `SOURCE_WORKFLOW_ID` (int, optional) — ID of the workflow to copy; or pass 'source_workflow_id' in --input.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.duplicate`
- Agent example: `mammoth workflow duplicate 123 --input '{"name": "Revenue report", "dataset_ids": [1]}'`

### `mammoth workflow email allow`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `EMAIL_ID` (int, required) — ID of the email.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_allow`
- Agent example: `mammoth workflow email allow 123 456`

### `mammoth workflow email create`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_create`
- Agent example: `mammoth workflow email create 123`

### `mammoth workflow email get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_get`
- Agent example: `mammoth workflow email get 123`

### `mammoth workflow email leave-out`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `EMAIL_ID` (int, required) — ID of the email.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_leave_out`
- Agent example: `mammoth workflow email leave-out 123 456`

### `mammoth workflow email new`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_new`
- Agent example: `mammoth workflow email new 123 --yes --confirm 123`

### `mammoth workflow email sender-remove`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_sender_remove`
- Agent example: `mammoth workflow email sender-remove 123 --input '{"sender": "ana@example.com"}' --yes`

### `mammoth workflow email set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_set`
- Agent example: `mammoth workflow email set 123 --input '{"on": true}'`

### `mammoth workflow email use`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `EMAIL_ID` (int, required) — ID of the email.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.email_use`
- Agent example: `mammoth workflow email use 123 456 --input '{"picks": [101]}' --yes --confirm 123`

### `mammoth workflow feed-chart offer`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.chart_feed_offer`
- Agent example: `mammoth workflow feed-chart offer 123 456`

### `mammoth workflow feed-chart point`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `DASHBOARD_ID` (int, required) — ID of the dashboard.
- `FIGURE_ID` (str, required) — ID of the figure.
- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.chart_feed`
- Agent example: `mammoth workflow feed-chart point 123 456 resource-123 789`

### `mammoth workflow file-matches`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.file_matches`
- Agent example: `mammoth workflow file-matches`

### `mammoth workflow for-each delete`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.for_each_delete`
- Agent example: `mammoth workflow for-each delete 123 --yes`

### `mammoth workflow for-each get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.for_each_get`
- Agent example: `mammoth workflow for-each get 123`

### `mammoth workflow for-each run`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.for_each_run`
- Agent example: `mammoth workflow for-each run 123 --yes`

### `mammoth workflow for-each set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.for_each_set`
- Agent example: `mammoth workflow for-each set 123 --input '{"name": "Revenue report"}'`

### `mammoth workflow for-each values`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.for_each_values`
- Agent example: `mammoth workflow for-each values 123 456 --input '{"column": "Status"}'`

### `mammoth workflow from-template`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.from_template`
- Agent example: `mammoth workflow from-template 123 --input '{"workflow_name": "Revenue report"}'`

### `mammoth workflow get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.get`
- Agent example: `mammoth workflow get 123`

### `mammoth workflow graph`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.graph`
- Agent example: `mammoth workflow graph`

### `mammoth workflow health least`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.health_least`
- Agent example: `mammoth workflow health least`

### `mammoth workflow health list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.health_scores`
- Agent example: `mammoth workflow health list`

### `mammoth workflow held check`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.holds_check`
- Agent example: `mammoth workflow held check 123`

### `mammoth workflow link create`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.link_create`
- Agent example: `mammoth workflow link create 123`

### `mammoth workflow link fire`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.link_fire`
- Agent example: `mammoth workflow link fire --input /private/path/request.json`

### `mammoth workflow link remove`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.link_remove`
- Agent example: `mammoth workflow link remove 123 --yes`

### `mammoth workflow list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.list`
- Agent example: `mammoth workflow list`

### `mammoth workflow name-suggestion dismiss`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.name_suggestion_dismiss`
- Agent example: `mammoth workflow name-suggestion dismiss 123`

### `mammoth workflow name-suggestion get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.name_suggestion_get`
- Agent example: `mammoth workflow name-suggestion get 123`

### `mammoth workflow pack list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.pack_list`
- Agent example: `mammoth workflow pack list`

### `mammoth workflow pack plan`

**Arguments**

- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.pack_plan`
- Agent example: `mammoth workflow pack plan Status`

### `mammoth workflow page list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.page_list`
- Agent example: `mammoth workflow page list`

### `mammoth workflow page start`

**Arguments**

- `SLUG` (str, required) — Workflow page slug, from its mammoth.io/workflows URL.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.start_page`
- Agent example: `mammoth workflow page start stripe-payout-reconciliation`

### `mammoth workflow people get`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.people_get`
- Agent example: `mammoth workflow people get 123`

### `mammoth workflow people list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.people_list`
- Agent example: `mammoth workflow people list`

### `mammoth workflow people owner`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.owner_set`
- Agent example: `mammoth workflow people owner 123 456 --yes --confirm 123`

### `mammoth workflow people unwatch`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.watcher_remove`
- Agent example: `mammoth workflow people unwatch 123 456`

### `mammoth workflow people watch`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `USER_ID` (int, required) — ID of the user.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.watcher_add`
- Agent example: `mammoth workflow people watch 123 456`

### `mammoth workflow production set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.production_set`
- Agent example: `mammoth workflow production set 123 --input '{"on": true}' --yes --confirm 123`

### `mammoth workflow promote`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.promote`
- Agent example: `mammoth workflow promote 123`

### `mammoth workflow repeat-counts`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.repeat_counts`
- Agent example: `mammoth workflow repeat-counts`

### `mammoth workflow resolve-held`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `KEY` (str, required) — Key identifying the resource.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.resolve_held`
- Agent example: `mammoth workflow resolve-held 123 Status --input '{"built": true}'`

### `mammoth workflow review apply`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `REVIEW_ID` (str, required) — ID of the review.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.review_apply`
- Agent example: `mammoth workflow review apply 123 resource-123 --yes --confirm 123`

### `mammoth workflow review decline`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `REVIEW_ID` (str, required) — ID of the review.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.review_decline`
- Agent example: `mammoth workflow review decline 123 resource-123 --yes`

### `mammoth workflow review request`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.review_request`
- Agent example: `mammoth workflow review request 123 --yes`

### `mammoth workflow run compare`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.runs_compare`
- Agent example: `mammoth workflow run compare 123 --input '{"a": "run-1"}'`

### `mammoth workflow run email`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_email`
- Agent example: `mammoth workflow run email 123 resource-123 --yes`

### `mammoth workflow run list`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.runs`
- Agent example: `mammoth workflow run list 123`

### `mammoth workflow run result`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_result`
- Agent example: `mammoth workflow run result 123 resource-123`

### `mammoth workflow run slack`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_slack`
- Agent example: `mammoth workflow run slack 123 resource-123 --yes`

### `mammoth workflow run start`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.run`
- Agent example: `mammoth workflow run start 123`

### `mammoth workflow run status`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_status`
- Agent example: `mammoth workflow run status 123 resource-123`

### `mammoth workflow run wait`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.wait_for_run`
- Agent example: `mammoth workflow run wait 123 resource-123`

### `mammoth workflow run-now`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_now`
- Agent example: `mammoth workflow run-now 123 --yes`

### `mammoth workflow run-summary set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_summary_set`
- Agent example: `mammoth workflow run-summary set 123 --input '{"on": true}'`

### `mammoth workflow run-with-file`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `SOURCE_ID` (int, required) — ID of the source.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.run_with_file`
- Agent example: `mammoth workflow run-with-file 123 456 --yes`

### `mammoth workflow runnable`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.list_runnable`
- Agent example: `mammoth workflow runnable`

### `mammoth workflow save`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.save`
- Agent example: `mammoth workflow save 123`

### `mammoth workflow save-cancel-step`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the Save run (from 'workflow save' or 'workflow get').
- `STEP` (int, required) — Number of the step to cancel (0 or more).

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.cancel_save_step`
- Agent example: `mammoth workflow save-cancel-step 123 resource-123 456`

### `mammoth workflow save-undo`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `RUN_ID` (str, required) — ID of the run.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.undo_save`
- Agent example: `mammoth workflow save-undo 123 resource-123 --yes`

### `mammoth workflow schedule set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.schedule_set`
- Agent example: `mammoth workflow schedule set 123 --input '{"frequency": "weekly", "by_week_day": ["mo"]}'`

### `mammoth workflow schedule unset`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflow_triggers.WorkflowTriggersAPI.schedule_unset`
- Agent example: `mammoth workflow schedule unset 123 --yes`

### `mammoth workflow send run-when-clear`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `TRIGGER_ID` (int, required) — ID of the trigger.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.send_run_when_clear`
- Agent example: `mammoth workflow send run-when-clear 123 456`

### `mammoth workflow send run-when-set`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `TRIGGER_ID` (int, required) — ID of the trigger.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.send_run_when_set`
- Agent example: `mammoth workflow send run-when-set 123 456 --input '{"outcome": "failed"}'`

### `mammoth workflow sentence dismiss-ask`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.sentence_ask_dismiss`
- Agent example: `mammoth workflow sentence dismiss-ask 123`

### `mammoth workflow sentence read`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.sentence_read`
- Agent example: `mammoth workflow sentence read 123 --input '{"text": "Quarterly revenue summary"}'`

### `mammoth workflow slack-me`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.slack_me_get`
- Agent example: `mammoth workflow slack-me 123`

### `mammoth workflow start`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.start`
- Agent example: `mammoth workflow start 123 --yes`

### `mammoth workflow step-lines`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.step_lines`
- Agent example: `mammoth workflow step-lines 123 --input '{"view_ids": [1]}'`

### `mammoth workflow swap apply`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `VIEW_ID` (int, required) — ID of the view.
- `DATASET_ID` (int, required) — ID of the dataset.

- Mutation class: `reversible_pipeline`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.swap`
- Agent example: `mammoth workflow swap apply 123 456 789`

### `mammoth workflow swap cancel`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.swap_cancel`
- Agent example: `mammoth workflow swap cancel 123`

### `mammoth workflow swap fit`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.swap_fit`
- Agent example: `mammoth workflow swap fit 123 456 --input '{"dataset_ids": [1]}'`

### `mammoth workflow swap undo`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.swap_undo`
- Agent example: `mammoth workflow swap undo 123`

### `mammoth workflow template build`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.build`
- Agent example: `mammoth workflow template build bank-reconciliation --input '{"inputs": {"main": 101}, "matches": {"main": {"amount": {"column": "Amount"}}}, "destination_name": "Bank reconciliation"}'`

### `mammoth workflow template fit`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.fit`
- Agent example: `mammoth workflow template fit bank-reconciliation --input '{"inputs": {"main": 101}}'`

### `mammoth workflow template fits`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.fits`
- Agent example: `mammoth workflow template fits`

### `mammoth workflow template get`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.get`
- Agent example: `mammoth workflow template get bank-reconciliation`

### `mammoth workflow template list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.list`
- Agent example: `mammoth workflow template list`

### `mammoth workflow template preview`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.preview`
- Agent example: `mammoth workflow template preview bank-reconciliation --input '{"inputs": {"main": 101}, "matches": {"main": {"amount": {"column": "Amount"}}}}'`

### `mammoth workflow template rank`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.rank`
- Agent example: `mammoth workflow template rank bank-reconciliation --input '{"input_key": "main", "dataset_ids": [101, 102]}'`

### `mammoth workflow template sample-result`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.sample_result`
- Agent example: `mammoth workflow template sample-result bank-reconciliation`

### `mammoth workflow template samples`

**Arguments**

- `KEY` (str, required) — Workflow template key, from 'workflow template list'.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.import_samples`
- Agent example: `mammoth workflow template samples bank-reconciliation`

### `mammoth workflow template settings`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.settings_get`
- Agent example: `mammoth workflow template settings 123`

### `mammoth workflow template settings-change`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.settings_change`
- Agent example: `mammoth workflow template settings-change 123 --input '{"index": 1, "settings": {"name": "Status"}}'`

### `mammoth workflow template share`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.share`
- Agent example: `mammoth workflow template share 123 --input '{"name": "Revenue report", "level": "project"}' --yes --confirm 123`

### `mammoth workflow template share-check`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.share_check`
- Agent example: `mammoth workflow template share-check 123`

### `mammoth workflow template unshare`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workflow_templates.WorkflowTemplatesAPI.unshare`
- Agent example: `mammoth workflow template unshare 123 --yes`

### `mammoth workflow update`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.update`
- Agent example: `mammoth workflow update 123`

### `mammoth workflow values`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.
- `VIEW_ID` (int, required) — ID of the view.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.view_values`
- Agent example: `mammoth workflow values 123 456 --input '{"column": "Status", "text": "Quarterly revenue summary"}'`

### `mammoth workflow verify-callback`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth_cli.commands.workflow_callback.verify_callback_file`
- Agent example: `mammoth workflow verify-callback --input '{"header": "t=1731230000,v1=ab12", "body_file": "./callback.json", "secret_file": "./callback-secret.txt"}'`

### `mammoth workflow version diff`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.version_diff`
- Agent example: `mammoth workflow version diff 123 --input '{"from_version": 1, "to_version": 1}'`

### `mammoth workflow version list`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.version_list`
- Agent example: `mammoth workflow version list 123`

### `mammoth workflow version rename`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.version_rename`
- Agent example: `mammoth workflow version rename 123 --input '{"number": 1, "name": "Revenue report"}'`

### `mammoth workflow version restore`

**Arguments**

- `WORKFLOW_ID` (int, required) — ID of the workflow.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.version_restore`
- Agent example: `mammoth workflow version restore 123 --input '{"number": 1}'`

### `mammoth workflow workspace-datasets`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.workspace_datasets`
- Agent example: `mammoth workflow workspace-datasets`

### `mammoth workflow workspace-exports`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.workspace_exports`
- Agent example: `mammoth workflow workspace-exports`

### `mammoth workflow workspace-sources`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workflows.WorkflowsAPI.workspace_sources`
- Agent example: `mammoth workflow workspace-sources`

## workspace

### `mammoth workspace accept-invite`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.accept_invite`
- Agent example: `mammoth workspace accept-invite --input /private/path/request.json`

### `mammoth workspace ai get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.ai_get`
- Agent example: `mammoth workspace ai get`

### `mammoth workspace app-usage`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.app_usage`
- Agent example: `mammoth workspace app-usage`

### `mammoth workspace built-summary`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.built_summary`
- Agent example: `mammoth workspace built-summary`

### `mammoth workspace check-expression`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.check_expression`
- Agent example: `mammoth workspace check-expression --input '{"body": {"intent": "Summarize revenue by region"}}'`

### `mammoth workspace create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.create`
- Agent example: `mammoth workspace create --input '{"body": {"user_email": "analyst@example.com"}}'`

### `mammoth workspace current`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.current`
- Agent example: `mammoth workspace current`

### `mammoth workspace delete`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.delete`
- Agent example: `mammoth workspace delete 123 --yes --confirm 123`

### `mammoth workspace email-group create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_group_create`
- Agent example: `mammoth workspace email-group create --input '{"name": "Revenue report", "emails": ["analyst@example.com"]}'`

### `mammoth workspace email-group delete`

**Arguments**

- `GROUP_ID` (int, required) — ID of the group.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_group_delete`
- Agent example: `mammoth workspace email-group delete 123 --yes`

### `mammoth workspace email-group list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_group_list`
- Agent example: `mammoth workspace email-group list`

### `mammoth workspace email-group mark-used`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_group_mark_used`
- Agent example: `mammoth workspace email-group mark-used --input '{"group_ids": [1]}'`

### `mammoth workspace email-group update`

**Arguments**

- `GROUP_ID` (int, required) — ID of the group.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_group_update`
- Agent example: `mammoth workspace email-group update 123 --input '{"name": "Finance leads"}'`

### `mammoth workspace email-settings get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_settings_get`
- Agent example: `mammoth workspace email-settings get`

### `mammoth workspace email-settings kind set`

**Arguments**

- `KIND` (str, required) — Key of the email kind, as workspace email-settings get lists it.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_settings_kind_set`
- Agent example: `mammoth workspace email-settings kind set pipeline_failed --yes`

### `mammoth workspace email-settings setup set`

**Arguments**

- `SOURCE` (str, required) — Where it was set up: digest, alert, email_update, automation or retention.
- `KEY` (str, required) — Key of the set-up email, as workspace email-settings get lists it.

- Mutation class: `benign_mutation`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.email_settings_setup_set`
- Agent example: `mammoth workspace email-settings setup set digest 12 --input '{"enabled": true}' --yes`

### `mammoth workspace export-hosts get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.exports.ExportsAPI.export_hosts`
- Agent example: `mammoth workspace export-hosts get`

### `mammoth workspace export-hosts set`

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.exports.ExportsAPI.set_export_hosts`
- Agent example: `mammoth workspace export-hosts set --input '{"restricted": true}' --yes`

### `mammoth workspace get`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.get`
- Agent example: `mammoth workspace get 123`

### `mammoth workspace home`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.home_summary`
- Agent example: `mammoth workspace home`

### `mammoth workspace invite delete`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.invite_delete`
- Agent example: `mammoth workspace invite delete --input '{"invite_ids": [1]}' --yes`

### `mammoth workspace invite list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.invite_list`
- Agent example: `mammoth workspace invite list`

### `mammoth workspace invite resend`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.invite_resend`
- Agent example: `mammoth workspace invite resend --input '{"invite_ids": [1]}'`

### `mammoth workspace invite revoke`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.invite_revoke`
- Agent example: `mammoth workspace invite revoke --input '{"invite_ids": [1]}' --yes`

### `mammoth workspace invite update-role`

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.invite_role_update`
- Agent example: `mammoth workspace invite update-role --input '{"invite_id": 1, "role": "workspace_member"}' --yes`

### `mammoth workspace join-request decide`

**Arguments**

- `JOIN_REQUEST_ID` (int, required) — ID of the join request.

- Mutation class: `external_effect`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.join_request_decide`
- Agent example: `mammoth workspace join-request decide 123 --input '{"decision": "let_in"}' --yes`

### `mammoth workspace join-request list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.join_request_list`
- Agent example: `mammoth workspace join-request list`

### `mammoth workspace join-request settings get`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.join_request_settings_get`
- Agent example: `mammoth workspace join-request settings get`

### `mammoth workspace join-request settings set`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.join_request_settings_set`
- Agent example: `mammoth workspace join-request settings set --input '{"enabled": true}'`

### `mammoth workspace list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.list`
- Agent example: `mammoth workspace list`

### `mammoth workspace llm-task`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.llm_task`
- Agent example: `mammoth workspace llm-task --input '{"task_type": "run_data_retrieval", "params": {"name": "Status"}}'`

### `mammoth workspace oauth-client create`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.oauth_clients.OAuthClientsAPI.create`
- Agent example: `mammoth workspace oauth-client create 123 --input '{"name": "Revenue report", "redirect_uris": ["https://example.com/data.csv"]}' --yes`

### `mammoth workspace oauth-client delete`

**Arguments**

- `OAUTH_CLIENT_ID` (int, required) — ID of the OAuth client.
- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.oauth_clients.OAuthClientsAPI.delete`
- Agent example: `mammoth workspace oauth-client delete 123 456 --yes --confirm 123`

### `mammoth workspace oauth-client list`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.oauth_clients.OAuthClientsAPI.list`
- Agent example: `mammoth workspace oauth-client list 123`

### `mammoth workspace oauth-client revoke-grant`

**Arguments**

- `OAUTH_CLIENT_ID` (int, required) — ID of the OAuth client.
- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.oauth_clients.OAuthClientsAPI.revoke_grant`
- Agent example: `mammoth workspace oauth-client revoke-grant 123 456 --yes --confirm 123`

### `mammoth workspace own-project`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.own_project`
- Agent example: `mammoth workspace own-project`

### `mammoth workspace reactivate`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.reactivate`
- Agent example: `mammoth workspace reactivate 123 --yes --confirm 123`

### `mammoth workspace role create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.role_create`
- Agent example: `mammoth workspace role create --input '{"name": "Revenue report", "scope": "workspace"}'`

### `mammoth workspace role delete`

**Arguments**

- `ROLE_ID` (int, required) — ID of the role.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.role_delete`
- Agent example: `mammoth workspace role delete 123 --yes`

### `mammoth workspace role list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.role_list`
- Agent example: `mammoth workspace role list`

### `mammoth workspace role update`

**Arguments**

- `ROLE_ID` (int, required) — ID of the role.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.role_update`
- Agent example: `mammoth workspace role update 123 --input '{"name": "Analyst"}'`

### `mammoth workspace storage-breakdown`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.storage_breakdown`
- Agent example: `mammoth workspace storage-breakdown`

### `mammoth workspace update`

**Arguments**

- `WORKSPACE_ID` (int, optional) — ID of the workspace to act on; defaults to the client's own workspace.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.update`
- Agent example: `mammoth workspace update 123 --input '{"patches": [{"op": "replace", "path": "name", "value": "Revenue team"}]}' --yes --confirm 123`

### `mammoth workspace user add`

- Mutation class: `benign_mutation`
- Confirmation: `yes_always`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.user_add`
- Agent example: `mammoth workspace user add --input '{"email_ids": ["analyst@example.com"]}' --yes`

### `mammoth workspace user get`

**Arguments**

- `USER_ID` (str, required) — ID of the user.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.get_user`
- Agent example: `mammoth workspace user get resource-123`

### `mammoth workspace user list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.list_users`
- Agent example: `mammoth workspace user list`

### `mammoth workspace user remove`

**Arguments**

- `USER_ID` (int, required) — ID of the user.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.user_remove`
- Agent example: `mammoth workspace user remove 123 --yes`

### `mammoth workspace user remove-batch`

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.user_remove_batch`
- Agent example: `mammoth workspace user remove-batch --yes`

### `mammoth workspace user update`

**Arguments**

- `USER_ID` (str, required) — ID of the user.

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workspace.WorkspaceAPI.update_user`
- Agent example: `mammoth workspace user update resource-123 --input '{"patches": [{"op": "replace", "path": "role", "value": "workspace_member"}]}' --yes --confirm resource-123`

### `mammoth workspace user update-batch`

- Mutation class: `high_impact`
- Confirmation: `confirm_target`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.user_update_batch`
- Agent example: `mammoth workspace user update-batch --input '{"patches": [{"name": "Status"}]}' --yes`

### `mammoth workspace view-template apply`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_apply`
- Agent example: `mammoth workspace view-template apply 123`

### `mammoth workspace view-template check`

**Arguments**

- `DATAVIEW_ID` (int, required) — ID of the dataview.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_check`
- Agent example: `mammoth workspace view-template check 123`

### `mammoth workspace view-template create`

- Mutation class: `benign_mutation`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_create`
- Agent example: `mammoth workspace view-template create --input '{"name": "Revenue report"}'`

### `mammoth workspace view-template delete`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `destructive`
- Confirmation: `prompt_or_yes`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_delete`
- Agent example: `mammoth workspace view-template delete 123 --yes`

### `mammoth workspace view-template get`

**Arguments**

- `TEMPLATE_ID` (int, required) — ID of the template.

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_get`
- Agent example: `mammoth workspace view-template get 123`

### `mammoth workspace view-template list`

- Mutation class: `read`
- Confirmation: `none`
- Backing SDK: `mammoth.api.workspaces.WorkspacesAPI.view_template_list`
- Agent example: `mammoth workspace view-template list`
