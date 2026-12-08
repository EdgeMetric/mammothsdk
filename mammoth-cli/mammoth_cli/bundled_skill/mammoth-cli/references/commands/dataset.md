# `dataset` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `dataset.accounts.get`

Run: `mammoth dataset accounts get`. Exact input fields: `mammoth schema get dataset.accounts.get`.

Example: `mammoth dataset accounts get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetAccountsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.accounts.set`

Run: `mammoth dataset accounts set`. Exact input fields: `mammoth schema get dataset.accounts.set`.

Example: `mammoth dataset accounts set 12 --input '{"mode": "picked", "connection_keys": ["conn_a", "conn_b"], "pull_now": false}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetAccountsSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.batch-data`

Run: `mammoth dataset batch-data`. Exact input fields: `mammoth schema get dataset.batch-data`.

Example: `mammoth dataset batch-data 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetBatchDataResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 1.1.11 — Published PyPI CLI 1.1.11 / SDK 0.7.1 batch-data read succeeded for an ID observed from retained dataset 29; bounded 50-row page. One observed-ID chain and page; not Full.

### `dataset.broken-rows.list`

Run: `mammoth dataset broken-rows list`. Exact input fields: `mammoth schema get dataset.broken-rows.list`.

Example: `mammoth dataset broken-rows list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetBrokenRowsListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.broken-rows.resolve`

Run: `mammoth dataset broken-rows resolve`. Exact input fields: `mammoth schema get dataset.broken-rows.resolve`.

Example: `mammoth dataset broken-rows resolve 123 --input '{"op": "add", "batch_id": 1, "rows": [{"line_num": 2, "line": "corrected,line,here"}]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetBrokenRowsResolveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.bulk-delete`

Run: `mammoth dataset bulk-delete`. Exact input fields: `mammoth schema get dataset.bulk-delete`.

Example: `mammoth dataset bulk-delete --input '{"dataset_ids": [456, 457]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetBulkDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.15 — re-verification 2026-09-18: exit 0 on release with CLI 2.0.15. Fix held: dataset_ids accepted as required list, no confirm-name issue blocked us, --yes sufficed. Response: {"data":null}. Reconciled: `dataset list --project 23` returned empty datasets array im…

### `dataset.bulk-update`

Run: `mammoth dataset bulk-update`. Exact input fields: `mammoth schema get dataset.bulk-update`.

Example: `mammoth dataset bulk-update --input '{"patch_data": {"name": "Status"}}' --yes`. Discovery only: this command is fail-closed and must not dispatch a request.

Execution is unavailable for the current contract and returns `unsupported_contract`. Do not infer request fields or retry it; use only a separately typed alternative.

Known restriction: BLOCKED[B07 DATASET_PATCH_UNTYPED]; reserved, not registered.

### `dataset.check.answer`

Run: `mammoth dataset check answer`. Exact input fields: `mammoth schema get dataset.check.answer`.

Example: `mammoth dataset check answer 12 --input '{"action": "leave", "fingerprint": "<fingerprint from dataset check get>"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckAnswerResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.get`

Run: `mammoth dataset check get`. Exact input fields: `mammoth schema get dataset.check.get`.

Example: `mammoth dataset check get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.list`

Run: `mammoth dataset check list`. Exact input fields: `mammoth schema get dataset.check.list`.

Example: `mammoth dataset check list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.rows`

Run: `mammoth dataset check rows`. Exact input fields: `mammoth schema get dataset.check.rows`.

Example: `mammoth dataset check rows 12 --input '{"fingerprint": "<fingerprint from dataset check get>", "limit": 10}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckRowsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.run`

Run: `mammoth dataset check run`. Exact input fields: `mammoth schema get dataset.check.run`.

Example: `mammoth dataset check run 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckRunResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.switch`

Run: `mammoth dataset check switch`. Exact input fields: `mammoth schema get dataset.check.switch`.

Example: `mammoth dataset check switch 12 --input '{"on": false}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckSwitchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.check.switch-many`

Run: `mammoth dataset check switch-many`. Exact input fields: `mammoth schema get dataset.check.switch-many`.

Example: `mammoth dataset check switch-many --input '{"dataset_ids": [12, 13], "on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCheckSwitchManyResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.column-stats`

Run: `mammoth dataset column-stats`. Exact input fields: `mammoth schema get dataset.column-stats`.

Example: `mammoth dataset column-stats`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetColumnStatsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.columns`

Run: `mammoth dataset columns`. Exact input fields: `mammoth schema get dataset.columns`.

Example: `mammoth dataset columns 10`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetColumnsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.create`

Run: `mammoth dataset create`. Exact input fields: `mammoth schema get dataset.create`.

Example: `mammoth dataset create --input '{"dataset_spec": {"url": "https://sampledata.mammoth.io/Multi-Store_Retail_Sales.csv"}, "ds_creation_type": "weburl"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: ran once on CLI 1.1.9 — Bounded owned-fixture create succeeded with pinned CLI 1.1.9 using the documented weburl variant (ds_creation_type=weburl + dataset_spec.url): dataset 16 returned ready with job 39. No Full claim: other creation variants and broader lifecycle/error coverage a…

### `dataset.create-from-pdf`

Run: `mammoth dataset create-from-pdf`. Exact input fields: `mammoth schema get dataset.create-from-pdf`.

Example: `mammoth dataset create-from-pdf 123 --input '{"file_name": "./sales.csv"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetCreateFromPdfResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: observed blocker — backend: POST /workspaces/4/projects/24/datasets-from-pdf. Re-check before relying on it.

### `dataset.data`

Run: `mammoth dataset data`. Exact input fields: `mammoth schema get dataset.data`.

Example: `mammoth dataset data 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetDataResult`; mutation `read`, confirmation `none`, wait policy `always_wait`.

Status on release: ran once on CLI 1.1.10 — Bounded retained-resource read with published CLI 1.1.10 and explicit timeout=30,poll_interval=1 returned 100 rows and five headers for dataset 28. No Full claim: retained ETL-owned resource and no option/error/lifecycle matrix beyond this read.

### `dataset.definition.add`

Run: `mammoth dataset definition add`. Exact input fields: `mammoth schema get dataset.definition.add`.

Example: `mammoth dataset definition add 123 --input '{"term": "late", "definition": "delivered more than 5 days after shipped_date"}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `DatasetDefinitionAddResult`; mutation `benign_mutation`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.definition.list`

Run: `mammoth dataset definition list`. Exact input fields: `mammoth schema get dataset.definition.list`.

Example: `mammoth dataset definition list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetDefinitionListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.definition.remove`

Run: `mammoth dataset definition remove`. Exact input fields: `mammoth schema get dataset.definition.remove`.

Example: `mammoth dataset definition remove 123 a1b2c3d4 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetDefinitionRemoveResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.delete`

Run: `mammoth dataset delete`. Exact input fields: `mammoth schema get dataset.delete`.

Example: `mammoth dataset delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Deleted dataset 85 (main fixture.csv/view 106) after get-back confirmed id/name. Single invocation only.

### `dataset.download`

Run: `mammoth dataset download`. Exact input fields: `mammoth schema get dataset.download`.

Example: `mammoth dataset download --input '{"resource_ids": [12, 13], "name": "sales", "file_type": "csv"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetDownloadResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `dataset.download-plan`

Run: `mammoth dataset download-plan`. Exact input fields: `mammoth schema get dataset.download-plan`.

Example: `mammoth dataset download-plan --input '{"resource_ids": [12, 13]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetDownloadPlanResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.file-settings.get`

Run: `mammoth dataset file-settings get`. Exact input fields: `mammoth schema get dataset.file-settings.get`.

Example: `mammoth dataset file-settings get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFileSettingsGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Read parse info (delimiter, header, ambiguous dates) for dataset 85. Single invocation only.

### `dataset.file-settings.undo`

Run: `mammoth dataset file-settings undo`. Exact input fields: `mammoth schema get dataset.file-settings.undo`.

Example: `mammoth dataset file-settings undo 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetFileSettingsUndoResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.15 — re-verification 2026-09-18: exit 0 on release with CLI 2.0.15. Fix held: 200 non-object body reported as success. Response: {"data":{"response":null,"status_code":200}}. Preceded by dataset.file-settings.update on dataset 53 to give the undo something to reve…

### `dataset.file-settings.update`

Run: `mammoth dataset file-settings update`. Exact input fields: `mammoth schema get dataset.file-settings.update`.

Example: `mammoth dataset file-settings update 123 --input '{"initial_skip_count": 2}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFileSettingsUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Confirmed settings for dataset 87; reached status=ready. Single invocation only.

### `dataset.find`

Run: `mammoth dataset find`. Exact input fields: `mammoth schema get dataset.find`.

Example: `mammoth dataset find sales`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFindResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.from-url.follow`

Run: `mammoth dataset from-url follow`. Exact input fields: `mammoth schema get dataset.from-url.follow`.

Example: `mammoth dataset from-url follow 123 --input '{"follow": false}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFromUrlFollowResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.from-url.links`

Run: `mammoth dataset from-url links`. Exact input fields: `mammoth schema get dataset.from-url.links`.

Example: `mammoth dataset from-url links`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFromUrlLinksResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.from-url.preview`

Run: `mammoth dataset from-url preview`. Exact input fields: `mammoth schema get dataset.from-url.preview`.

Example: `mammoth dataset from-url preview https://example.com/data.csv`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetFromUrlPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.get`

Run: `mammoth dataset get`. Exact input fields: `mammoth schema get dataset.get`.

Example: `mammoth dataset get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — golden-data check 2026-09-19: exit 0 on release with CLI 2.0.18. Single invocation only.

### `dataset.interpretation.confirm`

Run: `mammoth dataset interpretation confirm`. Exact input fields: `mammoth schema get dataset.interpretation.confirm`.

Example: `mammoth dataset interpretation confirm 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetInterpretationConfirmResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.interpretation.preview`

Run: `mammoth dataset interpretation preview`. Exact input fields: `mammoth schema get dataset.interpretation.preview`.

Example: `mammoth dataset interpretation preview 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetInterpretationPreviewResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.list`

Run: `mammoth dataset list`. Exact input fields: `mammoth schema get dataset.list`.

Example: `mammoth dataset list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.28 — ILG simulation 2026-09-19: exit 0 on release with CLI 2.0.28. Listed the datasets the sends created in the target project. Single invocation only.

### `dataset.refresh`

Run: `mammoth dataset refresh`. Exact input fields: `mammoth schema get dataset.refresh`.

Example: `mammoth dataset refresh 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `DatasetRefreshResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `dataset.rename`

Run: `mammoth dataset rename`. Exact input fields: `mammoth schema get dataset.rename`.

Example: `mammoth dataset rename 123 'Sales 2026'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetRenameResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.restore`

Run: `mammoth dataset restore`. Exact input fields: `mammoth schema get dataset.restore`.

Example: `mammoth dataset restore 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetRestoreResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.14 — write sweep 2026-09-18: exit 0 on release with CLI 2.0.14. job 312 restore_datasource -> status success. dataset list --project 21 confirms dataset 49 (name 'stores.csv 2') is back and visible alongside 48. Single invocation only.

### `dataset.schema-diff`

Run: `mammoth dataset schema-diff`. Exact input fields: `mammoth schema get dataset.schema-diff`.

Example: `mammoth dataset schema-diff 10 11`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetSchemaDiffResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.search`

Run: `mammoth dataset search`. Exact input fields: `mammoth schema get dataset.search`.

Example: `mammoth dataset search 'New Year Sale'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetSearchResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.tool-claim.get`

Run: `mammoth dataset tool-claim get`. Exact input fields: `mammoth schema get dataset.tool-claim.get`.

Example: `mammoth dataset tool-claim get --input '{"token": "replace-with-secret"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetToolClaimGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.tool-claim.redeem`

Run: `mammoth dataset tool-claim redeem`. Exact input fields: `mammoth schema get dataset.tool-claim.redeem`.

Example: `mammoth dataset tool-claim redeem --input '{"token": "replace-with-secret"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetToolClaimRedeemResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.trash`

Run: `mammoth dataset trash`. Exact input fields: `mammoth schema get dataset.trash`.

Example: `mammoth dataset trash 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetTrashResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: ran once on CLI 2.0.13 — Haiku e2e 2026-09-18: dataset trash then delete for owned datasets 44-47; final dataset list showed only the baseline ids. Single path only.

### `dataset.update`

Run: `mammoth dataset update`. Exact input fields: `mammoth schema get dataset.update`.

Example: `mammoth dataset update --input '{"patch_data": [{"name": "Status"}]}' --yes`. Discovery only: this command is fail-closed and must not dispatch a request.

Execution is unavailable for the current contract and returns `unsupported_contract`. Do not infer request fields or retry it; use only a separately typed alternative.

Known restriction: BLOCKED[B07 DATASET_PATCH_UNTYPED]: raw patch operations include rename/refresh/column changes/reattach/deletion; do not dispatch them. Use dataset.rename or dataset.file-settings.update for their typed variants. The pinned SDK has no public binding for the singular UpdateDataset route, so its other OpenAPI patch variants remain unavailable until a typed SDK contract exists.

### `dataset.update-method.get`

Run: `mammoth dataset update-method get`. Exact input fields: `mammoth schema get dataset.update-method.get`.

Example: `mammoth dataset update-method get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetUpdateMethodGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dataset.update-method.set`

Run: `mammoth dataset update-method set`. Exact input fields: `mammoth schema get dataset.update-method.set`.

Example: `mammoth dataset update-method set 123 --input '{"mode": "replace"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DatasetUpdateMethodSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
