# `workspace` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `workspace.accept-invite`

Run: `mammoth workspace accept-invite`. Exact input fields: `mammoth schema get workspace.accept-invite`.

Example: `mammoth workspace accept-invite --input /private/path/request.json`. Placeholders are illustrative; resolve IDs and input from observed reads.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `WorkspaceAcceptInviteResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.ai.get`

Run: `mammoth workspace ai get`. Exact input fields: `mammoth schema get workspace.ai.get`.

Example: `mammoth workspace ai get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceAiGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.app-usage`

Run: `mammoth workspace app-usage`. Exact input fields: `mammoth schema get workspace.app-usage`.

Example: `mammoth workspace app-usage`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceAppUsageResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: workspace. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workspace.built-summary`

Run: `mammoth workspace built-summary`. Exact input fields: `mammoth schema get workspace.built-summary`.

Example: `mammoth workspace built-summary`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceBuiltSummaryResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.check-expression`

Run: `mammoth workspace check-expression`. Exact input fields: `mammoth schema get workspace.check-expression`.

Example: `mammoth workspace check-expression --input '{"body": {"intent": "Summarize revenue by region"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceCheckExpressionResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.create`

Run: `mammoth workspace create`. Exact input fields: `mammoth schema get workspace.create`.

Example: `mammoth workspace create --input '{"body": {}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.current`

Run: `mammoth workspace current`. Exact input fields: `mammoth schema get workspace.current`.

Example: `mammoth workspace current`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceCurrentResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.delete`

Run: `mammoth workspace delete`. Exact input fields: `mammoth schema get workspace.delete`.

Example: `mammoth workspace delete 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceDeleteResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-group.create`

Run: `mammoth workspace email-group create`. Exact input fields: `mammoth schema get workspace.email-group.create`.

Example: `mammoth workspace email-group create --input '{"name": "Finance", "emails": ["a@example.com", "b@example.com"]}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceEmailGroupCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-group.delete`

Run: `mammoth workspace email-group delete`. Exact input fields: `mammoth schema get workspace.email-group.delete`.

Example: `mammoth workspace email-group delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceEmailGroupDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-group.list`

Run: `mammoth workspace email-group list`. Exact input fields: `mammoth schema get workspace.email-group.list`.

Example: `mammoth workspace email-group list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceEmailGroupListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-group.mark-used`

Run: `mammoth workspace email-group mark-used`. Exact input fields: `mammoth schema get workspace.email-group.mark-used`.

Example: `mammoth workspace email-group mark-used --input '{"group_ids": [12]}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceEmailGroupMarkUsedResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-group.update`

Run: `mammoth workspace email-group update`. Exact input fields: `mammoth schema get workspace.email-group.update`.

Example: `mammoth workspace email-group update 12 --input '{"name": "Finance team"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceEmailGroupUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-settings.get`

Run: `mammoth workspace email-settings get`. Exact input fields: `mammoth schema get workspace.email-settings.get`.

Example: `mammoth workspace email-settings get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceEmailSettingsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-settings.kind.set`

Run: `mammoth workspace email-settings kind set`. Exact input fields: `mammoth schema get workspace.email-settings.kind.set`.

Example: `mammoth workspace email-settings kind set pipeline_failed --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceEmailSettingsKindSetResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.email-settings.setup.set`

Run: `mammoth workspace email-settings setup set`. Exact input fields: `mammoth schema get workspace.email-settings.setup.set`.

Example: `mammoth workspace email-settings setup set digest 12 --input '{"enabled": true}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceEmailSettingsSetupSetResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.export-hosts.get`

Run: `mammoth workspace export-hosts get`. Exact input fields: `mammoth schema get workspace.export-hosts.get`.

Example: `mammoth workspace export-hosts get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceExportHostsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.export-hosts.set`

Run: `mammoth workspace export-hosts set`. Exact input fields: `mammoth schema get workspace.export-hosts.set`.

Example: `mammoth workspace export-hosts set --input '{"restricted": true}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceExportHostsSetResult`; mutation `high_impact`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.get`

Run: `mammoth workspace get`. Exact input fields: `mammoth schema get workspace.get`.

Example: `mammoth workspace get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Returned workspace 4 (API Tests) profile. Single invocation only.

### `workspace.home`

Run: `mammoth workspace home`. Exact input fields: `mammoth schema get workspace.home`.

Example: `mammoth workspace home`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceHomeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.invite.delete`

Run: `mammoth workspace invite delete`. Exact input fields: `mammoth schema get workspace.invite.delete`.

Example: `mammoth workspace invite delete --input '{"invite_ids": [1]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceInviteDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.invite.list`

Run: `mammoth workspace invite list`. Exact input fields: `mammoth schema get workspace.invite.list`.

Example: `mammoth workspace invite list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceInviteListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.invite.resend`

Run: `mammoth workspace invite resend`. Exact input fields: `mammoth schema get workspace.invite.resend`.

Example: `mammoth workspace invite resend --input '{"invite_ids": [1]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceInviteResendResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.invite.revoke`

Run: `mammoth workspace invite revoke`. Exact input fields: `mammoth schema get workspace.invite.revoke`.

Example: `mammoth workspace invite revoke --input '{"invite_ids": [1]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceInviteRevokeResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.invite.update-role`

Run: `mammoth workspace invite update-role`. Exact input fields: `mammoth schema get workspace.invite.update-role`.

Example: `mammoth workspace invite update-role --input '{"invite_id": 1, "role": "workspace_member"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceInviteUpdateRoleResult`; mutation `high_impact`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.join-request.decide`

Run: `mammoth workspace join-request decide`. Exact input fields: `mammoth schema get workspace.join-request.decide`.

Example: `mammoth workspace join-request decide 9 --input '{"decision": "let_in"}' --output json --no-input --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceJoinRequestDecideResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.join-request.list`

Run: `mammoth workspace join-request list`. Exact input fields: `mammoth schema get workspace.join-request.list`.

Example: `mammoth workspace join-request list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceJoinRequestListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.join-request.settings.get`

Run: `mammoth workspace join-request settings get`. Exact input fields: `mammoth schema get workspace.join-request.settings.get`.

Example: `mammoth workspace join-request settings get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceJoinRequestSettingsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.join-request.settings.set`

Run: `mammoth workspace join-request settings set`. Exact input fields: `mammoth schema get workspace.join-request.settings.set`.

Example: `mammoth workspace join-request settings set --input '{"enabled": true}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceJoinRequestSettingsSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.list`

Run: `mammoth workspace list`. Exact input fields: `mammoth schema get workspace.list`.

Example: `mammoth workspace list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: limit, next, offset, workspaces. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workspace.llm-task`

Run: `mammoth workspace llm-task`. Exact input fields: `mammoth schema get workspace.llm-task`.

Example: `mammoth workspace llm-task --input '{"task_type": "run_data_retrieval", "params": {"name": "Status"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceLlmTaskResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.oauth-client.create`

Run: `mammoth workspace oauth-client create`. Exact input fields: `mammoth schema get workspace.oauth-client.create`.

Example: `mammoth workspace oauth-client create 123 --input '{"name": "Revenue report", "redirect_uris": ["https://example.com/data.csv"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceOauthClientCreateResult`; mutation `high_impact`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.oauth-client.delete`

Run: `mammoth workspace oauth-client delete`. Exact input fields: `mammoth schema get workspace.oauth-client.delete`.

Example: `mammoth workspace oauth-client delete 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceOauthClientDeleteResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.oauth-client.list`

Run: `mammoth workspace oauth-client list`. Exact input fields: `mammoth schema get workspace.oauth-client.list`.

Example: `mammoth workspace oauth-client list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AuthOauthClientListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.oauth-client.revoke-grant`

Run: `mammoth workspace oauth-client revoke-grant`. Exact input fields: `mammoth schema get workspace.oauth-client.revoke-grant`.

Example: `mammoth workspace oauth-client revoke-grant 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceOauthClientRevokeGrantResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.own-project`

Run: `mammoth workspace own-project`. Exact input fields: `mammoth schema get workspace.own-project`.

Example: `mammoth workspace own-project`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceOwnProjectResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.reactivate`

Run: `mammoth workspace reactivate`. Exact input fields: `mammoth schema get workspace.reactivate`.

Example: `mammoth workspace reactivate 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceReactivateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.role.create`

Run: `mammoth workspace role create`. Exact input fields: `mammoth schema get workspace.role.create`.

Example: `mammoth workspace role create --input '{"name": "Analyst", "scope": "workspace", "capabilities": ["get_activity_log"]}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceRoleCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.role.delete`

Run: `mammoth workspace role delete`. Exact input fields: `mammoth schema get workspace.role.delete`.

Example: `mammoth workspace role delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceRoleDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.role.list`

Run: `mammoth workspace role list`. Exact input fields: `mammoth schema get workspace.role.list`.

Example: `mammoth workspace role list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceRoleListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.role.update`

Run: `mammoth workspace role update`. Exact input fields: `mammoth schema get workspace.role.update`.

Example: `mammoth workspace role update 12 --input '{"name": "Senior analyst", "capabilities": ["get_activity_log"]}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceRoleUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.segment.list`

Run: `mammoth workspace segment list`. Exact input fields: `mammoth schema get workspace.segment.list`.

Example: `mammoth workspace segment list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceSegmentListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.segment.update`

Run: `mammoth workspace segment update`. Exact input fields: `mammoth schema get workspace.segment.update`.

Example: `mammoth workspace segment update --input '{"patch": [{"name": "Status"}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceSegmentUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.storage-breakdown`

Run: `mammoth workspace storage-breakdown`. Exact input fields: `mammoth schema get workspace.storage-breakdown`.

Example: `mammoth workspace storage-breakdown`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceStorageBreakdownResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: items, limit, next, offset, total_count. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workspace.update`

Run: `mammoth workspace update`. Exact input fields: `mammoth schema get workspace.update`.

Example: `mammoth workspace update 123 --input '{"patches": [{"op": "replace", "path": "name", "value": "Revenue team"}]}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.add`

Run: `mammoth workspace user add`. Exact input fields: `mammoth schema get workspace.user.add`.

Example: `mammoth workspace user add --input '{"email_ids": ["analyst@example.com"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceUserAddResult`; mutation `benign_mutation`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.get`

Run: `mammoth workspace user get`. Exact input fields: `mammoth schema get workspace.user.get`.

Example: `mammoth workspace user get resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceUserGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.list`

Run: `mammoth workspace user list`. Exact input fields: `mammoth schema get workspace.user.list`.

Example: `mammoth workspace user list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceUserListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: l, i, s, t, [, 5, ]. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workspace.user.remove`

Run: `mammoth workspace user remove`. Exact input fields: `mammoth schema get workspace.user.remove`.

Example: `mammoth workspace user remove 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceUserRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.remove-batch`

Run: `mammoth workspace user remove-batch`. Exact input fields: `mammoth schema get workspace.user.remove-batch`.

Example: `mammoth workspace user remove-batch --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceUserRemoveBatchResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.update`

Run: `mammoth workspace user update`. Exact input fields: `mammoth schema get workspace.user.update`.

Example: `mammoth workspace user update resource-123 --input '{"patches": [{"op": "replace", "path": "role", "value": "workspace_member"}]}' --yes --confirm resource-123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceUserUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.user.update-batch`

Run: `mammoth workspace user update-batch`. Exact input fields: `mammoth schema get workspace.user.update-batch`.

Example: `mammoth workspace user update-batch --input '{"patches": [{"name": "Status"}]}' --yes`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkspaceUserUpdateBatchResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.view-template.apply`

Run: `mammoth workspace view-template apply`. Exact input fields: `mammoth schema get workspace.view-template.apply`.

Example: `mammoth workspace view-template apply 55 --input '{"template_id": 3, "columns": {"Amount": "Sales amount"}, "joins": {"lookup": 77}}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceViewTemplateApplyResult`; mutation `benign_mutation`, confirmation `none`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `workspace.view-template.check`

Run: `mammoth workspace view-template check`. Exact input fields: `mammoth schema get workspace.view-template.check`.

Example: `mammoth workspace view-template check 55 --input '{"template_id": 3}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceViewTemplateCheckResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.view-template.create`

Run: `mammoth workspace view-template create`. Exact input fields: `mammoth schema get workspace.view-template.create`.

Example: `mammoth workspace view-template create --input '{"name": "Clean sales", "dataview_id": 55, "visibility": "private"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceViewTemplateCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.view-template.delete`

Run: `mammoth workspace view-template delete`. Exact input fields: `mammoth schema get workspace.view-template.delete`.

Example: `mammoth workspace view-template delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkspaceViewTemplateDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.view-template.get`

Run: `mammoth workspace view-template get`. Exact input fields: `mammoth schema get workspace.view-template.get`.

Example: `mammoth workspace view-template get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceViewTemplateGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workspace.view-template.list`

Run: `mammoth workspace view-template list`. Exact input fields: `mammoth schema get workspace.view-template.list`.

Example: `mammoth workspace view-template list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkspaceViewTemplateListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
