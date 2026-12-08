# `support-workspace` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `support.workspace.activity`

Run: `mammoth support workspace activity`. Exact input fields: `mammoth schema get support.workspace.activity`.

Example: `mammoth support workspace activity 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceActivityResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.ai.get`

Run: `mammoth support workspace ai get`. Exact input fields: `mammoth schema get support.workspace.ai.get`.

Example: `mammoth support workspace ai get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceAiGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.ai.report`

Run: `mammoth support workspace ai report`. Exact input fields: `mammoth schema get support.workspace.ai.report`.

Example: `mammoth support workspace ai report 101 --input '{"output_path": "ai-report.pdf"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceAiReportResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.ai.set`

Run: `mammoth support workspace ai set`. Exact input fields: `mammoth schema get support.workspace.ai.set`.

Example: `mammoth support workspace ai set 101 --input '{"mode": "off"}' --output json --no-input --yes --confirm 101`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceAiSetResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.archive`

Run: `mammoth support workspace archive`. Exact input fields: `mammoth schema get support.workspace.archive`.

Example: `mammoth support workspace archive 123 --input '{"storage_class": "GLACIER_IR", "confirm_name": "Revenue report", "reason": "Customer left"}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceArchiveResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `support.workspace.archive-info`

Run: `mammoth support workspace archive-info`. Exact input fields: `mammoth schema get support.workspace.archive-info`.

Example: `mammoth support workspace archive-info 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceArchiveInfoResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.cancel-deletion`

Run: `mammoth support workspace cancel-deletion`. Exact input fields: `mammoth schema get support.workspace.cancel-deletion`.

Example: `mammoth support workspace cancel-deletion 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceCancelDeletionResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.chargebee-cancelled`

Run: `mammoth support workspace chargebee-cancelled`. Exact input fields: `mammoth schema get support.workspace.chargebee-cancelled`.

Example: `mammoth support workspace chargebee-cancelled 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceChargebeeCancelledResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.create`

Run: `mammoth support workspace create`. Exact input fields: `mammoth schema get support.workspace.create`.

Example: `mammoth support workspace create 'Revenue report' --input '{"user_email": "analyst@example.com", "payment_frequency": "monthly"}' --yes --confirm 'Revenue report'`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceCreateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.deal-seed`

Run: `mammoth support workspace deal-seed`. Exact input fields: `mammoth schema get support.workspace.deal-seed`.

Example: `mammoth support workspace deal-seed 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceDealSeedResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.delete`

Run: `mammoth support workspace delete`. Exact input fields: `mammoth schema get support.workspace.delete`.

Example: `mammoth support workspace delete 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceDeleteResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.delete-now`

Run: `mammoth support workspace delete-now`. Exact input fields: `mammoth schema get support.workspace.delete-now`.

Example: `mammoth support workspace delete-now 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceDeleteNowResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.entitlement`

Run: `mammoth support workspace entitlement`. Exact input fields: `mammoth schema get support.workspace.entitlement`.

Example: `mammoth support workspace entitlement 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceEntitlementResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.get`

Run: `mammoth support workspace get`. Exact input fields: `mammoth schema get support.workspace.get`.

Example: `mammoth support workspace get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.invite.cancel`

Run: `mammoth support workspace invite cancel`. Exact input fields: `mammoth schema get support.workspace.invite.cancel`.

Example: `mammoth support workspace invite cancel 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceInviteCancelResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.invite.resend`

Run: `mammoth support workspace invite resend`. Exact input fields: `mammoth schema get support.workspace.invite.resend`.

Example: `mammoth support workspace invite resend 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceInviteResendResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.list`

Run: `mammoth support workspace list`. Exact input fields: `mammoth schema get support.workspace.list`.

Example: `mammoth support workspace list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.15 — admin read sweep 2026-09-18: exit 0 on release with CLI 2.0.15. The CLI gates this GET behind --yes --confirm WORKSPACE_ID (confirm_target policy); with confirmation: exit 0; route returns a bare array so the SDK wraps it as {status_code:200, response:[...]}…

### `support.workspace.project.list`

Run: `mammoth support workspace project list`. Exact input fields: `mammoth schema get support.workspace.project.list`.

Example: `mammoth support workspace project list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceProjectListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.project.move-check`

Run: `mammoth support workspace project move-check`. Exact input fields: `mammoth schema get support.workspace.project.move-check`.

Example: `mammoth support workspace project move-check 123 456 --input '{"target_workspace_id": 1}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceProjectMoveCheckResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.project.move-start`

Run: `mammoth support workspace project move-start`. Exact input fields: `mammoth schema get support.workspace.project.move-start`.

Example: `mammoth support workspace project move-start 123 456 --input '{"target_workspace_id": 1}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceProjectMoveStartResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.restore-access`

Run: `mammoth support workspace restore-access`. Exact input fields: `mammoth schema get support.workspace.restore-access`.

Example: `mammoth support workspace restore-access 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceRestoreAccessResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.restore-archive`

Run: `mammoth support workspace restore-archive`. Exact input fields: `mammoth schema get support.workspace.restore-archive`.

Example: `mammoth support workspace restore-archive 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceRestoreArchiveResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `support.workspace.suspend-access`

Run: `mammoth support workspace suspend-access`. Exact input fields: `mammoth schema get support.workspace.suspend-access`.

Example: `mammoth support workspace suspend-access 123 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceSuspendAccessResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.update`

Run: `mammoth support workspace update`. Exact input fields: `mammoth schema get support.workspace.update`.

Example: `mammoth support workspace update 123 --input '{"name": "Revenue report", "payment_frequency": "monthly", "plan_id": 1}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.user-activity`

Run: `mammoth support workspace user-activity`. Exact input fields: `mammoth schema get support.workspace.user-activity`.

Example: `mammoth support workspace user-activity 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceUserActivityResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.user.add`

Run: `mammoth support workspace user add`. Exact input fields: `mammoth schema get support.workspace.user.add`.

Example: `mammoth support workspace user add 123 --input '{"email": "analyst@example.com", "role": "workspace_member"}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceUserAddResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.user.list`

Run: `mammoth support workspace user list`. Exact input fields: `mammoth schema get support.workspace.user.list`.

Example: `mammoth support workspace user list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `SupportWorkspaceUserListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.user.remove`

Run: `mammoth support workspace user remove`. Exact input fields: `mammoth schema get support.workspace.user.remove`.

Example: `mammoth support workspace user remove 123 456 --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceUserRemoveResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `support.workspace.user.transfer`

Run: `mammoth support workspace user transfer`. Exact input fields: `mammoth schema get support.workspace.user.transfer`.

Example: `mammoth support workspace user transfer 123 456 --input '{"role": "workspace_admin"}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `SupportWorkspaceUserTransferResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.
