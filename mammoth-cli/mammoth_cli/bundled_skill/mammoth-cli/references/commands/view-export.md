# `view-export` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `view.export.azure-blob`

Run: `mammoth view export azure-blob`. Exact input fields: `mammoth schema get view.export.azure-blob`.

Example: `mammoth view export azure-blob 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportAzureBlobResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.bigquery`

Run: `mammoth view export bigquery`. Exact input fields: `mammoth schema get view.export.bigquery`.

Example: `mammoth view export bigquery 123 456 --input '{"selected_profile": {}, "selected_identity": {}, "table": "exports"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportBigqueryResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.branch-view`

Run: `mammoth view export branch-view`. Exact input fields: `mammoth schema get view.export.branch-view`.

Example: `mammoth view export branch-view 123 --input '{"target_dataview_id": 456, "selected_columns": ["column_ab12"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportBranchViewResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.branch-view-preview`

Run: `mammoth view export branch-view-preview`. Exact input fields: `mammoth schema get view.export.branch-view-preview`.

Example: `mammoth view export branch-view-preview 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportBranchViewPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.branch-view-update`

Run: `mammoth view export branch-view-update`. Exact input fields: `mammoth schema get view.export.branch-view-update`.

Example: `mammoth view export branch-view-update 123 456 --input '{"selected_columns": ["column_ab12"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportBranchViewUpdateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.create`

Run: `mammoth view export create`. Exact input fields: `mammoth schema get view.export.create`.

Example: `mammoth view export create 123 --input '{"export_spec": {"DATAVIEW_ID": 1, "handler_type": "postgres", "trigger_type": "none", "run_immediately": true}}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportCreateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: ran once on CLI 2.0.27 — cross-project send 2026-09-19: exit 0 on release with CLI 2.0.27. Raw internal_dataset export accepted (job 831 add_action) and created dataset 113 in project 57. Without USER_ID the same spec is 4GENR007 Validation error with no detail (the backend checks th…

### `view.export.csv`

Run: `mammoth view export csv`. Exact input fields: `mammoth schema get view.export.csv`.

Example: `mammoth view export csv 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportCsvResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.dataset`

Run: `mammoth view export dataset`. Exact input fields: `mammoth schema get view.export.dataset`.

Example: `mammoth view export dataset 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportDatasetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.delete`

Run: `mammoth view export delete`. Exact input fields: `mammoth schema get view.export.delete`.

Example: `mammoth view export delete 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportDeleteResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.14 — write sweep 2026-09-18: exit 0 on release with CLI 2.0.14. Deleted export 2 -> {future_id:null,status:deleted,trigger_id:2}. Single invocation only.

### `view.export.download`

Run: `mammoth view export download`. Exact input fields: `mammoth schema get view.export.download`.

Example: `mammoth view export download 123 --input '{"file_type": "xml"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportDownloadResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.elasticsearch`

Run: `mammoth view export elasticsearch`. Exact input fields: `mammoth schema get view.export.elasticsearch`.

Example: `mammoth view export elasticsearch 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportElasticsearchResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.email`

Run: `mammoth view export email`. Exact input fields: `mammoth schema get view.export.email`.

Example: `mammoth view export email 123 456 --input '{"emails": ["recipient@example.com"]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportEmailResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.ftp`

Run: `mammoth view export ftp`. Exact input fields: `mammoth schema get view.export.ftp`.

Example: `mammoth view export ftp 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportFtpResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.get`

Run: `mammoth view export get`. Exact input fields: `mammoth schema get view.export.get`.

Example: `mammoth view export get 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.14 — write sweep 2026-09-18: exit 0 on release with CLI 2.0.14. export id 2 was created as a fixture via view.export.create using the schema's own postgres runnable_example (run_immediately:false) since the csv_file variant errors (see view.export.create). Returne…

### `view.export.list`

Run: `mammoth view export list`. Exact input fields: `mammoth schema get view.export.list`.

Example: `mammoth view export list 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.28 — ILG simulation 2026-09-19: exit 0 on release with CLI 2.0.28. Listed both internal_dataset exports with target_properties (DS_NAME, COLUMN_MAPPING, project fields). Single invocation only.

### `view.export.live-link`

Run: `mammoth view export live-link`. Exact input fields: `mammoth schema get view.export.live-link`.

Example: `mammoth view export live-link 123 456 --input '{"file_name": "report_share.csv"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportLiveLinkResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.live-link.fetches`

Run: `mammoth view export live-link fetches`. Exact input fields: `mammoth schema get view.export.live-link.fetches`.

Example: `mammoth view export live-link fetches 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportLiveLinkFetchesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.live-link.get`

Run: `mammoth view export live-link get`. Exact input fields: `mammoth schema get view.export.live-link.get`.

Example: `mammoth view export live-link get 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportLiveLinkGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.live-link.key`

Run: `mammoth view export live-link key`. Exact input fields: `mammoth schema get view.export.live-link.key`.

Example: `mammoth view export live-link key 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportLiveLinkKeyResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.live-link.rotate`

Run: `mammoth view export live-link rotate`. Exact input fields: `mammoth schema get view.export.live-link.rotate`.

Example: `mammoth view export live-link rotate 345 678 --input '{"keep_old_for": "day"}' --yes --confirm 345`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `ViewExportLiveLinkRotateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.live-link.update`

Run: `mammoth view export live-link update`. Exact input fields: `mammoth schema get view.export.live-link.update`.

Example: `mammoth view export live-link update 345 678 --input '{"access": "key", "keep_old_for": "day"}' --yes --confirm 345`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `ViewExportLiveLinkUpdateResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.managed-s3`

Run: `mammoth view export managed-s3`. Exact input fields: `mammoth schema get view.export.managed-s3`.

Example: `mammoth view export managed-s3 123 456 --input '{"file_name": "report.csv"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportManagedS3Result`; mutation `external_effect`, confirmation `yes_always`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.mssql`

Run: `mammoth view export mssql`. Exact input fields: `mammoth schema get view.export.mssql`.

Example: `mammoth view export mssql 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportMssqlResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.mysql`

Run: `mammoth view export mysql`. Exact input fields: `mammoth schema get view.export.mysql`.

Example: `mammoth view export mysql 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportMysqlResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.onedrive`

Run: `mammoth view export onedrive`. Exact input fields: `mammoth schema get view.export.onedrive`.

Example: `mammoth view export onedrive 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportOnedriveResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.postgres`

Run: `mammoth view export postgres`. Exact input fields: `mammoth schema get view.export.postgres`.

Example: `mammoth view export postgres 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportPostgresResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.powerbi`

Run: `mammoth view export powerbi`. Exact input fields: `mammoth schema get view.export.powerbi`.

Example: `mammoth view export powerbi 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportPowerbiResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.publish-db`

Run: `mammoth view export publish-db`. Exact input fields: `mammoth schema get view.export.publish-db`.

Example: `mammoth view export publish-db 123 --input '{"odbc_type": "postgres", "target_properties": {"name": "Status"}}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportPublishDbResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.14 — write sweep 2026-09-18: exit 0 on release with CLI 2.0.14. Attempt 1 target_properties:{} -> HTTP 400 4GENR007 extra=[{key:target_properties.table,message:"Field required"}] (clear). Attempt 2 target_properties:{table:sweep_stores} -> {job_id:339}; job get co…

### `view.export.publish-db-update`

Run: `mammoth view export publish-db-update`. Exact input fields: `mammoth schema get view.export.publish-db-update`.

Example: `mammoth view export publish-db-update 123 --input '{"patch": [{"op": "replace", "path": "credentials", "value": {"odbc_type": "postgres"}}]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportPublishDbUpdateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: CLI defect fixed, untried since — CLI defect fixed in 2.0.16 (example value is the documented {"odbc_type": "postgres"} object (a bare string is rejected)); not re-verified live yet. re-verification 2026-09-18 (2.0.16 fixes) observed not_rerun: Not re-run: needs a live publish-to-database exp…

### `view.export.published-table.drop`

Run: `mammoth view export published-table drop`. Exact input fields: `mammoth schema get view.export.published-table.drop`.

Example: `mammoth view export published-table drop 345 --input '{"published_table": "sales_2026"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportPublishedTableDropResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.published-table.list`

Run: `mammoth view export published-table list`. Exact input fields: `mammoth schema get view.export.published-table.list`.

Example: `mammoth view export published-table list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportPublishedTableListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.redshift`

Run: `mammoth view export redshift`. Exact input fields: `mammoth schema get view.export.redshift`.

Example: `mammoth view export redshift 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportRedshiftResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.rest`

Run: `mammoth view export rest`. Exact input fields: `mammoth schema get view.export.rest`.

Example: `mammoth view export rest 123 456 --input '{"base_url": "https://api.example", "endpoint_path": "/records"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportRestResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.rest-fill`

Run: `mammoth view export rest-fill`. Exact input fields: `mammoth schema get view.export.rest-fill`.

Example: `mammoth view export rest-fill 123 456 --input '{"docs_url": "https://example.com/data.csv"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportRestFillResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `view.export.runs`

Run: `mammoth view export runs`. Exact input fields: `mammoth schema get view.export.runs`.

Example: `mammoth view export runs 123 456 789`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportRunsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.sftp`

Run: `mammoth view export sftp`. Exact input fields: `mammoth schema get view.export.sftp`.

Example: `mammoth view export sftp 123 456 --input '{"host": "sftp.example", "username": "agent"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportSftpResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.sharepoint`

Run: `mammoth view export sharepoint`. Exact input fields: `mammoth schema get view.export.sharepoint`.

Example: `mammoth view export sharepoint 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportSharepointResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.tableau`

Run: `mammoth view export tableau`. Exact input fields: `mammoth schema get view.export.tableau`.

Example: `mammoth view export tableau 123 456 --input /private/path/request.json --yes`. Illustrative only: append `--yes` after observing an owned target.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `ViewExportTableauResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `returns_job`.

Status on release: untried; no live run recorded.

### `view.export.timing`

Run: `mammoth view export timing`. Exact input fields: `mammoth schema get view.export.timing`.

Example: `mammoth view export timing 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `ViewExportTimingResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `view.export.update`

Run: `mammoth view export update`. Exact input fields: `mammoth schema get view.export.update`.

Example: `mammoth view export update 123 456 --input '{"save_as_mode": "APPEND_TO_DS"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `ViewExportUpdateResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.14 — write sweep 2026-09-18: exit 0 on release with CLI 2.0.14. Attempt 1 path:target_properties -> HTTP 400 4GENR007, clear message: path must be one of run/suspend/restore/discard/params, and value must be the FULL export spec (DATAVIEW_ID,handler_type,trigger_t…
