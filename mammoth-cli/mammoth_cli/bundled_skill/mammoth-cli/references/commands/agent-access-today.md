# `agent-access-today` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `agent.access.today`

Run: `mammoth agent access today`. Exact input fields: `mammoth schema get agent.access.today`.

Example: `mammoth agent access today`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.ask`

Run: `mammoth agent access today ask`. Exact input fields: `mammoth schema get agent.access.today.ask`.

Example: `mammoth agent access today ask --input '{"question": "Summarize revenue by region"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAskResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.about`

Run: `mammoth agent access today asks about`. Exact input fields: `mammoth schema get agent.access.today.asks.about`.

Example: `mammoth agent access today asks about`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksAboutResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.get`

Run: `mammoth agent access today asks get`. Exact input fields: `mammoth schema get agent.access.today.asks.get`.

Example: `mammoth agent access today asks get`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.ideas`

Run: `mammoth agent access today asks ideas`. Exact input fields: `mammoth schema get agent.access.today.asks.ideas`.

Example: `mammoth agent access today asks ideas`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksIdeasResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.request`

Run: `mammoth agent access today asks request`. Exact input fields: `mammoth schema get agent.access.today.asks.request`.

Example: `mammoth agent access today asks request resource-123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessTodayAsksRequestResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.reset`

Run: `mammoth agent access today asks reset`. Exact input fields: `mammoth schema get agent.access.today.asks.reset`.

Example: `mammoth agent access today asks reset --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `AgentAccessTodayAsksResetResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.reword`

Run: `mammoth agent access today asks reword`. Exact input fields: `mammoth schema get agent.access.today.asks.reword`.

Example: `mammoth agent access today asks reword resource-123 --input '{"text": "Quarterly revenue summary"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksRewordResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.save`

Run: `mammoth agent access today asks save`. Exact input fields: `mammoth schema get agent.access.today.asks.save`.

Example: `mammoth agent access today asks save --input '{"texts": ["Quarterly revenue summary"]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksSaveResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.asks.skip`

Run: `mammoth agent access today asks skip`. Exact input fields: `mammoth schema get agent.access.today.asks.skip`.

Example: `mammoth agent access today asks skip`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayAsksSkipResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.check`

Run: `mammoth agent access today block check`. Exact input fields: `mammoth schema get agent.access.today.block.check`.

Example: `mammoth agent access today block check --input '{"about": "Revenue this month against last month"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockCheckResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.explore`

Run: `mammoth agent access today block explore`. Exact input fields: `mammoth schema get agent.access.today.block.explore`.

Example: `mammoth agent access today block explore --input '{"block": {"name": "Status"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockExploreResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.follow-ups`

Run: `mammoth agent access today block follow-ups`. Exact input fields: `mammoth schema get agent.access.today.block.follow-ups`.

Example: `mammoth agent access today block follow-ups --input '{"about": "Revenue this month against last month"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockFollowUpsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.preview`

Run: `mammoth agent access today block preview`. Exact input fields: `mammoth schema get agent.access.today.block.preview`.

Example: `mammoth agent access today block preview --input '{"about": "Revenue this month against last month"}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockPreviewResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.block.suggest`

Run: `mammoth agent access today block suggest`. Exact input fields: `mammoth schema get agent.access.today.block.suggest`.

Example: `mammoth agent access today block suggest`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayBlockSuggestResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.fact.forget`

Run: `mammoth agent access today fact forget`. Exact input fields: `mammoth schema get agent.access.today.fact.forget`.

Example: `mammoth agent access today fact forget resource-123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayFactForgetResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.issue.get`

Run: `mammoth agent access today issue get`. Exact input fields: `mammoth schema get agent.access.today.issue.get`.

Example: `mammoth agent access today issue get --input '{"no": 1}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayIssueGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.issue.list`

Run: `mammoth agent access today issue list`. Exact input fields: `mammoth schema get agent.access.today.issue.list`.

Example: `mammoth agent access today issue list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodayIssueListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `agent.access.today.seen`

Run: `mammoth agent access today seen`. Exact input fields: `mammoth schema get agent.access.today.seen`.

Example: `mammoth agent access today seen`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `AgentAccessTodaySeenResult`; mutation `benign_mutation`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.
