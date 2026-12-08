# `workflow` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `workflow.after.loops`

Run: `mammoth workflow after loops`. Exact input fields: `mammoth schema get workflow.after.loops`.

Example: `mammoth workflow after loops 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAfterLoopsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.after.set`

Run: `mammoth workflow after set`. Exact input fields: `mammoth schema get workflow.after.set`.

Example: `mammoth workflow after set 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAfterSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.after.unset`

Run: `mammoth workflow after unset`. Exact input fields: `mammoth schema get workflow.after.unset`.

Example: `mammoth workflow after unset 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowAfterUnsetResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.approval.answer`

Run: `mammoth workflow approval answer`. Exact input fields: `mammoth schema get workflow.approval.answer`.

Example: `mammoth workflow approval answer 41 7 --input '{"decision": "approve", "note": "Rows checked"}' --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowApprovalAnswerResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.approval.list`

Run: `mammoth workflow approval list`. Exact input fields: `mammoth schema get workflow.approval.list`.

Example: `mammoth workflow approval list 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowApprovalListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.archive`

Run: `mammoth workflow archive`. Exact input fields: `mammoth schema get workflow.archive`.

Example: `mammoth workflow archive 123 --input '{"archived": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowArchiveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.attach-dataset`

Run: `mammoth workflow attach-dataset`. Exact input fields: `mammoth schema get workflow.attach-dataset`.

Example: `mammoth workflow attach-dataset 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAttachDatasetResult`; mutation `reversible_pipeline`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.audit`

Run: `mammoth workflow audit`. Exact input fields: `mammoth schema get workflow.audit`.

Example: `mammoth workflow audit 41 --input '{"kinds": "run,approval", "limit": 20}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAuditResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.audit-csv`

Run: `mammoth workflow audit-csv`. Exact input fields: `mammoth schema get workflow.audit-csv`.

Example: `mammoth workflow audit-csv 41 --input '{"from_time": "2026-12-01T00:00:00Z"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAuditCsvResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.audit-csv-all`

Run: `mammoth workflow audit-csv-all`. Exact input fields: `mammoth schema get workflow.audit-csv-all`.

Example: `mammoth workflow audit-csv-all --input '{"kinds": "save,run"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowAuditCsvAllResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.before-after`

Run: `mammoth workflow before-after`. Exact input fields: `mammoth schema get workflow.before-after`.

Example: `mammoth workflow before-after 123 --input '{"keys": ["Status"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowBeforeAfterResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.block.add`

Run: `mammoth workflow block add`. Exact input fields: `mammoth schema get workflow.block.add`.

Example: `mammoth workflow block add 123 --input '{"block_type": "source"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowBlockAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.block.auth`

Run: `mammoth workflow block auth`. Exact input fields: `mammoth schema get workflow.block.auth`.

Example: `mammoth workflow block auth 123 456 --input '{"auth_data": {"name": "Status"}}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowBlockAuthResult`; mutation `benign_mutation`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.block.config`

Run: `mammoth workflow block config`. Exact input fields: `mammoth schema get workflow.block.config`.

Example: `mammoth workflow block config 123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowBlockConfigResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.block.type`

Run: `mammoth workflow block type`. Exact input fields: `mammoth schema get workflow.block.type`.

Example: `mammoth workflow block type 123 456 --input '{"connection_type": "postgres"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowBlockTypeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.canvas`

Run: `mammoth workflow canvas`. Exact input fields: `mammoth schema get workflow.canvas`.

Example: `mammoth workflow canvas 12 --input '{"canvas_state": {"proposed_changes": [{"op": "add_view", "dataset_id": 415, "name": "Urgent tickets", "ref": "urgent"}, {"op": "add_step", "view_ref": "urgent", "transform": "filter", "params": {"condition": {"column": "Priority", "operator": "EQ", "value": "Urgent"}}, "label": "Keep urgent tickets"}, {"op": "send_to_new_dataset", "dataset_id": 415, "view_ref": "urgent", "name": "Urgent tickets by team"}]}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowCanvasResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.cleanup`

Run: `mammoth workflow cleanup`. Exact input fields: `mammoth schema get workflow.cleanup`.

Example: `mammoth workflow cleanup --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowCleanupResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.create`

Run: `mammoth workflow create`. Exact input fields: `mammoth schema get workflow.create`.

Example: `mammoth workflow create 'Revenue report'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Created workflow id=1 seeded from dataset 85. Single invocation only.

### `workflow.delete`

Run: `mammoth workflow delete`. Exact input fields: `mammoth schema get workflow.delete`.

Example: `mammoth workflow delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `always_wait`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Deleted workflow 1; read-back get now returns 404 WORKFLOW_NOT_FOUND, confirming deletion. Single invocation only.

### `workflow.delete-plan`

Run: `mammoth workflow delete-plan`. Exact input fields: `mammoth schema get workflow.delete-plan`.

Example: `mammoth workflow delete-plan 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDeletePlanResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.build`

Run: `mammoth workflow describe build`. Exact input fields: `mammoth schema get workflow.describe.build`.

Example: `mammoth workflow describe build --input '{"spec": {"name": "Status"}, "destination_name": "Revenue report"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeBuildResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.check`

Run: `mammoth workflow describe check`. Exact input fields: `mammoth schema get workflow.describe.check`.

Example: `mammoth workflow describe check --input '{"spec": {"name": "Status"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeCheckResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.fed-by`

Run: `mammoth workflow describe fed-by`. Exact input fields: `mammoth schema get workflow.describe.fed-by`.

Example: `mammoth workflow describe fed-by 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeFedByResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.get`

Run: `mammoth workflow describe get`. Exact input fields: `mammoth schema get workflow.describe.get`.

Example: `mammoth workflow describe get d-3f2a`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.kept`

Run: `mammoth workflow describe kept`. Exact input fields: `mammoth schema get workflow.describe.kept`.

Example: `mammoth workflow describe kept --input '{"keep": "k-1"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeKeptResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.merge`

Run: `mammoth workflow describe merge`. Exact input fields: `mammoth schema get workflow.describe.merge`.

Example: `mammoth workflow describe merge --input '{"dataset_ids": [812, 815], "name": "All payouts"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeMergeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.merge-result`

Run: `mammoth workflow describe merge-result`. Exact input fields: `mammoth schema get workflow.describe.merge-result`.

Example: `mammoth workflow describe merge-result --input '{"dataset_ids": [812, 815], "name": "All payouts", "file": "csv"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeMergeResultResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.report-build`

Run: `mammoth workflow describe report-build`. Exact input fields: `mammoth schema get workflow.describe.report-build`.

Example: `mammoth workflow describe report-build --input '{"name": "Weekly sales", "folder": "Sales reports", "samples": ["s-1"], "report_schema": {}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeReportBuildResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.report-propose`

Run: `mammoth workflow describe report-propose`. Exact input fields: `mammoth schema get workflow.describe.report-propose`.

Example: `mammoth workflow describe report-propose --input '{"samples": ["s-1"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeReportProposeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.sample`

Run: `mammoth workflow describe sample`. Exact input fields: `mammoth schema get workflow.describe.sample`.

Example: `mammoth workflow describe sample --input '{"file": "./sales.csv"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeSampleResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.sample-from-file`

Run: `mammoth workflow describe sample-from-file`. Exact input fields: `mammoth schema get workflow.describe.sample-from-file`.

Example: `mammoth workflow describe sample-from-file 812`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeSampleFromFileResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.start`

Run: `mammoth workflow describe start`. Exact input fields: `mammoth schema get workflow.describe.start`.

Example: `mammoth workflow describe start --input '{"text": "Quarterly revenue summary"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeStartResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.describe.wait`

Run: `mammoth workflow describe wait`. Exact input fields: `mammoth schema get workflow.describe.wait`.

Example: `mammoth workflow describe wait d-3f2a`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDescribeWaitResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.draft.delete`

Run: `mammoth workflow draft delete`. Exact input fields: `mammoth schema get workflow.draft.delete`.

Example: `mammoth workflow draft delete 7f0c2a9e-3b1d-4c5e-9a41-2d6f8b0e1c73 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowDraftDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.draft.get`

Run: `mammoth workflow draft get`. Exact input fields: `mammoth schema get workflow.draft.get`.

Example: `mammoth workflow draft get 7f0c2a9e-3b1d-4c5e-9a41-2d6f8b0e1c73`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDraftGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.draft.list`

Run: `mammoth workflow draft list`. Exact input fields: `mammoth schema get workflow.draft.list`.

Example: `mammoth workflow draft list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDraftListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.draft.save`

Run: `mammoth workflow draft save`. Exact input fields: `mammoth schema get workflow.draft.save`.

Example: `mammoth workflow draft save 7f0c2a9e-3b1d-4c5e-9a41-2d6f8b0e1c73 --input '{"state": {"text": "Match payouts to the bank feed"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDraftSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.drop-start.get`

Run: `mammoth workflow drop-start get`. Exact input fields: `mammoth schema get workflow.drop-start.get`.

Example: `mammoth workflow drop-start get 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDropStartGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.drop-start.set`

Run: `mammoth workflow drop-start set`. Exact input fields: `mammoth schema get workflow.drop-start.set`.

Example: `mammoth workflow drop-start set 41 --input '{"paused": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDropStartSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.duplicate`

Run: `mammoth workflow duplicate`. Exact input fields: `mammoth schema get workflow.duplicate`.

Example: `mammoth workflow duplicate 123 --input '{"name": "Revenue report", "dataset_ids": [1]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowDuplicateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `workflow.email.allow`

Run: `mammoth workflow email allow`. Exact input fields: `mammoth schema get workflow.email.allow`.

Example: `mammoth workflow email allow 41 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowEmailAllowResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.create`

Run: `mammoth workflow email create`. Exact input fields: `mammoth schema get workflow.email.create`.

Example: `mammoth workflow email create 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowEmailCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.get`

Run: `mammoth workflow email get`. Exact input fields: `mammoth schema get workflow.email.get`.

Example: `mammoth workflow email get 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowEmailGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.leave-out`

Run: `mammoth workflow email leave-out`. Exact input fields: `mammoth schema get workflow.email.leave-out`.

Example: `mammoth workflow email leave-out 41 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowEmailLeaveOutResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.new`

Run: `mammoth workflow email new`. Exact input fields: `mammoth schema get workflow.email.new`.

Example: `mammoth workflow email new 41 --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowEmailNewResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.sender-remove`

Run: `mammoth workflow email sender-remove`. Exact input fields: `mammoth schema get workflow.email.sender-remove`.

Example: `mammoth workflow email sender-remove 41 --input '{"sender": "ana@example.com"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowEmailSenderRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.set`

Run: `mammoth workflow email set`. Exact input fields: `mammoth schema get workflow.email.set`.

Example: `mammoth workflow email set 41 --input '{"on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowEmailSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.email.use`

Run: `mammoth workflow email use`. Exact input fields: `mammoth schema get workflow.email.use`.

Example: `mammoth workflow email use 41 12 --input '{"picks": [101]}' --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowEmailUseResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.feed-chart.offer`

Run: `mammoth workflow feed-chart offer`. Exact input fields: `mammoth schema get workflow.feed-chart.offer`.

Example: `mammoth workflow feed-chart offer 41 30`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowFeedChartOfferResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.feed-chart.point`

Run: `mammoth workflow feed-chart point`. Exact input fields: `mammoth schema get workflow.feed-chart.point`.

Example: `mammoth workflow feed-chart point 41 30 chart-1 55`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowFeedChartPointResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.file-matches`

Run: `mammoth workflow file-matches`. Exact input fields: `mammoth schema get workflow.file-matches`.

Example: `mammoth workflow file-matches --input '{"file_object_id": 812}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowFileMatchesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.for-each.delete`

Run: `mammoth workflow for-each delete`. Exact input fields: `mammoth schema get workflow.for-each.delete`.

Example: `mammoth workflow for-each delete 41 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowForEachDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.for-each.get`

Run: `mammoth workflow for-each get`. Exact input fields: `mammoth schema get workflow.for-each.get`.

Example: `mammoth workflow for-each get 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowForEachGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.for-each.run`

Run: `mammoth workflow for-each run`. Exact input fields: `mammoth schema get workflow.for-each.run`.

Example: `mammoth workflow for-each run 41 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowForEachRunResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.for-each.set`

Run: `mammoth workflow for-each set`. Exact input fields: `mammoth schema get workflow.for-each.set`.

Example: `mammoth workflow for-each set 41 --input '{"name": "region", "values": ["north", "south"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowForEachSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.for-each.values`

Run: `mammoth workflow for-each values`. Exact input fields: `mammoth schema get workflow.for-each.values`.

Example: `mammoth workflow for-each values 41 55 --input '{"column": "Region"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowForEachValuesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.from-template`

Run: `mammoth workflow from-template`. Exact input fields: `mammoth schema get workflow.from-template`.

Example: `mammoth workflow from-template 123 --input '{"workflow_name": "Revenue report"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowFromTemplateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.get`

Run: `mammoth workflow get`. Exact input fields: `mammoth schema get workflow.get`.

Example: `mammoth workflow get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Read back workflow 1, fields match create response. Single invocation only.

### `workflow.graph`

Run: `mammoth workflow graph`. Exact input fields: `mammoth schema get workflow.graph`.

Example: `mammoth workflow graph`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowGraphResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: cli_navigation, datasets, dataviews, skeleton_workflows, workflows. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workflow.health.least`

Run: `mammoth workflow health least`. Exact input fields: `mammoth schema get workflow.health.least`.

Example: `mammoth workflow health least --input '{"limit": 5}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowHealthLeastResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.health.list`

Run: `mammoth workflow health list`. Exact input fields: `mammoth schema get workflow.health.list`.

Example: `mammoth workflow health list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowHealthListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.held.check`

Run: `mammoth workflow held check`. Exact input fields: `mammoth schema get workflow.held.check`.

Example: `mammoth workflow held check 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowHeldCheckResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.link.create`

Run: `mammoth workflow link create`. Exact input fields: `mammoth schema get workflow.link.create`.

Example: `mammoth workflow link create 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowLinkCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.link.fire`

Run: `mammoth workflow link fire`. Exact input fields: `mammoth schema get workflow.link.fire`.

Example: `mammoth workflow link fire --input /private/path/request.json`. Placeholders are illustrative; resolve IDs and input from observed reads.

Secret fields: pass the body as `--input FILE` (mode 0600); never inline.

Result: `WorkflowLinkFireResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.link.remove`

Run: `mammoth workflow link remove`. Exact input fields: `mammoth schema get workflow.link.remove`.

Example: `mammoth workflow link remove 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowLinkRemoveResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.list`

Run: `mammoth workflow list`. Exact input fields: `mammoth schema get workflow.list`.

Example: `mammoth workflow list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Empty result on this fixture. Empty after family 5 cleanup, as expected. Single invocation only.

### `workflow.name-suggestion.dismiss`

Run: `mammoth workflow name-suggestion dismiss`. Exact input fields: `mammoth schema get workflow.name-suggestion.dismiss`.

Example: `mammoth workflow name-suggestion dismiss 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowNameSuggestionDismissResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.name-suggestion.get`

Run: `mammoth workflow name-suggestion get`. Exact input fields: `mammoth schema get workflow.name-suggestion.get`.

Example: `mammoth workflow name-suggestion get 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowNameSuggestionGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.pack.list`

Run: `mammoth workflow pack list`. Exact input fields: `mammoth schema get workflow.pack.list`.

Example: `mammoth workflow pack list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPackListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.pack.plan`

Run: `mammoth workflow pack plan`. Exact input fields: `mammoth schema get workflow.pack.plan`.

Example: `mammoth workflow pack plan sales-pack --input '{"tables": {"sales": {"main": 4521}}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPackPlanResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.page.list`

Run: `mammoth workflow page list`. Exact input fields: `mammoth schema get workflow.page.list`.

Example: `mammoth workflow page list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPageListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.page.start`

Run: `mammoth workflow page start`. Exact input fields: `mammoth schema get workflow.page.start`.

Example: `mammoth workflow page start stripe-payout-reconciliation`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPageStartResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.people.get`

Run: `mammoth workflow people get`. Exact input fields: `mammoth schema get workflow.people.get`.

Example: `mammoth workflow people get 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPeopleGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.people.list`

Run: `mammoth workflow people list`. Exact input fields: `mammoth schema get workflow.people.list`.

Example: `mammoth workflow people list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPeopleListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.people.owner`

Run: `mammoth workflow people owner`. Exact input fields: `mammoth schema get workflow.people.owner`.

Example: `mammoth workflow people owner 41 18 --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowPeopleOwnerResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.people.unwatch`

Run: `mammoth workflow people unwatch`. Exact input fields: `mammoth schema get workflow.people.unwatch`.

Example: `mammoth workflow people unwatch 41 18`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPeopleUnwatchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.people.watch`

Run: `mammoth workflow people watch`. Exact input fields: `mammoth schema get workflow.people.watch`.

Example: `mammoth workflow people watch 41 18`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPeopleWatchResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.production.set`

Run: `mammoth workflow production set`. Exact input fields: `mammoth schema get workflow.production.set`.

Example: `mammoth workflow production set 41 --input '{"on": true}' --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowProductionSetResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.promote`

Run: `mammoth workflow promote`. Exact input fields: `mammoth schema get workflow.promote`.

Example: `mammoth workflow promote 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowPromoteResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.repeat-counts`

Run: `mammoth workflow repeat-counts`. Exact input fields: `mammoth schema get workflow.repeat-counts`.

Example: `mammoth workflow repeat-counts`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRepeatCountsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.resolve-held`

Run: `mammoth workflow resolve-held`. Exact input fields: `mammoth schema get workflow.resolve-held`.

Example: `mammoth workflow resolve-held 123 Status --input '{"built": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowResolveHeldResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.review.apply`

Run: `mammoth workflow review apply`. Exact input fields: `mammoth schema get workflow.review.apply`.

Example: `mammoth workflow review apply 41 rev-1 --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowReviewApplyResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.review.decline`

Run: `mammoth workflow review decline`. Exact input fields: `mammoth schema get workflow.review.decline`.

Example: `mammoth workflow review decline 41 rev-1 --input '{"note": "Not this quarter"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowReviewDeclineResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.review.request`

Run: `mammoth workflow review request`. Exact input fields: `mammoth schema get workflow.review.request`.

Example: `mammoth workflow review request 41 --input '{"note": "New region filter"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowReviewRequestResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run-now`

Run: `mammoth workflow run-now`. Exact input fields: `mammoth schema get workflow.run-now`.

Example: `mammoth workflow run-now 41 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowRunNowResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run-summary.set`

Run: `mammoth workflow run-summary set`. Exact input fields: `mammoth schema get workflow.run-summary.set`.

Example: `mammoth workflow run-summary set 41 --input '{"on": true}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunSummarySetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run-with-file`

Run: `mammoth workflow run-with-file`. Exact input fields: `mammoth schema get workflow.run-with-file`.

Example: `mammoth workflow run-with-file 41 101 --input '{"file_object_id": 812}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowRunWithFileResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.compare`

Run: `mammoth workflow run compare`. Exact input fields: `mammoth schema get workflow.run.compare`.

Example: `mammoth workflow run compare 41 --input '{"a": "run-1", "b": "last_week"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunCompareResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.email`

Run: `mammoth workflow run email`. Exact input fields: `mammoth schema get workflow.run.email`.

Example: `mammoth workflow run email 41 run-1 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowRunEmailResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.list`

Run: `mammoth workflow run list`. Exact input fields: `mammoth schema get workflow.run.list`.

Example: `mammoth workflow run list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.result`

Run: `mammoth workflow run result`. Exact input fields: `mammoth schema get workflow.run.result`.

Example: `mammoth workflow run result 123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunResultResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.slack`

Run: `mammoth workflow run slack`. Exact input fields: `mammoth schema get workflow.run.slack`.

Example: `mammoth workflow run slack 41 run-1 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowRunSlackResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.start`

Run: `mammoth workflow run start`. Exact input fields: `mammoth schema get workflow.run.start`.

Example: `mammoth workflow run start 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunStartResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.status`

Run: `mammoth workflow run status`. Exact input fields: `mammoth schema get workflow.run.status`.

Example: `mammoth workflow run status 123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunStatusResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.run.wait`

Run: `mammoth workflow run wait`. Exact input fields: `mammoth schema get workflow.run.wait`.

Example: `mammoth workflow run wait 123 resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunWaitResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.runnable`

Run: `mammoth workflow runnable`. Exact input fields: `mammoth schema get workflow.runnable`.

Example: `mammoth workflow runnable`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowRunnableResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.save`

Run: `mammoth workflow save`. Exact input fields: `mammoth schema get workflow.save`.

Example: `mammoth workflow save 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.save-cancel-step`

Run: `mammoth workflow save-cancel-step`. Exact input fields: `mammoth schema get workflow.save-cancel-step`.

Example: `mammoth workflow save-cancel-step 123 resource-123 456`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSaveCancelStepResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.save-undo`

Run: `mammoth workflow save-undo`. Exact input fields: `mammoth schema get workflow.save-undo`.

Example: `mammoth workflow save-undo 123 resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowSaveUndoResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `always_wait`.

Status on release: untried; no live run recorded.

### `workflow.schedule.set`

Run: `mammoth workflow schedule set`. Exact input fields: `mammoth schema get workflow.schedule.set`.

Example: `mammoth workflow schedule set 123 --input '{"frequency": "weekly", "by_week_day": ["mo"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowScheduleSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.schedule.unset`

Run: `mammoth workflow schedule unset`. Exact input fields: `mammoth schema get workflow.schedule.unset`.

Example: `mammoth workflow schedule unset 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowScheduleUnsetResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.send.run-when-clear`

Run: `mammoth workflow send run-when-clear`. Exact input fields: `mammoth schema get workflow.send.run-when-clear`.

Example: `mammoth workflow send run-when-clear 41 9`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSendRunWhenClearResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.send.run-when-set`

Run: `mammoth workflow send run-when-set`. Exact input fields: `mammoth schema get workflow.send.run-when-set`.

Example: `mammoth workflow send run-when-set 41 9 --input '{"outcome": "failed", "check_id": 9}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSendRunWhenSetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.sentence.dismiss-ask`

Run: `mammoth workflow sentence dismiss-ask`. Exact input fields: `mammoth schema get workflow.sentence.dismiss-ask`.

Example: `mammoth workflow sentence dismiss-ask 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSentenceDismissAskResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.sentence.read`

Run: `mammoth workflow sentence read`. Exact input fields: `mammoth schema get workflow.sentence.read`.

Example: `mammoth workflow sentence read 123 --input '{"text": "Quarterly revenue summary"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSentenceReadResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.slack-me`

Run: `mammoth workflow slack-me`. Exact input fields: `mammoth schema get workflow.slack-me`.

Example: `mammoth workflow slack-me 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSlackMeResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.start`

Run: `mammoth workflow start`. Exact input fields: `mammoth schema get workflow.start`.

Example: `mammoth workflow start 41 --input '{"callback_url": "https://hooks.example.com/mammoth/runs"}' --yes --reveal`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowStartResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.step-lines`

Run: `mammoth workflow step-lines`. Exact input fields: `mammoth schema get workflow.step-lines`.

Example: `mammoth workflow step-lines 123 --input '{"view_ids": [1]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowStepLinesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.swap.apply`

Run: `mammoth workflow swap apply`. Exact input fields: `mammoth schema get workflow.swap.apply`.

Example: `mammoth workflow swap apply 123 456 789`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSwapApplyResult`; mutation `reversible_pipeline`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.swap.cancel`

Run: `mammoth workflow swap cancel`. Exact input fields: `mammoth schema get workflow.swap.cancel`.

Example: `mammoth workflow swap cancel 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSwapCancelResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.swap.fit`

Run: `mammoth workflow swap fit`. Exact input fields: `mammoth schema get workflow.swap.fit`.

Example: `mammoth workflow swap fit 123 456 --input '{"dataset_ids": [1]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSwapFitResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.swap.undo`

Run: `mammoth workflow swap undo`. Exact input fields: `mammoth schema get workflow.swap.undo`.

Example: `mammoth workflow swap undo 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowSwapUndoResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.build`

Run: `mammoth workflow template build`. Exact input fields: `mammoth schema get workflow.template.build`.

Example: `mammoth workflow template build bank-reconciliation --input '{"inputs": {"main": 101}, "matches": {"main": {"amount": {"column": "Amount"}}}, "destination_name": "Bank reconciliation"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateBuildResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.fit`

Run: `mammoth workflow template fit`. Exact input fields: `mammoth schema get workflow.template.fit`.

Example: `mammoth workflow template fit bank-reconciliation --input '{"inputs": {"main": 101}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateFitResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.fits`

Run: `mammoth workflow template fits`. Exact input fields: `mammoth schema get workflow.template.fits`.

Example: `mammoth workflow template fits`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateFitsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.get`

Run: `mammoth workflow template get`. Exact input fields: `mammoth schema get workflow.template.get`.

Example: `mammoth workflow template get bank-reconciliation`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.list`

Run: `mammoth workflow template list`. Exact input fields: `mammoth schema get workflow.template.list`.

Example: `mammoth workflow template list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.preview`

Run: `mammoth workflow template preview`. Exact input fields: `mammoth schema get workflow.template.preview`.

Example: `mammoth workflow template preview bank-reconciliation --input '{"inputs": {"main": 101}, "matches": {"main": {"amount": {"column": "Amount"}}}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplatePreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.rank`

Run: `mammoth workflow template rank`. Exact input fields: `mammoth schema get workflow.template.rank`.

Example: `mammoth workflow template rank bank-reconciliation --input '{"input_key": "main", "dataset_ids": [101, 102]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateRankResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.sample-result`

Run: `mammoth workflow template sample-result`. Exact input fields: `mammoth schema get workflow.template.sample-result`.

Example: `mammoth workflow template sample-result bank-reconciliation`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateSampleResultResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.samples`

Run: `mammoth workflow template samples`. Exact input fields: `mammoth schema get workflow.template.samples`.

Example: `mammoth workflow template samples bank-reconciliation`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateSamplesResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.settings`

Run: `mammoth workflow template settings`. Exact input fields: `mammoth schema get workflow.template.settings`.

Example: `mammoth workflow template settings 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateSettingsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.settings-change`

Run: `mammoth workflow template settings-change`. Exact input fields: `mammoth schema get workflow.template.settings-change`.

Example: `mammoth workflow template settings-change 41 --input '{"index": 0, "settings": {"threshold": 10}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateSettingsChangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.share`

Run: `mammoth workflow template share`. Exact input fields: `mammoth schema get workflow.template.share`.

Example: `mammoth workflow template share 41 --input '{"name": "Payout match", "level": "project", "with_samples": false}' --yes --confirm 41`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `WorkflowTemplateShareResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.share-check`

Run: `mammoth workflow template share-check`. Exact input fields: `mammoth schema get workflow.template.share-check`.

Example: `mammoth workflow template share-check 41 --input '{"name": "Payout match"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowTemplateShareCheckResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.template.unshare`

Run: `mammoth workflow template unshare`. Exact input fields: `mammoth schema get workflow.template.unshare`.

Example: `mammoth workflow template unshare 6 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `WorkflowTemplateUnshareResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.update`

Run: `mammoth workflow update`. Exact input fields: `mammoth schema get workflow.update`.

Example: `mammoth workflow update 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowUpdateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.18 — fixture-lifecycle sweep 2026-09-19: exit 0 on release with CLI 2.0.18. Updated notes field; response reflects change and bumped updated_at. Single invocation only.

### `workflow.values`

Run: `mammoth workflow values`. Exact input fields: `mammoth schema get workflow.values`.

Example: `mammoth workflow values 123 456 --input '{"column": "Status", "text": "Quarterly revenue summary"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowValuesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.verify-callback`

Run: `mammoth workflow verify-callback`. Exact input fields: `mammoth schema get workflow.verify-callback`.

Example: `mammoth workflow verify-callback --input '{"header": "t=1731230000,v1=ab12", "body_file": "./callback.json", "secret_file": "./callback-secret.txt"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowVerifyCallbackResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.version.diff`

Run: `mammoth workflow version diff`. Exact input fields: `mammoth schema get workflow.version.diff`.

Example: `mammoth workflow version diff 41 --input '{"from_version": 3, "to_version": 5}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowVersionDiffResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.version.list`

Run: `mammoth workflow version list`. Exact input fields: `mammoth schema get workflow.version.list`.

Example: `mammoth workflow version list 41`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowVersionListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.version.rename`

Run: `mammoth workflow version rename`. Exact input fields: `mammoth schema get workflow.version.rename`.

Example: `mammoth workflow version rename 41 --input '{"number": 5, "name": "Before the region split"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowVersionRenameResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.version.restore`

Run: `mammoth workflow version restore`. Exact input fields: `mammoth schema get workflow.version.restore`.

Example: `mammoth workflow version restore 41 --input '{"number": 3}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowVersionRestoreResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `workflow.workspace-datasets`

Run: `mammoth workflow workspace-datasets`. Exact input fields: `mammoth schema get workflow.workspace-datasets`.

Example: `mammoth workflow workspace-datasets`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowWorkspaceDatasetsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: l, i, s, t, [, 6, ]. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workflow.workspace-exports`

Run: `mammoth workflow workspace-exports`. Exact input fields: `mammoth schema get workflow.workspace-exports`.

Example: `mammoth workflow workspace-exports`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowWorkspaceExportsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: l, i, s, t, [, 0, ]. Single read only; no fixture variants, error envelopes, or write paths assessed.

### `workflow.workspace-sources`

Run: `mammoth workflow workspace-sources`. Exact input fields: `mammoth schema get workflow.workspace-sources`.

Example: `mammoth workflow workspace-sources`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `WorkflowWorkspaceSourcesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: ran once on CLI 2.0.11 — Read-only sweep 2026-09-18: exit 0 on release with CLI 2.0.11; result keys: l, i, s, t, [, 0, ]. Single read only; no fixture variants, error envelopes, or write paths assessed.
