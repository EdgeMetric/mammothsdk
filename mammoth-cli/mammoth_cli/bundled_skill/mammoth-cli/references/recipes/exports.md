# Exports and artifacts

```bash
mammoth schema find "view export"
mammoth schema get view.export.csv
mammoth view export csv VIEW_ID --project PROJECT_ID --input '{"dataset_id": DATASET_ID, "output_path": "out.csv"}'
mammoth view export list VIEW_ID DATASET_ID --project PROJECT_ID
```

`view export csv` takes one positional (the view); `dataset_id` and
`output_path` go in `--input`. It is a download, not a pipeline step. A file
that already exists is never replaced: the command stops with `file_exists` (exit 6)
and the same command with `--overwrite` replaces it. `dashboard bi-export` and
`view explore-panel export-image` follow the same rule. When
embedded (see `mammoth_cli.embed.invoke`), it writes no local file and returns
`download_url` instead, for the host to hand to its user; `output_path` is
refused in that case.

If the export or its source dataset/view is requested as a deliverable, mark
both as retained before starting. Wait/reconcile returned jobs. Verify local
artifact headers, rows and hash;
for external destinations use required confirmation and destination readback.
Never put connector secrets in argv. Exit 7 or unknown outcome requires
reconciliation before replay.

Representative successful local export data is typically an envelope with a
returned export/artifact identifier or path under `data`; verify that path is
owned, exists, has the expected schema/row count, and hash it. If the command
returns `job_id`, run `mammoth job wait JOB_ID` (not a hand-rolled poll of
`job get`) and read the result once before inspecting the artifact.
If `schema get view.export.csv` rejects requested fields, preserve the
structured error and discover another declared export route rather than using
raw HTTP.

## Share a view as a live link

```bash
mammoth view export live-link VIEW_ID DATASET_ID --project PROJECT_ID --yes
# -> {"url": "<the live link>"}
```

An S3 export flagged `liveLink`: a public URL that serves the view's data and
stays current as the view's pipeline re-runs. Optional `--input` fields are
`file_name` (`<prefix>_<token>.csv`; the server replaces the token), `file_type`
(`csv`, `json`, `parquet`) and `include_hidden`. A plan without live links is
refused by the backend; its message comes back as the error. Hand the URL to the
user as returned; anyone holding it can read the data.

## Send a view into another project (parallel send, branch-out)

`view export dataset` writes the view's rows into a Mammoth dataset **as a
pipeline step of the source view**, so the copy is refreshed every time the
source pipeline re-runs; existing tasks and existing exports (for example a
Power BI send) are not touched — it is appended at the end of the pipeline.
`target_project_id` puts the dataset in another project (proven on release:
view 134 in project 58 → dataset 114 in project 57, refreshed 302 → 301 rows
after a filter was added upstream).

```bash
mammoth view export dataset SOURCE_VIEW_ID SOURCE_DATASET_ID --yes \
  --input '{"target_project_id": TARGET_PROJECT_ID}'
# -> {"dataset_id": N, "project_id": TARGET_PROJECT_ID, "next": "mammoth view list N --project TARGET_PROJECT_ID"}
mammoth view export list SOURCE_VIEW_ID SOURCE_DATASET_ID     # handler internal_dataset, status executed, TARGET_DS_ID N
```

The product's per-destination "Export Auto-Sync" toggle is this same
pipeline-step behavior seen from the UI: it is the CLI's `trigger_type`
(default `pipeline`; pass `"none"` to turn Auto-Sync off) and `run_immediately`
(whether it also executes once now) fields on the typed export commands —
there is no separate Auto-Sync endpoint or field to find.

The target is a live feed, not a one-time copy, so read a refresh by its
batches rather than by a row total. Each send is one batch of the target:
`source.type` is `project_in` for a dataset in another project
(`mammoth_branch_in` in the same project), and `source` names the sending
project, view (`dataview_id`) and dataset by their current names.

```bash
mammoth batch list TARGET_DATASET_ID   # each batch: id, row_count, created_at, state, source
```

The newest `project_in` batch is the last upstream run; its `row_count` is
what that run sent. `source_deleted` true means the sending view or project is
gone, so the target stops refreshing. With `REPLACE_IN_DS` (below) the earlier sends of the same
export are gone, so one such batch is normal. With `APPEND_TO_DS` there is
one per run.

`target_ds_id` writes into an existing dataset instead of creating one
(`save_as_mode` `REPLACE_IN_DS` or `APPEND_TO_DS`). `REPLACE_IN_DS` (the
default) is destructive on an existing target: on every run the backend first
drops the batches that earlier runs of this same export added to the target, then adds the new rows. Rows from other sources
(uploads, appends, other exports) are kept, and the first run drops nothing. `APPEND_TO_DS` adds
a full copy of the rows on every run, so totals grow each run. Read the delivery back in
the target project (`view list N --project P`, `view data get`) before
reporting it. An append that leaves target columns unfilled (a partial
`column_mapping`, or a source with fewer columns) is refused with
`append_leaves_columns_blank` unless the input lists exactly those columns,
`"blank_columns": ["id","score"]`; confirm that with the user, and never
clone the source view or delete its columns to get around the refusal. Do not build this with `view export create`: the raw
`internal_dataset` spec needs `USER_ID` and the `export_project` /
`project_id` / `source_project_id` trio, and without them the backend answers
`4GENR007 Validation error` with no detail; the typed command fills them.

## Destination exports that carry a secret

`schema get` lists `secret_fields` for every typed destination export
(`postgres`, `mysql`, `mssql`, `redshift`, `elasticsearch`, `ftp`, `sftp`,
`powerbi`, `tableau`, `azure-blob`, `onedrive`, `sharepoint`, `rest`). When
that list is non-empty:

- In a shell, the operator writes the request body to a `0600` file and
  passes it as `--input FILE` -- never an inline document, and never in
  argv.
- Embedded in a product with no shell and no file system (see
  `mammoth_cli.embed.invoke`), where every write is shown to the user on a
  confirmation card before it runs, the secret goes in the `--input`
  JSON's credential field instead: a password or token the user supplies
  for their own destination is used there, behind the card.

In every case the secret never appears in a reply, a note, a checkpoint, or
the run log. The connector command is `external_effect` with
`confirmation: yes_always`, so `--yes` is required.

```bash
mammoth schema get view.export.postgres   # read secret_fields, required fields
# operator writes /private/path/request.json (mode 0600):
# {"host":"db.example","port":5432,"database":"analytics","table":"exports",
#  "username":"agent","password":"…","replace_table":true,"dataset_id":DATASET_ID}
mammoth view export postgres VIEW_ID DATASET_ID --project PROJECT_ID \
  --input /private/path/request.json --yes
mammoth view export list VIEW_ID DATASET_ID --project PROJECT_ID
```

The command returns after the export has run. The result carries
`export: {id, status, error, ran_at, result}`: `status` `ok` means the run
finished, so there is nothing to poll or read back to confirm it. A run that
failed is an `export_failed` error naming the destination's error. With
`"run_immediately": false` nothing runs now and `export.status` is `scheduled`.
`mammoth job wait JOB_ID` on the add job (`add_action`) returns the same
`export` block.

If the operator has not supplied such a file, stop and ask for it; do not
compose the body yourself from values seen in chat.

A database export (`postgres`, `mysql`, `mssql`, `redshift`, `bigquery` with
`export_type` REPLACE, and `publish-db`) drops and recreates its destination
table now and on every later run of the view's pipeline, so any existing table
of that name is lost. It is refused (`replace_table_not_acknowledged`) unless
the input says `"replace_table": true`; only set that for a table the user said
may be overwritten. `postgres` and `mysql` also cut a table name to 60
characters and write a different table, so a longer name is refused
(`table_name_too_long`). The result carries `refreshes_on_pipeline_run` and a
`note` saying so.

## Generic export routes

`view export csv` and the typed destination commands are the proven path. The
generic `view export create` accepts a raw `export_spec`; for `handler_type`
`csv_file` the release job failed with a bare `'destination'` key even when
`target_properties.destination` was set, so do not use it for CSV. `view export
publish-db-update` only rotates credentials: the body is
`{"patch":[{"op":"replace","path":"credentials","value":"postgres"|"bigquery"}]}`.
