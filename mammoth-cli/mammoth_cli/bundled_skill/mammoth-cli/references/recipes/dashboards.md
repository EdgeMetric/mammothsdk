# Dashboards

`dashboard create` (the legacy AI-generation engine) does not exist as a
command: it has no handler in current apiv2 (always 404s; historically HTTP
409 `4DASH012 DASHBOARD_LEGACY_CREATION_RETIRED`).

**Intent only.** Every dashboard is built and changed from what the user asked
for, in their own words: `dashboard v3 generate` builds a board, `dashboard chat
edit` changes one. Pass the user's request as the `intent` / `prompt`; do not
write canvas JSON, KPI cards, charts, filters or layout yourself, and do not
work around a request the builder handled badly by hand-crafting the result.
`dashboard create-blank`, `canvas save`, `canvas restore`, `pages add`,
`template apply|fit|use|create` and `import-workbook` are for a person at the
standalone CLI; an in-product run refuses them with `intent_only_dashboards`.
Reads (`dashboard get`, `canvas get`, `descriptor-data`) are always fine.
`dashboard source list` is an observed blocker on release (see
capabilities); verify the view binding with `dashboard get DASHBOARD_ID`
(`data.sources`) instead.

```bash
mammoth dashboard v3 generate --input '{"body": {"params": {"intent": "Monthly revenue by region, with top customers", "dataview_id": VIEW_ID}}}'
mammoth dashboard chat edit DASHBOARD_ID --input '{"body": {"params": {"prompt": "Add a chart of orders by status"}}}'
mammoth dashboard figure add DASHBOARD_ID --input '{"intent": "Top 10 products by revenue"}'
mammoth dashboard get DASHBOARD_ID
```

`dashboard figure add` with an `intent` adds one chart, and the server picks it
(the same route as `dashboard figure-intent`); an exact `figure` spec with
`dataview_id` is for a person at the standalone CLI.

The dashboard writes (`figure add`, `figure-intent`, `v3 generate`, `chat edit`,
`filter add`, `canvas save`, `canvas restore`) return a compact result: ids,
checks, `verify` and a `canvas_summary` (pages, and each figure's id, kind,
title and page); `compact.omitted` names what was left out and
`compact.read_with` reads it (`dashboard canvas get DASHBOARD_ID`). Do not run
the write again to see more; `--full` on a later run returns the complete
response.

`chat edit` sees only the page in view, page 1 unless told otherwise. To edit a
card on another page pass `"page"` (an id such as `p2`, or the page title) next
to `body`: `--input '{"page": "Store vs Usual", "body": {"params": {"prompt": "..."}}}'`.

`chat edit` is not for combining tables: one dashboard reads one dataview, so a
join runs on that view (`dashboard canvas get ID` shows its `dataview_id`, then
`view transform join`). An ask for a join, or for another data source, ends with
error `dashboard_chat_join_refused` / `dashboard_chat_swap_data_refused` (exit 2,
nothing changed) and the route in `recovery_commands`. A question the assistant
answers comes back with `reply_kind: "question"` and `options`, exit 0: send one
option as the next prompt.

`v3 generate` waits for the bake (about 30 s) and returns the baked canvas;
`chat edit` returns `changed` and a one-line `message`. Quote one number from
the board before you report it done.

Before you say anything about a board that already exists (what a chart shows,
its numbers, the period it covers), run `dashboard get DASHBOARD_ID`: its
`values` carry every KPI card's and tile's number and the `period` it counts.
Answer from those, never from an earlier turn.
`dashboard get ID` and `dashboard canvas get ID` read by id whichever project is
active, so a board open in another project needs no `--project`; the result's
`project_id` names the project it lives in (null when the backend does not say).

Verify the board with `dashboard get DASHBOARD_ID` (binding, `values`) after
every change. A creation response alone is not proof of a usable published
view. If the dashboard is requested as a deliverable, keep the dashboard ID
named in the returned `data` and do not clean it up. Otherwise, classify it
explicitly as temporary/intermediate before authorizing deletion.

If the board is not what the user asked for (a wrong chart, a missing unit, a
tile they do not want), say so in the next `chat edit` prompt in the user's
words ("show revenue in pounds", "remove the Key insights tile"); the builder
decides how.

## A chart or table from another view

A board reads one table per page. To show a second view on an existing board, add a
page that reads it, with its chart; add more figures on that page with `figure add` and
the page id (`mammoth how "add a table to an existing dashboard"`, or `mammoth recipe run
add-to-existing-dashboard`). Do not build a blank board to borrow its table.

```bash
mammoth dashboard pages add DASHBOARD_ID --yes --confirm DASHBOARD_ID --input '{"body": {"params": {"pages": [{"title": "Orders", "dataset": {"dataview_id": VIEW_ID}, "charts": [{"kind": "hbar", "title": "Revenue by region", "dim": "Region", "measure": "Revenue", "agg": "sum"}]}]}}}'
mammoth dashboard figure add DASHBOARD_ID --input '{"dataview_id": VIEW_ID, "page": {"id": "PAGE_ID"}, "figure": {"kind": "hbar", "title": "Revenue by region", "dim": "Region", "measure": "Revenue", "agg": "sum"}}'
```

## A month axis

To chart by month from a date, extract `year_month_number` ("2026-10") with
`view transform extract-date`: it sorts in time order. `year_month`
("2026, October") is text and a chart axis sorts it alphabetically, April
before August; use it only when the user asks for that wording.

## "Per region", "per month", "for each X": one board and a filter control

A request for a board "per <dimension>" (per region, per month, per rep, by
status) is ONE board with a **filter control** on that column: the viewer picks
the value. Do not build a copy of the board for each value. Build the board
once, then add the control:

```bash
mammoth dashboard filter add DASHBOARD_ID --input '{"field": "Region"}'
mammoth dashboard filter list DASHBOARD_ID
mammoth dashboard filter remove DASHBOARD_ID --input '{"field": "Region"}'
```

`field` is a column of the board's data. `control` is optional: leave it out
and the column's type picks one (a category gets a selection list, a number or
a date gets a range). Set it to choose: `dropdown`, `chips`, `multi` or
`search` for a category, `range` for a number or a date, `motion` for a date
that plays over time. `label` is the text the viewer sees, and `default` (a
list of values) is what is selected when the board opens:
`--input '{"field": "Region", "control": "dropdown", "label": "Region", "default": ["North"]}'`.
A second `add` on the same column replaces the first. The command refuses a
column the board does not have (and names the columns it has) and a control
the column's type cannot take. Its result carries the declared `filters` and a
`bake_job_id`; `dashboard filter list` reads them back. Say "per month" the same
way: a filter on the date column with `range`, or `dashboard chat edit` for a
chart that groups by month (`date_bucket`).

Build only the board you were asked for. If the user wants the board for one
region only, that is the control's `default`, not a second board.

## Put the money on the board

If the data has money (a price, an amount, revenue or cost), the dashboard
must show it. A board that shows only counts or quantities has left out the
number the user most likely wants.

- A money column must be `NUMERIC` first. `view data get` flags a money
  column that is stored as text in `column_warnings`.
- A unit price is not revenue. Do not sum a price. If the data has a
  quantity and a unit price, add a revenue column before you build the
  board, then chart the sum of that column:

```bash
mammoth view transform math VIEW_ID --project PROJECT_ID \
  --input '{"dataset_id":DATASET_ID,"expression":"qty * price","new_column":"revenue"}'
```

- Add every column the board needs before `v3 generate`. A dashboard sees
  only the columns the view had when the dashboard was made; a later column
  is not on it. If you added it after, generate a new dashboard and delete the
  old one if you made it for this task. The upload result's `before_dashboard`
  names the column to add.
- Ask for the money in the intent ("revenue by product, by segment and by
  month, with a revenue card"). Rows with an empty price give an empty
  revenue. Say how many there are in your report.
- A generate or edit result may carry `deliverable_check`: `money_not_shown`
  (with the `math` command in `fix`), `unit_price_summed`,
  `columns_not_on_dashboard` (view columns added after the dashboard was made),
  `count_titled_as_rate` (a card or tile counts rows, but its title reads as a
  rate) and one `blank_values` entry for each column on the board that has blanks.
  Fix each warning (add the column, then ask again in words), or say in your
  report why you kept it.

**Read the bindings back, then the numbers.** `dashboard canvas get` returns
`data.meta.figures` — `"p1:kpi:2": {"descriptors": {"value": "<id>"}}` per
card and tile — and `data.plan.hints.kpis` with the agg per card. Evaluate
ids with a filter:

```bash
mammoth dashboard descriptor-data DASHBOARD_ID --input '{"body": {"params": {
  "descriptor_ids": ["<id>", "<id>"],
  "filter_state": {"Month": ["2025-01-01", "2025-03-31"]}}}}'
# -> data.results.<id>.value (scalar) or .data (rows); filter fields must be declared canvas filters
```

A card that reads the same with and without the filter, or a distinct count
that equals a row count, is a wrong binding, not a data fact.

## Limits

- A board starts on one table (`v3 generate` takes one `dataview_id`), and
  each page can read its own. To show another table, add a page on it:
  `dashboard page plan`, then `dashboard pages add` with
  `"dataset": {"dataview_id": V}` (and `date_field`) on the page. `chat edit`
  cannot add a tile from another view. Join the tables only when one chart
  needs columns from both.
- The smallest date grain is day (day/week/month/quarter/year): hourly data
  shows as daily points.
- Currently a view with no numeric column gets no table or bar chart. Add a
  numeric column such as a count, or build from a view that has a measure.

## Canvas, widget data and PDF

`dashboard canvas get DASHBOARD_ID` reads the canvas (`data.canvas` incl.
`style_tokens`). It is for reading; change a board with `chat edit`, never by
writing a canvas back.
Widget ids for `dashboard data draft` / `dashboard data published` come from
that canvas: `--input '{"widget_id": "WIDGET_UUID"}'` (optional
`global_filters` / `drilldown_filters` objects). `dashboard query` needs a
descriptor with a `kind` (`scalar`, `group`, `rate`, `detail`, `options`,
`range`); `{"kind":"scalar","agg":"count"}` is the smallest that runs.

There is NO slide/PowerPoint export. Never answer "turn this into a slide deck"
by editing the user's board (`dashboard chat edit`, `canvas save`) into a
"brief"; say plainly that a slide file is not possible and offer a PDF instead.

PDF from the CLI:

```bash
mammoth dashboard pdf export DASHBOARD_ID --input '{"body":{"params":{"carousel":true}}}'
# -> job_id; wait for it, then: mammoth dashboard pdf-artifact DASHBOARD_ID JOB_ID
```

`carousel:true` prints the board's narrative as 1080x1350 cards, one claim per
card (the closest thing to a short deck), and needs no `params.data`. A layout
print (no `carousel`) needs the browser-hydrated `DashboardData` map in
`params.data` ONLY for `dashboard`/`qa` style boards; the backend refuses to
rebuild it (HTTP 400 `params.data`). For that print, offer the carousel or tell
the user to use Download PDF in the app; never retry with `{"data": {}}`.
`dashboard video export` needs a motion-story dashboard.

## Publishing and the url routes

`dashboard share DASHBOARD_ID --input '{"type_of_auth":"public"}'` alone does
not publish: `was_published` stays false until you also run
`dashboard action DASHBOARD_ID --input '{"action":"publish-presentation"}'`.
`share` returns `data: null`; read the url slug back with `dashboard get`.

To put the link behind a password, write it (8 to 128 characters) to a file and
pass the path, never the password itself:
`mammoth dashboard share ID --input '{"type_of_auth": "password", "password_file": "./pw.txt"}' --yes`.
The file must not be readable by group or others (`chmod 600`). The trailing
newline is stripped and the password is never printed or logged.
This needs a Mammoth with PRD-656. On an older one the password is ignored: the
CLI reads the share back, and unless `options.has_password` is true it exits
non-zero with `unsupported_by_server` and puts the earlier share back (the
error says whether it did; if not, run
`mammoth dashboard share ID --input '{"type_of_auth": "mammoth"}' --yes`).
Sharing as `password` again without `password_file` keeps the old password;
`dashboard get` shows `options.has_password: true`, never the password. To undo,
share as `mammoth` or `public` again. Viewers enter the password on the link.
`dashboard action` with `publish-data` on a board that was never published
publishes the presentation instead and says so. `share` and `action` print the
deliverable check in their confirmation text.
Auto-publish (`auto_publish: true`) republishes **data refreshes only**. A chat
edit or any other layout change stays in the draft, and `dashboard get` shows
`is_publish_presentation_pending: true`, until you run `publish-presentation`.
After editing a live board with auto-publish on, tell the user the layout
change is not live yet, and publish only if they asked for it.
Only then do `dashboard published canvas URL`, `published data URL`,
`job-by-url URL JOB_ID` and the other `/dashboards/url/...` routes answer;
before that they return 404 `DASHBOARD_NOT_FOUND`. Legacy widget routes
(`widget-data`, `widget-data-by-url`, `published-data-by-url`, `data draft`,
`data published`) answer 409 `DASHBOARD_WRONG_ENGINE` on a v3 dashboard.
`video export` needs a motion-story dashboard. Revert the share
(`type_of_auth: "mammoth"`) before trashing a temporary dashboard.

## Embedding a board on a third-party page

`dashboard embed config get DASHBOARD_ID` reads the board's embed settings
(mode, origin allowlist, the `embed_url`/`sdk_url` a snippet needs); the first
read on a non-public board without a key auto-mints one, so there is always a
key to copy. `dashboard embed config set DASHBOARD_ID --yes --confirm
DASHBOARD_ID --input '{"allow_any_origin": false, "allowed_origins":
["https://intranet.example.com"]}'` restricts which sites may frame it —
`allow_any_origin` defaults to true (any site). `mode: "signed"` requires a
host-signed token instead of the board's key, and only applies while the
board has no public link. `config set` is a `confirm_target` command, like
`dashboard archive`: it can expose the board outside Mammoth (enabling
embedding or widening the allowlist) or break every live embed on that board
(disabling it or narrowing the allowlist).

`dashboard embed key rotate DASHBOARD_ID --yes --confirm DASHBOARD_ID`
replaces the board's embed key (the old key keeps working for 24h unless
`keep_previous: false` is passed) — also `confirm_target`. `dashboard embed
origin revoke DASHBOARD_ID --yes --confirm DASHBOARD_ID --input
'{"origin": "https://old.example.com"}'` removes one origin from the
allowlist without touching the rest — also `confirm_target`: it immediately
breaks the embed on that origin's site. `dashboard embed usage get
DASHBOARD_ID` reports per-origin render counts and health from the embed
registry. `dashboard embed preview-token create DASHBOARD_ID` mints a
short-lived signed token for testing a row-level-security-scoped embed
before publishing.

Two settings are workspace-scoped, not board-scoped: `dashboard embed secret
rotate WORKSPACE_ID --yes --confirm WORKSPACE_ID` (also `confirm_target`;
returns the plaintext signing secret once, never on a read) and `dashboard
embed lifetime set WORKSPACE_ID --input '{"token_ttl": 900}'` (60-3600
seconds, how long a minted embed viewer session lives).


## Pin a dashboard, file it "under" a name

Pinning is a per-user preference: `user preference get`, read
`GLOBAL.DASHBOARDS.pinned_ids`, then write the whole list back with the id
appended as a string: `user preference update --input
'{"patch":[{"op":"replace","path":"global.dashboards","value":{"pinned_ids":["123"]}}]}'`
(unpin = write it without the id). Dashboards live in no folder, so
`folder move` cannot file one; the library groups by tags: `dashboard tags set
DASHBOARD_ID --input '{"tags":["Finance"]}' --yes --confirm DASHBOARD_ID`.
