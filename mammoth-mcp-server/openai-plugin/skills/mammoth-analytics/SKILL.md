---
name: mammoth-analytics
description: Use when the user wants to store, explore, clean, transform, query with SQL, total or export data in Mammoth Analytics, the data engine for agents.
---

# Working with Mammoth Analytics

Data is organised as workspace, project, dataset, view. A view is a pipeline of steps over a dataset.

1. Find the data first: `list_workspaces`, `list_projects`, `list_datasets`, `list_views`.
2. Answer with numbers from Mammoth. Use `aggregate_data`, or the values `get_dashboard` reports. Never add up rows yourself.
3. Before adding a step, call `get_schema` for its settings, then `add_transformations`.
4. Ask the user before anything that sends data out, publishes or keeps running: an export, a published dashboard, an automation.
5. When a result carries `mammoth_url` or `share_url`, give the user that link.

## Also useful

- `whoami`: who is signed in, the workspace, the plan, whether the connection is read-only and which projects it is limited to. Call it first when unsure what you may do.
- `usage_get`: this month's results used, the plan's allowance and whether results are paused. Call it before a large read, or when a read was refused because the month's results are used up.
- `load_sample`: puts Mammoth's sample dataset in a project, once. Use it when the project has no data to try things on. If it answers with a `job_id`, call `get_job` and do not call `load_sample` again.
- `query_sql`: read-only SQL over a project's views, which are the tables `view_<id>` (joins across views, free SQL). It is listed once the Mammoth server supports it; if it is not in your tool list, use `aggregate_data` for one view's totals. `aggregate_data` stays the tool for one view.
- `download_view`: a file of a view's rows as `parquet` (the default), `csv`, `xlsx`, `json`, `ndjson`, `xml` or `yaml`, and a link to fetch it. Use `parquet` to hand the rows to DuckDB or pandas. The link leaves Mammoth: tell the user who can open it.
- `list_connections`, `list_tables`, `preview_query` and `add_dataset_from_connection` also read a Parquet or data-lake connection: the folder is the `schema` and each Parquet file a table. Add the file to the project with a query on it.
- A tool that deletes (`delete_views`, `delete_file`, `delete_automation`, `delete_dashboard`, `delete_export`, `delete_workflow`, `delete_transformation_step`, and `undo` when it throws data away) deletes nothing on its first call. It answers with `goes_with_them`: show that to the user, ask, and only when they agree call again with `confirmed` true.

## First time

If Mammoth is not connected yet, or the user asks to set it up, read the setup playbook at https://mammoth.io/SKILL.md.
