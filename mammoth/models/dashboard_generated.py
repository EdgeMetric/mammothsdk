# ruff: noqa: N801, N815
"""Generated dashboard request and response models. Do not edit by hand."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, RootModel

from ._base import MammothModel


class AddPagesParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    pages: Annotated[list[dict[str, Any]], Field(min_length=1)]
    base_sequence: int | None = None
    activity: dict[str, Any] | None = None


class AddPagesResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    bake_job_id: int
    added_page_ids: list[str] | None = None
    message: str | None = None
    filter_notes: list[str] | None = None


class AddPagesSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AddPagesParams


class AddTextBlockParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    tile: str
    text: Annotated[str, Field(max_length=1000)]
    kind: Literal["source", "caveat"] | None = None
    title: Annotated[str | None, Field(max_length=200)] = None


class AddTextBlockResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    bake_job_id: int | None = None
    page_id: str
    block_id: str
    created: bool


class AddTextBlockSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AddTextBlockParams


class AdhocQueryParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    descriptor: dict[str, Any]
    page_id: Annotated[str | None, Field(max_length=128)] = None
    table: Annotated[str | None, Field(max_length=128)] = None


class AdhocQueryResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job_id: int
    descriptor_id: str


class AdhocQuerySpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AdhocQueryParams


class AppendFigureParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataview_id: int
    figure: dict[str, Any]
    banded: dict[str, Any] | None = None
    derived: dict[str, Any] | None = None
    page: FigurePageTarget | None = None
    base_sequence: int | None = None
    on_duplicate: Literal["add", "refuse", "replace"] | None = None


class AppendFigureResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    bake_job_id: int
    page_id: str
    figure_id: str
    layout_key: str
    page_title: str | None = None


class AppendFigureSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AppendFigureParams


class ApplyContextReviewParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    keep: list[str] | None = None
    base_sequence: int | None = None


class ApplyContextReviewSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ApplyContextReviewParams


class ApplyTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataview_id: Annotated[int, Field(ge=1.0)]
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None


class ApplyTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ApplyTemplateParams


class ArrangeStartScreenParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dashboard_ids: Annotated[list[int], Field(max_length=200)]


class ArrangeStartScreenSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ArrangeStartScreenParams


class AskParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, Field(min_length=1, max_length=2000)]
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    ask_id: Annotated[str | None, Field(max_length=64)] = None
    filter_state: dict[str, Any] | None = None
    conversation_history: list[dict[str, Any]] | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class AttachmentAction(MammothModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["purpose", "apply_look", "apply_brief"]
    purpose: Annotated[str | None, Field(max_length=40)] = None
    card: AttachmentCard | None = None
    save_context: bool | None = None


class AttachmentCard(MammothModel):
    model_config = ConfigDict(extra="forbid")
    instruction: Annotated[str | None, Field(max_length=4000)] = None
    signals: AttachmentSignals | None = None
    left_out: Annotated[list[LeftOut] | None, Field(max_length=20)] = None
    colours: Annotated[list[AttachmentColour] | None, Field(max_length=10)] = None
    must_cover: Annotated[list[BriefAsk] | None, Field(max_length=20)] = None
    call_out: Annotated[list[BriefAsk] | None, Field(max_length=20)] = None
    number_checks: Annotated[list[NumberCheck] | None, Field(max_length=20)] = None


class AttachmentColour(MammothModel):
    model_config = ConfigDict(extra="forbid")
    hex: str
    name: Annotated[str, Field(max_length=40)]


class AttachmentIntentForm(MammothModel):
    model_config = ConfigDict(extra="forbid")
    target_dataview_id: int


class AttachmentJob(MammothModel):
    model_config = ConfigDict(extra="allow")
    future_id: int


class AttachmentResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    attachment_id: int
    filename: str
    kind: str


class AttachmentSignals(MammothModel):
    model_config = ConfigDict(extra="forbid")
    primary: str
    accents: Annotated[list[str] | None, Field(max_length=4)] = None
    ground: str | None = None
    fontName: str | None = None


class AudienceAnonymous(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    public_views: int
    password_views: int


class AudienceCountries(MammothModel):
    model_config = ConfigDict(extra="allow")
    coverage: float
    items: list[AudienceCountry]


class AudienceCountry(MammothModel):
    model_config = ConfigDict(extra="allow")
    code: str
    views: int


class AudienceDailyPoint(MammothModel):
    model_config = ConfigDict(extra="allow")
    date: str
    views: int
    people: int


class AudienceDevices(MammothModel):
    model_config = ConfigDict(extra="allow")
    coverage: float
    desktop: int
    mobile: int
    tablet: int


class AudienceNeverOpened(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    name: str
    invited_at: str | None = None


class AudiencePage(MammothModel):
    model_config = ConfigDict(extra="allow")
    page_id: str
    views: int
    avg_seconds: int | None = None


class AudiencePrevTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    people: int
    avg_seconds: int | None = None


class AudienceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    range_days: int
    as_of: str
    published: bool
    published_at: str | None = None
    totals: AudienceTotals
    concurrent_now: int
    daily: list[AudienceDailyPoint]
    daily_prev: list[AudienceDailyPoint]
    viewers: list[AudienceViewer]
    viewers_total: int
    anonymous: AudienceAnonymous
    countries: AudienceCountries
    devices: AudienceDevices
    viewport: AudienceViewport
    never_opened: list[AudienceNeverOpened]
    pages: list[AudiencePage]
    tiles: list[AudienceTile]
    actions: dict[str, Any]
    last_viewed_at: str | None = None


class AudienceSummaryItem(MammothModel):
    model_config = ConfigDict(extra="allow")
    views_7d: int
    people_7d: int
    views_30d: int
    embed_renders_7d: int | None = None
    embed_renders_30d: int | None = None
    last_viewed_at: str | None = None
    published_since: str | None = None
    daily_14: list[int]


class AudienceSummaryResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    items: dict[str, Any]


class AudienceTile(MammothModel):
    model_config = ConfigDict(extra="allow")
    page_id: str
    tile_id: str
    views: int


class AudienceTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    people: int
    named_people: int
    anonymous_views: int
    avg_seconds: int | None = None
    prev: AudiencePrevTotals


class AudienceViewer(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    name: str
    last_viewed_at: str | None = None
    visits: int
    seconds: int


class AudienceViewport(MammothModel):
    model_config = ConfigDict(extra="allow")
    coverage: float
    buckets: dict[str, Any]


class BoardPreviewOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    title: str
    published: bool
    rls: bool
    figures: list[FigureOut]
    choices: list[FigureOut]


class BoardStatusModel(MammothModel):
    model_config = ConfigDict(extra="allow")
    state: Literal["active", "archived", "trashed"]
    by_name: str | None = None


class BriefAsk(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ask: str
    lands_as: str
    carried: bool
    reason: str | None = None


class BulkReplaceDynamicValueParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    OPERATOR: str
    VALUE: str | None = None
    EXCLUDED_VALUES: list[str] | None = None
    MATCH_CASE: bool | None = None


class BulkReplaceGroupParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    NAME: str
    STATIC_VALUES: list[str] | None = None
    DYNAMIC_VALUES: list[BulkReplaceDynamicValueParam] | None = None


class BulkReplaceMatchesPageParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    GROUP_NAME: str
    OPERATOR: str
    VALUE: str | None = None
    SKIP: Annotated[int | None, Field(ge=0.0)] = None
    LIMIT: Annotated[int | None, Field(ge=1.0, le=50.0)] = None


class BulkReplaceOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    MATCH_CASE: bool | None = None
    GROUPS: list[BulkReplaceGroupParam] | None = None
    EXPANDED_CONDITION: BulkReplaceMatchesPageParam | None = None
    SUGGESTION_VALUES: list[str] | None = None


class BulkWidgetDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    widgets: Annotated[list[WidgetDataParams], Field(min_length=1, max_length=100)]
    rls_preview_value: str | None = None


class BulkWidgetDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: BulkWidgetDataParams


class CanvasMeta(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    signature_token: str | None = None
    signature_locked: bool | None = None
    artifact_version: str | None = None
    filters: dict[str, Any] | None = None
    figures: dict[str, Any] | None = None
    stale_bake: bool | None = None
    bake_error: dict[str, Any] | str | None = None
    heal_notes: list[str] | None = None
    unbuilt_notes: list[str] | None = None
    fanout_notes: list[str] | None = None
    unweighted_means: list[str] | None = None
    broken_bindings: list[dict[str, Any]] | None = None
    receipts: dict[str, Any] | None = None
    drill: dict[str, Any] | None = None
    rows: dict[str, Any] | None = None
    context_drift: list[dict[str, Any]] | None = None
    published_context_drift: list[dict[str, Any]] | None = None
    context_baseline: bool | None = None
    currency: dict[str, Any] | None = None
    on_sample_data: bool | None = None
    sanctioned_demo_publish: bool | None = None
    rls_scoped: bool | None = None
    filter_pages: dict[str, Any] | None = None
    page_facts: dict[str, Any] | None = None
    page_hints: dict[str, Any] | None = None
    page_sources: dict[str, Any] | None = None
    figure_sources: dict[str, Any] | None = None
    page_errors: dict[str, Any] | None = None


class CanvasResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    canvas: dict[str, Any]
    plan: dict[str, Any] | None = None
    specs: dict[str, Any] | None = None
    meta: CanvasMeta
    dashboard_id: int | None = None
    unavailable_files: list[UnavailableFileType] | None = None


class CardPick(MammothModel):
    model_config = ConfigDict(extra="allow")
    column: Annotated[str, Field(max_length=200)]
    why: Annotated[str | None, Field(max_length=80)] = None


class ChangeAudienceParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    audience: Literal["workspace", "public", "sites"]
    allowed_origins: list[str] | None = None


class ChangeAudienceSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ChangeAudienceParams


class ChartTypeItem(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: str
    name: str
    recipe: dict[str, Any]
    needs: list[ChartTypeNeed]
    binding_template: dict[str, Any]
    created_by_name: str
    created_at: str
    updated_at: str


class ChartTypeListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    chart_types: list[ChartTypeItem] | None = None


class ChartTypeNeed(MammothModel):
    model_config = ConfigDict(extra="allow")
    field: str
    type: str
    role: str
    label: str


class ChartTypeParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    recipe: dict[str, Any]
    needs: list[dict[str, Any]]
    binding_template: dict[str, Any] | None = None


class ChartTypeSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ChartTypeParams


class ChatAttachmentResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    ref: str
    name: str
    kind: Literal["image", "document", "text"]
    media_type: str
    byte_size: int
    pages: int | None = None
    pages_read: int | None = None
    words: int | None = None
    truncated: bool | None = None


class ChatEditParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str | None = None
    scope: dict[str, Any] | None = None
    selected_fig: int | None = None
    active_page_id: str | None = None
    target_tile_id: str | None = None
    conversation_history: list[dict[str, Any]] | None = None
    client_turn_id: str | None = None
    change: list[dict[str, Any]] | dict[str, Any] | None = None
    attachments: Annotated[list[str] | None, Field(max_length=5)] = None
    attachment_action: AttachmentAction | None = None
    custom_chart_action: CustomChartAction | None = None


class ChatEditSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ChatEditParams


class ChatRevision(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    updated_at: str | None = None
    updated_by: int | None = None
    updated_by_name: str | None = None


class ColumnRoster(MammothModel):
    model_config = ConfigDict(extra="allow")
    row_count: int | None = None
    columns: list[RosterColumn] | None = None
    signals: RosterSignals | None = None
    on_board_count: int | None = None


class CommentParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    body: Annotated[str, Field(min_length=1, max_length=2000)]


class CommentSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CommentParams


class ComparePick(MammothModel):
    model_config = ConfigDict(extra="allow")
    x: Annotated[str, Field(max_length=200)]
    y: Annotated[str, Field(max_length=200)]
    why: Annotated[str | None, Field(max_length=80)] = None


class ConditionFilter(MammothModel):
    model_config = ConfigDict(extra="forbid")
    FILTER_TYPE: Literal["SHOW", "REMOVE", None] | None = None
    STRING_PROP: StringPropFilter | None = None
    PROMPT: str | None = None
    AND: list[ConditionFilter] | None = None
    OR: list[ConditionFilter] | None = None
    NOT: ConditionFilter | None = None


class ContextExtractParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    size: int | None = None
    type: str | None = None
    text: str | None = None
    content: str | None = None


class ContextExtractResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    file: dict[str, Any] | None = None
    rejected: dict[str, Any] | None = None
    shape: dict[str, Any] | None = None
    figureHeavy: list[str] | None = None
    suggestions: dict[str, Any] | None = None
    condensed: dict[str, Any] | None = None
    skipped: dict[str, Any] | None = None


class ContextExtractSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ContextExtractParams


class ContextListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    contexts: list[dict[str, Any]] | None = None


class ContextParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    type: str | None = None
    files: list[dict[str, Any]] | None = None
    background: str | None = None
    goals: str | None = None
    definitions: str | None = None
    emphasis: str | None = None
    guardrails: str | None = None


class ContextResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    context: dict[str, Any]


class ContextSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ContextParams | None = None


class CreateBlankParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataview_id: int
    style: str | None = None
    title: str | None = None
    explore: bool | None = None


class CreateBlankResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    sequence: int


class CreateBlankSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CreateBlankParams


class CreateLiveChartParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    view_id: Annotated[int, Field(ge=1.0)]
    figure: dict[str, Any]
    derived: dict[str, Any] | None = None
    title: Annotated[str, Field(min_length=1, max_length=200)]
    audience: Literal["workspace", "public", "sites"] | None = None
    allowed_origins: list[str] | None = None
    origin: LiveChartOrigin | None = None
    on_start_screen: bool | None = None


class CreateLiveChartResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    job_id: int | None = None


class CreateLiveChartSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CreateLiveChartParams


class CreateSessionParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str | None, Field(max_length=200)] = None


class CreateSessionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CreateSessionParams | None = None


class CreatorDashboardHtmlType(MammothModel):
    model_config = ConfigDict(extra="allow")
    html: str
    sources: list[int]
    messages: list[dict[str, Any]]
    title: str
    share: DashboardAuthResponse | None = None
    url: str
    engine: str | None = None
    theme: str
    role: str
    id: int
    was_published: bool
    auto_sync: dict[str, Any]
    auto_publish: bool
    is_sync_pending: bool
    is_publish_pending: bool
    is_publish_presentation_pending: bool
    project_id: int | None = None
    workspace_id: int | None = None


class CustomChartAction(MammothModel):
    model_config = ConfigDict(extra="forbid")
    op: Literal["add_closest", "use_kind", "force_custom"]
    tile_id: Annotated[str | None, Field(max_length=64)] = None
    kind: Annotated[str | None, Field(max_length=40)] = None
    describe: Annotated[str | None, Field(max_length=500)] = None


class CustomStyleParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    signals: dict[str, Any] | None = None
    tokens: dict[str, Any] | None = None
    name: str | None = None
    blurb: str | None = None
    source: dict[str, Any] | None = None


class CustomStyleSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CustomStyleParams | None = None


class DashboardAction(
    RootModel[
        Literal[
            "sync",
            "publish-data",
            "publish-presentation",
            "unpublish",
            "auto-sync",
            "auto-publish",
            "delete-source",
            "restore",
            "set-rls-config",
        ]
    ]
):
    model_config = ConfigDict(defer_build=True)


class DashboardActionParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool | None = None
    view_id: int | None = None
    sequence: int | None = None
    notify_authors: bool | None = None
    rooms: Literal["add", "hide", None] | None = None
    filter_column: str | None = None


class DashboardActionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    action: DashboardAction
    params: DashboardActionParams | None = None


class DashboardAnalyticsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    total_views: int
    average_time_spent_seconds: float | None = None
    viewed_by: str
    current_concurrent_viewers: int


class DashboardArchiveParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    archived: bool


class DashboardAuth(MammothModel):
    model_config = ConfigDict(extra="forbid")
    type_of_auth: Literal["mammoth", "public", "password"]
    options: dict[str, Any] | None = None
    sequence: int | None = None


class DashboardAuthResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    type_of_auth: Literal["mammoth", "public", "password"]
    options: dict[str, Any] | None = None
    sequence: int | None = None


class DashboardEditParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    op: mmai_dashboard_schema_OpValues
    path: mmai_dashboard_schema_PathValues
    value: str | dict[str, Any]


class DashboardEditSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    patch: list[DashboardEditParams]


class DashboardListSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboards: list[DashboardModelType]


class DashboardModelType(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    updated_at: str
    created_at: str
    status: DashboardStatus
    role: str
    sources: list[int]
    share: Any
    url: str
    updated_by: int
    title: str
    theme: str
    auto_sync: dict[str, Any]
    auto_publish: bool
    is_sync_pending: bool
    is_publish_pending: bool
    is_publish_presentation_pending: bool
    was_published: bool
    published_by: int | None = None
    sequence: int | None = None
    sub_sequence: int | None = None
    engine: str | None = None
    project_id: int | None = None
    workspace_id: int | None = None
    format: str | None = None
    archived: bool | None = None
    tags: list[str] | None = None
    page_count: int | None = None
    shared_by_name: str | None = None
    collection_ids: list[int] | None = None
    personal: bool | None = None
    unavailable_files: list[UnavailableFileType] | None = None
    source_files: list[UnavailableFileType] | None = None
    shared_with_count: int | None = None
    view_link: bool | None = None


class DashboardPlaceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    title: str
    figure_id: str


class DashboardShareParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    auth: DashboardAuth
    notify: bool | None = None


class DashboardShareSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DashboardShareParams


class DashboardSource(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    name: str
    rows: int
    columns: int
    updated_at: str
    workspace_name: str


class DashboardSourcesType(MammothModel):
    model_config = ConfigDict(extra="allow")
    sources: list[DashboardSource]


class DashboardStatus(RootModel[Literal["draft", "published", "archived", "deleted", "error"]]):
    model_config = ConfigDict(defer_build=True)


class DashboardTagsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    tags: list[str] | None = None


class DashboardUnlockResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    token: str
    expires_in: int


class DashboardUnlockSpecType(MammothModel):
    model_config = ConfigDict(extra="forbid")
    password: str


class DashboardViewConfigType(MammothModel):
    model_config = ConfigDict(extra="allow")
    auto_sync: bool
    is_sync_pending: bool
    last_synced_at: str | None = None


class DataviewData(MammothModel):
    model_config = ConfigDict(extra="forbid")
    sequence: Annotated[int | None, Field(ge=-1)] = None
    offset: Annotated[int | None, Field(ge=1.0)] = None
    limit: Annotated[int | None, Field(ge=1.0)] = None
    columns: list[str] | None = None
    condition: dict[str, Any] | None = None
    sort: str | None = None
    raw: bool | None = None


class DateTruncUnit(
    RootModel[
        Literal[
            "SECOND",
            "MINUTE",
            "HOUR",
            "DAY",
            "WEEK",
            "MONTH",
            "QUARTER",
            "YEAR",
            "DECADE",
            "CENTURY",
            "MILLENNIUM",
            "AUTO",
        ]
    ]
):
    model_config = ConfigDict(defer_build=True)


class DefaultStyleParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    styleId: Annotated[str, Field(min_length=1)]


class DefaultStyleResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    style_id: str


class DefaultStyleSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DefaultStyleParams


class DeriveStyleParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    signals: dict[str, Any] | None = None


class DeriveStyleResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    style_tokens: dict[str, Any]


class DeriveStyleSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DeriveStyleParams | None = None


class DescriptorDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    descriptor_ids: Annotated[list[str], Field(min_length=1, max_length=200)]
    filter_state: dict[str, Any] | None = None
    rls_preview_value: str | None = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    period: str | None = None


class DescriptorDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DescriptorDataParams


class DigestPrefResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    enabled: bool
    explicit: bool | None = None
    default_on: bool | None = None


class DigestPrefSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool | None = None


class DraftHeadResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    head_sequence: int
    base_sequence: int | None = None
    count: int
    moves: list[DraftMove] | None = None


class DraftMove(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    user_id: int | None = None
    user_name: str | None = None
    at: str | None = None
    kind: Literal["edit", "assistant", "sync"]
    label: str | None = None


class DrillStep(MammothModel):
    model_config = ConfigDict(extra="forbid")
    key: str | int | float | bool


class DuplicateDashboardResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    swap_job_id: int | None = None


class ElementsOrder(MammothModel):
    model_config = ConfigDict(extra="forbid")
    NORMAL: list[Any] | None = None
    EXPANDED: list[Any] | None = None


class ElementsPanel(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SHOW: bool | None = None
    EXPANDED: bool | None = None
    EXPANDED_STATE: int | None = None
    ELEMENTS_ORDER: ElementsOrder | None = None
    METRIC_GRID_VIEW: bool | None = None


class EmailUpdateOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    enabled: bool
    trigger: Trigger
    frequency: Frequency
    weekday: int | None = None
    monthday: int | None = None
    time_of_day: str
    timezone: str
    numbers: dict[str, Any]
    next_run_at: str | None = None
    last_run_at: str | None = None
    last_status: str | None = None
    last_detail: str | None = None
    last_delivered: int | None = None
    left_out: dict[str, Any] | None = None


class EmailUpdateSettingsBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool
    trigger: Trigger | None = None
    timezone: Annotated[str, Field(min_length=1, max_length=64)]
    frequency: Frequency | None = None
    weekday: Annotated[int | None, Field(le=6)] = None
    monthday: Annotated[int | None, Field(ge=1, le=28)] = None
    time_of_day: str | None = None
    numbers: dict[str, Any] | None = None


class EmailUpdateSubscriptionBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    subscribed: bool


class EmailUpdateSubscriptionOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    available: bool
    subscribed: bool


class EmailUpdateSummaryList(MammothModel):
    model_config = ConfigDict(extra="allow")
    updates: list[EmailUpdateSummaryOut]


class EmailUpdateSummaryOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    collection_id: int | None = None
    dashboard_id: int | None = None
    enabled: bool
    trigger: Trigger
    frequency: Frequency
    last_run_at: str | None = None
    last_status: str | None = None
    last_detail: str | None = None
    last_delivered: int | None = None
    left_out: list[int] | None = None
    unsubscribed: list[str] | None = None


class EmailUpdateTestOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    sent: int


class EmailUpdatesOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    update: EmailUpdateOut | None = None
    people: int
    unsubscribed: list[str]
    boards: list[BoardPreviewOut]
    covered_by: list[str] | None = None


class EmbedPlaceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    origin: str
    renders_30d: int
    last_seen_at: str | None = None


class EngagementActionDay(MammothModel):
    model_config = ConfigDict(extra="allow")
    pdf: int
    link_copy: int
    powerbi: int
    tableau: int
    video: int
    date: str


class EngagementActions(MammothModel):
    model_config = ConfigDict(extra="allow")
    pdf: int
    link_copy: int
    powerbi: int
    tableau: int
    video: int
    daily: list[EngagementActionDay]


class EngagementAnonymous(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    seconds: int


class EngagementDailyPoint(MammothModel):
    model_config = ConfigDict(extra="allow")
    date: str
    views: int
    people: int
    prev_views: int
    prev_people: int


class EngagementDevices(MammothModel):
    model_config = ConfigDict(extra="allow")
    desktop: int
    mobile: int
    tablet: int
    coverage: float


class EngagementEvent(MammothModel):
    model_config = ConfigDict(extra="allow")
    at: str
    kind: Literal["published", "edited", "refreshed", "shared"]
    count: int
    label: str


class EngagementPage(MammothModel):
    model_config = ConfigDict(extra="allow")
    page_id: str
    name: str
    reached: int
    views: int
    avg_s: int | None = None
    tiles: list[EngagementTile]


class EngagementPerson(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    name: str
    email: str | None = None
    visits: int
    seconds: int
    pages_read: int
    last_seen: str | None = None
    status: Literal["engaged", "active", "drifting", "never"]
    daily: list[int]
    shared: bool
    reminded_at: str | None = None
    can_remind: bool


class EngagementPersonResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    name: str
    visits: list[EngagementVisit]


class EngagementPrevTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    people: int
    avg_engaged_s: int | None = None
    questions: int


class EngagementReach(MammothModel):
    model_config = ConfigDict(extra="allow")
    shared: int
    opened: int
    returned: int
    engaged: int
    prev: EngagementReachCounts


class EngagementReachCounts(MammothModel):
    model_config = ConfigDict(extra="allow")
    shared: int
    opened: int
    returned: int
    engaged: int


class EngagementRemindResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sent: list[int]
    skipped: list[EngagementRemindSkip]


class EngagementRemindSkip(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    reason: Literal["not_shared", "opened", "no_email", "recently_reminded", "send_failed"]
    next_at: str | None = None


class EngagementRemindSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    user_ids: Annotated[list[int], Field(min_length=1, max_length=200)]


class EngagementResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    range_days: int
    as_of: str
    published: bool
    published_at: str | None = None
    tz: str
    engaged_rule: EngagementRule
    reach: EngagementReach
    totals: EngagementTotals
    daily: list[EngagementDailyPoint]
    pages: list[EngagementPage]
    people: list[EngagementPerson]
    anonymous: EngagementAnonymous
    hours: list[list[int]]
    surface: EngagementSurface
    devices: EngagementDevices
    actions: EngagementActions
    events: list[EngagementEvent]


class EngagementRule(MammothModel):
    model_config = ConfigDict(extra="allow")
    seconds: int
    pages: int


class EngagementSurface(MammothModel):
    model_config = ConfigDict(extra="allow")
    app: int
    link: int
    embed: int


class EngagementTile(MammothModel):
    model_config = ConfigDict(extra="allow")
    tile_id: str
    title: str | None = None
    seen_pct: float


class EngagementTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    views: int
    people: int
    anon_views: int
    avg_engaged_s: int | None = None
    questions: int
    unanswered: int
    prev: EngagementPrevTotals


class EngagementVisit(MammothModel):
    model_config = ConfigDict(extra="allow")
    started_at: str | None = None
    seconds: int | None = None
    pages: list[EngagementVisitPage]
    device: str | None = None
    surface: Literal["app", "link", "embed"]


class EngagementVisitPage(MammothModel):
    model_config = ConfigDict(extra="allow")
    page_id: str
    name: str
    seconds: int


class ExemplarExtractParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    size: int | None = None
    type: str | None = None
    content: str | None = None
    text: str | None = None
    dataview_id: int | None = None
    table_item_id: int | None = None


class ExemplarExtractResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    spec: dict[str, Any] | None = None
    rejected: dict[str, Any] | None = None
    source: dict[str, Any] | None = None
    palette: list[str] | None = None
    measures: list[str] | None = None
    countable: list[str] | None = None
    brand: dict[str, Any] | None = None
    scopes: list[dict[str, Any]] | None = None


class ExemplarExtractSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ExemplarExtractParams


class ExploreCards(MammothModel):
    model_config = ConfigDict(extra="allow")
    cards: Annotated[list[CardPick] | None, Field(max_length=8)] = None
    compare: ComparePick | None = None


class ExploreColumnOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    internal_name: str
    display_name: str
    type: str


class ExploreDownloadBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    condition: dict[str, Any] | None = None
    sort: str | None = None
    format: Literal["csv", "xlsx"] | None = None


class ExploreJobResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job_id: int


class ExploreMetricBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    condition: dict[str, Any] | None = None


class ExploreMetricOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    param: dict[str, Any]
    display_properties: dict[str, Any]


class ExploreMetricsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    metrics: list[ExploreMetricOut]


class ExplorePanel(MammothModel):
    model_config = ConfigDict(extra="forbid")
    cards: Annotated[list[dict[str, Any]], Field(max_length=40)]
    height: Annotated[int | None, Field(le=4000)] = None
    start: Annotated[list[dict[str, Any]] | None, Field(max_length=40)] = None


class ExplorePanelResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    cards: Annotated[list[dict[str, Any]], Field(max_length=40)]
    height: Annotated[int | None, Field(le=4000)] = None
    start: Annotated[list[dict[str, Any]] | None, Field(max_length=40)] = None


class ExploreResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    page_id: str
    tables: list[ExploreTableOut]
    cards: list[str] | None = None
    downloads: bool
    max_download_rows: int
    open_link: bool | None = None
    view_link: bool | None = None
    sign_in_to_download: bool | None = None
    panels: dict[str, Any] | None = None


class ExploreTableOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    key: str
    name: str
    columns: list[ExploreColumnOut]
    metadata: list[dict[str, Any]]
    format_info: dict[str, Any]


class ExtractBrandParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    url: Annotated[str, Field(min_length=1)]


class ExtractBrandSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ExtractBrandParams


class FeedbackParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    rating: Literal["up", "down", None] | None = None


class FeedbackSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FeedbackParams | None = None


class FigureDrillParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    figure: Annotated[str, Field(min_length=1, max_length=120)]
    series: Annotated[str | None, Field(max_length=120)] = None
    path: Annotated[list[DrillStep], Field(min_length=1, max_length=4)]
    filter_state: dict[str, Any] | None = None
    rls_preview_value: str | None = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None


class FigureDrillResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job_id: int
    descriptor_id: str
    level_field: str
    level_label: str
    grain: str | None = None
    columns: list[str] | None = None


class FigureDrillSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureDrillParams


class FigureIntentParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    intent: str | None = None
    kind: str | None = None
    fields: dict[str, Any] | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class FigureIntentResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    kind: str
    added: dict[str, Any] | None = None
    spec: dict[str, Any] | None = None
    empty: bool | None = None
    caption: str | None = None
    caveat: str | None = None
    text: TextBlockSpec | None = None
    refused: str | None = None
    recipe: FigureRecipeResponse | None = None
    intent_applied: bool


class FigureIntentSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureIntentParams | None = None


class FigureOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    key: str
    label: str
    value: str | None = None


class FigurePageTarget(MammothModel):
    model_config = ConfigDict(extra="forbid")
    id: str | None = None
    new_title: Annotated[str | None, Field(max_length=80)] = None


class FigureRecipeParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    describe: Annotated[str, Field(min_length=1, max_length=500)]
    force_custom: bool | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class FigureRecipeResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    outcome: Literal["library", "custom", "fallback", "refused"]
    kind: str
    message: str
    added: dict[str, Any] | None = None
    actions: list[str] | None = None
    problems: list[str] | None = None


class FigureRecipeSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureRecipeParams


class FigureRowsDescriptorIds(MammothModel):
    model_config = ConfigDict(extra="allow")
    rows: str
    count: str
    total: str | None = None


class FigureRowsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    figure: Annotated[str, Field(min_length=1, max_length=120)]
    series: Annotated[str | None, Field(max_length=120)] = None
    key: str | int | float | bool | None = None
    path: Annotated[list[DrillStep] | None, Field(max_length=4)] = None
    filter_state: dict[str, Any] | None = None
    rls_preview_value: str | None = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None


class FigureRowsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job_id: int
    descriptor_ids: FigureRowsDescriptorIds
    columns: list[str]
    sort: str | None = None
    scale: dict[str, Any]
    applied_filters: list[str] | None = None


class FigureRowsSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureRowsParams


class FormatFloorApplied(MammothModel):
    model_config = ConfigDict(extra="allow")
    filters_added: int | None = None
    pages_added: list[str] | None = None
    cover_added: bool | None = None
    charts_composed: int | None = None


class FormatPreviewNotShown(MammothModel):
    model_config = ConfigDict(extra="allow")
    what: str
    count: int
    reason: str


class FormatPreviewResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    style: str
    charts_carried: int | None = None
    kpis_carried: int | None = None
    filters_carried: int | None = None
    pages_after: int | None = None
    filters_added: int | None = None
    pages_added: list[str] | None = None
    cover_added: bool | None = None
    qa_added: bool | None = None
    not_shown: list[FormatPreviewNotShown] | None = None


class Frequency(RootModel[Literal["daily", "weekdays", "weekly", "monthly"]]):
    model_config = ConfigDict(defer_build=True)


class FunctionExpressionValue(MammothModel):
    model_config = ConfigDict(extra="forbid")
    FUNCTION: Literal["SUM", "COUNT", "AVG", "MIN", "MAX", "STDDEV", "DISTINCT_COUNT", "INT", "ABS"]
    ARGUMENT: str | None = None


class FunnelOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    UNIQUE: str
    TIMESTAMP: str
    SOURCE: str
    VALUES: Annotated[list[str], Field(min_length=2)]


class FunnelQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SEQUENCE_NUMBER: int | None = None
    CONDITION: ConditionFilter | None = None
    FUNNEL: FunnelOperationParam


class GenerateDashboardV3Params(MammothModel):
    model_config = ConfigDict(extra="forbid")
    intent: str | None = None
    dataview_id: Annotated[int, Field(ge=1.0)]
    format: Literal["dashboard", "presentation", "document", "qa", None] | None = None
    contexts: list[str] | None = None
    client_turn_id: str | None = None
    title: Annotated[str | None, Field(max_length=200)] = None
    structure: Annotated[str | None, Field(max_length=40)] = None
    design_from: Annotated[int | None, Field(ge=1)] = None
    also_dataview_ids: Annotated[list[int] | None, Field(max_length=4)] = None


class GenerateDashboardV3Spec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: GenerateDashboardV3Params


class Highlights(MammothModel):
    model_config = ConfigDict(extra="allow")
    facts: list[explore_highlights_Fact] | None = None
    quiet: bool | None = None


class HighlightsAsk(MammothModel):
    model_config = ConfigDict(extra="forbid")
    number: Annotated[str, Field(min_length=1, max_length=200)]
    breakdown: Annotated[str, Field(min_length=1, max_length=200)]
    groups: Annotated[list[Total], Field(max_length=500)]
    months: Annotated[list[Total] | None, Field(max_length=500)] = None


class ImportWorkbookForm(MammothModel):
    model_config = ConfigDict(extra="forbid")
    file: str
    project_id: int | None = None


class JobResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job: JobSchema


class JobSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: Annotated[int, Field(ge=0.0)]
    status: Literal["success", "failure", "processing", "error"]
    response: dict[str, Any] | list[Any]
    last_updated_at: str
    created_at: str
    path: str
    operation: str


class LeftOut(MammothModel):
    model_config = ConfigDict(extra="forbid")
    item: str
    reason: str


class LiveChartBroken(MammothModel):
    model_config = ConfigDict(extra="allow")
    reasons: list[str]
    since: str


class LiveChartListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    items: list[LiveChartRef]


class LiveChartOrigin(MammothModel):
    model_config = ConfigDict(extra="forbid")
    session_id: Annotated[str, Field(min_length=1, max_length=64)]
    message_id: Annotated[str, Field(min_length=1, max_length=64)]
    chart_index: Annotated[int, Field(ge=0.0, le=99.0)]


class LiveChartRef(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    message_id: str
    chart_index: int
    state: Literal["pending", "live", "failed", "broken"]
    audience: Literal["workspace", "public", "sites"]
    view_name: str | None = None


class LiveChartResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    title: str
    token: str
    state: Literal["pending", "live", "failed", "broken"]
    audience: Literal["workspace", "public", "sites"]
    allowed_origins: list[str]
    view_id: int
    view_name: str | None = None
    figure: dict[str, Any] | None = None
    derived: dict[str, Any] | None = None
    data_updated_at: int | None = None
    broken: LiveChartBroken | None = None
    created_at: str
    embed_url: str
    share_url: str
    embed_snippet: str | None = None
    oembed: bool


class LiveChartUsageResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    embeds: list[EmbedPlaceResponse]
    dashboards: list[DashboardPlaceResponse]
    link_views_30d: int


class MetricExpression(MammothModel):
    model_config = ConfigDict(extra="forbid")
    TYPE: MetricExpressionType
    VALUE: FunctionExpressionValue | str | int | float


class MetricExpressionType(RootModel[Literal["FUNCTION", "OPERATOR", "NUMBER"]]):
    model_config = ConfigDict(defer_build=True)


class MetricOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    EXPRESSION: list[MetricExpression | list[MetricExpression]] | SqlMetricExpression
    AS: str
    INTERNAL_NAME: str | None = None


class MetricQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SEQUENCE_NUMBER: int | None = None
    CONDITION: ConditionFilter | None = None
    METRIC: MetricOperationParam


class NumberCheck(MammothModel):
    model_config = ConfigDict(extra="forbid")
    brief_says: str
    about: str
    data_shows: str | None = None


class ObjectJobSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    status_code: int | None = None
    job_id: int | None = None
    failure_reason: str | None = None


class OkResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    ok: bool


class OwnDataAcceptParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    choice: Literal["proposal", "partial", "reshape"] | None = None
    exclude: Annotated[list[str] | None, Field(max_length=20)] = None


class OwnDataAcceptSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: OwnDataAcceptParams


class OwnDataRunResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    status: str | None = None
    stage: str | None = None
    file_name: str | None = None
    dataset_id: int | None = None
    dataview_id: int | None = None
    job_id: int | None = None
    error: str | None = None
    updated_at: str | None = None
    proposal: dict[str, Any] | None = None
    sheets: list[OwnDataSheetChoice] | None = None


class OwnDataSheetChoice(MammothModel):
    model_config = ConfigDict(extra="allow")
    name: str
    rows: int | None = None


class OwnDataSheetParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    sheet: Annotated[str, Field(min_length=1, max_length=255)]


class OwnDataSheetSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: OwnDataSheetParams


class OwnDataStartParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ingest_job_id: Annotated[int | None, Field(ge=1)] = None
    dataset_id: Annotated[int | None, Field(ge=1)] = None
    dataview_id: Annotated[int | None, Field(ge=1)] = None
    file_name: Annotated[str | None, Field(max_length=255)] = None


class OwnDataStartSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: OwnDataStartParams


class PageTableParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataview_id: Annotated[int | None, Field(ge=1)] = None
    dataset_id: Annotated[int | None, Field(ge=1)] = None


class PdfExportParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    data: dict[str, Any] | None = None
    paper: str | None = None
    carousel: bool | None = None
    compare: dict[str, Any] | None = None


class PdfExportSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PdfExportParams


class PendingTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    slug: str | None = None


class PivotAggregateItem(MammothModel):
    model_config = ConfigDict(extra="forbid")
    FUNCTION: Literal[
        "COUNT", "SUM", "MIN", "MAX", "AVG", "STDDEV", "PERCENTAGE", "DISTINCT_COUNT", "CONCAT"
    ]
    AS: str
    INTERNAL_NAME: str
    COLUMN: str | None = None
    AGGREGATION: (
        Literal["COUNT", "SUM", "MIN", "MAX", "AVG", "STDDEV", "DISTINCT_COUNT", None] | None
    ) = None


class PivotOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SELECT: Annotated[list[PivotAggregateItem], Field(min_length=1)]
    GROUP_BY: list[dataview_schema_PivotGroupByItem] | None = None
    REPLACE: BulkReplaceOperationParam | None = None


class PivotQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SEQUENCE_NUMBER: int | None = None
    CONDITION: ConditionFilter | None = None
    PIVOT: PivotOperationParam


class PlanPageParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    intent: str | None = None
    archetype: str | None = None
    kind: str | None = None
    fields: dict[str, Any] | None = None
    page_id: str | None = None
    dataset: PageTableParams | None = None


class PlanPageResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    page: dict[str, Any]
    composed: bool
    message: str | None = None
    preview: list[dict[str, Any]] | None = None
    too_small: str | None = None


class PlanPageSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PlanPageParams | None = None


class PowerBiPreflightResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    exportable: bool
    blocked_reason: str | None = None
    figures_total: int | None = None
    figures_exported: int | None = None
    figures_refused: int | None = None
    degraded: bool | None = None
    refusals: list[PowerBiRefusal] | None = None
    row_count: int | None = None
    column_count: int | None = None


class PowerBiRefusal(MammothModel):
    model_config = ConfigDict(extra="allow")
    title: str
    reason: str


class PresenceParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    client_id: Annotated[str, Field(min_length=1, max_length=64)]
    page_id: Annotated[str | None, Field(max_length=128)] = None
    tile_id: Annotated[str | None, Field(max_length=128)] = None
    busy_tile_id: Annotated[str | None, Field(max_length=128)] = None
    idle: bool | None = None
    since: int | None = None
    leave: bool | None = None


class PresenceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    others: list[PresentEditor] | None = None
    status: BoardStatusModel
    head: DraftHeadResponse | None = None


class PresenceSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PresenceParams


class PresentEditor(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    user_name: str | None = None
    page_id: str | None = None
    tile_id: str | None = None
    busy_tile_id: str | None = None
    idle: bool | None = None


class PreviewTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataview_id: Annotated[int | None, Field(ge=1)] = None
    target_dataset_id: Annotated[int | None, Field(ge=1)] = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    table_item_id: Annotated[int | None, Field(ge=1)] = None
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None


class PreviewTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    canvas: dict[str, Any]
    plan: dict[str, Any] | None = None
    specs: dict[str, Any] | None = None
    meta: dict[str, Any] | None = None
    mapping: dict[str, Any]
    fidelity: dict[str, Any]
    target_fields: dict[str, Any] | None = None
    results: dict[str, Any] | None = None
    coverage: dict[str, Any] | None = None


class PreviewTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PreviewTemplateParams


class PublicTemplateListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    templates: list[dict[str, Any]] | None = None
    total: int | None = None
    use_cases: list[dict[str, Any]] | None = None
    functions: list[dict[str, Any]] | None = None
    industries: list[dict[str, Any]] | None = None
    formats: list[dict[str, Any]] | None = None


class PublicTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    template: dict[str, Any]


class QaInsightsFeedback(MammothModel):
    model_config = ConfigDict(extra="allow")
    up: int
    down: int


class QaInsightsFields(MammothModel):
    model_config = ConfigDict(extra="allow")
    measure: str | None = None
    dimension: str | None = None


class QaInsightsGroup(MammothModel):
    model_config = ConfigDict(extra="allow")
    text: str
    count: int
    last_asked_at: str
    down: int
    up: int
    unanswered: int
    fields: QaInsightsFields | None = None


class QaInsightsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    range_days: int
    questions_total: int
    feedback: QaInsightsFeedback
    groups: list[QaInsightsGroup]


class QaSettingsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    allow_viewer_qa: bool


class QaSettingsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    allow_viewer_qa: bool
    can_manage: bool | None = None
    public_link: bool | None = None


class QaSettingsSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: QaSettingsParams


class RecordPlacementParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dashboard_id: Annotated[int, Field(ge=1.0)]
    figure_id: Annotated[str, Field(min_length=1, max_length=64)]


class RecordPlacementSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RecordPlacementParams


class RenameSessionParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(min_length=1, max_length=200)]


class RenameSessionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RenameSessionParams


class RenameTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(min_length=1, max_length=80)]
    description: Annotated[str | None, Field(max_length=240)] = None


class RenameTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RenameTemplateParams


class RenderFigureSvgResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    svg: str


class RenderFigureSvgSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    spec: dict[str, Any]
    style_id: str | None = None


class ResolveTemplateMappingParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataview_id: Annotated[int | None, Field(ge=1)] = None
    target_dataset_id: Annotated[int | None, Field(ge=1)] = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class ResolveTemplateMappingResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    mapping: dict[str, Any]
    fidelity: dict[str, Any]
    target_fields: dict[str, Any] | None = None


class ResolveTemplateMappingSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ResolveTemplateMappingParams


class RestoreCanvasParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    target_sequence: Annotated[int, Field(ge=1.0)]
    base_sequence: int | None = None
    history_index: int | None = None
    activity: dict[str, Any] | None = None


class RestoreCanvasSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RestoreCanvasParams


class ReviewContextParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    scope: str | None = None
    note: Annotated[str | None, Field(max_length=1000)] = None
    fresh: bool | None = None


class ReviewContextSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ReviewContextParams | None = None


class RlsAssignmentEntry(MammothModel):
    model_config = ConfigDict(extra="forbid")
    email: str
    all_access: bool | None = None
    values: list[str] | None = None


class RlsAssignmentView(MammothModel):
    model_config = ConfigDict(extra="allow")
    email: str
    all_access: bool
    values: list[str]
    value_missing: bool


class RlsAssignmentsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    assignments: list[RlsAssignmentEntry] | None = None


class RlsAssignmentsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    enabled: bool
    filter_column: str | None = None
    assignments: list[RlsAssignmentView]


class RlsAssignmentsSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RlsAssignmentsParams


class RlsColumnsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    columns: list[str]


class RlsDistinctValuesResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    column: str
    total: int
    values: list[Any]


class RosterColumn(MammothModel):
    model_config = ConfigDict(extra="allow")
    name: str
    label: str
    type: str
    cardinality: int | None = None
    non_empty: int | None = None
    min: float | None = None
    max: float | None = None
    null_rate: float | None = None
    distinct_count: int | None = None
    semantic: str | None = None
    agg: str | None = None
    per_unit: bool | None = None
    currency: str | None = None
    currency_assumed: bool | None = None
    distinct_per: list[str] | None = None
    samples: list[str] | None = None
    top_share: float | None = None
    has_empty: bool | None = None
    identifier: bool | None = None
    sensitive: bool | None = None
    min_date: str | None = None
    max_date: str | None = None
    span_months: int | None = None
    as_of_like: bool | None = None
    on_board: bool | None = None


class RosterCorrelation(MammothModel):
    model_config = ConfigDict(extra="allow")
    a: str
    b: str
    r: float


class RosterGeoDim(MammothModel):
    model_config = ConfigDict(extra="allow")
    field: str
    scope: str


class RosterHierarchy(MammothModel):
    model_config = ConfigDict(extra="allow")
    outer: str
    inner: str


class RosterSignals(MammothModel):
    model_config = ConfigDict(extra="allow")
    correlations: list[RosterCorrelation] | None = None
    hierarchy: RosterHierarchy | None = None
    ledger_field: str | None = None
    geo_dims: list[RosterGeoDim] | None = None


class SaveCanvasParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    canvas: dict[str, Any]
    base_sequence: int | None = None
    activity: dict[str, Any] | None = None
    prefer: Literal["mine", "theirs", None] | None = None
    base_canvas: dict[str, Any] | None = None
    loaded_sequence: int | None = None
    prefer_for_head: int | None = None
    accepts_merge: bool | None = None


class SaveCanvasResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sequence: int
    merged: bool | None = None
    merged_moves: DraftHeadResponse | None = None
    bake_job_id: int
    recomposed: bool | None = None
    changed_tiles: int | None = None
    seeded_pages: list[str] | None = None
    format_floor: FormatFloorApplied | None = None


class SaveCanvasSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SaveCanvasParams


class SaveTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dashboard_id: Annotated[int, Field(ge=1.0)]
    title: Annotated[str, Field(min_length=1, max_length=80)]
    description: Annotated[str | None, Field(max_length=240)] = None


class SaveTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SaveTemplateParams


class SelectQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SEQUENCE_NUMBER: int | None = None
    CONDITION: ConditionFilter | None = None
    SELECT: str


class SessionListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    mine: list[dict[str, Any]] | None = None
    shared: list[dict[str, Any]] | None = None


class SessionResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    session: dict[str, Any]


class ShareDashboardHtmlType(MammothModel):
    model_config = ConfigDict(extra="allow")
    html: str
    title: str
    id: int
    auth_type: str
    was_published: bool
    project_id: int | None = None
    workspace_id: int | None = None


class ShowRows(MammothModel):
    model_config = ConfigDict(extra="allow")
    on: Literal["breakdown", "month"]
    values: list[str]


class SignatureListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    signatures: list[dict[str, Any]] | None = None


class SignatureParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    logo: str | None = None
    footer: str | None = None
    link: str | None = None
    align: str | None = None
    layout: str | None = None


class SignatureResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    signature: dict[str, Any]


class SignatureSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SignatureParams | None = None


class SourceChooseParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    choice_id: Annotated[str, Field(min_length=1, max_length=200)]


class SourceChooseSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SourceChooseParams


class SourceConnectChoice(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: str
    label: str


class SourceConnectSource(MammothModel):
    model_config = ConfigDict(extra="allow")
    key: str
    builtin: str | None = None
    name: str
    table: str
    subject: str
    columns: list[str]
    asks: dict[str, Any]
    set_up: bool
    export: str | None = None


class SourceConnectView(MammothModel):
    model_config = ConfigDict(extra="allow")
    source: SourceConnectSource | None = None
    stage: str | None = None
    error: str | None = None
    choices: list[SourceConnectChoice] | None = None
    account: str | None = None
    refresh: str | None = None
    dataset_id: int | None = None
    dataview_id: int | None = None


class SourceFinishParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, Field(min_length=1, max_length=4096)]
    state: Annotated[str, Field(min_length=1, max_length=200)]


class SourceFinishSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SourceFinishParams


class SourceSignInParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    values: Annotated[list[str] | None, Field(max_length=4)] = None


class SourceSignInSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SourceSignInParams | None = None


class SourceSignInUrl(MammothModel):
    model_config = ConfigDict(extra="allow")
    oauth_url: str


class SqlMetricExpression(MammothModel):
    model_config = ConfigDict(extra="forbid")
    USER_QUERY: str


class SqlQueryDataResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    data: list[dict[str, Any]]


class StartScreenResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    items: list[StartTileResponse]


class StartTileResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    title: str
    token: str
    state: Literal["pending", "live", "broken"]
    view_name: str | None = None
    on_home: bool | None = None


class StringPropFilter(MammothModel):
    model_config = ConfigDict(extra="forbid")
    CASE: Literal["CASE-INSENSITIVE", "CASE-SENSITIVE", None] | None = None


class StyleListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    styles: list[dict[str, Any]] | None = None


class StylePresetsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    presets: list[dict[str, Any]] | None = None


class StyleResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    style: dict[str, Any]


class StyleTokensResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    tokens: dict[str, Any]


class SwapDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataview_id: Annotated[int | None, Field(ge=1)] = None
    dataset_id: Annotated[int | None, Field(ge=1)] = None
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None
    currency: Annotated[str | None, Field(max_length=8)] = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class SwapDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SwapDataParams


class SwapFitParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataview_ids: Annotated[list[int] | None, Field(min_length=1, max_length=60)] = None
    target_dataset_ids: Annotated[list[int] | None, Field(min_length=1, max_length=60)] = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    include_over_budget: bool | None = None
    seconds_budget: Annotated[float | None, Field(le=30)] = None


class SwapFitSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SwapFitParams


class TagMergeParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    target_id: int


class TagRenameParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    name: str


class TallyMapSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    date: str | None = None
    voucher_type: str | None = None
    voucher_type_fixed: str | None = None
    voucher_number: str | None = None
    ledger: str | None = None
    amount: str | None = None
    dr_cr: str | None = None
    other_side: Annotated[str | None, Field(max_length=200)] = None
    narration: str | None = None


class TemplateDetailResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    template: dict[str, Any]
    self_fit: dict[str, Any]
    source_dashboard_id: int
    explore: dict[str, Any] | None = None


class TemplateFitResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    fits: list[dict[str, Any]] | None = None
    dataview_id: int


class TemplateListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    templates: list[dict[str, Any]] | None = None
    use_cases: list[dict[str, Any]] | None = None
    functions: list[dict[str, Any]] | None = None
    industries: list[dict[str, Any]] | None = None
    formats: list[dict[str, Any]] | None = None


class TextBlockSpec(MammothModel):
    model_config = ConfigDict(extra="allow")
    kind: str
    title: str | None = None
    text: str


class Total(MammothModel):
    model_config = ConfigDict(extra="forbid")
    key: Annotated[str, Field(max_length=200)]
    total: float


class TrackActionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    action: str


class TrackHeartbeatSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str
    page_id: Annotated[str | None, Field(max_length=200)] = None
    visible_tiles: Annotated[list[str] | None, Field(max_length=200)] = None


class TrackViewResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    session_id: str | None = None


class TrackViewSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    viewport_w: Annotated[int | None, Field(le=100000)] = None
    surface: Annotated[str | None, Field(max_length=24)] = None
    page_id: Annotated[str | None, Field(max_length=200)] = None


class Trigger(RootModel[Literal["new_data", "schedule"]]):
    model_config = ConfigDict(defer_build=True)


class UnavailableFileType(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    name: str


class UnpublishedAuthor(MammothModel):
    model_config = ConfigDict(extra="allow")
    user_id: int
    user_name: str | None = None
    count: int


class UnpublishedChange(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: str
    sequence: int | None = None
    user_id: int | None = None
    user_name: str | None = None
    at: str | None = None
    kind: Literal["edit", "assistant", "sync", "undo"]
    label: str | None = None
    scopes: list[dict[str, Any]] | None = None


class UnpublishedChangesResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    published_sequence: int
    head_sequence: int
    published_history_index: int | None = None
    count: int
    changes: list[UnpublishedChange] | None = None


class UseTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    project_id: Annotated[int, Field(ge=1.0)]
    request_token: Annotated[str | None, Field(max_length=64)] = None
    style_id: Annotated[str | None, Field(max_length=128)] = None
    mode: Literal["light", "dark", None] | None = None
    show_summary: bool | None = None
    show_filters: bool | None = None
    kpi_style: Literal["cards", "accent", "tinted", "strip", None] | None = None
    insight_style: Literal["list", "tinted", "cards", "numbered", "banner", None] | None = None
    header_treatment: Literal["photo", "pattern", "gradient", "plain", None] | None = None


class UseTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: UseTemplateParams


class V3DashboardMetaType(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    title: str
    share: DashboardAuthResponse | None = None
    url: str
    engine: str | None = None
    was_published: bool
    sources: list[int] | None = None
    auto_sync: dict[str, Any] | None = None
    auto_publish: bool | None = None
    is_sync_pending: bool | None = None
    is_publish_pending: bool | None = None
    is_publish_presentation_pending: bool | None = None
    unpublished_authors: list[UnpublishedAuthor] | None = None
    role: str | None = None
    project_id: int | None = None
    tables_project_id: int | None = None
    unavailable_files: list[UnavailableFileType] | None = None


class VideoStateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    status: Literal["none", "ready", "stale"]
    stale: bool
    sequence: int | None = None
    seconds: float | None = None
    bytes: int | None = None
    url: str | None = None
    blocked: Literal["rls", None] | None = None
    blocked_reason: str | None = None


class ViewAsPeopleResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    rls_column: str | None = None
    people: list[ViewAsPersonSchema]


class ViewAsPersonSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    email: str
    name: str
    via: str
    rows: str
    values: list[str] | None = None


class ViewLinkParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = None
    columns: list[str] | None = None


class ViewLinkResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    exists: bool
    live: bool | None = None
    ready: bool | None = None
    sample_data: bool | None = None
    dashboard_id: int | None = None
    url: str | None = None
    type_of_auth: str | None = None
    auto_publish: bool | None = None
    downloads: bool | None = None
    columns: list[str] | None = None
    views_30d: int | None = None
    settled: bool | None = None
    ask_columns: list[str] | None = None
    never_columns: list[str] | None = None


class ViewLinkSettingsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    all_columns: bool | None = None
    columns: list[str] | None = None
    downloads: bool | None = None
    up_to_date: bool | None = None


class ViewLinkSettingsSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ViewLinkSettingsParams


class ViewLinkSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ViewLinkParams | None = None


class VisibilityParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    visibility: str


class VisibilitySpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: VisibilityParams


class VolatileQueryBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    param: (
        PivotQueryParam
        | MetricQueryParam
        | SelectQueryParam
        | FunnelQueryParam
        | WidthBucketsQueryParam
    )
    display_properties: VolatileQueryDisplayProperties | None = None


class VolatileQueryDisplayProperties(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SORT: list[list[str]] | None = None
    FORMAT_INFO: dict[str, Any] | None = None
    COLUMN_WIDTHS: dict[str, Any] | None = None
    HIDDEN_COLUMNS: list[str] | None = None
    COLUMN_NAMES: dict[str, Any] | None = None
    COLUMN_ORDER: dict[str, Any] | None = None
    REVERT_COLUMN_NAMES: list[str] | None = None
    EXPLORE_PANEL: dict[str, Any] | None = None
    TALLY_EXPORT: TallyMapSpec | None = None
    ASK_EXPLORE_PANEL: dict[str, Any] | None = None
    ELEMENTS_PANEL: ElementsPanel | None = None
    WHITESPACE_HIGHLIGHTED_COLUMNS_IN_GRID: list[str] | None = None
    WHITESPACE_HIGHLIGHTED_COLUMNS_IN_EXPLORE_SECTION: list[str] | None = None
    LIMIT: Annotated[int | None, Field(ge=1)] = None
    SKIP: int | None = None
    CONDITION: ConditionFilter | None = None
    USE_SCIENTIFIC_FORMAT: bool | None = None


class WidgetDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    widget_id: Annotated[
        str,
        Field(
            pattern="^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
        ),
    ]
    global_filters: dict[str, Any] | None = None
    drilldown_filters: dict[str, Any] | None = None


class WidgetDataResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    data: list[dict[str, Any]]


class WidgetDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: WidgetDataParams


class WidthBucketsOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    COLUMN: str
    RESOLUTION: float | None = None


class WidthBucketsQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SEQUENCE_NUMBER: int | None = None
    CONDITION: ConditionFilter | None = None
    WIDTH_BUCKETS: WidthBucketsOperationParam


class WritingRequestResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    queued: bool


class apiv2_mmai_dashboards_v3_schema_AskSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AskParams


class dataview_schema_PivotGroupByItem(MammothModel):
    model_config = ConfigDict(extra="forbid")
    COLUMN: str
    RESOLUTION: str | int | None = None
    TRUNCATE: DateTruncUnit | None = None
    INTERNAL_NAME: str


class explore_highlights_Fact(MammothModel):
    model_config = ConfigDict(extra="allow")
    kind: Literal["top", "runner_up", "other_side", "sides", "month_jump"]
    label: str
    hero: str
    text: str
    values: dict[str, Any]
    formats: dict[str, Any]
    show: ShowRows


class mmai_dashboard_schema_OpValues(RootModel[Literal["add", "replace"]]):
    model_config = ConfigDict(defer_build=True)


class mmai_dashboard_schema_PathValues(
    RootModel[Literal["intent", "title", "theme", "pages", "filters"]]
):
    model_config = ConfigDict(defer_build=True)


class mmai_dashboards_v3_schema_ChatHistoryResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    messages: list[dict[str, Any]] | None = None
    sequence: int
    history_index: int | None = None
    revisions: list[ChatRevision] | None = None


class mmai_dashboards_v3_schema_SwapFitResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    fits: list[dict[str, Any]] | None = None
    cell_budget: int
    sample_dataview_ids: list[int] | None = None
    seconds_spent: float | None = None
    seconds_budget: float | None = None


AskSpec = apiv2_mmai_dashboards_v3_schema_AskSpec

PivotGroupByItem = dataview_schema_PivotGroupByItem

Fact = explore_highlights_Fact

OpValues = mmai_dashboard_schema_OpValues

PathValues = mmai_dashboard_schema_PathValues

ChatHistoryResponse = mmai_dashboards_v3_schema_ChatHistoryResponse

SwapFitResponse = mmai_dashboards_v3_schema_SwapFitResponse

__all__ = [
    "AddPagesParams",
    "AddPagesResponse",
    "AddPagesSpec",
    "AddTextBlockParams",
    "AddTextBlockResponse",
    "AddTextBlockSpec",
    "AdhocQueryParams",
    "AdhocQueryResponse",
    "AdhocQuerySpec",
    "AppendFigureParams",
    "AppendFigureResponse",
    "AppendFigureSpec",
    "ApplyContextReviewParams",
    "ApplyContextReviewSpec",
    "ApplyTemplateParams",
    "ApplyTemplateSpec",
    "ArrangeStartScreenParams",
    "ArrangeStartScreenSpec",
    "AskParams",
    "AttachmentAction",
    "AttachmentCard",
    "AttachmentColour",
    "AttachmentIntentForm",
    "AttachmentJob",
    "AttachmentResponse",
    "AttachmentSignals",
    "AudienceAnonymous",
    "AudienceCountries",
    "AudienceCountry",
    "AudienceDailyPoint",
    "AudienceDevices",
    "AudienceNeverOpened",
    "AudiencePage",
    "AudiencePrevTotals",
    "AudienceResponse",
    "AudienceSummaryItem",
    "AudienceSummaryResponse",
    "AudienceTile",
    "AudienceTotals",
    "AudienceViewer",
    "AudienceViewport",
    "BoardPreviewOut",
    "BoardStatusModel",
    "BriefAsk",
    "BulkReplaceDynamicValueParam",
    "BulkReplaceGroupParam",
    "BulkReplaceMatchesPageParam",
    "BulkReplaceOperationParam",
    "BulkWidgetDataParams",
    "BulkWidgetDataSpec",
    "CanvasMeta",
    "CanvasResponse",
    "CardPick",
    "ChangeAudienceParams",
    "ChangeAudienceSpec",
    "ChartTypeItem",
    "ChartTypeListResponse",
    "ChartTypeNeed",
    "ChartTypeParams",
    "ChartTypeSpec",
    "ChatAttachmentResponse",
    "ChatEditParams",
    "ChatEditSpec",
    "ChatRevision",
    "ColumnRoster",
    "CommentParams",
    "CommentSpec",
    "ComparePick",
    "ConditionFilter",
    "ContextExtractParams",
    "ContextExtractResponse",
    "ContextExtractSpec",
    "ContextListResponse",
    "ContextParams",
    "ContextResponse",
    "ContextSpec",
    "CreateBlankParams",
    "CreateBlankResponse",
    "CreateBlankSpec",
    "CreateLiveChartParams",
    "CreateLiveChartResponse",
    "CreateLiveChartSpec",
    "CreateSessionParams",
    "CreateSessionSpec",
    "CreatorDashboardHtmlType",
    "CustomChartAction",
    "CustomStyleParams",
    "CustomStyleSpec",
    "DashboardAction",
    "DashboardActionParams",
    "DashboardActionSpec",
    "DashboardAnalyticsResponse",
    "DashboardArchiveParams",
    "DashboardAuth",
    "DashboardAuthResponse",
    "DashboardEditParams",
    "DashboardEditSpec",
    "DashboardListSchema",
    "DashboardModelType",
    "DashboardPlaceResponse",
    "DashboardShareParams",
    "DashboardShareSpec",
    "DashboardSource",
    "DashboardSourcesType",
    "DashboardStatus",
    "DashboardTagsParams",
    "DashboardUnlockResponse",
    "DashboardUnlockSpecType",
    "DashboardViewConfigType",
    "DataviewData",
    "DateTruncUnit",
    "DefaultStyleParams",
    "DefaultStyleResponse",
    "DefaultStyleSpec",
    "DeriveStyleParams",
    "DeriveStyleResponse",
    "DeriveStyleSpec",
    "DescriptorDataParams",
    "DescriptorDataSpec",
    "DigestPrefResponse",
    "DigestPrefSpec",
    "DraftHeadResponse",
    "DraftMove",
    "DrillStep",
    "DuplicateDashboardResponse",
    "ElementsOrder",
    "ElementsPanel",
    "EmailUpdateOut",
    "EmailUpdateSettingsBody",
    "EmailUpdateSubscriptionBody",
    "EmailUpdateSubscriptionOut",
    "EmailUpdateSummaryList",
    "EmailUpdateSummaryOut",
    "EmailUpdateTestOut",
    "EmailUpdatesOut",
    "EmbedPlaceResponse",
    "EngagementActionDay",
    "EngagementActions",
    "EngagementAnonymous",
    "EngagementDailyPoint",
    "EngagementDevices",
    "EngagementEvent",
    "EngagementPage",
    "EngagementPerson",
    "EngagementPersonResponse",
    "EngagementPrevTotals",
    "EngagementReach",
    "EngagementReachCounts",
    "EngagementRemindResponse",
    "EngagementRemindSkip",
    "EngagementRemindSpec",
    "EngagementResponse",
    "EngagementRule",
    "EngagementSurface",
    "EngagementTile",
    "EngagementTotals",
    "EngagementVisit",
    "EngagementVisitPage",
    "ExemplarExtractParams",
    "ExemplarExtractResponse",
    "ExemplarExtractSpec",
    "ExploreCards",
    "ExploreColumnOut",
    "ExploreDownloadBody",
    "ExploreJobResponse",
    "ExploreMetricBody",
    "ExploreMetricOut",
    "ExploreMetricsResponse",
    "ExplorePanel",
    "ExplorePanelResponse",
    "ExploreResponse",
    "ExploreTableOut",
    "ExtractBrandParams",
    "ExtractBrandSpec",
    "FeedbackParams",
    "FeedbackSpec",
    "FigureDrillParams",
    "FigureDrillResponse",
    "FigureDrillSpec",
    "FigureIntentParams",
    "FigureIntentResponse",
    "FigureIntentSpec",
    "FigureOut",
    "FigurePageTarget",
    "FigureRecipeParams",
    "FigureRecipeResponse",
    "FigureRecipeSpec",
    "FigureRowsDescriptorIds",
    "FigureRowsParams",
    "FigureRowsResponse",
    "FigureRowsSpec",
    "FormatFloorApplied",
    "FormatPreviewNotShown",
    "FormatPreviewResponse",
    "Frequency",
    "FunctionExpressionValue",
    "FunnelOperationParam",
    "FunnelQueryParam",
    "GenerateDashboardV3Params",
    "GenerateDashboardV3Spec",
    "Highlights",
    "HighlightsAsk",
    "ImportWorkbookForm",
    "JobResponse",
    "JobSchema",
    "LeftOut",
    "LiveChartBroken",
    "LiveChartListResponse",
    "LiveChartOrigin",
    "LiveChartRef",
    "LiveChartResponse",
    "LiveChartUsageResponse",
    "MetricExpression",
    "MetricExpressionType",
    "MetricOperationParam",
    "MetricQueryParam",
    "NumberCheck",
    "ObjectJobSchema",
    "OkResponse",
    "OwnDataAcceptParams",
    "OwnDataAcceptSpec",
    "OwnDataRunResponse",
    "OwnDataSheetChoice",
    "OwnDataSheetParams",
    "OwnDataSheetSpec",
    "OwnDataStartParams",
    "OwnDataStartSpec",
    "PageTableParams",
    "PdfExportParams",
    "PdfExportSpec",
    "PendingTemplateResponse",
    "PivotAggregateItem",
    "PivotOperationParam",
    "PivotQueryParam",
    "PlanPageParams",
    "PlanPageResponse",
    "PlanPageSpec",
    "PowerBiPreflightResponse",
    "PowerBiRefusal",
    "PresenceParams",
    "PresenceResponse",
    "PresenceSpec",
    "PresentEditor",
    "PreviewTemplateParams",
    "PreviewTemplateResponse",
    "PreviewTemplateSpec",
    "PublicTemplateListResponse",
    "PublicTemplateResponse",
    "QaInsightsFeedback",
    "QaInsightsFields",
    "QaInsightsGroup",
    "QaInsightsResponse",
    "QaSettingsParams",
    "QaSettingsResponse",
    "QaSettingsSpec",
    "RecordPlacementParams",
    "RecordPlacementSpec",
    "RenameSessionParams",
    "RenameSessionSpec",
    "RenameTemplateParams",
    "RenameTemplateSpec",
    "RenderFigureSvgResponse",
    "RenderFigureSvgSpec",
    "ResolveTemplateMappingParams",
    "ResolveTemplateMappingResponse",
    "ResolveTemplateMappingSpec",
    "RestoreCanvasParams",
    "RestoreCanvasSpec",
    "ReviewContextParams",
    "ReviewContextSpec",
    "RlsAssignmentEntry",
    "RlsAssignmentView",
    "RlsAssignmentsParams",
    "RlsAssignmentsResponse",
    "RlsAssignmentsSpec",
    "RlsColumnsResponse",
    "RlsDistinctValuesResponse",
    "RosterColumn",
    "RosterCorrelation",
    "RosterGeoDim",
    "RosterHierarchy",
    "RosterSignals",
    "SaveCanvasParams",
    "SaveCanvasResponse",
    "SaveCanvasSpec",
    "SaveTemplateParams",
    "SaveTemplateSpec",
    "SelectQueryParam",
    "SessionListResponse",
    "SessionResponse",
    "ShareDashboardHtmlType",
    "ShowRows",
    "SignatureListResponse",
    "SignatureParams",
    "SignatureResponse",
    "SignatureSpec",
    "SourceChooseParams",
    "SourceChooseSpec",
    "SourceConnectChoice",
    "SourceConnectSource",
    "SourceConnectView",
    "SourceFinishParams",
    "SourceFinishSpec",
    "SourceSignInParams",
    "SourceSignInSpec",
    "SourceSignInUrl",
    "SqlMetricExpression",
    "SqlQueryDataResponse",
    "StartScreenResponse",
    "StartTileResponse",
    "StringPropFilter",
    "StyleListResponse",
    "StylePresetsResponse",
    "StyleResponse",
    "StyleTokensResponse",
    "SwapDataParams",
    "SwapDataSpec",
    "SwapFitParams",
    "SwapFitSpec",
    "TagMergeParams",
    "TagRenameParams",
    "TallyMapSpec",
    "TemplateDetailResponse",
    "TemplateFitResponse",
    "TemplateListResponse",
    "TextBlockSpec",
    "Total",
    "TrackActionSpec",
    "TrackHeartbeatSpec",
    "TrackViewResponse",
    "TrackViewSpec",
    "Trigger",
    "UnavailableFileType",
    "UnpublishedAuthor",
    "UnpublishedChange",
    "UnpublishedChangesResponse",
    "UseTemplateParams",
    "UseTemplateSpec",
    "V3DashboardMetaType",
    "VideoStateResponse",
    "ViewAsPeopleResponse",
    "ViewAsPersonSchema",
    "ViewLinkParams",
    "ViewLinkResponse",
    "ViewLinkSettingsParams",
    "ViewLinkSettingsSpec",
    "ViewLinkSpec",
    "VisibilityParams",
    "VisibilitySpec",
    "VolatileQueryBody",
    "VolatileQueryDisplayProperties",
    "WidgetDataParams",
    "WidgetDataResponse",
    "WidgetDataSpec",
    "WidthBucketsOperationParam",
    "WidthBucketsQueryParam",
    "WritingRequestResponse",
    "apiv2_mmai_dashboards_v3_schema_AskSpec",
    "dataview_schema_PivotGroupByItem",
    "explore_highlights_Fact",
    "mmai_dashboard_schema_OpValues",
    "mmai_dashboard_schema_PathValues",
    "mmai_dashboards_v3_schema_ChatHistoryResponse",
    "mmai_dashboards_v3_schema_SwapFitResponse",
    "AskSpec",
    "PivotGroupByItem",
    "Fact",
    "OpValues",
    "PathValues",
    "ChatHistoryResponse",
    "SwapFitResponse",
]
