# `room` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `room.boards`

Run: `mammoth room boards`. Exact input fields: `mammoth schema get room.boards`.

Example: `mammoth room boards 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomBoardsResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.create`

Run: `mammoth room create`. Exact input fields: `mammoth schema get room.create`.

Example: `mammoth room create --input '{"name": "Revenue report"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomCreateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.delete`

Run: `mammoth room delete`. Exact input fields: `mammoth schema get room.delete`.

Example: `mammoth room delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.get`

Run: `mammoth room get`. Exact input fields: `mammoth schema get room.get`.

Example: `mammoth room get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.list`

Run: `mammoth room list`. Exact input fields: `mammoth schema get room.list`.

Example: `mammoth room list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.publish`

Run: `mammoth room publish`. Exact input fields: `mammoth schema get room.publish`.

Example: `mammoth room publish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomPublishResult`; mutation `external_effect`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.retest`

Run: `mammoth room retest`. Exact input fields: `mammoth schema get room.retest`.

Example: `mammoth room retest 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRetestResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.add`

Run: `mammoth room rules add`. Exact input fields: `mammoth schema get room.rules.add`.

Example: `mammoth room rules add 123 --input '{"text": "Show money in EUR."}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRulesAddResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.list`

Run: `mammoth room rules list`. Exact input fields: `mammoth schema get room.rules.list`.

Example: `mammoth room rules list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomRulesListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.rules.set`

Run: `mammoth room rules set`. Exact input fields: `mammoth schema get room.rules.set`.

Example: `mammoth room rules set 123 --input '{"rules": ["Show money in EUR.", "Answer in plain words."]}' --yes --confirm 123`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomRulesSetResult`; mutation `high_impact`, confirmation `yes_always`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.suggested-blocks`

Run: `mammoth room suggested-blocks`. Exact input fields: `mammoth schema get room.suggested-blocks`.

Example: `mammoth room suggested-blocks --input '{"items": [{"name": "Status"}]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomSuggestedBlocksResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.tables`

Run: `mammoth room tables`. Exact input fields: `mammoth schema get room.tables`.

Example: `mammoth room tables 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTablesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.test`

Run: `mammoth room test`. Exact input fields: `mammoth schema get room.test`.

Example: `mammoth room test 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTestResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.try-block`

Run: `mammoth room try-block`. Exact input fields: `mammoth schema get room.try-block`.

Example: `mammoth room try-block --input '{"items": [{"name": "Status"}], "block": {"name": "Status"}}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `RoomTryBlockResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.unpublish`

Run: `mammoth room unpublish`. Exact input fields: `mammoth schema get room.unpublish`.

Example: `mammoth room unpublish 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomUnpublishResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `room.update`

Run: `mammoth room update`. Exact input fields: `mammoth schema get room.update`.

Example: `mammoth room update 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `RoomUpdateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.
