# ruff: noqa: F401, I001
"""Generated public dashboard API wrappers. Do not edit by hand."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from mammoth.models.dashboard_generated import (
    AddPagesParams,
    AddPagesResponse,
    AddPagesSpec,
    AddTextBlockParams,
    AddTextBlockResponse,
    AddTextBlockSpec,
    AdhocQueryParams,
    AdhocQueryResponse,
    AdhocQuerySpec,
    AppendFigureParams,
    AppendFigureResponse,
    AppendFigureSpec,
    ApplyContextReviewParams,
    ApplyContextReviewSpec,
    ApplyTemplateParams,
    ApplyTemplateSpec,
    ArrangeStartScreenParams,
    ArrangeStartScreenSpec,
    AskParams,
    AttachmentAction,
    AttachmentCard,
    AttachmentColour,
    AttachmentIntentForm,
    AttachmentJob,
    AttachmentResponse,
    AttachmentSignals,
    AudienceAnonymous,
    AudienceCountries,
    AudienceCountry,
    AudienceDailyPoint,
    AudienceDevices,
    AudienceNeverOpened,
    AudiencePage,
    AudiencePrevTotals,
    AudienceResponse,
    AudienceSummaryItem,
    AudienceSummaryResponse,
    AudienceTile,
    AudienceTotals,
    AudienceViewer,
    AudienceViewport,
    BoardPreviewOut,
    BoardStatusModel,
    BriefAsk,
    BulkReplaceDynamicValueParam,
    BulkReplaceGroupParam,
    BulkReplaceMatchesPageParam,
    BulkReplaceOperationParam,
    BulkWidgetDataParams,
    BulkWidgetDataSpec,
    CanvasMeta,
    CanvasResponse,
    CardPick,
    ChangeAudienceParams,
    ChangeAudienceSpec,
    ChartTypeItem,
    ChartTypeListResponse,
    ChartTypeNeed,
    ChartTypeParams,
    ChartTypeSpec,
    ChatAttachmentResponse,
    ChatEditParams,
    ChatEditSpec,
    ChatRevision,
    ColumnRoster,
    CommentParams,
    CommentSpec,
    ComparePick,
    ConditionFilter,
    ContextExtractParams,
    ContextExtractResponse,
    ContextExtractSpec,
    ContextListResponse,
    ContextParams,
    ContextResponse,
    ContextSpec,
    CreateBlankParams,
    CreateBlankResponse,
    CreateBlankSpec,
    CreateLiveChartParams,
    CreateLiveChartResponse,
    CreateLiveChartSpec,
    CreateSessionParams,
    CreateSessionSpec,
    CreatorDashboardHtmlType,
    CustomChartAction,
    CustomStyleParams,
    CustomStyleSpec,
    DashboardAction,
    DashboardActionParams,
    DashboardActionSpec,
    DashboardAnalyticsResponse,
    DashboardArchiveParams,
    DashboardAuth,
    DashboardEditParams,
    DashboardEditSpec,
    DashboardListSchema,
    DashboardModelType,
    DashboardPlaceResponse,
    DashboardShareParams,
    DashboardShareSpec,
    DashboardSource,
    DashboardSourcesType,
    DashboardStatus,
    DashboardTagsParams,
    DashboardUnlockResponse,
    DashboardUnlockSpecType,
    DashboardViewConfigType,
    DataviewData,
    DateTruncUnit,
    DefaultStyleParams,
    DefaultStyleResponse,
    DefaultStyleSpec,
    DeriveStyleParams,
    DeriveStyleResponse,
    DeriveStyleSpec,
    DescriptorDataParams,
    DescriptorDataSpec,
    DigestPrefResponse,
    DigestPrefSpec,
    DraftHeadResponse,
    DraftMove,
    DrillStep,
    DuplicateDashboardResponse,
    ElementsOrder,
    ElementsPanel,
    EmailUpdateOut,
    EmailUpdateSettingsBody,
    EmailUpdateSubscriptionBody,
    EmailUpdateSubscriptionOut,
    EmailUpdateSummaryList,
    EmailUpdateSummaryOut,
    EmailUpdateTestOut,
    EmailUpdatesOut,
    EmbedPlaceResponse,
    EngagementActionDay,
    EngagementActions,
    EngagementAnonymous,
    EngagementDailyPoint,
    EngagementDevices,
    EngagementEvent,
    EngagementPage,
    EngagementPerson,
    EngagementPersonResponse,
    EngagementPrevTotals,
    EngagementReach,
    EngagementReachCounts,
    EngagementRemindResponse,
    EngagementRemindSkip,
    EngagementRemindSpec,
    EngagementResponse,
    EngagementRule,
    EngagementSurface,
    EngagementTile,
    EngagementTotals,
    EngagementVisit,
    EngagementVisitPage,
    ExemplarExtractParams,
    ExemplarExtractResponse,
    ExemplarExtractSpec,
    ExploreCards,
    ExploreColumnOut,
    ExploreDownloadBody,
    ExploreJobResponse,
    ExploreMetricBody,
    ExploreMetricOut,
    ExploreMetricsResponse,
    ExplorePanel,
    ExploreResponse,
    ExploreTableOut,
    ExtractBrandParams,
    ExtractBrandSpec,
    FeedbackParams,
    FeedbackSpec,
    FigureDrillParams,
    FigureDrillResponse,
    FigureDrillSpec,
    FigureIntentParams,
    FigureIntentResponse,
    FigureIntentSpec,
    FigureOut,
    FigurePageTarget,
    FigureRecipeParams,
    FigureRecipeResponse,
    FigureRecipeSpec,
    FigureRowsDescriptorIds,
    FigureRowsParams,
    FigureRowsResponse,
    FigureRowsSpec,
    FormatFloorApplied,
    FormatPreviewNotShown,
    FormatPreviewResponse,
    Frequency,
    FunctionExpressionValue,
    FunnelOperationParam,
    FunnelQueryParam,
    GenerateDashboardV3Params,
    GenerateDashboardV3Spec,
    Highlights,
    HighlightsAsk,
    ImportWorkbookForm,
    JobResponse,
    JobSchema,
    LeftOut,
    LiveChartBroken,
    LiveChartListResponse,
    LiveChartOrigin,
    LiveChartRef,
    LiveChartResponse,
    LiveChartUsageResponse,
    MetricExpression,
    MetricExpressionType,
    MetricOperationParam,
    MetricQueryParam,
    NumberCheck,
    ObjectJobSchema,
    OkResponse,
    OwnDataAcceptParams,
    OwnDataAcceptSpec,
    OwnDataRunResponse,
    OwnDataSheetChoice,
    OwnDataSheetParams,
    OwnDataSheetSpec,
    OwnDataStartParams,
    OwnDataStartSpec,
    PageTableParams,
    PdfExportParams,
    PdfExportSpec,
    PendingTemplateResponse,
    PivotAggregateItem,
    PivotOperationParam,
    PivotQueryParam,
    PlanPageParams,
    PlanPageResponse,
    PlanPageSpec,
    PowerBiPreflightResponse,
    PowerBiRefusal,
    PresenceParams,
    PresenceResponse,
    PresenceSpec,
    PresentEditor,
    PreviewTemplateParams,
    PreviewTemplateResponse,
    PreviewTemplateSpec,
    PublicTemplateListResponse,
    PublicTemplateResponse,
    QaInsightsFeedback,
    QaInsightsFields,
    QaInsightsGroup,
    QaInsightsResponse,
    QaSettingsParams,
    QaSettingsResponse,
    QaSettingsSpec,
    RecordPlacementParams,
    RecordPlacementSpec,
    RenameSessionParams,
    RenameSessionSpec,
    RenameTemplateParams,
    RenameTemplateSpec,
    RenderFigureSvgResponse,
    RenderFigureSvgSpec,
    ResolveTemplateMappingParams,
    ResolveTemplateMappingResponse,
    ResolveTemplateMappingSpec,
    RestoreCanvasParams,
    RestoreCanvasSpec,
    ReviewContextParams,
    ReviewContextSpec,
    RlsAssignmentEntry,
    RlsAssignmentView,
    RlsAssignmentsParams,
    RlsAssignmentsResponse,
    RlsAssignmentsSpec,
    RlsColumnsResponse,
    RlsDistinctValuesResponse,
    RosterColumn,
    RosterCorrelation,
    RosterGeoDim,
    RosterHierarchy,
    RosterSignals,
    SaveCanvasParams,
    SaveCanvasResponse,
    SaveCanvasSpec,
    SaveTemplateParams,
    SaveTemplateSpec,
    SelectQueryParam,
    SessionListResponse,
    SessionResponse,
    ShareDashboardHtmlType,
    ShowRows,
    SignatureListResponse,
    SignatureParams,
    SignatureResponse,
    SignatureSpec,
    SourceChooseParams,
    SourceChooseSpec,
    SourceConnectChoice,
    SourceConnectSource,
    SourceConnectView,
    SourceFinishParams,
    SourceFinishSpec,
    SourceSignInParams,
    SourceSignInSpec,
    SourceSignInUrl,
    SqlMetricExpression,
    SqlQueryDataResponse,
    StartScreenResponse,
    StartTileResponse,
    StringPropFilter,
    StyleListResponse,
    StylePresetsResponse,
    StyleResponse,
    StyleTokensResponse,
    SwapDataParams,
    SwapDataSpec,
    SwapFitParams,
    SwapFitSpec,
    TagMergeParams,
    TagRenameParams,
    TallyMapSpec,
    TemplateDetailResponse,
    TemplateFitResponse,
    TemplateListResponse,
    TextBlockSpec,
    Total,
    TrackActionSpec,
    TrackHeartbeatSpec,
    TrackViewResponse,
    TrackViewSpec,
    Trigger,
    UnavailableFileType,
    UnpublishedAuthor,
    UnpublishedChange,
    UnpublishedChangesResponse,
    UseTemplateParams,
    UseTemplateSpec,
    V3DashboardMetaType,
    VideoStateResponse,
    ViewAsPeopleResponse,
    ViewAsPersonSchema,
    ViewLinkParams,
    ViewLinkResponse,
    ViewLinkSettingsParams,
    ViewLinkSettingsSpec,
    ViewLinkSpec,
    VisibilityParams,
    VisibilitySpec,
    VolatileQueryBody,
    VolatileQueryDisplayProperties,
    WidgetDataParams,
    WidgetDataResponse,
    WidgetDataSpec,
    WidthBucketsOperationParam,
    WidthBucketsQueryParam,
    WritingRequestResponse,
    apiv2_mmai_dashboards_v3_schema_AskSpec,
    dataview_schema_PivotGroupByItem,
    explore_highlights_Fact,
    mmai_dashboard_schema_OpValues,
    mmai_dashboard_schema_PathValues,
    mmai_dashboards_v3_schema_ChatHistoryResponse,
    mmai_dashboards_v3_schema_SwapFitResponse,
)


def _json_body(body: BaseModel | dict[str, Any]) -> dict[str, Any]:
    if isinstance(body, BaseModel):
        return body.model_dump(mode="json", by_alias=True, exclude_none=True)
    return body


def _typed_response(
    response: Any,
    models: tuple[type[BaseModel], ...],
    *,
    allow_untyped: bool = False,
) -> Any:
    """Coerce ``response`` into the best-matching model.

    Response models tolerate additive server fields, so more than one may
    validate a payload. The best match is the model that populates the most
    declared fields (ties broken toward the model with more fields). When the
    operation also documents an untyped branch (``allow_untyped``) and no model
    is a positive match, the raw response is returned instead of raising -- so a
    valid arbitrary-object response is never rejected.

    A successful (2xx) body that matches no generated model is also returned
    unchanged: the models are a snapshot of the API contract and the live
    server may answer with a newer shape, which is data, not an error.
    """
    ranked = sorted(models, key=lambda model: len(model.model_fields), reverse=True)
    best: Any = None
    best_score = -1
    for model in ranked:
        try:
            validated = model.model_validate(response)
        except ValidationError:
            continue
        if isinstance(response, dict):
            score = sum(
                1
                for name, field in model.model_fields.items()
                if (field.alias or name) in response or name in response
            )
        else:
            score = 0
        if score > best_score:
            best, best_score = validated, score
    if best is not None and (best_score > 0 or not allow_untyped):
        return best
    if not models:
        raise ValueError("typed response requires at least one model")
    return response


async def email_updates_list(self: Any) -> EmailUpdateSummaryList:
    """Email updates in this workspace."""
    path = "/dashboards/email-updates"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (EmailUpdateSummaryList,), allow_untyped=False)


async def oembed(
    self: Any,
    url: str | None = None,
    maxwidth: str | None = None,
    maxheight: str | None = None,
    format: str | None = None,
) -> dict[str, Any]:
    """oEmbed provider — a pasted board link, as a live embed."""
    path = "/dashboards/oembed"
    params = {
        key: value
        for key, value in {
            "url": url,
            "maxwidth": maxwidth,
            "maxheight": maxheight,
            "format": format,
        }.items()
        if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return response


async def source_list(self: Any) -> DashboardSourcesType:
    """Get Dashboard Sources."""
    path = "/dashboards/sources"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (DashboardSourcesType,), allow_untyped=False)


async def tags_list(self: Any) -> dict[str, Any]:
    """List the workspace tag vocabulary."""
    path = "/dashboards/tags"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return response


async def tags_delete(self: Any, tag_id: int) -> dict[str, Any]:
    """Delete a tag from the workspace vocabulary."""
    path = "/dashboards/tags/{tag_id}"
    path = path.replace("{tag_id}", str(tag_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return response


async def tags_rename(self: Any, tag_id: int, body: TagRenameParams) -> dict[str, Any]:
    """Rename a tag."""
    path = "/dashboards/tags/{tag_id}"
    path = path.replace("{tag_id}", str(tag_id))
    params = None
    response = await self._client._request_json("PATCH", path, params=params, json=_json_body(body))
    return response


async def tags_merge(self: Any, tag_id: int, body: TagMergeParams) -> dict[str, Any]:
    """Merge one tag into another."""
    path = "/dashboards/tags/{tag_id}/merge"
    path = path.replace("{tag_id}", str(tag_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return response


async def published_canvas(self: Any, url: str, preview_as: str | None = None) -> CanvasResponse:
    """Get a published dashboard's viewer canvas."""
    path = "/dashboards/url/{url}/canvas"
    path = path.replace("{url}", str(url))
    params = {key: value for key, value in {"preview_as": preview_as}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (CanvasResponse,), allow_untyped=False)


async def published_data(
    self: Any, url: str, body: DescriptorDataSpec
) -> ObjectJobSchema | JobResponse:
    """Descriptor data for a published dashboard."""
    path = "/dashboards/url/{url}/data"
    path = path.replace("{url}", str(url))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def published_og_card(self: Any, url: str) -> dict[str, Any]:
    """Published dashboard's link-unfurl OG card (baked PNG)."""
    path = "/dashboards/url/{url}/og-card"
    path = path.replace("{url}", str(url))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def published_pdf_export(
    self: Any, url: str, body: PdfExportSpec
) -> ObjectJobSchema | JobResponse:
    """Kick a published-dashboard PDF export."""
    path = "/dashboards/url/{url}/pdf"
    path = path.replace("{url}", str(url))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def published_pdf_artifact(self: Any, url: str, job_id: int) -> dict[str, Any]:
    """Download a completed published PDF export."""
    path = "/dashboards/url/{url}/pdf/{job_id}"
    path = path.replace("{url}", str(url))
    path = path.replace("{job_id}", str(job_id))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def published_share_page(self: Any, url: str) -> dict[str, Any]:
    """Published dashboard's link-unfurl share page (crawler-facing HTML)."""
    path = "/dashboards/url/{url}/share"
    path = path.replace("{url}", str(url))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def published_video_export(
    self: Any,
    url: str,
    aspect: Literal["landscape", "square", "feed", "portrait", None] | None = None,
) -> ObjectJobSchema | JobResponse:
    """Kick a motion-story video export (published view)."""
    path = "/dashboards/url/{url}/video"
    path = path.replace("{url}", str(url))
    params = {key: value for key, value in {"aspect": aspect}.items() if value is not None}
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def published_video_artifact(self: Any, url: str) -> dict[str, Any]:
    """Stream a published motion-story video (Range-enabled)."""
    path = "/dashboards/url/{url}/video.mp4"
    path = path.replace("{url}", str(url))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def pbix_assess(self: Any, attachment_id: int) -> AttachmentJob:
    """Read an attached workbook before importing it."""
    path = "/dashboards/v3/attachments/{attachment_id}/assess"
    path = path.replace("{attachment_id}", str(attachment_id))
    params = None
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (AttachmentJob,), allow_untyped=False)


async def pbix_intent(self: Any, attachment_id: int, body: AttachmentIntentForm) -> AttachmentJob:
    """Read an attached workbook against one of your views."""
    path = "/dashboards/v3/attachments/{attachment_id}/intent"
    path = path.replace("{attachment_id}", str(attachment_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (AttachmentJob,), allow_untyped=False)


async def context_list(self: Any) -> ContextListResponse:
    """List the workspace's contexts."""
    path = "/dashboards/v3/contexts"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (ContextListResponse,), allow_untyped=False)


async def context_create(self: Any, body: ContextSpec) -> ContextResponse:
    """Create a workspace context that dashboards can apply."""
    path = "/dashboards/v3/contexts"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ContextResponse,), allow_untyped=False)


async def context_extract(self: Any, body: ContextExtractSpec) -> ContextExtractResponse:
    """Read a context file into slot suggestions."""
    path = "/dashboards/v3/contexts/extract"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ContextExtractResponse,), allow_untyped=False)


async def context_delete(self: Any, context_id: str) -> OkResponse:
    """Delete a workspace context."""
    path = "/dashboards/v3/contexts/{context_id}"
    path = path.replace("{context_id}", str(context_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return _typed_response(response, (OkResponse,), allow_untyped=False)


async def context_update(self: Any, context_id: str, body: ContextSpec) -> ContextResponse:
    """Update a workspace context."""
    path = "/dashboards/v3/contexts/{context_id}"
    path = path.replace("{context_id}", str(context_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (ContextResponse,), allow_untyped=False)


async def exemplar_extract(self: Any, body: ExemplarExtractSpec) -> ExemplarExtractResponse:
    """Read an example report into an editable spec."""
    path = "/dashboards/v3/exemplar/extract"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ExemplarExtractResponse,), allow_untyped=False)


async def v3_generate(
    self: Any, body: GenerateDashboardV3Spec, project_id: int | None = None
) -> ObjectJobSchema | JobResponse:
    """Generate a v3 dashboard."""
    path = "/dashboards/v3/generate"
    params = {key: value for key, value in {"project_id": project_id}.items() if value is not None}
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def live_chart_list(self: Any, session_id: str) -> LiveChartListResponse:
    """The charts one chat made live."""
    path = "/dashboards/v3/live-charts"
    params = {key: value for key, value in {"session_id": session_id}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (LiveChartListResponse,), allow_untyped=False)


async def live_chart_create(
    self: Any, body: CreateLiveChartSpec, project_id: int | None = None
) -> CreateLiveChartResponse:
    """Make a chat chart live."""
    path = "/dashboards/v3/live-charts"
    params = {key: value for key, value in {"project_id": project_id}.items() if value is not None}
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (CreateLiveChartResponse,), allow_untyped=False)


async def live_chart_get(self: Any, dashboard_id: int) -> LiveChartResponse:
    """Read a live chart."""
    path = "/dashboards/v3/live-charts/{dashboard_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (LiveChartResponse,), allow_untyped=False)


async def live_chart_audience(
    self: Any, dashboard_id: int, body: ChangeAudienceSpec
) -> LiveChartResponse:
    """Change who can see a live chart."""
    path = "/dashboards/v3/live-charts/{dashboard_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PATCH", path, params=params, json=_json_body(body))
    return _typed_response(response, (LiveChartResponse,), allow_untyped=False)


async def live_chart_placement(
    self: Any, dashboard_id: int, body: RecordPlacementSpec
) -> dict[str, Any]:
    """Record a dashboard the chart was added to."""
    path = "/dashboards/v3/live-charts/{dashboard_id}/placements"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return response


async def live_chart_usage(self: Any, dashboard_id: int) -> LiveChartUsageResponse:
    """Where a live chart is used."""
    path = "/dashboards/v3/live-charts/{dashboard_id}/usage"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (LiveChartUsageResponse,), allow_untyped=False)


async def signature_list(self: Any) -> SignatureListResponse:
    """List the workspace's signatures."""
    path = "/dashboards/v3/signatures"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (SignatureListResponse,), allow_untyped=False)


async def signature_create(self: Any, body: SignatureSpec) -> SignatureResponse:
    """Create a workspace signature."""
    path = "/dashboards/v3/signatures"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (SignatureResponse,), allow_untyped=False)


async def signature_delete(self: Any, signature_id: str) -> OkResponse:
    """Delete a signature."""
    path = "/dashboards/v3/signatures/{signature_id}"
    path = path.replace("{signature_id}", str(signature_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return _typed_response(response, (OkResponse,), allow_untyped=False)


async def signature_update(self: Any, signature_id: str, body: SignatureSpec) -> SignatureResponse:
    """Update a signature."""
    path = "/dashboards/v3/signatures/{signature_id}"
    path = path.replace("{signature_id}", str(signature_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (SignatureResponse,), allow_untyped=False)


async def style_custom_list(self: Any) -> StyleListResponse:
    """List the workspace's custom styles."""
    path = "/dashboards/v3/styles/custom"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (StyleListResponse,), allow_untyped=False)


async def style_custom_create(self: Any, body: CustomStyleSpec) -> StyleResponse:
    """Create a workspace custom style."""
    path = "/dashboards/v3/styles/custom"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (StyleResponse,), allow_untyped=False)


async def style_custom_delete(self: Any, style_id: str) -> OkResponse:
    """Delete a custom style."""
    path = "/dashboards/v3/styles/custom/{style_id}"
    path = path.replace("{style_id}", str(style_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return _typed_response(response, (OkResponse,), allow_untyped=False)


async def style_custom_update(self: Any, style_id: str, body: CustomStyleSpec) -> StyleResponse:
    """Update a custom style."""
    path = "/dashboards/v3/styles/custom/{style_id}"
    path = path.replace("{style_id}", str(style_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (StyleResponse,), allow_untyped=False)


async def style_default_get(self: Any) -> DefaultStyleResponse:
    """Get the workspace's default style id."""
    path = "/dashboards/v3/styles/default"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (DefaultStyleResponse,), allow_untyped=False)


async def style_default_set(self: Any, body: DefaultStyleSpec) -> DefaultStyleResponse:
    """Set the workspace default style id."""
    path = "/dashboards/v3/styles/default"
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (DefaultStyleResponse,), allow_untyped=False)


async def style_derive(self: Any, body: DeriveStyleSpec) -> DeriveStyleResponse | dict[str, Any]:
    """Derive a full Style bundle from signals."""
    path = "/dashboards/v3/styles/derive"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (DeriveStyleResponse,), allow_untyped=True)


async def style_extract_brand(self: Any, body: ExtractBrandSpec) -> ObjectJobSchema | JobResponse:
    """Kick a brand extraction from a URL."""
    path = "/dashboards/v3/styles/extract-brand"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def style_preset_list(self: Any) -> StylePresetsResponse:
    """Style presets (stock + custom)."""
    path = "/dashboards/v3/styles/presets"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (StylePresetsResponse,), allow_untyped=False)


async def style_token_list(self: Any, id: str) -> StyleTokensResponse:
    """Get a full style bundle by id (stock or custom)."""
    path = "/dashboards/v3/styles/tokens"
    params = {key: value for key, value in {"id": id}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (StyleTokensResponse,), allow_untyped=False)


async def suggestion_list(
    self: Any,
    dataview_id: int,
    table_item_id: int | None = None,
    warm: bool | None = None,
    angle: str | None = None,
) -> ObjectJobSchema | JobResponse:
    """Data-grounded starting points for the create screen."""
    path = "/dashboards/v3/suggestions"
    params = {
        key: value
        for key, value in {
            "dataview_id": dataview_id,
            "table_item_id": table_item_id,
            "warm": warm,
            "angle": angle,
        }.items()
        if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def template_list(self: Any) -> TemplateListResponse:
    """Curated template catalog."""
    path = "/dashboards/v3/templates"
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (TemplateListResponse,), allow_untyped=False)


async def template_create(self: Any, body: SaveTemplateSpec) -> TemplateDetailResponse:
    """Save a dashboard as a workspace template."""
    path = "/dashboards/v3/templates"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (TemplateDetailResponse,), allow_untyped=False)


async def template_apply(
    self: Any, body: ApplyTemplateSpec, project_id: int | None = None
) -> ObjectJobSchema | JobResponse:
    """Apply a template to a target dataset."""
    path = "/dashboards/v3/templates/apply"
    params = {key: value for key, value in {"project_id": project_id}.items() if value is not None}
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def template_fit(
    self: Any, dataview_id: int, table_item_id: int | None = None
) -> TemplateFitResponse:
    """Fit-score the whole catalog against one dataset."""
    path = "/dashboards/v3/templates/fit"
    params = {
        key: value
        for key, value in {"dataview_id": dataview_id, "table_item_id": table_item_id}.items()
        if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (TemplateFitResponse,), allow_untyped=False)


async def templates_pending(self: Any) -> PendingTemplateResponse:
    """Take the template this workspace signed up for."""
    path = "/dashboards/v3/templates/pending"
    params = None
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (PendingTemplateResponse,), allow_untyped=False)


async def template_preview(self: Any, body: PreviewTemplateSpec) -> PreviewTemplateResponse:
    """Preview a template mapping applied to a target dataset."""
    path = "/dashboards/v3/templates/preview"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (PreviewTemplateResponse,), allow_untyped=False)


async def template_resolve_mapping(
    self: Any, body: ResolveTemplateMappingSpec
) -> ResolveTemplateMappingResponse:
    """Propose a template mapping onto a target dataset."""
    path = "/dashboards/v3/templates/resolve-mapping"
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ResolveTemplateMappingResponse,), allow_untyped=False)


async def templates_use(
    self: Any, slug: str, body: UseTemplateSpec
) -> ObjectJobSchema | JobResponse:
    """Take a template on its own sample data."""
    path = "/dashboards/v3/templates/{slug}/use"
    path = path.replace("{slug}", str(slug))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def template_delete(self: Any, template_id: str) -> OkResponse:
    """Delete a saved workspace template."""
    path = "/dashboards/v3/templates/{template_id}"
    path = path.replace("{template_id}", str(template_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return _typed_response(response, (OkResponse,), allow_untyped=False)


async def template_get(self: Any, template_id: str) -> TemplateDetailResponse:
    """One template's metadata + self-fit recipe."""
    path = "/dashboards/v3/templates/{template_id}"
    path = path.replace("{template_id}", str(template_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (TemplateDetailResponse,), allow_untyped=False)


async def template_rename(
    self: Any, template_id: str, body: RenameTemplateSpec
) -> TemplateDetailResponse:
    """Rename a saved workspace template."""
    path = "/dashboards/v3/templates/{template_id}"
    path = path.replace("{template_id}", str(template_id))
    params = None
    response = await self._client._request_json("PATCH", path, params=params, json=_json_body(body))
    return _typed_response(response, (TemplateDetailResponse,), allow_untyped=False)


async def analytics(self: Any, dashboard_id: int) -> DashboardAnalyticsResponse:
    """Get Dashboard Analytics."""
    path = "/dashboards/{dashboard_id}/analytics"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (DashboardAnalyticsResponse,), allow_untyped=False)


async def audience_get(self: Any, dashboard_id: int, days: int | None = None) -> AudienceResponse:
    """Dashboard audience."""
    path = "/dashboards/{dashboard_id}/audience"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {key: value for key, value in {"days": days}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (AudienceResponse,), allow_untyped=False)


async def canvas_get(
    self: Any, dashboard_id: int, sequence: int | None = None, rls_preview_value: str | None = None
) -> CanvasResponse:
    """Get a dashboard's draft canvas, as the editor shows it."""
    path = "/dashboards/{dashboard_id}/canvas"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {
        key: value
        for key, value in {"sequence": sequence, "rls_preview_value": rls_preview_value}.items()
        if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (CanvasResponse,), allow_untyped=False)


async def canvas_save(self: Any, dashboard_id: int, body: SaveCanvasSpec) -> SaveCanvasResponse:
    """Save the draft canvas as a new version."""
    path = "/dashboards/{dashboard_id}/canvas"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (SaveCanvasResponse,), allow_untyped=False)


async def canvas_restore(
    self: Any, dashboard_id: int, body: RestoreCanvasSpec
) -> ObjectJobSchema | JobResponse:
    """Undo, redo or revert the draft canvas to a target version."""
    path = "/dashboards/{dashboard_id}/canvas/restore"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def chat_history(
    self: Any, dashboard_id: int, sequence: int | None = None
) -> mmai_dashboards_v3_schema_ChatHistoryResponse:
    """Get a dashboard's editor chat transcript."""
    path = "/dashboards/{dashboard_id}/chat"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {key: value for key, value in {"sequence": sequence}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(
        response, (mmai_dashboards_v3_schema_ChatHistoryResponse,), allow_untyped=False
    )


async def chat_edit(
    self: Any, dashboard_id: int, body: ChatEditSpec
) -> ObjectJobSchema | JobResponse:
    """Send one chat message that edits the dashboard."""
    path = "/dashboards/{dashboard_id}/chat"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def columns(self: Any, dashboard_id: int, page_id: str | None = None) -> ColumnRoster:
    """Source columns (Data panel)."""
    path = "/dashboards/{dashboard_id}/columns"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {key: value for key, value in {"page_id": page_id}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (ColumnRoster,), allow_untyped=False)


async def descriptor_data(
    self: Any, dashboard_id: int, body: DescriptorDataSpec
) -> ObjectJobSchema | JobResponse:
    """Start an asynchronous fetch of a dashboard's descriptor data."""
    path = "/dashboards/{dashboard_id}/data"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def email_updates_get(self: Any, dashboard_id: int) -> EmailUpdatesOut:
    """A dashboard's email updates."""
    path = "/dashboards/{dashboard_id}/email-updates"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (EmailUpdatesOut,), allow_untyped=False)


async def email_updates_set(
    self: Any, dashboard_id: int, body: EmailUpdateSettingsBody
) -> EmailUpdatesOut:
    """Turn a dashboard's email updates on, off, or change them."""
    path = "/dashboards/{dashboard_id}/email-updates"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (EmailUpdatesOut,), allow_untyped=False)


async def email_updates_me_get(self: Any, dashboard_id: int) -> EmailUpdateSubscriptionOut:
    """Whether I get this dashboard's email updates."""
    path = "/dashboards/{dashboard_id}/email-updates/me"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (EmailUpdateSubscriptionOut,), allow_untyped=False)


async def email_updates_me_set(
    self: Any, dashboard_id: int, body: EmailUpdateSubscriptionBody
) -> EmailUpdateSubscriptionOut:
    """Turn my email updates for this dashboard back on, or off."""
    path = "/dashboards/{dashboard_id}/email-updates/me"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (EmailUpdateSubscriptionOut,), allow_untyped=False)


async def email_updates_test(self: Any, dashboard_id: int) -> EmailUpdateTestOut:
    """Send me a test email update."""
    path = "/dashboards/{dashboard_id}/email-updates/test"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (EmailUpdateTestOut,), allow_untyped=False)


async def engagement_get(
    self: Any,
    dashboard_id: int,
    days: int | None = None,
    viewers: Literal["all", "named", "anonymous"] | None = None,
) -> EngagementResponse:
    """Dashboard engagement report."""
    path = "/dashboards/{dashboard_id}/engagement"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {
        key: value for key, value in {"days": days, "viewers": viewers}.items() if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (EngagementResponse,), allow_untyped=False)


async def figure_intent(
    self: Any, dashboard_id: int, body: FigureIntentSpec
) -> FigureIntentResponse:
    """Resolve an AI-add figure from an intent."""
    path = "/dashboards/{dashboard_id}/figure-intent"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (FigureIntentResponse,), allow_untyped=False)


async def figure_add(self: Any, dashboard_id: int, body: AppendFigureSpec) -> AppendFigureResponse:
    """Append one authored figure (no LLM turn, no canvas round trip)."""
    path = "/dashboards/{dashboard_id}/figures"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (AppendFigureResponse,), allow_untyped=False)


async def data_draft(
    self: Any, dashboard_id: int, body: WidgetDataSpec
) -> WidgetDataResponse | ObjectJobSchema | JobResponse:
    """Get draft data from given SQL query."""
    path = "/dashboards/{dashboard_id}/getDraftData"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(
        response, (WidgetDataResponse, ObjectJobSchema, JobResponse), allow_untyped=False
    )


async def data_published(
    self: Any, dashboard_id: int, body: WidgetDataSpec
) -> WidgetDataResponse | ObjectJobSchema | JobResponse:
    """Get published data from given SQL query."""
    path = "/dashboards/{dashboard_id}/getPublishData"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(
        response, (WidgetDataResponse, ObjectJobSchema, JobResponse), allow_untyped=False
    )


async def og_card(self: Any, dashboard_id: int) -> dict[str, Any]:
    """Dashboard card thumbnail (draft or published PNG)."""
    path = "/dashboards/{dashboard_id}/og-card"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def pages_add(self: Any, dashboard_id: int, body: AddPagesSpec) -> AddPagesResponse:
    """Add pages structurally (no LLM turn)."""
    path = "/dashboards/{dashboard_id}/pages"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (AddPagesResponse,), allow_untyped=False)


async def pdf_export(
    self: Any, dashboard_id: int, body: PdfExportSpec
) -> ObjectJobSchema | JobResponse:
    """Kick a draft-dashboard PDF export."""
    path = "/dashboards/{dashboard_id}/pdf"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def pdf_artifact(self: Any, dashboard_id: int, job_id: int) -> dict[str, Any]:
    """Download a completed draft PDF export."""
    path = "/dashboards/{dashboard_id}/pdf/{job_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{job_id}", str(job_id))
    params = None
    response = await self._client._request_binary("GET", path, params=params)
    return response


async def page_plan(self: Any, dashboard_id: int, body: PlanPageSpec) -> PlanPageResponse:
    """Compose a new page from an intent."""
    path = "/dashboards/{dashboard_id}/plan-page"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (PlanPageResponse,), allow_untyped=False)


async def bi_preflight(self: Any, dashboard_id: int) -> PowerBiPreflightResponse:
    """What a Power BI export would carry."""
    path = "/dashboards/{dashboard_id}/powerbi"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (PowerBiPreflightResponse,), allow_untyped=False)


async def qa_session_list(self: Any, dashboard_id: int) -> SessionListResponse:
    """List Q&A sessions."""
    path = "/dashboards/{dashboard_id}/qa/sessions"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (SessionListResponse,), allow_untyped=False)


async def qa_session_create(
    self: Any, dashboard_id: int, body: CreateSessionSpec
) -> SessionResponse:
    """Create a Q&A session."""
    path = "/dashboards/{dashboard_id}/qa/sessions"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_session_delete(self: Any, dashboard_id: int, session_id: int) -> dict[str, Any]:
    """Delete a Q&A session (owner only)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return response


async def qa_session_get(self: Any, dashboard_id: int, session_id: int) -> SessionResponse:
    """Read a Q&A session (replayable — carries baked answers)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_ask(
    self: Any, dashboard_id: int, session_id: int, body: apiv2_mmai_dashboards_v3_schema_AskSpec
) -> ObjectJobSchema | JobResponse:
    """Ask one question in a Q&A session; the answer arrives asynchronously."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/ask"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def qa_comment_create(
    self: Any, dashboard_id: int, session_id: int, body: CommentSpec
) -> SessionResponse:
    """Comment on a shared Q&A session."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/comments"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_comment_delete(
    self: Any, dashboard_id: int, session_id: int, comment_id: int
) -> SessionResponse:
    """Delete a comment (author or session owner)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/comments/{comment_id}"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    path = path.replace("{comment_id}", str(comment_id))
    params = None
    response = await self._client._request_json("DELETE", path, params=params)
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_session_fork(self: Any, dashboard_id: int, session_id: int) -> SessionResponse:
    """Fork a shared Q&A session into a private copy."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/fork"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_feedback(
    self: Any, dashboard_id: int, session_id: int, message_id: int, body: FeedbackSpec
) -> SessionResponse:
    """Rate an assistant answer (up/down; null clears)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/messages/{message_id}/feedback"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    path = path.replace("{message_id}", str(message_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_session_rename(
    self: Any, dashboard_id: int, session_id: int, body: RenameSessionSpec
) -> SessionResponse:
    """Rename a Q&A session (owner only)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/title"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_session_set_visibility(
    self: Any, dashboard_id: int, session_id: int, body: VisibilitySpec
) -> SessionResponse:
    """Share/unshare a Q&A session (owner only)."""
    path = "/dashboards/{dashboard_id}/qa/sessions/{session_id}/visibility"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    path = path.replace("{session_id}", str(session_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (SessionResponse,), allow_untyped=False)


async def qa_settings_get(self: Any, dashboard_id: int) -> QaSettingsResponse:
    """Get this dashboard's Q&A settings."""
    path = "/dashboards/{dashboard_id}/qa/settings"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (QaSettingsResponse,), allow_untyped=False)


async def qa_settings_set(self: Any, dashboard_id: int, body: QaSettingsSpec) -> QaSettingsResponse:
    """Update this dashboard's Q&A settings (editors only)."""
    path = "/dashboards/{dashboard_id}/qa/settings"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return _typed_response(response, (QaSettingsResponse,), allow_untyped=False)


async def query(self: Any, dashboard_id: int, body: AdhocQuerySpec) -> AdhocQueryResponse:
    """Run an ad-hoc descriptor query from the editor."""
    path = "/dashboards/{dashboard_id}/query"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("POST", path, params=params, json=_json_body(body))
    return _typed_response(response, (AdhocQueryResponse,), allow_untyped=False)


async def rls_assignment_list(self: Any, dashboard_id: int) -> RlsAssignmentsResponse:
    """List RLS viewer assignments."""
    path = "/dashboards/{dashboard_id}/rls/assignments"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (RlsAssignmentsResponse,), allow_untyped=False)


async def rls_assignment_set(
    self: Any, dashboard_id: int, body: RlsAssignmentsSpec
) -> dict[str, Any]:
    """Replace RLS viewer assignments."""
    path = "/dashboards/{dashboard_id}/rls/assignments"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return response


async def rls_column_list(self: Any, dashboard_id: int) -> RlsColumnsResponse:
    """Candidate columns for the RLS filter."""
    path = "/dashboards/{dashboard_id}/rls/columns"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (RlsColumnsResponse,), allow_untyped=False)


async def rls_value_list(
    self: Any, dashboard_id: int, column: str, search: str | None = None
) -> RlsDistinctValuesResponse:
    """Distinct values for an RLS filter column."""
    path = "/dashboards/{dashboard_id}/rls/values"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {
        key: value
        for key, value in {"column": column, "search": search}.items()
        if value is not None
    }
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (RlsDistinctValuesResponse,), allow_untyped=False)


async def tags_set(self: Any, dashboard_id: int, body: DashboardTagsParams) -> dict[str, Any]:
    """Set a dashboard's tags."""
    path = "/dashboards/{dashboard_id}/tags"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("PUT", path, params=params, json=_json_body(body))
    return response


async def unpublished(self: Any, dashboard_id: int) -> UnpublishedChangesResponse:
    """Draft changes since the published version."""
    path = "/dashboards/{dashboard_id}/unpublished"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = None
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (UnpublishedChangesResponse,), allow_untyped=False)


async def video_export(
    self: Any,
    dashboard_id: int,
    aspect: Literal["landscape", "square", "feed", "portrait", None] | None = None,
) -> ObjectJobSchema | JobResponse:
    """Kick a motion-story video export."""
    path = "/dashboards/{dashboard_id}/video"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {key: value for key, value in {"aspect": aspect}.items() if value is not None}
    response = await self._client._request_json("POST", path, params=params)
    return _typed_response(response, (ObjectJobSchema, JobResponse), allow_untyped=False)


async def video_state(
    self: Any,
    dashboard_id: int,
    aspect: Literal["landscape", "square", "feed", "portrait", None] | None = None,
) -> VideoStateResponse:
    """Motion-story video export state (never kicks a render)."""
    path = "/dashboards/{dashboard_id}/video-state"
    path = path.replace("{dashboard_id}", str(dashboard_id))
    params = {key: value for key, value in {"aspect": aspect}.items() if value is not None}
    response = await self._client._request_json("GET", path, params=params)
    return _typed_response(response, (VideoStateResponse,), allow_untyped=False)


GENERATED_METHODS = [
    "email_updates_list",
    "oembed",
    "source_list",
    "tags_list",
    "tags_delete",
    "tags_rename",
    "tags_merge",
    "published_canvas",
    "published_data",
    "published_og_card",
    "published_pdf_export",
    "published_pdf_artifact",
    "published_share_page",
    "published_video_export",
    "published_video_artifact",
    "pbix_assess",
    "pbix_intent",
    "context_list",
    "context_create",
    "context_extract",
    "context_delete",
    "context_update",
    "exemplar_extract",
    "v3_generate",
    "live_chart_list",
    "live_chart_create",
    "live_chart_get",
    "live_chart_audience",
    "live_chart_placement",
    "live_chart_usage",
    "signature_list",
    "signature_create",
    "signature_delete",
    "signature_update",
    "style_custom_list",
    "style_custom_create",
    "style_custom_delete",
    "style_custom_update",
    "style_default_get",
    "style_default_set",
    "style_derive",
    "style_extract_brand",
    "style_preset_list",
    "style_token_list",
    "suggestion_list",
    "template_list",
    "template_create",
    "template_apply",
    "template_fit",
    "templates_pending",
    "template_preview",
    "template_resolve_mapping",
    "templates_use",
    "template_delete",
    "template_get",
    "template_rename",
    "analytics",
    "audience_get",
    "canvas_get",
    "canvas_save",
    "canvas_restore",
    "chat_history",
    "chat_edit",
    "columns",
    "descriptor_data",
    "email_updates_get",
    "email_updates_set",
    "email_updates_me_get",
    "email_updates_me_set",
    "email_updates_test",
    "engagement_get",
    "figure_intent",
    "figure_add",
    "data_draft",
    "data_published",
    "og_card",
    "pages_add",
    "pdf_export",
    "pdf_artifact",
    "page_plan",
    "bi_preflight",
    "qa_session_list",
    "qa_session_create",
    "qa_session_delete",
    "qa_session_get",
    "qa_ask",
    "qa_comment_create",
    "qa_comment_delete",
    "qa_session_fork",
    "qa_feedback",
    "qa_session_rename",
    "qa_session_set_visibility",
    "qa_settings_get",
    "qa_settings_set",
    "query",
    "rls_assignment_list",
    "rls_assignment_set",
    "rls_column_list",
    "rls_value_list",
    "tags_set",
    "unpublished",
    "video_export",
    "video_state",
]
