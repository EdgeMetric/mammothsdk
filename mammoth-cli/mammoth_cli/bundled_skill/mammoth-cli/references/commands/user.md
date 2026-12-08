# `user` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `user.agent-email.address.add`

Run: `mammoth user agent-email address add`. Exact input fields: `mammoth schema get user.agent-email.address.add`.

Example: `mammoth user agent-email address add --input '{"address": "me@example.com"}' --output json --no-input --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `UserAgentEmailAddressAddResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.ask.get`

Run: `mammoth user agent-email ask get`. Exact input fields: `mammoth schema get user.agent-email.ask.get`.

Example: `mammoth user agent-email ask get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailAskGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.ask.set`

Run: `mammoth user agent-email ask set`. Exact input fields: `mammoth schema get user.agent-email.ask.set`.

Example: `mammoth user agent-email ask set 12 --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailAskSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.get`

Run: `mammoth user agent-email get`. Exact input fields: `mammoth schema get user.agent-email.get`.

Example: `mammoth user agent-email get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.link`

Run: `mammoth user agent-email link`. Exact input fields: `mammoth schema get user.agent-email.link`.

Example: `mammoth user agent-email link --input '{"code": "abc123", "workspace_id": 12, "project_id": 34}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailLinkResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.link-preview`

Run: `mammoth user agent-email link-preview`. Exact input fields: `mammoth schema get user.agent-email.link-preview`.

Example: `mammoth user agent-email link-preview --input '{"code": "abc123"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailLinkPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.set-workspace`

Run: `mammoth user agent-email set-workspace`. Exact input fields: `mammoth schema get user.agent-email.set-workspace`.

Example: `mammoth user agent-email set-workspace 12 --input '{"project_id": 34}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailSetWorkspaceResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.signer-confirm`

Run: `mammoth user agent-email signer-confirm`. Exact input fields: `mammoth schema get user.agent-email.signer-confirm`.

Example: `mammoth user agent-email signer-confirm --input '{"code": "abc123", "yes": true}' --output json --no-input --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `UserAgentEmailSignerConfirmResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.signer-preview`

Run: `mammoth user agent-email signer-preview`. Exact input fields: `mammoth schema get user.agent-email.signer-preview`.

Example: `mammoth user agent-email signer-preview --input '{"code": "abc123"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailSignerPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.agent-email.unlink`

Run: `mammoth user agent-email unlink`. Exact input fields: `mammoth schema get user.agent-email.unlink`.

Example: `mammoth user agent-email unlink --input '{"address": "me@example.com"}' --output json --no-input`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAgentEmailUnlinkResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.avatar.delete`

Run: `mammoth user avatar delete`. Exact input fields: `mammoth schema get user.avatar.delete`.

Example: `mammoth user avatar delete --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `UserAvatarDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.avatar.upload`

Run: `mammoth user avatar upload`. Exact input fields: `mammoth schema get user.avatar.upload`.

Example: `mammoth user avatar upload ./sales.csv`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserAvatarUploadResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `user.delete-account`

Run: `mammoth user delete-account`. Exact input fields: `mammoth schema get user.delete-account`.

Example: `mammoth user delete-account --yes`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `UserDeleteAccountResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.get`

Run: `mammoth user get`. Exact input fields: `mammoth schema get user.get`.

Example: `mammoth user get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Returned current user's profile (<api user>). Single invocation only.

### `user.join-request.create`

Run: `mammoth user join-request create`. Exact input fields: `mammoth schema get user.join-request.create`.

Example: `mammoth user join-request create --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `UserJoinRequestCreateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.join-suggestion.get`

Run: `mammoth user join-suggestion get`. Exact input fields: `mammoth schema get user.join-suggestion.get`.

Example: `mammoth user join-suggestion get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserJoinSuggestionGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.preference.get`

Run: `mammoth user preference get`. Exact input fields: `mammoth schema get user.preference.get`.

Example: `mammoth user preference get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserPreferenceGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 1.1.10 — Bounded release read with published CLI 1.1.10 succeeded for user preferences; GLOBAL and WORKSPACE_PREFERENCES returned empty objects. No Full claim: no preference mutation/readback variant.

### `user.preference.update`

Run: `mammoth user preference update`. Exact input fields: `mammoth schema get user.preference.update`.

Example: `mammoth user preference update --input '{"patch": [{"op": "replace", "path": "GLOBAL.PREFERENCES.TOP_TABS", "value": []}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserPreferenceUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.15 — re-verification 2026-09-18: exit 0 on release with CLI 2.0.15. Fix held: command accepted the release {patch:[...]} list shape. Read `user preference get` first (GLOBAL.FIRST_TIME_ON_DL=true), wrote back the SAME value. Response: {"data":{"response":null,"sta…

### `user.update`

Run: `mammoth user update`. Exact input fields: `mammoth schema get user.update`.

Example: `mammoth user update --input '{"first_name": "Jane"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `UserUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `user.verification-email.send`

Run: `mammoth user verification-email send`. Exact input fields: `mammoth schema get user.verification-email.send`.

Example: `mammoth user verification-email send --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `UserVerificationEmailSendResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.
