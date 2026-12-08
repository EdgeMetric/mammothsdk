# ruff: noqa: N801, N815
"""Generated dashboard request and response models. Do not edit by hand."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, RootModel

from ._base import MammothModel


class AddPagesParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    activity: dict[str, Any] | None = None
    base_sequence: int | None = None
    pages: Annotated[list[dict[str, Any]], Field(min_length=1)]


class AddPagesResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    added_page_ids: list[str] | None = None
    bake_job_id: int
    filter_notes: list[str] | None = None
    message: str | None = None
    sequence: int


class AddPagesSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AddPagesParams


class AddTextBlockParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["source", "caveat"] | None = None
    text: Annotated[str, Field(max_length=1000)]
    tile: str
    title: Annotated[str | None, Field(max_length=200)] = None


class AddTextBlockResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    bake_job_id: int | None = None
    block_id: str
    created: bool
    page_id: str
    sequence: int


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
    descriptor_id: str
    job_id: int


class AdhocQuerySpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AdhocQueryParams


class AppendFigureParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    banded: dict[str, Any] | None = None
    base_sequence: int | None = None
    dataview_id: int
    derived: dict[str, Any] | None = None
    figure: dict[str, Any]
    on_duplicate: Literal["add", "refuse", "replace"] | None = None
    page: FigurePageTarget | None = None


class AppendFigureResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    bake_job_id: int
    figure_id: str
    layout_key: str
    page_id: str
    page_title: str | None = None
    sequence: int


class AppendFigureSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: AppendFigureParams


class ApplyContextReviewParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    base_sequence: int | None = None
    keep: list[str] | None = None


class ApplyContextReviewSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ApplyContextReviewParams


class ApplyTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataview_id: Annotated[int, Field(ge=1.0)]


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
    ask_id: Annotated[str | None, Field(max_length=64)] = None
    conversation_history: list[dict[str, Any]] | None = None
    filter_state: dict[str, Any] | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    question: Annotated[str, Field(min_length=1, max_length=2000)]


class AttachmentAction(MammothModel):
    model_config = ConfigDict(extra="forbid")
    card: AttachmentCard | None = None
    kind: Literal["purpose", "apply_look", "apply_brief"]
    purpose: Annotated[str | None, Field(max_length=40)] = None
    save_context: bool | None = None


class AttachmentCard(MammothModel):
    model_config = ConfigDict(extra="forbid")
    call_out: Annotated[list[BriefAsk] | None, Field(max_length=20)] = None
    colours: Annotated[list[AttachmentColour] | None, Field(max_length=10)] = None
    instruction: Annotated[str | None, Field(max_length=4000)] = None
    left_out: Annotated[list[LeftOut] | None, Field(max_length=20)] = None
    must_cover: Annotated[list[BriefAsk] | None, Field(max_length=20)] = None
    number_checks: Annotated[list[NumberCheck] | None, Field(max_length=20)] = None
    signals: AttachmentSignals | None = None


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
    accents: Annotated[list[str] | None, Field(max_length=4)] = None
    fontName: str | None = None
    ground: str | None = None
    primary: str


class AudienceAnonymous(MammothModel):
    model_config = ConfigDict(extra="allow")
    password_views: int
    public_views: int
    views: int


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
    people: int
    views: int


class AudienceDevices(MammothModel):
    model_config = ConfigDict(extra="allow")
    coverage: float
    desktop: int
    mobile: int
    tablet: int


class AudienceNeverOpened(MammothModel):
    model_config = ConfigDict(extra="allow")
    invited_at: str | None = None
    name: str
    user_id: int


class AudiencePage(MammothModel):
    model_config = ConfigDict(extra="allow")
    avg_seconds: int | None = None
    page_id: str
    views: int


class AudiencePrevTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    avg_seconds: int | None = None
    people: int
    views: int


class AudienceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    actions: dict[str, Any]
    anonymous: AudienceAnonymous
    as_of: str
    concurrent_now: int
    countries: AudienceCountries
    daily: list[AudienceDailyPoint]
    daily_prev: list[AudienceDailyPoint]
    devices: AudienceDevices
    last_viewed_at: str | None = None
    never_opened: list[AudienceNeverOpened]
    pages: list[AudiencePage]
    published: bool
    published_at: str | None = None
    range_days: int
    tiles: list[AudienceTile]
    totals: AudienceTotals
    viewers: list[AudienceViewer]
    viewers_total: int
    viewport: AudienceViewport


class AudienceSummaryItem(MammothModel):
    model_config = ConfigDict(extra="allow")
    daily_14: list[int]
    embed_renders_30d: int | None = None
    embed_renders_7d: int | None = None
    last_viewed_at: str | None = None
    people_7d: int
    published_since: str | None = None
    views_30d: int
    views_7d: int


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
    anonymous_views: int
    avg_seconds: int | None = None
    named_people: int
    people: int
    prev: AudiencePrevTotals
    views: int


class AudienceViewer(MammothModel):
    model_config = ConfigDict(extra="allow")
    last_viewed_at: str | None = None
    name: str
    seconds: int
    user_id: int
    visits: int


class AudienceViewport(MammothModel):
    model_config = ConfigDict(extra="allow")
    buckets: dict[str, Any]
    coverage: float


class BoardPreviewOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    choices: list[FigureOut]
    dashboard_id: int
    figures: list[FigureOut]
    published: bool
    rls: bool
    title: str


class BoardStatusModel(MammothModel):
    model_config = ConfigDict(extra="allow")
    by_name: str | None = None
    state: Literal["active", "archived", "trashed"]


class BriefAsk(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ask: str
    carried: bool
    lands_as: str
    reason: str | None = None


class BulkReplaceDynamicValueParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    EXCLUDED_VALUES: list[str] | None = None
    MATCH_CASE: bool | None = None
    OPERATOR: str
    VALUE: str | None = None


class BulkReplaceGroupParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    DYNAMIC_VALUES: list[BulkReplaceDynamicValueParam] | None = None
    NAME: str
    STATIC_VALUES: list[str] | None = None


class BulkReplaceMatchesPageParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    GROUP_NAME: str
    LIMIT: Annotated[int | None, Field(ge=1.0, le=50.0)] = None
    OPERATOR: str
    SKIP: Annotated[int | None, Field(ge=0.0)] = None
    VALUE: str | None = None


class BulkReplaceOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    EXPANDED_CONDITION: BulkReplaceMatchesPageParam | None = None
    GROUPS: list[BulkReplaceGroupParam] | None = None
    MATCH_CASE: bool | None = None
    SUGGESTION_VALUES: list[str] | None = None


class BulkWidgetDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    rls_preview_value: str | None = None
    widgets: Annotated[list[WidgetDataParams], Field(min_length=1, max_length=100)]


class BulkWidgetDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: BulkWidgetDataParams


class CanvasMeta(MammothModel):
    model_config = ConfigDict(extra="allow")
    artifact_version: str | None = None
    bake_error: dict[str, Any] | str | None = None
    broken_bindings: list[dict[str, Any]] | None = None
    context_baseline: bool | None = None
    context_drift: list[dict[str, Any]] | None = None
    currency: dict[str, Any] | None = None
    drill: dict[str, Any] | None = None
    fanout_notes: list[str] | None = None
    figure_sources: dict[str, Any] | None = None
    figures: dict[str, Any] | None = None
    filter_pages: dict[str, Any] | None = None
    filters: dict[str, Any] | None = None
    heal_notes: list[str] | None = None
    on_sample_data: bool | None = None
    page_errors: dict[str, Any] | None = None
    page_facts: dict[str, Any] | None = None
    page_hints: dict[str, Any] | None = None
    page_sources: dict[str, Any] | None = None
    published_context_drift: list[dict[str, Any]] | None = None
    receipts: dict[str, Any] | None = None
    rls_scoped: bool | None = None
    rows: dict[str, Any] | None = None
    sanctioned_demo_publish: bool | None = None
    sequence: int
    signature_locked: bool | None = None
    signature_token: str | None = None
    stale_bake: bool | None = None
    unbuilt_notes: list[str] | None = None
    unweighted_means: list[str] | None = None


class CanvasResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    canvas: dict[str, Any]
    dashboard_id: int | None = None
    meta: CanvasMeta
    plan: dict[str, Any] | None = None
    specs: dict[str, Any] | None = None
    unavailable_files: list[UnavailableFileType] | None = None


class CardPick(MammothModel):
    model_config = ConfigDict(extra="allow")
    column: Annotated[str, Field(max_length=200)]
    why: Annotated[str | None, Field(max_length=80)] = None


class ChangeAudienceParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    allowed_origins: list[str] | None = None
    audience: Literal["workspace", "public", "sites"]


class ChangeAudienceSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ChangeAudienceParams


class ChartTypeItem(MammothModel):
    model_config = ConfigDict(extra="allow")
    binding_template: dict[str, Any]
    created_at: str
    created_by_name: str
    id: str
    name: str
    needs: list[ChartTypeNeed]
    recipe: dict[str, Any]
    updated_at: str


class ChartTypeListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    chart_types: list[ChartTypeItem] | None = None


class ChartTypeNeed(MammothModel):
    model_config = ConfigDict(extra="allow")
    field: str
    label: str
    role: str
    type: str


class ChartTypeParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    binding_template: dict[str, Any] | None = None
    name: str
    needs: list[dict[str, Any]]
    recipe: dict[str, Any]


class ChartTypeSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ChartTypeParams


class ChatAttachmentResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    byte_size: int
    kind: Literal["image", "document", "text"]
    media_type: str
    name: str
    pages: int | None = None
    pages_read: int | None = None
    ref: str
    truncated: bool | None = None
    words: int | None = None


class ChatEditParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    active_page_id: str | None = None
    attachment_action: AttachmentAction | None = None
    attachments: Annotated[list[str] | None, Field(max_length=5)] = None
    change: list[dict[str, Any]] | dict[str, Any] | None = None
    client_turn_id: str | None = None
    conversation_history: list[dict[str, Any]] | None = None
    custom_chart_action: CustomChartAction | None = None
    prompt: str | None = None
    scope: dict[str, Any] | None = None
    selected_fig: int | None = None
    target_tile_id: str | None = None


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
    columns: list[RosterColumn] | None = None
    on_board_count: int | None = None
    row_count: int | None = None
    signals: RosterSignals | None = None


class CommentParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    body: Annotated[str, Field(min_length=1, max_length=2000)]


class CommentSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CommentParams


class ComparePick(MammothModel):
    model_config = ConfigDict(extra="allow")
    why: Annotated[str | None, Field(max_length=80)] = None
    x: Annotated[str, Field(max_length=200)]
    y: Annotated[str, Field(max_length=200)]


class ConditionFilter(MammothModel):
    model_config = ConfigDict(extra="forbid")
    AND: list[ConditionFilter] | None = None
    FILTER_TYPE: Literal["SHOW", "REMOVE", None] | None = None
    NOT: ConditionFilter | None = None
    OR: list[ConditionFilter] | None = None
    PROMPT: str | None = None
    STRING_PROP: StringPropFilter | None = None


class ContextExtractParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    content: str | None = None
    name: str
    size: int | None = None
    text: str | None = None
    type: str | None = None


class ContextExtractResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    condensed: dict[str, Any] | None = None
    figureHeavy: list[str] | None = None
    file: dict[str, Any] | None = None
    rejected: dict[str, Any] | None = None
    shape: dict[str, Any] | None = None
    skipped: dict[str, Any] | None = None
    suggestions: dict[str, Any] | None = None


class ContextExtractSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ContextExtractParams


class ContextListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    contexts: list[dict[str, Any]] | None = None


class ContextParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    background: str | None = None
    definitions: str | None = None
    emphasis: str | None = None
    files: list[dict[str, Any]] | None = None
    goals: str | None = None
    guardrails: str | None = None
    name: str | None = None
    type: str | None = None


class ContextResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    context: dict[str, Any]


class ContextSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ContextParams | None = None


class CreateBlankParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataview_id: int
    explore: bool | None = None
    style: str | None = None
    title: str | None = None


class CreateBlankResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    sequence: int


class CreateBlankSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: CreateBlankParams


class CreateLiveChartParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    allowed_origins: list[str] | None = None
    audience: Literal["workspace", "public", "sites"] | None = None
    derived: dict[str, Any] | None = None
    figure: dict[str, Any]
    on_start_screen: bool | None = None
    origin: LiveChartOrigin | None = None
    title: Annotated[str, Field(min_length=1, max_length=200)]
    view_id: Annotated[int, Field(ge=1.0)]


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
    auto_publish: bool
    auto_sync: dict[str, Any]
    engine: str | None = None
    html: str
    id: int
    is_publish_pending: bool
    is_publish_presentation_pending: bool
    is_sync_pending: bool
    messages: list[dict[str, Any]]
    project_id: int | None = None
    role: str
    share: DashboardAuthResponse | None = None
    sources: list[int]
    theme: str
    title: str
    url: str
    was_published: bool
    workspace_id: int | None = None


class CustomChartAction(MammothModel):
    model_config = ConfigDict(extra="forbid")
    describe: Annotated[str | None, Field(max_length=500)] = None
    kind: Annotated[str | None, Field(max_length=40)] = None
    op: Literal["add_closest", "use_kind", "force_custom"]
    tile_id: Annotated[str | None, Field(max_length=64)] = None


class CustomStyleParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    blurb: str | None = None
    name: str | None = None
    signals: dict[str, Any] | None = None
    source: dict[str, Any] | None = None
    tokens: dict[str, Any] | None = None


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
    filter_column: str | None = None
    notify_authors: bool | None = None
    rooms: Literal["add", "hide", None] | None = None
    sequence: int | None = None
    view_id: int | None = None


class DashboardActionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    action: DashboardAction
    params: DashboardActionParams | None = None


class DashboardAnalyticsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    average_time_spent_seconds: float | None = None
    current_concurrent_viewers: int
    total_views: int
    viewed_by: str


class DashboardArchiveParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    archived: bool


class DashboardAuth(MammothModel):
    model_config = ConfigDict(extra="forbid")
    options: dict[str, Any] | None = None
    sequence: int | None = None
    type_of_auth: Literal["mammoth", "public", "password"]


class DashboardAuthResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    options: dict[str, Any] | None = None
    sequence: int | None = None
    type_of_auth: Literal["mammoth", "public", "password"]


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
    archived: bool | None = None
    auto_publish: bool
    auto_sync: dict[str, Any]
    collection_ids: list[int] | None = None
    created_at: str
    engine: str | None = None
    format: str | None = None
    id: int
    is_publish_pending: bool
    is_publish_presentation_pending: bool
    is_sync_pending: bool
    page_count: int | None = None
    personal: bool | None = None
    project_id: int | None = None
    published_by: int | None = None
    role: str
    sequence: int | None = None
    share: Any
    shared_by_name: str | None = None
    shared_with_count: int | None = None
    source_files: list[UnavailableFileType] | None = None
    sources: list[int]
    status: DashboardStatus
    sub_sequence: int | None = None
    tags: list[str] | None = None
    theme: str
    title: str
    unavailable_files: list[UnavailableFileType] | None = None
    updated_at: str
    updated_by: int
    url: str
    view_link: bool | None = None
    was_published: bool
    workspace_id: int | None = None


class DashboardPlaceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboard_id: int
    figure_id: str
    title: str


class DashboardShareParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    auth: DashboardAuth
    notify: bool | None = None


class DashboardShareSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DashboardShareParams


class DashboardSource(MammothModel):
    model_config = ConfigDict(extra="allow")
    columns: int
    id: int
    name: str
    rows: int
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
    expires_in: int
    token: str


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
    columns: list[str] | None = None
    condition: dict[str, Any] | None = None
    limit: Annotated[int | None, Field(ge=1.0)] = None
    offset: Annotated[int | None, Field(ge=1.0)] = None
    raw: bool | None = None
    sequence: Annotated[int | None, Field(ge=-1)] = None
    sort: str | None = None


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
    period: str | None = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    rls_preview_value: str | None = None


class DescriptorDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: DescriptorDataParams


class DigestPrefResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    default_on: bool | None = None
    enabled: bool
    explicit: bool | None = None


class DigestPrefSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool | None = None


class DraftHeadResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    base_sequence: int | None = None
    count: int
    head_sequence: int
    moves: list[DraftMove] | None = None


class DraftMove(MammothModel):
    model_config = ConfigDict(extra="allow")
    at: str | None = None
    kind: Literal["edit", "assistant", "sync"]
    label: str | None = None
    sequence: int
    user_id: int | None = None
    user_name: str | None = None


class DrillStep(MammothModel):
    model_config = ConfigDict(extra="forbid")
    key: str | int | float | bool


class DuplicateDashboardResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    swap_job_id: int | None = None


class ElementsOrder(MammothModel):
    model_config = ConfigDict(extra="forbid")
    EXPANDED: list[Any] | None = None
    NORMAL: list[Any] | None = None


class ElementsPanel(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ELEMENTS_ORDER: ElementsOrder | None = None
    EXPANDED: bool | None = None
    EXPANDED_STATE: int | None = None
    METRIC_GRID_VIEW: bool | None = None
    SHOW: bool | None = None


class EmailUpdateOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    enabled: bool
    frequency: Frequency
    id: int
    last_delivered: int | None = None
    last_detail: str | None = None
    last_run_at: str | None = None
    last_status: str | None = None
    left_out: dict[str, Any] | None = None
    monthday: int | None = None
    next_run_at: str | None = None
    numbers: dict[str, Any]
    time_of_day: str
    timezone: str
    trigger: Trigger
    weekday: int | None = None


class EmailUpdateSettingsBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool
    frequency: Frequency | None = None
    monthday: Annotated[int | None, Field(ge=1, le=28)] = None
    numbers: dict[str, Any] | None = None
    time_of_day: str | None = None
    timezone: Annotated[str, Field(min_length=1, max_length=64)]
    trigger: Trigger | None = None
    weekday: Annotated[int | None, Field(le=6)] = None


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
    frequency: Frequency
    last_delivered: int | None = None
    last_detail: str | None = None
    last_run_at: str | None = None
    last_status: str | None = None
    left_out: list[int] | None = None
    trigger: Trigger
    unsubscribed: list[str] | None = None


class EmailUpdateTestOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    sent: int


class EmailUpdatesOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    boards: list[BoardPreviewOut]
    covered_by: list[str] | None = None
    people: int
    unsubscribed: list[str]
    update: EmailUpdateOut | None = None


class EmbedPlaceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    last_seen_at: str | None = None
    origin: str
    renders_30d: int


class EngagementActionDay(MammothModel):
    model_config = ConfigDict(extra="allow")
    date: str
    link_copy: int
    pdf: int
    powerbi: int
    tableau: int
    video: int


class EngagementActions(MammothModel):
    model_config = ConfigDict(extra="allow")
    daily: list[EngagementActionDay]
    link_copy: int
    pdf: int
    powerbi: int
    tableau: int
    video: int


class EngagementAnonymous(MammothModel):
    model_config = ConfigDict(extra="allow")
    seconds: int
    views: int


class EngagementDailyPoint(MammothModel):
    model_config = ConfigDict(extra="allow")
    date: str
    people: int
    prev_people: int
    prev_views: int
    views: int


class EngagementDevices(MammothModel):
    model_config = ConfigDict(extra="allow")
    coverage: float
    desktop: int
    mobile: int
    tablet: int


class EngagementEvent(MammothModel):
    model_config = ConfigDict(extra="allow")
    at: str
    count: int
    kind: Literal["published", "edited", "refreshed", "shared"]
    label: str


class EngagementPage(MammothModel):
    model_config = ConfigDict(extra="allow")
    avg_s: int | None = None
    name: str
    page_id: str
    reached: int
    tiles: list[EngagementTile]
    views: int


class EngagementPerson(MammothModel):
    model_config = ConfigDict(extra="allow")
    can_remind: bool
    daily: list[int]
    email: str | None = None
    last_seen: str | None = None
    name: str
    pages_read: int
    reminded_at: str | None = None
    seconds: int
    shared: bool
    status: Literal["engaged", "active", "drifting", "never"]
    user_id: int
    visits: int


class EngagementPersonResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    name: str
    user_id: int
    visits: list[EngagementVisit]


class EngagementPrevTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    avg_engaged_s: int | None = None
    people: int
    questions: int
    views: int


class EngagementReach(MammothModel):
    model_config = ConfigDict(extra="allow")
    engaged: int
    opened: int
    prev: EngagementReachCounts
    returned: int
    shared: int


class EngagementReachCounts(MammothModel):
    model_config = ConfigDict(extra="allow")
    engaged: int
    opened: int
    returned: int
    shared: int


class EngagementRemindResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    sent: list[int]
    skipped: list[EngagementRemindSkip]


class EngagementRemindSkip(MammothModel):
    model_config = ConfigDict(extra="allow")
    next_at: str | None = None
    reason: Literal["not_shared", "opened", "no_email", "recently_reminded", "send_failed"]
    user_id: int


class EngagementRemindSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    user_ids: Annotated[list[int], Field(min_length=1, max_length=200)]


class EngagementResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    actions: EngagementActions
    anonymous: EngagementAnonymous
    as_of: str
    daily: list[EngagementDailyPoint]
    devices: EngagementDevices
    engaged_rule: EngagementRule
    events: list[EngagementEvent]
    hours: list[list[int]]
    pages: list[EngagementPage]
    people: list[EngagementPerson]
    published: bool
    published_at: str | None = None
    range_days: int
    reach: EngagementReach
    surface: EngagementSurface
    totals: EngagementTotals
    tz: str


class EngagementRule(MammothModel):
    model_config = ConfigDict(extra="allow")
    pages: int
    seconds: int


class EngagementSurface(MammothModel):
    model_config = ConfigDict(extra="allow")
    app: int
    embed: int
    link: int


class EngagementTile(MammothModel):
    model_config = ConfigDict(extra="allow")
    seen_pct: float
    tile_id: str
    title: str | None = None


class EngagementTotals(MammothModel):
    model_config = ConfigDict(extra="allow")
    anon_views: int
    avg_engaged_s: int | None = None
    people: int
    prev: EngagementPrevTotals
    questions: int
    unanswered: int
    views: int


class EngagementVisit(MammothModel):
    model_config = ConfigDict(extra="allow")
    device: str | None = None
    pages: list[EngagementVisitPage]
    seconds: int | None = None
    started_at: str | None = None
    surface: Literal["app", "link", "embed"]


class EngagementVisitPage(MammothModel):
    model_config = ConfigDict(extra="allow")
    name: str
    page_id: str
    seconds: int


class ExemplarExtractParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    content: str | None = None
    dataview_id: int | None = None
    name: str
    size: int | None = None
    table_item_id: int | None = None
    text: str | None = None
    type: str | None = None


class ExemplarExtractResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    brand: dict[str, Any] | None = None
    countable: list[str] | None = None
    measures: list[str] | None = None
    palette: list[str] | None = None
    rejected: dict[str, Any] | None = None
    scopes: list[dict[str, Any]] | None = None
    source: dict[str, Any] | None = None
    spec: dict[str, Any] | None = None


class ExemplarExtractSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ExemplarExtractParams


class ExploreCards(MammothModel):
    model_config = ConfigDict(extra="allow")
    cards: Annotated[list[CardPick] | None, Field(max_length=8)] = None
    compare: ComparePick | None = None


class ExploreColumnOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    display_name: str
    internal_name: str
    type: str


class ExploreDownloadBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    condition: dict[str, Any] | None = None
    format: Literal["csv", "xlsx"] | None = None
    sort: str | None = None


class ExploreJobResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job_id: int


class ExploreMetricBody(MammothModel):
    model_config = ConfigDict(extra="forbid")
    condition: dict[str, Any] | None = None


class ExploreMetricOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    display_properties: dict[str, Any]
    id: int
    param: dict[str, Any]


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
    cards: list[str] | None = None
    downloads: bool
    max_download_rows: int
    open_link: bool | None = None
    page_id: str
    panels: dict[str, Any] | None = None
    sign_in_to_download: bool | None = None
    tables: list[ExploreTableOut]
    view_link: bool | None = None


class ExploreTableOut(MammothModel):
    model_config = ConfigDict(extra="allow")
    columns: list[ExploreColumnOut]
    format_info: dict[str, Any]
    key: str
    metadata: list[dict[str, Any]]
    name: str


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
    filter_state: dict[str, Any] | None = None
    path: Annotated[list[DrillStep], Field(min_length=1, max_length=4)]
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    rls_preview_value: str | None = None
    series: Annotated[str | None, Field(max_length=120)] = None


class FigureDrillResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    columns: list[str] | None = None
    descriptor_id: str
    grain: str | None = None
    job_id: int
    level_field: str
    level_label: str


class FigureDrillSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureDrillParams


class FigureIntentParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    fields: dict[str, Any] | None = None
    intent: str | None = None
    kind: str | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class FigureIntentResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    added: dict[str, Any] | None = None
    caption: str | None = None
    caveat: str | None = None
    empty: bool | None = None
    intent_applied: bool
    kind: str
    recipe: FigureRecipeResponse | None = None
    refused: str | None = None
    spec: dict[str, Any] | None = None
    text: TextBlockSpec | None = None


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
    actions: list[str] | None = None
    added: dict[str, Any] | None = None
    kind: str
    message: str
    outcome: Literal["library", "custom", "fallback", "refused"]
    problems: list[str] | None = None


class FigureRecipeSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureRecipeParams


class FigureRowsDescriptorIds(MammothModel):
    model_config = ConfigDict(extra="allow")
    count: str
    rows: str
    total: str | None = None


class FigureRowsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    figure: Annotated[str, Field(min_length=1, max_length=120)]
    filter_state: dict[str, Any] | None = None
    key: str | int | float | bool | None = None
    path: Annotated[list[DrillStep] | None, Field(max_length=4)] = None
    preview_as: Annotated[str | None, Field(max_length=320)] = None
    rls_preview_value: str | None = None
    series: Annotated[str | None, Field(max_length=120)] = None


class FigureRowsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    applied_filters: list[str] | None = None
    columns: list[str]
    descriptor_ids: FigureRowsDescriptorIds
    job_id: int
    scale: dict[str, Any]
    sort: str | None = None


class FigureRowsSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: FigureRowsParams


class FormatFloorApplied(MammothModel):
    model_config = ConfigDict(extra="allow")
    charts_composed: int | None = None
    cover_added: bool | None = None
    filters_added: int | None = None
    pages_added: list[str] | None = None


class FormatPreviewNotShown(MammothModel):
    model_config = ConfigDict(extra="allow")
    count: int
    reason: str
    what: str


class FormatPreviewResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    charts_carried: int | None = None
    cover_added: bool | None = None
    filters_added: int | None = None
    filters_carried: int | None = None
    kpis_carried: int | None = None
    not_shown: list[FormatPreviewNotShown] | None = None
    pages_added: list[str] | None = None
    pages_after: int | None = None
    qa_added: bool | None = None
    style: str


class Frequency(RootModel[Literal["daily", "weekdays", "weekly", "monthly"]]):
    model_config = ConfigDict(defer_build=True)


class FunctionExpressionValue(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ARGUMENT: str | None = None
    FUNCTION: Literal["SUM", "COUNT", "AVG", "MIN", "MAX", "STDDEV", "DISTINCT_COUNT", "INT", "ABS"]


class FunnelOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    SOURCE: str
    TIMESTAMP: str
    UNIQUE: str
    VALUES: Annotated[list[str], Field(min_length=2)]


class FunnelQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    CONDITION: ConditionFilter | None = None
    FUNNEL: FunnelOperationParam
    SEQUENCE_NUMBER: int | None = None


class GenerateDashboardV3Params(MammothModel):
    model_config = ConfigDict(extra="forbid")
    also_dataview_ids: Annotated[list[int] | None, Field(max_length=4)] = None
    client_turn_id: str | None = None
    contexts: list[str] | None = None
    dataview_id: Annotated[int, Field(ge=1.0)]
    design_from: Annotated[int | None, Field(ge=1)] = None
    format: Literal["dashboard", "presentation", "document", "qa", None] | None = None
    intent: str | None = None
    structure: Annotated[str | None, Field(max_length=40)] = None
    title: Annotated[str | None, Field(max_length=200)] = None


class GenerateDashboardV3Spec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: GenerateDashboardV3Params


class Highlights(MammothModel):
    model_config = ConfigDict(extra="allow")
    facts: list[explore_highlights_Fact] | None = None
    quiet: bool | None = None


class HighlightsAsk(MammothModel):
    model_config = ConfigDict(extra="forbid")
    breakdown: Annotated[str, Field(min_length=1, max_length=200)]
    groups: Annotated[list[Total], Field(max_length=500)]
    months: Annotated[list[Total] | None, Field(max_length=500)] = None
    number: Annotated[str, Field(min_length=1, max_length=200)]


class ImportWorkbookForm(MammothModel):
    model_config = ConfigDict(extra="forbid")
    file: str
    project_id: int | None = None


class JobResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    job: JobSchema


class JobSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    created_at: str
    id: Annotated[int, Field(ge=0.0)]
    last_updated_at: str
    operation: str
    path: str
    response: dict[str, Any] | list[Any]
    status: Literal["success", "failure", "processing", "error"]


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
    chart_index: Annotated[int, Field(ge=0.0, le=99.0)]
    message_id: Annotated[str, Field(min_length=1, max_length=64)]
    session_id: Annotated[str, Field(min_length=1, max_length=64)]


class LiveChartRef(MammothModel):
    model_config = ConfigDict(extra="allow")
    audience: Literal["workspace", "public", "sites"]
    chart_index: int
    dashboard_id: int
    message_id: str
    state: Literal["pending", "live", "failed", "broken"]
    view_name: str | None = None


class LiveChartResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    allowed_origins: list[str]
    audience: Literal["workspace", "public", "sites"]
    broken: LiveChartBroken | None = None
    created_at: str
    dashboard_id: int
    data_updated_at: int | None = None
    derived: dict[str, Any] | None = None
    embed_snippet: str | None = None
    embed_url: str
    figure: dict[str, Any] | None = None
    oembed: bool
    share_url: str
    state: Literal["pending", "live", "failed", "broken"]
    title: str
    token: str
    view_id: int
    view_name: str | None = None


class LiveChartUsageResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dashboards: list[DashboardPlaceResponse]
    embeds: list[EmbedPlaceResponse]
    link_views_30d: int


class MetricExpression(MammothModel):
    model_config = ConfigDict(extra="forbid")
    TYPE: MetricExpressionType
    VALUE: FunctionExpressionValue | str | int | float


class MetricExpressionType(RootModel[Literal["FUNCTION", "OPERATOR", "NUMBER"]]):
    model_config = ConfigDict(defer_build=True)


class MetricOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    AS: str
    EXPRESSION: list[MetricExpression | list[MetricExpression]] | SqlMetricExpression
    INTERNAL_NAME: str | None = None


class MetricQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    CONDITION: ConditionFilter | None = None
    METRIC: MetricOperationParam
    SEQUENCE_NUMBER: int | None = None


class NumberCheck(MammothModel):
    model_config = ConfigDict(extra="forbid")
    about: str
    brief_says: str
    data_shows: str | None = None


class ObjectJobSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    failure_reason: str | None = None
    job_id: int | None = None
    status_code: int | None = None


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
    dataset_id: int | None = None
    dataview_id: int | None = None
    error: str | None = None
    file_name: str | None = None
    job_id: int | None = None
    proposal: dict[str, Any] | None = None
    sheets: list[OwnDataSheetChoice] | None = None
    stage: str | None = None
    status: str | None = None
    updated_at: str | None = None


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
    dataset_id: Annotated[int | None, Field(ge=1)] = None
    dataview_id: Annotated[int | None, Field(ge=1)] = None
    file_name: Annotated[str | None, Field(max_length=255)] = None
    ingest_job_id: Annotated[int | None, Field(ge=1)] = None


class OwnDataStartSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: OwnDataStartParams


class PageTableParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: Annotated[int | None, Field(ge=1)] = None
    dataview_id: Annotated[int | None, Field(ge=1)] = None


class PdfExportParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    carousel: bool | None = None
    compare: dict[str, Any] | None = None
    data: dict[str, Any] | None = None
    paper: str | None = None


class PdfExportSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PdfExportParams


class PendingTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    slug: str | None = None


class PivotAggregateItem(MammothModel):
    model_config = ConfigDict(extra="forbid")
    AGGREGATION: (
        Literal["COUNT", "SUM", "MIN", "MAX", "AVG", "STDDEV", "DISTINCT_COUNT", None] | None
    ) = None
    AS: str
    COLUMN: str | None = None
    FUNCTION: Literal[
        "COUNT", "SUM", "MIN", "MAX", "AVG", "STDDEV", "PERCENTAGE", "DISTINCT_COUNT", "CONCAT"
    ]
    INTERNAL_NAME: str


class PivotOperationParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    GROUP_BY: list[dataview_schema_PivotGroupByItem] | None = None
    REPLACE: BulkReplaceOperationParam | None = None
    SELECT: Annotated[list[PivotAggregateItem], Field(min_length=1)]


class PivotQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    CONDITION: ConditionFilter | None = None
    PIVOT: PivotOperationParam
    SEQUENCE_NUMBER: int | None = None


class PlanPageParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    archetype: str | None = None
    dataset: PageTableParams | None = None
    fields: dict[str, Any] | None = None
    intent: str | None = None
    kind: str | None = None
    page_id: str | None = None


class PlanPageResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    composed: bool
    message: str | None = None
    page: dict[str, Any]
    preview: list[dict[str, Any]] | None = None
    too_small: str | None = None


class PlanPageSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PlanPageParams | None = None


class PowerBiPreflightResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    blocked_reason: str | None = None
    column_count: int | None = None
    degraded: bool | None = None
    exportable: bool
    figures_exported: int | None = None
    figures_refused: int | None = None
    figures_total: int | None = None
    refusals: list[PowerBiRefusal] | None = None
    row_count: int | None = None


class PowerBiRefusal(MammothModel):
    model_config = ConfigDict(extra="allow")
    reason: str
    title: str


class PresenceParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    busy_tile_id: Annotated[str | None, Field(max_length=128)] = None
    client_id: Annotated[str, Field(min_length=1, max_length=64)]
    idle: bool | None = None
    leave: bool | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    since: int | None = None
    tile_id: Annotated[str | None, Field(max_length=128)] = None


class PresenceResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    head: DraftHeadResponse | None = None
    others: list[PresentEditor] | None = None
    status: BoardStatusModel


class PresenceSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PresenceParams


class PresentEditor(MammothModel):
    model_config = ConfigDict(extra="allow")
    busy_tile_id: str | None = None
    idle: bool | None = None
    page_id: str | None = None
    tile_id: str | None = None
    user_id: int
    user_name: str | None = None


class PreviewTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    table_item_id: Annotated[int | None, Field(ge=1)] = None
    target_dataset_id: Annotated[int | None, Field(ge=1)] = None
    target_dataview_id: Annotated[int | None, Field(ge=1)] = None


class PreviewTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    canvas: dict[str, Any]
    coverage: dict[str, Any] | None = None
    fidelity: dict[str, Any]
    mapping: dict[str, Any]
    meta: dict[str, Any] | None = None
    plan: dict[str, Any] | None = None
    results: dict[str, Any] | None = None
    specs: dict[str, Any] | None = None
    target_fields: dict[str, Any] | None = None


class PreviewTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: PreviewTemplateParams


class PublicTemplateListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    formats: list[dict[str, Any]] | None = None
    functions: list[dict[str, Any]] | None = None
    industries: list[dict[str, Any]] | None = None
    templates: list[dict[str, Any]] | None = None
    total: int | None = None
    use_cases: list[dict[str, Any]] | None = None


class PublicTemplateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    template: dict[str, Any]


class QaInsightsFeedback(MammothModel):
    model_config = ConfigDict(extra="allow")
    down: int
    up: int


class QaInsightsFields(MammothModel):
    model_config = ConfigDict(extra="allow")
    dimension: str | None = None
    measure: str | None = None


class QaInsightsGroup(MammothModel):
    model_config = ConfigDict(extra="allow")
    count: int
    down: int
    fields: QaInsightsFields | None = None
    last_asked_at: str
    text: str
    unanswered: int
    up: int


class QaInsightsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    feedback: QaInsightsFeedback
    groups: list[QaInsightsGroup]
    questions_total: int
    range_days: int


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
    description: Annotated[str | None, Field(max_length=240)] = None
    title: Annotated[str, Field(min_length=1, max_length=80)]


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
    page_id: Annotated[str | None, Field(max_length=128)] = None
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataset_id: Annotated[int | None, Field(ge=1)] = None
    target_dataview_id: Annotated[int | None, Field(ge=1)] = None


class ResolveTemplateMappingResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    fidelity: dict[str, Any]
    mapping: dict[str, Any]
    target_fields: dict[str, Any] | None = None


class ResolveTemplateMappingSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ResolveTemplateMappingParams


class RestoreCanvasParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    activity: dict[str, Any] | None = None
    base_sequence: int | None = None
    history_index: int | None = None
    target_sequence: Annotated[int, Field(ge=1.0)]


class RestoreCanvasSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: RestoreCanvasParams


class ReviewContextParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    fresh: bool | None = None
    note: Annotated[str | None, Field(max_length=1000)] = None
    scope: str | None = None


class ReviewContextSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: ReviewContextParams | None = None


class RlsAssignmentEntry(MammothModel):
    model_config = ConfigDict(extra="forbid")
    all_access: bool | None = None
    email: str
    values: list[str] | None = None


class RlsAssignmentView(MammothModel):
    model_config = ConfigDict(extra="allow")
    all_access: bool
    email: str
    value_missing: bool
    values: list[str]


class RlsAssignmentsParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    assignments: list[RlsAssignmentEntry] | None = None


class RlsAssignmentsResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    assignments: list[RlsAssignmentView]
    enabled: bool
    filter_column: str | None = None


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
    agg: str | None = None
    as_of_like: bool | None = None
    cardinality: int | None = None
    currency: str | None = None
    currency_assumed: bool | None = None
    distinct_count: int | None = None
    distinct_per: list[str] | None = None
    has_empty: bool | None = None
    identifier: bool | None = None
    label: str
    max: float | None = None
    max_date: str | None = None
    min: float | None = None
    min_date: str | None = None
    name: str
    non_empty: int | None = None
    null_rate: float | None = None
    on_board: bool | None = None
    per_unit: bool | None = None
    samples: list[str] | None = None
    semantic: str | None = None
    sensitive: bool | None = None
    span_months: int | None = None
    top_share: float | None = None
    type: str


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
    inner: str
    outer: str


class RosterSignals(MammothModel):
    model_config = ConfigDict(extra="allow")
    correlations: list[RosterCorrelation] | None = None
    geo_dims: list[RosterGeoDim] | None = None
    hierarchy: RosterHierarchy | None = None
    ledger_field: str | None = None


class SaveCanvasParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    accepts_merge: bool | None = None
    activity: dict[str, Any] | None = None
    base_canvas: dict[str, Any] | None = None
    base_sequence: int | None = None
    canvas: dict[str, Any]
    loaded_sequence: int | None = None
    prefer: Literal["mine", "theirs", None] | None = None
    prefer_for_head: int | None = None


class SaveCanvasResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    bake_job_id: int
    changed_tiles: int | None = None
    format_floor: FormatFloorApplied | None = None
    merged: bool | None = None
    merged_moves: DraftHeadResponse | None = None
    recomposed: bool | None = None
    seeded_pages: list[str] | None = None
    sequence: int


class SaveCanvasSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SaveCanvasParams


class SaveTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    dashboard_id: Annotated[int, Field(ge=1.0)]
    description: Annotated[str | None, Field(max_length=240)] = None
    title: Annotated[str, Field(min_length=1, max_length=80)]


class SaveTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SaveTemplateParams


class SelectQueryParam(MammothModel):
    model_config = ConfigDict(extra="forbid")
    CONDITION: ConditionFilter | None = None
    SELECT: str
    SEQUENCE_NUMBER: int | None = None


class SessionListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    mine: list[dict[str, Any]] | None = None
    shared: list[dict[str, Any]] | None = None


class SessionResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    session: dict[str, Any]


class ShareDashboardHtmlType(MammothModel):
    model_config = ConfigDict(extra="allow")
    auth_type: str
    html: str
    id: int
    project_id: int | None = None
    title: str
    was_published: bool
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
    align: str | None = None
    footer: str | None = None
    layout: str | None = None
    link: str | None = None
    logo: str | None = None
    name: str | None = None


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
    asks: dict[str, Any]
    builtin: str | None = None
    columns: list[str]
    export: str | None = None
    key: str
    name: str
    set_up: bool
    subject: str
    table: str


class SourceConnectView(MammothModel):
    model_config = ConfigDict(extra="allow")
    account: str | None = None
    choices: list[SourceConnectChoice] | None = None
    dataset_id: int | None = None
    dataview_id: int | None = None
    error: str | None = None
    refresh: str | None = None
    source: SourceConnectSource | None = None
    stage: str | None = None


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
    on_home: bool | None = None
    state: Literal["pending", "live", "broken"]
    title: str
    token: str
    view_name: str | None = None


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
    currency: Annotated[str | None, Field(max_length=8)] = None
    dataset_id: Annotated[int | None, Field(ge=1)] = None
    dataview_id: Annotated[int | None, Field(ge=1)] = None
    mapping: dict[str, Any] | None = None
    overrides: dict[str, Any] | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None


class SwapDataSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: SwapDataParams


class SwapFitParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    include_over_budget: bool | None = None
    page_id: Annotated[str | None, Field(max_length=128)] = None
    seconds_budget: Annotated[float | None, Field(le=30)] = None
    source_dashboard_id: Annotated[int, Field(ge=1.0)]
    target_dataset_ids: Annotated[list[int] | None, Field(min_length=1, max_length=60)] = None
    target_dataview_ids: Annotated[list[int] | None, Field(min_length=1, max_length=60)] = None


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
    amount: str | None = None
    date: str | None = None
    dr_cr: str | None = None
    ledger: str | None = None
    narration: str | None = None
    other_side: Annotated[str | None, Field(max_length=200)] = None
    voucher_number: str | None = None
    voucher_type: str | None = None
    voucher_type_fixed: str | None = None


class TemplateDetailResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    explore: dict[str, Any] | None = None
    self_fit: dict[str, Any]
    source_dashboard_id: int
    template: dict[str, Any]


class TemplateFitResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    dataview_id: int
    fits: list[dict[str, Any]] | None = None


class TemplateListResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    formats: list[dict[str, Any]] | None = None
    functions: list[dict[str, Any]] | None = None
    industries: list[dict[str, Any]] | None = None
    templates: list[dict[str, Any]] | None = None
    use_cases: list[dict[str, Any]] | None = None


class TextBlockSpec(MammothModel):
    model_config = ConfigDict(extra="allow")
    kind: str
    text: str
    title: str | None = None


class Total(MammothModel):
    model_config = ConfigDict(extra="forbid")
    key: Annotated[str, Field(max_length=200)]
    total: float


class TrackActionSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    action: str


class TrackHeartbeatSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    page_id: Annotated[str | None, Field(max_length=200)] = None
    session_id: str
    visible_tiles: Annotated[list[str] | None, Field(max_length=200)] = None


class TrackViewResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    session_id: str | None = None


class TrackViewSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    page_id: Annotated[str | None, Field(max_length=200)] = None
    surface: Annotated[str | None, Field(max_length=24)] = None
    viewport_w: Annotated[int | None, Field(le=100000)] = None


class Trigger(RootModel[Literal["new_data", "schedule"]]):
    model_config = ConfigDict(defer_build=True)


class UnavailableFileType(MammothModel):
    model_config = ConfigDict(extra="allow")
    id: int
    name: str


class UnpublishedAuthor(MammothModel):
    model_config = ConfigDict(extra="allow")
    count: int
    user_id: int
    user_name: str | None = None


class UnpublishedChange(MammothModel):
    model_config = ConfigDict(extra="allow")
    at: str | None = None
    id: str
    kind: Literal["edit", "assistant", "sync", "undo"]
    label: str | None = None
    scopes: list[dict[str, Any]] | None = None
    sequence: int | None = None
    user_id: int | None = None
    user_name: str | None = None


class UnpublishedChangesResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    changes: list[UnpublishedChange] | None = None
    count: int
    head_sequence: int
    published_history_index: int | None = None
    published_sequence: int


class UseTemplateParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    header_treatment: Literal["photo", "pattern", "gradient", "plain", None] | None = None
    insight_style: Literal["list", "tinted", "cards", "numbered", "banner", None] | None = None
    kpi_style: Literal["cards", "accent", "tinted", "strip", None] | None = None
    mode: Literal["light", "dark", None] | None = None
    project_id: Annotated[int, Field(ge=1.0)]
    request_token: Annotated[str | None, Field(max_length=64)] = None
    show_filters: bool | None = None
    show_summary: bool | None = None
    style_id: Annotated[str | None, Field(max_length=128)] = None


class UseTemplateSpec(MammothModel):
    model_config = ConfigDict(extra="forbid")
    params: UseTemplateParams


class V3DashboardMetaType(MammothModel):
    model_config = ConfigDict(extra="allow")
    auto_publish: bool | None = None
    auto_sync: dict[str, Any] | None = None
    engine: str | None = None
    id: int
    is_publish_pending: bool | None = None
    is_publish_presentation_pending: bool | None = None
    is_sync_pending: bool | None = None
    project_id: int | None = None
    role: str | None = None
    share: DashboardAuthResponse | None = None
    sources: list[int] | None = None
    tables_project_id: int | None = None
    title: str
    unavailable_files: list[UnavailableFileType] | None = None
    unpublished_authors: list[UnpublishedAuthor] | None = None
    url: str
    was_published: bool


class VideoStateResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    blocked: Literal["rls", None] | None = None
    blocked_reason: str | None = None
    bytes: int | None = None
    seconds: float | None = None
    sequence: int | None = None
    stale: bool
    status: Literal["none", "ready", "stale"]
    url: str | None = None


class ViewAsPeopleResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    people: list[ViewAsPersonSchema]
    rls_column: str | None = None


class ViewAsPersonSchema(MammothModel):
    model_config = ConfigDict(extra="allow")
    email: str
    name: str
    rows: str
    values: list[str] | None = None
    via: str


class ViewLinkParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    columns: list[str] | None = None
    title: str | None = None


class ViewLinkResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    ask_columns: list[str] | None = None
    auto_publish: bool | None = None
    columns: list[str] | None = None
    dashboard_id: int | None = None
    downloads: bool | None = None
    exists: bool
    live: bool | None = None
    never_columns: list[str] | None = None
    ready: bool | None = None
    sample_data: bool | None = None
    settled: bool | None = None
    type_of_auth: str | None = None
    url: str | None = None
    views_30d: int | None = None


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
    display_properties: VolatileQueryDisplayProperties | None = None
    param: (
        PivotQueryParam
        | MetricQueryParam
        | SelectQueryParam
        | FunnelQueryParam
        | WidthBucketsQueryParam
    )


class VolatileQueryDisplayProperties(MammothModel):
    model_config = ConfigDict(extra="forbid")
    ASK_EXPLORE_PANEL: dict[str, Any] | None = None
    COLUMN_NAMES: dict[str, Any] | None = None
    COLUMN_ORDER: dict[str, Any] | None = None
    COLUMN_WIDTHS: dict[str, Any] | None = None
    CONDITION: ConditionFilter | None = None
    ELEMENTS_PANEL: ElementsPanel | None = None
    EXPLORE_PANEL: dict[str, Any] | None = None
    FORMAT_INFO: dict[str, Any] | None = None
    HIDDEN_COLUMNS: list[str] | None = None
    LIMIT: Annotated[int | None, Field(ge=1)] = None
    REVERT_COLUMN_NAMES: list[str] | None = None
    SKIP: int | None = None
    SORT: list[list[str]] | None = None
    TALLY_EXPORT: TallyMapSpec | None = None
    USE_SCIENTIFIC_FORMAT: bool | None = None
    WHITESPACE_HIGHLIGHTED_COLUMNS_IN_EXPLORE_SECTION: list[str] | None = None
    WHITESPACE_HIGHLIGHTED_COLUMNS_IN_GRID: list[str] | None = None


class WidgetDataParams(MammothModel):
    model_config = ConfigDict(extra="forbid")
    drilldown_filters: dict[str, Any] | None = None
    global_filters: dict[str, Any] | None = None
    widget_id: Annotated[
        str,
        Field(
            pattern="^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
        ),
    ]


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
    CONDITION: ConditionFilter | None = None
    SEQUENCE_NUMBER: int | None = None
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
    INTERNAL_NAME: str
    RESOLUTION: str | int | None = None
    TRUNCATE: DateTruncUnit | None = None


class explore_highlights_Fact(MammothModel):
    model_config = ConfigDict(extra="allow")
    formats: dict[str, Any]
    hero: str
    kind: Literal["top", "runner_up", "other_side", "sides", "month_jump"]
    label: str
    show: ShowRows
    text: str
    values: dict[str, Any]


class mmai_dashboard_schema_OpValues(RootModel[Literal["add", "replace"]]):
    model_config = ConfigDict(defer_build=True)


class mmai_dashboard_schema_PathValues(
    RootModel[Literal["intent", "title", "theme", "pages", "filters"]]
):
    model_config = ConfigDict(defer_build=True)


class mmai_dashboards_v3_schema_ChatHistoryResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    history_index: int | None = None
    messages: list[dict[str, Any]] | None = None
    revisions: list[ChatRevision] | None = None
    sequence: int


class mmai_dashboards_v3_schema_SwapFitResponse(MammothModel):
    model_config = ConfigDict(extra="allow")
    cell_budget: int
    fits: list[dict[str, Any]] | None = None
    sample_dataview_ids: list[int] | None = None
    seconds_budget: float | None = None
    seconds_spent: float | None = None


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
