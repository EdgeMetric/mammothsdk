# `topic` commands

Every command returns the standard JSON envelope. On nonzero exit, read the error envelope and its `recovery_commands`; do not guess request fields. "Status on release" is joined from `docs/release-capability-matrix.json`: *ran once* means one bounded live run succeeded on the named CLI release, *untried* means nobody has run it (use it normally: confirm writes with the user, check the result afterwards), *not supported* means the backend refuses it. When this file disagrees with [capabilities](../capabilities.md) or a recipe, they win. Envelope shapes: [machine output](../machine-output.md).

### `topic.add-board`

Run: `mammoth topic add-board`. Exact input fields: `mammoth schema get topic.add-board`.

Example: `mammoth topic add-board 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicAddBoardResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.add-table`

Run: `mammoth topic add-table`. Exact input fields: `mammoth schema get topic.add-table`.

Example: `mammoth topic add-table 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicAddTableResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.board-choices`

Run: `mammoth topic board-choices`. Exact input fields: `mammoth schema get topic.board-choices`.

Example: `mammoth topic board-choices 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicBoardChoicesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.confirm`

Run: `mammoth topic confirm`. Exact input fields: `mammoth schema get topic.confirm`.

Example: `mammoth topic confirm 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicConfirmResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.create`

Run: `mammoth topic create`. Exact input fields: `mammoth schema get topic.create`.

Example: `mammoth topic create --input '{"name": "Revenue report", "file_ids": [1]}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicCreateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.delete`

Run: `mammoth topic delete`. Exact input fields: `mammoth schema get topic.delete`.

Example: `mammoth topic delete 123 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicDeleteResult`; mutation `destructive`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.draft`

Run: `mammoth topic draft`. Exact input fields: `mammoth schema get topic.draft`.

Example: `mammoth topic draft --input '{"file_ids": [101, 102]}'`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicDraftResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.get`

Run: `mammoth topic get`. Exact input fields: `mammoth schema get topic.get`.

Example: `mammoth topic get 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicGetResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.history`

Run: `mammoth topic history`. Exact input fields: `mammoth schema get topic.history`.

Example: `mammoth topic history 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicHistoryResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.list`

Run: `mammoth topic list`. Exact input fields: `mammoth schema get topic.list`.

Example: `mammoth topic list`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.map`

Run: `mammoth topic map`. Exact input fields: `mammoth schema get topic.map`.

Example: `mammoth topic map 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicMapResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.remove-board`

Run: `mammoth topic remove-board`. Exact input fields: `mammoth schema get topic.remove-board`.

Example: `mammoth topic remove-board 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicRemoveBoardResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.remove-table`

Run: `mammoth topic remove-table`. Exact input fields: `mammoth schema get topic.remove-table`.

Example: `mammoth topic remove-table 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicRemoveTableResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.room.add`

Run: `mammoth topic room add`. Exact input fields: `mammoth schema get topic.room.add`.

Example: `mammoth topic room add 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicRoomAddResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.room.list`

Run: `mammoth topic room list`. Exact input fields: `mammoth schema get topic.room.list`.

Example: `mammoth topic room list 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicRoomListResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.room.remove`

Run: `mammoth topic room remove`. Exact input fields: `mammoth schema get topic.room.remove`.

Example: `mammoth topic room remove 123 456 --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicRoomRemoveResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.split`

Run: `mammoth topic split`. Exact input fields: `mammoth schema get topic.split`.

Example: `mammoth topic split 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicSplitResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.tables`

Run: `mammoth topic tables`. Exact input fields: `mammoth schema get topic.tables`.

Example: `mammoth topic tables 123`. Placeholders are illustrative; resolve IDs and input from observed reads.

Result: `TopicTablesResult`; mutation `read`, confirmation `none`, wait policy `not_async`.

Status on release: untried; no live run recorded.

### `topic.update`

Run: `mammoth topic update`. Exact input fields: `mammoth schema get topic.update`.

Example: `mammoth topic update 123 --input '{"name": "Sales EU"}' --yes`. Illustrative only: append `--yes` after observing an owned target.

Result: `TopicUpdateResult`; mutation `benign_mutation`, confirmation `prompt_or_yes`, wait policy `not_async`.

Status on release: untried; no live run recorded.
