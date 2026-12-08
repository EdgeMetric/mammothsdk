# `dashboard-live-chart` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `dashboard.live-chart.audience`

Run: `mammoth dashboard live-chart audience`. Exact input fields: `mammoth schema get dashboard.live-chart.audience`.

Example: `mammoth dashboard live-chart audience 123 --input '{"body": {"params": {"audience": "workspace"}}}' --yes --confirm 123`. Illustrative only: append `--yes --confirm <EXACT_TARGET>` after observing the target.

Result: `DashboardLiveChartAudienceResult`; mutation `high_impact`, confirmation `confirm_target`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.create`

Run: `mammoth dashboard live-chart create`. Exact input fields: `mammoth schema get dashboard.live-chart.create`.

Example: `mammoth dashboard live-chart create --input '{"body": {"params": {"view_id": 1, "figure": {}, "title": "Revenue report"}}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartCreateResult`; mutation `benign_mutation`, confirmation `none`, wait policy `start_or_wait`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.get`

Run: `mammoth dashboard live-chart get`. Exact input fields: `mammoth schema get dashboard.live-chart.get`.

Example: `mammoth dashboard live-chart get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.list`

Run: `mammoth dashboard live-chart list`. Exact input fields: `mammoth schema get dashboard.live-chart.list`.

Example: `mammoth dashboard live-chart list resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.placement`

Run: `mammoth dashboard live-chart placement`. Exact input fields: `mammoth schema get dashboard.live-chart.placement`.

Example: `mammoth dashboard live-chart placement 123 --input '{"body": {"params": {"dashboard_id": 1, "figure_id": "resource-123"}}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartPlacementResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.saved`

Run: `mammoth dashboard live-chart saved`. Exact input fields: `mammoth schema get dashboard.live-chart.saved`.

Example: `mammoth dashboard live-chart saved`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartSavedResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.start-screen.add`

Run: `mammoth dashboard live-chart start-screen add`. Exact input fields: `mammoth schema get dashboard.live-chart.start-screen.add`.

Example: `mammoth dashboard live-chart start-screen add 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartStartScreenAddResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.start-screen.arrange`

Run: `mammoth dashboard live-chart start-screen arrange`. Exact input fields: `mammoth schema get dashboard.live-chart.start-screen.arrange`.

Example: `mammoth dashboard live-chart start-screen arrange --input '{"dashboard_ids": [12, 9, 31]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartStartScreenArrangeResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.start-screen.get`

Run: `mammoth dashboard live-chart start-screen get`. Exact input fields: `mammoth schema get dashboard.live-chart.start-screen.get`.

Example: `mammoth dashboard live-chart start-screen get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartStartScreenGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.start-screen.remove`

Run: `mammoth dashboard live-chart start-screen remove`. Exact input fields: `mammoth schema get dashboard.live-chart.start-screen.remove`.

Example: `mammoth dashboard live-chart start-screen remove 12`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartStartScreenRemoveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `dashboard.live-chart.usage`

Run: `mammoth dashboard live-chart usage`. Exact input fields: `mammoth schema get dashboard.live-chart.usage`.

Example: `mammoth dashboard live-chart usage 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `DashboardLiveChartUsageResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
