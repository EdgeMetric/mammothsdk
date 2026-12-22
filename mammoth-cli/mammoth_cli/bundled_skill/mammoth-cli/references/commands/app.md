# `app` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `app.build`

Run: `mammoth app build`. Exact input fields: `mammoth schema get app.build`.

Example: `mammoth app build 123 'Add a revenue chart'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppBuildResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.create`

Run: `mammoth app create`. Exact input fields: `mammoth schema get app.create`.

Example: `mammoth app create 'Sales board'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.delete`

Run: `mammoth app delete`. Exact input fields: `mammoth schema get app.delete`.

Example: `mammoth app delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.embed-keys.create`

Run: `mammoth app embed-keys create`. Exact input fields: `mammoth schema get app.embed-keys.create`.

Example: `mammoth app embed-keys create 123 --reveal`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppEmbedKeysCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.embed-keys.list`

Run: `mammoth app embed-keys list`. Exact input fields: `mammoth schema get app.embed-keys.list`.

Example: `mammoth app embed-keys list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppEmbedKeysListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.embed-keys.revoke`

Run: `mammoth app embed-keys revoke`. Exact input fields: `mammoth schema get app.embed-keys.revoke`.

Example: `mammoth app embed-keys revoke 123 k_1a2b3c --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppEmbedKeysRevokeResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.embed-session.create`

Run: `mammoth app embed-session create`. Exact input fields: `mammoth schema get app.embed-session.create`.

Example: `mammoth app embed-session create --input /private/path/request.json --reveal`. Placeholders are illustrative; resolve IDs and input from observed reads.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `AppEmbedSessionCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.env.list`

Run: `mammoth app env list`. Exact input fields: `mammoth schema get app.env.list`.

Example: `mammoth app env list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppEnvListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.env.set`

Run: `mammoth app env set`. Exact input fields: `mammoth schema get app.env.set`.

Example: `mammoth app env set 123 OPENAI_API_KEY -`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppEnvSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.env.unset`

Run: `mammoth app env unset`. Exact input fields: `mammoth schema get app.env.unset`.

Example: `mammoth app env unset 123 OPENAI_API_KEY --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppEnvUnsetResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.get`

Run: `mammoth app get`. Exact input fields: `mammoth schema get app.get`.

Example: `mammoth app get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.list`

Run: `mammoth app list`. Exact input fields: `mammoth schema get app.list`.

Example: `mammoth app list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.members.add`

Run: `mammoth app members add`. Exact input fields: `mammoth schema get app.members.add`.

Example: `mammoth app members add 123 ana@example.com`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppMembersAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.members.list`

Run: `mammoth app members list`. Exact input fields: `mammoth schema get app.members.list`.

Example: `mammoth app members list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppMembersListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.members.remove`

Run: `mammoth app members remove`. Exact input fields: `mammoth schema get app.members.remove`.

Example: `mammoth app members remove 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppMembersRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.open`

Run: `mammoth app open`. Exact input fields: `mammoth schema get app.open`.

Example: `mammoth app open 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppOpenResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.publish`

Run: `mammoth app publish`. Exact input fields: `mammoth schema get app.publish`.

Example: `mammoth app publish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppPublishResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.pull`

Run: `mammoth app pull`. Exact input fields: `mammoth schema get app.pull`.

Example: `mammoth app pull 123 ./my-app`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppPullResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.push`

Run: `mammoth app push`. Exact input fields: `mammoth schema get app.push`.

Example: `mammoth app push 123 ./my-app`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppPushResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.rename`

Run: `mammoth app rename`. Exact input fields: `mammoth schema get app.rename`.

Example: `mammoth app rename 123 'Sales board 2'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppRenameResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.resume`

Run: `mammoth app resume`. Exact input fields: `mammoth schema get app.resume`.

Example: `mammoth app resume 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppResumeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.row-rules.get`

Run: `mammoth app row-rules get`. Exact input fields: `mammoth schema get app.row-rules.get`.

Example: `mammoth app row-rules get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppRowRulesGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.row-rules.set`

Run: `mammoth app row-rules set`. Exact input fields: `mammoth schema get app.row-rules.set`.

Example: `mammoth app row-rules set 123 --input '{"rules": [{"source": "invoices", "column": "vendor", "values_by": "viewer_email"}]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppRowRulesSetResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.stop`

Run: `mammoth app stop`. Exact input fields: `mammoth schema get app.stop`.

Example: `mammoth app stop 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppStopResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.templates.list`

Run: `mammoth app templates list`. Exact input fields: `mammoth schema get app.templates.list`.

Example: `mammoth app templates list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppTemplatesListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.templates.save`

Run: `mammoth app templates save`. Exact input fields: `mammoth schema get app.templates.save`.

Example: `mammoth app templates save 123 'Sales board'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppTemplatesSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.templates.use`

Run: `mammoth app templates use`. Exact input fields: `mammoth schema get app.templates.use`.

Example: `mammoth app templates use builtin:invoice-portal --input '{"name": "Sales board", "mapping": {"invoices": 12}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppTemplatesUseResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.unpublish`

Run: `mammoth app unpublish`. Exact input fields: `mammoth schema get app.unpublish`.

Example: `mammoth app unpublish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AppUnpublishResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `app.versions.files`

Run: `mammoth app versions files`. Exact input fields: `mammoth schema get app.versions.files`.

Example: `mammoth app versions files 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AppVersionsFilesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
