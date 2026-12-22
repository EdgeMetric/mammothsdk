#!/usr/bin/env python3
"""Load the reviewed SDK-symbol -> command catalog and CLI-only command specs.

The catalog source (``spec/manifests/sdk-catalog.source.yaml``) is a committed,
primary-reviewed build input. A few catalog command ids are normalized to the
canonical CLI scheme used across the manifests.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

SPEC = Path(__file__).resolve().parent.parent / "spec"
CATALOG_SOURCE = SPEC / "manifests" / "sdk-catalog.source.yaml"

# Normalize catalog command ids to the canonical CLI scheme.
CATALOG_COMMAND_REMAP = {
    "project.browse": "browse.project",
    # ``dataset file-settings`` is both a leaf and the parent of ``... get``'s
    # sibling verbs (``update``/``undo``); Click then reads the leaf's required
    # dataset-id positional as a (missing) subcommand name, so the command was
    # uninvokable. Move the read leaf to an unambiguous ``dataset file-settings
    # get DATASET_ID`` so ``file-settings`` is a pure group. Remapping the SDK
    # method's canonical command here keeps the real ``get_file_settings`` symbol
    # bound to the new id (the operation map is updated in lockstep), so no
    # fabricated symbol or duplicate command is emitted.
    "dataset.file-settings": "dataset.file-settings.get",
}

# Underlying OpenAPI operation(s) and HTTP method for SDK-convenience commands
# that do not map 1:1 to a single operation (they share an operation).
EXTRA_OP_HINTS: dict[str, dict[str, Any]] = {
    # Server master only (master-20261021): not in the production snapshot yet.
    "dashboard.figure.drill": {"operation_ids": ["FigureDrill"], "method": "POST"},
    "dashboard.published.drill": {"operation_ids": ["FigureDrillByUrl"], "method": "POST"},
    "dashboard.figure.rows": {"operation_ids": ["FigureRows"], "method": "POST"},
    "dashboard.published.rows": {"operation_ids": ["FigureRowsByUrl"], "method": "POST"},
    "dashboard.figure.recipe": {"operation_ids": ["FigureRecipe"], "method": "POST"},
    "dashboard.chart-type.list": {"operation_ids": ["ListWorkspaceChartTypes"], "method": "GET"},
    "dashboard.chart-type.create": {
        "operation_ids": ["CreateWorkspaceChartType"],
        "method": "POST",
    },
    "dashboard.chart-type.delete": {
        "operation_ids": ["DeleteWorkspaceChartType"],
        "method": "DELETE",
    },
    "automation.folders": {"operation_ids": ["GetWatchedFolders"], "method": "GET"},
    "automation.runs": {"operation_ids": ["GetAutomationRuns"], "method": "GET"},
    "automation.route.preview": {"operation_ids": ["PreviewRoutes"], "method": "POST"},
    "automation.route.order": {"operation_ids": ["SetRouteOrder"], "method": "PUT"},
    "automation.run-file.add-anyway": {"operation_ids": ["AddRunFileAnyway"], "method": "POST"},
    "connector.draft.list": {"operation_ids": ["ListConnectorDrafts"], "method": "GET"},
    "connector.draft.create": {"operation_ids": ["CreateConnectorDraft"], "method": "POST"},
    "connector.draft.known-sources": {
        "operation_ids": ["ListConnectorKnownSources"],
        "method": "GET",
    },
    "connector.connection.tables": {"operation_ids": ["ListConnectionTables"], "method": "GET"},
    "connector.draft.get": {"operation_ids": ["GetConnectorDraft"], "method": "GET"},
    "connector.draft.update": {"operation_ids": ["PatchConnectorDraft"], "method": "PATCH"},
    "connector.draft.discard": {"operation_ids": ["DiscardConnectorDraft"], "method": "DELETE"},
    "connector.draft.browse": {
        "operation_ids": ["BrowseConnectorDraftFolderConnectorDrafts"],
        "method": "GET",
    },
    "connector.draft.fill": {"operation_ids": ["FillConnectorDraftGap"], "method": "POST"},
    "connector.draft.open": {"operation_ids": ["OpenConnectorDraftEntry"], "method": "POST"},
    "connector.draft.read-tables": {
        "operation_ids": ["ReadConnectorDraftTables"],
        "method": "POST",
    },
    "connector.draft.sample": {
        "operation_ids": ["ShapeConnectorDraftFromSample"],
        "method": "POST",
    },
    "connector.draft.save": {"operation_ids": ["StartConnectorDraftSave"], "method": "POST"},
    "connector.draft.source.list": {
        "operation_ids": ["ListConnectorDraftSources"],
        "method": "GET",
    },
    "connector.draft.source.join-candidates": {
        "operation_ids": ["ListConnectorDraftJoinCandidates"],
        "method": "GET",
    },
    "connector.draft.source.preview": {
        "operation_ids": ["PreviewConnectorDraftSource"],
        "method": "POST",
    },
    "dashboard.context.extract": {"operation_ids": ["ExtractContext"], "method": "POST"},
    "dashboard.exemplar.extract": {"operation_ids": ["ExtractExemplar"], "method": "POST"},
    "dashboard.swap-data": {"operation_ids": ["SwapDashboardData"], "method": "POST"},
    "dashboard.templates.pending": {
        "operation_ids": ["DashboardV3TakePendingTemplate"],
        "method": "POST",
    },
    "dashboard.templates.use": {"operation_ids": ["UseTemplate"], "method": "POST"},
    "dashboard.assess-twb": {"operation_ids": ["AssessTwb"], "method": "POST"},
    "dashboard.assess-pbix": {"operation_ids": ["AssessPbix"], "method": "POST"},
    "dashboard.import-workbook": {"operation_ids": ["ImportWorkbookDataset"], "method": "POST"},
    "agent.action.delete": {"operation_ids": ["DeleteAgentSessionAction"], "method": "DELETE"},
    "agent.run.extend": {"operation_ids": ["ExtendAgentRun"], "method": "POST"},
    "agent.run.instance.list": {"operation_ids": ["ListAgentRunInstances"], "method": "GET"},
    "agent.run.instance.messages": {
        "operation_ids": ["ListAgentInstanceMessages"],
        "method": "GET",
    },
    "agent.run.instance.transcript": {
        "operation_ids": ["GetAgentInstanceTranscript"],
        "method": "GET",
    },
    "agent.run.retry": {"operation_ids": ["RetryAgentRun"], "method": "POST"},
    "agent.run.units.list": {"operation_ids": ["ListAgentRunUnits"], "method": "GET"},
    "agent.message.set-request-kind": {
        "operation_ids": ["CorrectAgentRequestKind"],
        "method": "PATCH",
    },
    "agent.plan.edit-proposal": {"operation_ids": ["EditAgentPlanProposal"], "method": "PATCH"},
    "agent.run.pause": {"operation_ids": ["PauseAgentRun"], "method": "POST"},
    "agent.run.resume": {"operation_ids": ["ResumeAgentRun"], "method": "POST"},
    "agent.run.stop": {"operation_ids": ["StopAgentRun"], "method": "POST"},
    "agent.run.units.set": {"operation_ids": ["RegisterAgentRunUnits"], "method": "POST"},
    "agent.turn.cancel": {"operation_ids": ["CancelAgentTurn"], "method": "POST"},
    "ai.retention.condition": {"operation_ids": ["RetentionCondition"], "method": "POST"},
    "batch.create-spec": {"operation_ids": ["CreateBatch"], "method": "POST"},
    "billing.stripe.resume": {"operation_ids": ["ResumeWorkspaceSubscription"], "method": "POST"},
    "billing.stripe.recheck-limits": {
        "operation_ids": ["RecheckWorkspaceLimits"],
        "method": "POST",
    },
    "billing.stripe.storage.set": {
        "operation_ids": ["UpdateSubscriptionStorage"],
        "method": "POST",
    },
    "auth.connected-apps.list": {"operation_ids": ["ListConnectedApps"], "method": "GET"},
    "auth.connected-apps.revoke": {"operation_ids": ["RevokeConnectedApp"], "method": "DELETE"},
    "workspace.current": {"operation_ids": ["GetCurrentWorkspace"], "method": "GET"},
    "workspace.oauth-client.list": {"operation_ids": ["ListOauthClients"], "method": "GET"},
    "workspace.oauth-client.create": {"operation_ids": ["CreateOauthClient"], "method": "POST"},
    "workspace.oauth-client.delete": {"operation_ids": ["DeleteOauthClient"], "method": "DELETE"},
    "workspace.oauth-client.revoke-grant": {
        "operation_ids": ["RevokeOauthGrant"],
        "method": "DELETE",
    },
    "dashboard.archive": {"operation_ids": ["ArchiveDashboard"], "method": "POST"},
    "dashboard.create-blank": {"operation_ids": ["CreateBlankDashboard"], "method": "POST"},
    "dashboard.pages.add": {"operation_ids": ["AddPages"], "method": "POST"},
    "dashboard.figure.add": {"operation_ids": ["AppendFigure"], "method": "POST"},
    "collection.list": {"operation_ids": ["ListCollections"], "method": "GET"},
    "collection.get": {"operation_ids": ["GetCollection"], "method": "GET"},
    "collection.get-by-url": {"operation_ids": ["GetCollectionByUrl"], "method": "GET"},
    "collection.create": {"operation_ids": ["CreateCollection"], "method": "POST"},
    "collection.update": {"operation_ids": ["UpdateCollection"], "method": "PATCH"},
    "collection.delete": {"operation_ids": ["DeleteCollection"], "method": "DELETE"},
    "collection.dashboards.add": {"operation_ids": ["AddDashboards"], "method": "POST"},
    "collection.dashboards.remove": {"operation_ids": ["RemoveDashboard"], "method": "DELETE"},
    "collection.share": {"operation_ids": ["ShareCollection"], "method": "POST"},
    "collection.members.remove": {"operation_ids": ["RemoveMember"], "method": "DELETE"},
    "collection.for-dashboard": {"operation_ids": ["CollectionsForDashboard"], "method": "GET"},
    "collection.activity": {"operation_ids": ["CollectionActivity"], "method": "GET"},
    "collection.pipeline-changes": {"operation_ids": ["PipelineChanges"], "method": "GET"},
    "collection.files.upload": {"operation_ids": ["UploadFile"], "method": "POST"},
    "collection.active-job": {"operation_ids": ["ActiveJob"], "method": "GET"},
    "collection.job": {"operation_ids": ["GetRefreshJob"], "method": "GET"},
    "dashboard.attachment-create": {"operation_ids": ["CreateAttachment"], "method": "POST"},
    "dashboard.engagement.get": {"operation_ids": ["GetDashboardEngagement"], "method": "GET"},
    "dashboard.engagement.person": {
        "operation_ids": ["GetDashboardEngagementPerson"],
        "method": "GET",
    },
    "dashboard.engagement.remind": {
        "operation_ids": ["PostDashboardEngagementRemind"],
        "method": "POST",
    },
    "dashboard.own-data.status": {"operation_ids": ["GetOwnData"], "method": "GET"},
    "dashboard.own-data.start": {"operation_ids": ["StartOwnData"], "method": "POST"},
    "dashboard.own-data.preview": {"operation_ids": ["PreviewOwnData"], "method": "GET"},
    "dashboard.own-data.accept": {"operation_ids": ["AcceptOwnData"], "method": "POST"},
    "dashboard.own-data.dismiss": {"operation_ids": ["DismissOwnData"], "method": "POST"},
    "dashboard.template.thumbnail.set": {
        "operation_ids": ["DashboardV3PutTemplateThumbnail"],
        "method": "POST",
    },
    "dashboard.template.thumbnail.clear": {
        "operation_ids": ["DashboardV3DeleteTemplateThumbnail"],
        "method": "DELETE",
    },
    "dashboard.audience.digest.set": {"operation_ids": ["SetAudienceDigest"], "method": "POST"},
    "dashboard.context.apply": {"operation_ids": ["ApplyContextReview"], "method": "POST"},
    "dataset.broken-rows.resolve": {"operation_ids": ["PatchUnstructuredRows"], "method": "DELETE"},
    "project.ensure": {"operation_ids": ["GetProject", "CreateProject"], "method": "POST"},
    "project.memory.add": {"operation_ids": ["UpdateProject"], "method": "POST"},
    "project.memory.remove": {"operation_ids": ["UpdateProject"], "method": "POST"},
    "project.resource-dependencies.update": {"operation_ids": ["BulkModify"], "method": "POST"},
    "project.copy": {"operation_ids": ["CopyProject"], "method": "POST"},
    "support.plan.unarchive": {"operation_ids": ["UnarchivePlan"], "method": "POST"},
    "support.plan.storage-option.create": {
        "operation_ids": ["CreateStorageOption"],
        "method": "POST",
    },
    "support.plan.storage-option.update": {
        "operation_ids": ["UpdateStorageOption"],
        "method": "POST",
    },
    "support.plan.storage-option.archive": {
        "operation_ids": ["ArchiveStorageOption"],
        "method": "POST",
    },
    "support.template.edit": {"operation_ids": ["DashboardV3AdminEditRow"], "method": "POST"},
    "support.template.publish": {"operation_ids": ["DashboardV3AdminPublish"], "method": "POST"},
    "support.template.unpublish": {
        "operation_ids": ["DashboardV3AdminUnpublish"],
        "method": "POST",
    },
    "support.template.retire": {"operation_ids": ["DashboardV3AdminRetire"], "method": "POST"},
    "support.template.import": {
        "operation_ids": ["DashboardV3AdminImportBundle"],
        "method": "POST",
    },
    "support.template.thumbnail.set": {
        "operation_ids": ["DashboardV3AdminPutThumbnail"],
        "method": "POST",
    },
    "support.template.thumbnail.clear": {
        "operation_ids": ["DashboardV3AdminDeleteThumbnail"],
        "method": "POST",
    },
    "support.template.discard": {
        "operation_ids": ["DashboardV3AdminDiscardImport"],
        "method": "DELETE",
    },
    "view.export.azure-blob": {"operation_ids": ["AddExport"], "method": "POST"},
    "view.exportable-config.apply": {"operation_ids": ["ApplyExportableConfig"], "method": "POST"},
    "view.optimize": {"operation_ids": ["OptimizePipeline"], "method": "POST"},
    "view.explore-panel.set": {"operation_ids": ["Patch"], "method": "POST"},
    "view.explore-panel.export-image": {"operation_ids": ["RenderFigureSvg"], "method": "POST"},
    "workspace.invite.delete": {"operation_ids": ["UpdateUserToWorkspace"], "method": "DELETE"},
    "workspace.invite.resend": {"operation_ids": ["UpdateUserToWorkspace"], "method": "POST"},
    "workspace.invite.revoke": {"operation_ids": ["UpdateUserToWorkspace"], "method": "DELETE"},
    "workspace.invite.update-role": {"operation_ids": ["UpdateUserToWorkspace"], "method": "POST"},
    **{
        f"view.export.{name}": {"operation_ids": ["AddExport"], "method": "POST"}
        for name in (
            "azure-blob bigquery dataset elasticsearch email ftp managed-s3 live-link mssql mysql "
            "onedrive postgres powerbi redshift rest sftp sharepoint tableau"
        ).split()
    },
    # All typed transforms add one pipeline task.
    **{
        f"view.transform.{name}": {"operation_ids": ["AddTask"], "method": "POST"}
        for name in (
            "add-column delete-columns copy-columns combine-columns convert-type filter "
            "set-values math small-large text replace bulk-replace split substring "
            "extract-date date-diff increment-date fill-missing limit-rows discard-duplicates "
            "repeat-rows "
            "unnest pivot window crosstab join lookup json-extract ai generate-sql add-sql"
        ).split()
    },
    # Draft verbs execute one draft-mode command endpoint.
    **{
        f"view.draft.{name}": {"operation_ids": ["ExecutePipelineDraftCommand"], "method": "POST"}
        for name in ("enter submit discard status auto-run").split()
    },
    "view.export.csv": {"operation_ids": ["AddExport"], "method": "POST"},
    "view.export.download": {"operation_ids": ["AddExport"], "method": "POST"},
    "view.pipeline.wait": {"operation_ids": [], "method": "GET"},
    "job.wait": {"operation_ids": ["GetJob"], "method": "GET"},
    "job.wait-many": {"operation_ids": ["GetJobs"], "method": "GET"},
    "dataset.rename": {"operation_ids": ["UpdateDataset"], "method": "PATCH"},
    "file.extract-sheets": {"operation_ids": ["UpdateFileConfigs"], "method": "PATCH"},
    "file.set-password": {"operation_ids": ["UpdateFileConfigs"], "method": "PATCH"},
    "file.upload-folder": {"operation_ids": ["CreateFileDataset"], "method": "POST"},
    "file.multi-sheet-preview": {
        "operation_ids": ["PreviewMultiSheetInterpretation"],
        "method": "POST",
    },
    "file.multi-sheet-extract": {
        "operation_ids": ["CreateDatasetsFromMultiSheetFile"],
        "method": "POST",
    },
    "workflow.save": {"operation_ids": ["SaveWorkflow"], "method": "POST"},
    "workflow.archive": {"operation_ids": ["SetArchived"], "method": "PUT"},
    "workflow.attach-dataset": {"operation_ids": ["AttachDataset"], "method": "POST"},
    "workflow.resolve-held": {"operation_ids": ["ResolveHeldChange"], "method": "POST"},
    "folder.root": {"operation_ids": ["ListFolders"], "method": "GET"},
    "project.get": {"operation_ids": [], "method": "GET"},
    "workspace.user.get": {"operation_ids": [], "method": "GET"},
    "dashboard.tags.list": {"operation_ids": ["ListDashboardTags"], "method": "GET"},
    "dashboard.tags.rename": {"operation_ids": ["RenameDashboardTag"], "method": "PATCH"},
    "dashboard.tags.set": {"operation_ids": ["SetDashboardTags"], "method": "PUT"},
    "dashboard.tags.delete": {"operation_ids": ["DeleteDashboardTag"], "method": "DELETE"},
    "dashboard.tags.merge": {"operation_ids": ["MergeDashboardTags"], "method": "POST"},
    # Server release only (mvc-service #7166, #7169): not in any pinned snapshot yet.
    "dataset.from-url.preview": {"operation_ids": ["PreviewLinkFile"], "method": "POST"},
    "dataset.from-url.follow": {"operation_ids": ["UpdateDataset"], "method": "PATCH"},
    "dataset.update-method.get": {"operation_ids": ["GetDataset"], "method": "GET"},
    "dataset.update-method.set": {"operation_ids": ["UpdateDataset"], "method": "PATCH"},
    "dataset.from-url.links": {"operation_ids": ["GetProjectLinks"], "method": "GET"},
    # mvc-service #7302: on origin/release, in no pinned snapshot yet.
    "connector.draft.spec.get": {"operation_ids": [], "method": "GET"},
    "connector.version.spec.get": {"operation_ids": [], "method": "GET"},
    # Branch out to a view (mammothsdk#452): mvc-service #7701, not merged yet.
    "view.export.branch-view": {"operation_ids": ["AddExport"], "method": "POST"},
    "view.export.branch-view-update": {"operation_ids": ["EditExport"], "method": "PATCH"},
    "view.export.branch-view-preview": {"operation_ids": [], "method": "POST"},
    "view.source.get": {"operation_ids": [], "method": "GET"},
    "view.source.unlink": {"operation_ids": [], "method": "DELETE"},
    # Connector versions (mammothsdk#464, mvc-service #8250): on release, in no pin yet.
    "connector.version.list": {"operation_ids": [], "method": "GET"},
    "connector.version.by-code": {"operation_ids": [], "method": "GET"},
    "connector.version.delete": {"operation_ids": [], "method": "DELETE"},
    # The Today page read: on mvc-service master and release, in no pinned snapshot yet.
    "agent.access.today": {"operation_ids": [], "method": "GET"},
    # Apps builder routes: on the mvc-service PRD-4183..4191 branches, in no pin yet.
    "app.create": {"operation_ids": [], "method": "POST"},
    "app.list": {"operation_ids": [], "method": "GET"},
    "app.get": {"operation_ids": [], "method": "GET"},
    "app.rename": {"operation_ids": [], "method": "PATCH"},
    "app.delete": {"operation_ids": [], "method": "DELETE"},
    "app.push": {"operation_ids": [], "method": "POST"},
    "app.pull": {"operation_ids": [], "method": "GET"},
    "app.publish": {"operation_ids": [], "method": "POST"},
    "app.unpublish": {"operation_ids": [], "method": "DELETE"},
    "app.members.list": {"operation_ids": [], "method": "GET"},
    "app.members.add": {"operation_ids": [], "method": "POST"},
    "app.members.remove": {"operation_ids": [], "method": "DELETE"},
    "app.open": {"operation_ids": [], "method": "GET"},
    "app.build": {"operation_ids": [], "method": "POST"},
    "app.templates.list": {"operation_ids": [], "method": "GET"},
    "app.templates.use": {"operation_ids": [], "method": "POST"},
    "app.env.list": {"operation_ids": [], "method": "GET"},
    "app.env.set": {"operation_ids": [], "method": "PUT"},
    "app.env.unset": {"operation_ids": [], "method": "DELETE"},
    "app.row-rules.get": {"operation_ids": [], "method": "GET"},
    "app.row-rules.set": {"operation_ids": [], "method": "PUT"},
    "app.stop": {"operation_ids": [], "method": "POST"},
    "app.resume": {"operation_ids": [], "method": "DELETE"},
    "app.embed-keys.list": {"operation_ids": [], "method": "GET"},
    "app.embed-keys.create": {"operation_ids": [], "method": "POST"},
    "app.embed-keys.revoke": {"operation_ids": [], "method": "DELETE"},
    "app.embed-session.create": {"operation_ids": [], "method": "POST"},
    "app.templates.save": {"operation_ids": [], "method": "POST"},
    "app.versions.files": {"operation_ids": [], "method": "GET"},
    # Room topics (A1184) and house rules (#514): on mvc-service master, in no pin yet.
    "topic.list": {"operation_ids": [], "method": "GET"},
    "topic.get": {"operation_ids": [], "method": "GET"},
    "topic.create": {"operation_ids": [], "method": "POST"},
    "topic.update": {"operation_ids": [], "method": "PUT"},
    "topic.delete": {"operation_ids": [], "method": "DELETE"},
    "topic.tables": {"operation_ids": [], "method": "GET"},
    "topic.add-table": {"operation_ids": [], "method": "PUT"},
    "topic.remove-table": {"operation_ids": [], "method": "PUT"},
    "topic.confirm": {"operation_ids": [], "method": "POST"},
    "topic.add-board": {"operation_ids": [], "method": "POST"},
    "topic.remove-board": {"operation_ids": [], "method": "DELETE"},
    "topic.room.add": {"operation_ids": [], "method": "PUT"},
    "topic.room.remove": {"operation_ids": [], "method": "DELETE"},
    "topic.room.list": {"operation_ids": [], "method": "GET"},
    "room.rules.list": {"operation_ids": [], "method": "GET"},
    "room.rules.add": {"operation_ids": [], "method": "POST"},
    "room.rules.set": {"operation_ids": [], "method": "PUT"},
    # mvc-service #7203.
    "dataset.download": {"operation_ids": ["CreateDownload"], "method": "POST"},
    "dataset.download-plan": {"operation_ids": ["PlanDownload"], "method": "POST"},
    # The project workflow-template catalog: on origin/release, in no pinned snapshot yet.
    "workflow.template.list": {"operation_ids": ["ListCatalog"], "method": "GET"},
    "workflow.template.get": {"operation_ids": ["GetCatalogTemplate"], "method": "GET"},
    "workflow.template.sample-result": {
        "operation_ids": ["GetCatalogSampleResult"],
        "method": "GET",
    },
    "workflow.template.rank": {"operation_ids": ["RankCatalogTables"], "method": "POST"},
    "workflow.template.fit": {"operation_ids": ["FitCatalogTemplate"], "method": "POST"},
    "workflow.template.preview": {"operation_ids": ["PreviewCatalogTemplate"], "method": "POST"},
    "workflow.template.samples": {"operation_ids": ["ImportCatalogSamples"], "method": "POST"},
    "workflow.template.build": {"operation_ids": ["BuildCatalogTemplate"], "method": "POST"},
    # Workflow automation (triggers, describe, editing): on origin/master, not in the prod pin.
    "workflow.template.fits": {"operation_ids": ["FitsCatalogTemplates"], "method": "POST"},
    "workflow.page.start": {"operation_ids": ["StartWorkflowPage"], "method": "POST"},
    # Run now: mvc-service feat/workflow-run-route, in no pinned snapshot yet.
    "workflow.run.start": {"operation_ids": [], "method": "POST"},
    "workflow.run.wait": {"operation_ids": ["GetWorkflowRuns"], "method": "GET"},
    "workflow.run.list": {"operation_ids": ["GetWorkflowRuns"], "method": "GET"},
    # The Workflows API: on origin/release and master, in no pinned snapshot yet.
    "workflow.runnable": {"operation_ids": ["ListRunnableWorkflows"], "method": "GET"},
    "workflow.run.status": {"operation_ids": ["GetWorkflowRunStatus"], "method": "GET"},
    "workflow.run.result": {"operation_ids": ["GetWorkflowRunResult"], "method": "GET"},
    "workflow.schedule.set": {"operation_ids": ["PutWorkflowSchedule"], "method": "PUT"},
    "workflow.after.set": {"operation_ids": ["PutWorkflowAfter"], "method": "PUT"},
    "workflow.after.loops": {"operation_ids": ["GetWorkflowAfterLoops"], "method": "GET"},
    "workflow.link.create": {"operation_ids": ["PostWorkflowLink"], "method": "POST"},
    "workflow.link.remove": {"operation_ids": ["DeleteWorkflowLink"], "method": "DELETE"},
    # PRD-3685: mvc-service #7977 (clock and "after" removal), on origin/release for the rest.
    "workflow.link.fire": {"operation_ids": ["PostWorkflowLinkCall"], "method": "POST"},
    "workflow.schedule.unset": {"operation_ids": ["DeleteWorkflowSchedule"], "method": "DELETE"},
    "workflow.after.unset": {"operation_ids": ["DeleteWorkflowAfter"], "method": "DELETE"},
    "annotation.access": {"operation_ids": ["CommentAccess"], "method": "GET"},
    "annotation.comment.edit": {"operation_ids": ["EditComment"], "method": "PATCH"},
    "annotation.comment.delete": {
        "operation_ids": ["WorkflowAnnotationDeleteComment"],
        "method": "DELETE",
    },
    "workflow.describe.start": {"operation_ids": ["DescribeWorkflow"], "method": "POST"},
    "workflow.describe.get": {"operation_ids": ["DescribedWorkflow"], "method": "GET"},
    "workflow.describe.wait": {"operation_ids": ["DescribedWorkflow"], "method": "GET"},
    "workflow.describe.check": {"operation_ids": ["CheckDescribedSpec"], "method": "POST"},
    "workflow.describe.build": {"operation_ids": ["BuildDescribedWorkflow"], "method": "POST"},
    "workflow.describe.sample": {"operation_ids": ["KeepDescribeSample"], "method": "POST"},
    "workflow.describe.fed-by": {"operation_ids": ["WorkflowFeedingBoard"], "method": "GET"},
    "workflow.step-lines": {"operation_ids": ["GetWorkflowStepLines"], "method": "GET"},
    "workflow.repeat-counts": {"operation_ids": ["GetWorkflowRepeatCounts"], "method": "GET"},
    "workflow.before-after": {"operation_ids": ["WorkflowBeforeAfter"], "method": "GET"},
    "workflow.values": {"operation_ids": ["ViewColumnValues"], "method": "GET"},
    "workflow.held.check": {"operation_ids": ["CheckHeldChanges"], "method": "POST"},
    # Server release (apiv2/webhooks/controller.py, PRD-3319): the log of pushes a webhook took
    # or turned away.
    "webhook.deliveries": {"operation_ids": ["GetWebhookDeliveries"], "method": "GET"},
    "workflow.sentence.read": {"operation_ids": ["ReadSentence"], "method": "POST"},
    "workflow.sentence.dismiss-ask": {"operation_ids": ["DismissSentenceAsk"], "method": "DELETE"},
    "workflow.swap.fit": {"operation_ids": ["WorkflowSwapFit"], "method": "POST"},
    "workflow.swap.apply": {"operation_ids": ["SwapTable"], "method": "POST"},
    "workflow.swap.cancel": {"operation_ids": ["CancelSwap"], "method": "DELETE"},
    "workflow.swap.undo": {"operation_ids": ["UndoSwap"], "method": "POST"},
}

# CLI-only commands: no OpenAPI operation and no Mammoth transport. They are
# handled locally (auth, config, context, diagnostics, discovery, skill).
CLI_ONLY_COMMANDS: dict[str, dict[str, Any]] = {
    "auth.login": {
        "sdk_symbol": "mammoth_cli.context.auth.login",
        "mutation_class": "benign_mutation",
        "agent_example": "mammoth auth login --input creds.json --output json --no-input",
        "live_exemption_reason": "Local credential storage; no mutating server call.",
    },
    "auth.logout": {
        "sdk_symbol": "mammoth_cli.context.auth.logout",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local credential removal.",
    },
    "auth.switch": {
        "sdk_symbol": "mammoth_cli.context.auth.switch",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": (
            "Needs a server with the refresh-grant workspace switch; local credential write."
        ),
    },
    "auth.status": {
        "sdk_symbol": "mammoth_cli.context.auth.status",
        "mutation_class": "read",
        "live_exemption_reason": "Local credential status.",
    },
    "config.get": {
        "sdk_symbol": "mammoth_cli.context.config.get",
        "mutation_class": "read",
        "live_exemption_reason": "Local configuration read.",
    },
    "config.set": {
        "sdk_symbol": "mammoth_cli.context.config.set",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local configuration write.",
    },
    "config.list": {
        "sdk_symbol": "mammoth_cli.context.config.list",
        "mutation_class": "read",
        "live_exemption_reason": "Local configuration read.",
        "pagination_policy": "none",
    },
    "config.path": {
        "sdk_symbol": "mammoth_cli.context.config.path",
        "mutation_class": "read",
        "live_exemption_reason": "Local configuration path.",
    },
    "context.show": {
        "sdk_symbol": "mammoth_cli.context.show",
        "mutation_class": "read",
        "live_exemption_reason": "Local context read.",
    },
    "context.project.status": {
        "sdk_symbol": "mammoth_cli.context.project.status",
        "mutation_class": "read",
        "live_exemption_reason": "Local project context read.",
    },
    "context.project.use": {
        "sdk_symbol": "mammoth_cli.context.project.use",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local project context write.",
    },
    "context.project.clear": {
        "sdk_symbol": "mammoth_cli.context.project.clear",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local project context clear.",
    },
    "doctor": {
        "sdk_symbol": "mammoth_cli.commands.doctor.run",
        "mutation_class": "read",
        "live_exemption_reason": "Diagnostic; safe read-only checks.",
    },
    "upgrade": {
        "sdk_symbol": "mammoth_cli.commands.upgrade.run",
        "mutation_class": "external_effect",
        "confirmation": "prompt_or_yes",
        "live_exemption_reason": "Local package upgrade; no Mammoth server call.",
    },
    "capability.list": {
        "sdk_symbol": "mammoth_cli.commands.capability.list_",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest read.",
        "pagination_policy": "none",
    },
    "capability.get": {
        "sdk_symbol": "mammoth_cli.commands.capability.get",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest read.",
    },
    "capability.find": {
        "sdk_symbol": "mammoth_cli.commands.capability.find_capabilities",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest search.",
        "pagination_policy": "offset",
    },
    "schema.list": {
        "sdk_symbol": "mammoth_cli.commands.schema.list_",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest read.",
        "pagination_policy": "none",
    },
    "schema.get": {
        "sdk_symbol": "mammoth_cli.commands.schema.get",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest read.",
    },
    "schema.find": {
        "sdk_symbol": "mammoth_cli.commands.schema.find",
        "mutation_class": "read",
        "live_exemption_reason": "Local manifest search.",
    },
    "completion.install": {
        "sdk_symbol": "mammoth_cli.commands.completion.install",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local shell completion install.",
    },
    "completion.show": {
        "sdk_symbol": "mammoth_cli.commands.completion.show",
        "mutation_class": "read",
        "live_exemption_reason": "Local shell completion output.",
    },
    "skill.install": {
        "sdk_symbol": "mammoth_cli.skills.installer.install",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local agent-skill install.",
    },
    "skill.list": {
        "sdk_symbol": "mammoth_cli.skills.installer.list_",
        "mutation_class": "read",
        "live_exemption_reason": "Local agent-skill list.",
        "pagination_policy": "none",
    },
    "skill.path": {
        "sdk_symbol": "mammoth_cli.skills.installer.path",
        "mutation_class": "read",
        "live_exemption_reason": "Local agent-skill path.",
    },
    "skill.update": {
        "sdk_symbol": "mammoth_cli.skills.installer.update",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local agent-skill update.",
    },
    "skill.uninstall": {
        "sdk_symbol": "mammoth_cli.skills.installer.uninstall",
        "mutation_class": "benign_mutation",
        "live_exemption_reason": "Local agent-skill uninstall.",
    },
    "version": {
        "sdk_symbol": "mammoth_cli.commands.meta.version",
        "mutation_class": "read",
        "live_exemption_reason": "Local version output.",
    },
}


def load_sdk_catalog() -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(CATALOG_SOURCE.read_text(encoding="utf-8"))
    catalog: dict[str, dict[str, Any]] = {}
    for record in data.get("sdk_methods", []):
        record = dict(record)
        for key in ("canonical_command", "alias_of"):
            value = record.get(key)
            if value in CATALOG_COMMAND_REMAP:
                record[key] = CATALOG_COMMAND_REMAP[value]
        catalog[record["sdk_symbol"]] = record
    return catalog


if __name__ == "__main__":
    cat = load_sdk_catalog()
    print("catalog rows:", len(cat))
    print("extra op hints:", len(EXTRA_OP_HINTS))
    print("cli-only commands:", len(CLI_ONLY_COMMANDS))
