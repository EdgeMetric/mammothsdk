"""Command input fields that the CLI, rather than the SDK call, supplies."""

from __future__ import annotations

from typing import Any

from mammoth_cli.services.positionals import resolve_positionals

_HANDLER_OWNED_FIELDS: dict[str, frozenset[str]] = {
    # The handler turns ``parent_resource_id`` (the id ``folder list`` shows) into this.
    "folder.create": frozenset({"parent_folder_id"}),
    # The chat session comes from the global ``--session`` option.
    **{
        f"agent.{command}": frozenset({"session_id"})
        for command in (
            "action.list",
            "action.delete",
            "run.status",
            "run.list",
            "run.pause",
            "run.resume",
            "run.stop",
            "run.extend",
            "run.units.set",
            "run.units.list",
            "run.retry",
            "run.instance.list",
            "run.instance.messages",
            "run.instance.transcript",
            "message.set-request-kind",
            "plan.edit-proposal",
            "turn.cancel",
        )
    },
    # The focused ``set`` commands send one slice of ``AgentDefinitionsAPI.update``;
    # the other update fields belong to ``agent update``.
    **{
        f"agent.{command}": (
            frozenset({"name", "description", "charter", "role", "propose", "project_ids", "team"})
            - frozenset(fields)
        )
        for command, fields in {
            "charter.set": ("charter",),
            "access.set": ("role", "propose"),
            "projects.clear": (),
            "projects.set": ("project_ids",),
            "team.set": ("team",),
        }.items()
    },
    # The server's per-submit idempotency key is made by the SDK, never asked of the user.
    "agent.chat": frozenset({"request_key"}),
    # The note kind comes from the command (``memory`` is facts, ``scratch`` is working notes).
    **{
        f"agent.{command}": frozenset({"kind"})
        for command in ("memory.add", "memory.list", "scratch.set", "scratch.get", "scratch.list")
    },
    # Skill handlers deliberately derive filesystem roots from the running
    # process and generate their own backup timestamp.  User input must not
    # claim to control values that the handlers replace or omit.
    "skill.install": frozenset({"home", "cwd", "timestamp"}),
    "skill.update": frozenset({"home", "cwd", "timestamp"}),
    "skill.uninstall": frozenset({"home", "cwd"}),
    "skill.path": frozenset({"home", "cwd"}),
    # ``job get`` is an immediate status read; only wait commands implement
    # the CLI's timeout/polling behavior.
    "job.get": frozenset({"timeout"}),
    # ``view export rest-fill`` always waits for its job, bounded by ``--job-timeout``
    # (``--return-running`` hands back the running job); the SDK's own switches are not inputs.
    "view.export.rest-fill": frozenset({"wait", "timeout"}),
    # ``PipelineAPI.get_draft_status`` carries a legacy ``dataset_id`` alongside
    # the ``dataview_id`` the handler forwards from the view positional; the
    # handler never reads it, so it must not be advertised as an --input field.
    "view.draft.status": frozenset({"dataset_id"}),
    # These handlers supply the SDK dataview_id from the VIEW_ID positional.
    "view.exportable-config.get": frozenset({"dataview_id"}),
    "view.exportable-config.apply": frozenset({"dataview_id"}),
    # The list summary picks its own ``fields``; the get handler returns the standard set.
    "dataset.list": frozenset({"fields"}),
    "dataset.get": frozenset({"fields"}),
    # ``sort`` is the backend's internal result-column pairs; the CLI takes
    # ``order_by`` (result labels) and maps it, so a raw ``sort`` would be dropped.
    "view.data.aggregate": frozenset({"sort"}),
    # ``view update`` offers only the typed rename; the handler builds the patch.
    "view.update": frozenset({"patch_data"}),
    # These run one fixed ``run`` command patch; the handler builds it.
    "view.pipeline.run": frozenset({"patches"}),
    "automation.run": frozenset({"patch"}),
    # The endpoint names the target page as ``page``; the handler maps it onto these two.
    "dashboard.figure.add": frozenset({"page_id", "page_new_title"}),
    # The password comes from ``password_file``, never from the command line.
    "dashboard.share": frozenset({"password"}),
    # The handler builds the panel from ``edits`` and the figure from ``card``.
    "view.explore-panel.edit": frozenset({"panel"}),
    "view.explore-panel.add-to-dashboard": frozenset(
        {"dashboard_id", "dataview_id", "figure", "banded", "page_id", "page_new_title"}
    ),
    # The handler builds the engine spec from the card's rows; the SDK's ``spec`` is not an input.
    "view.explore-panel.export-image": frozenset({"spec"}),
}

# CLI-only commands whose complete request is carried by positionals/context.
# This is the single source used by both resolved contracts and runtime
# admission; an unresolved Python signature must not make these commands open.
_CLOSED_ZERO_INPUT_COMMANDS = frozenset({"config.get"})


#: Extra ``--input`` fields to weave into a command's generated ``agent_example``.
#: A few commands enforce a runtime "exactly one of" / identifier requirement that
#: the SDK signature marks optional (so the auto-generated example, which only fills
#: signature-required fields, omits it and is not actually runnable as shown). Each
#: value here is a genuine, accepted --input field so the documented example both
#: validates against the input schema and works when run.
_EXAMPLE_INPUT_HINTS: dict[str, dict[str, Any]] = {
    # Fixed-vocabulary and free-form fields whose generated placeholder would be a
    # bare ``<field>``: the values are the ones the API documents (OpenAPI enums, or
    # the SDK method's own docstring/validator), so each example is a call that works.
    "agent.message.set-request-kind": {"request_kind": "ask"},
    # The sampled 1 is outside the server's 60..3600 seconds (#283).
    "dashboard.embed.lifetime.set": {"token_ttl": 900},
    # The format is the point of this command; csv has its own (#282).
    "view.export.download": {"file_type": "xml"},
    "support.plan.update-entitlements": {"values": {"dashboardBranding": "no_branding"}},
    # Server-master routes: drill, rows behind a mark, describe-a-chart, chart types,
    # file routing and connector drafts.
    "dashboard.figure.drill": {
        "body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "path": [{"key": "West"}]}}
    },
    "dashboard.published.drill": {
        "body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "path": [{"key": "West"}]}}
    },
    "dashboard.figure.rows": {"body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "key": "West"}}},
    "dashboard.published.rows": {
        "body": {"params": {"figure": "p1:add:t-Eh6h-ImH", "key": "West"}}
    },
    "dashboard.figure.recipe": {"body": {"params": {"describe": "Revenue by region as bars"}}},
    "dashboard.chart-type.create": {
        "body": {
            "params": {
                "name": "Lollipop",
                "recipe": {
                    "version": 1,
                    "layout": "rows",
                    "names": {"field": "region", "position": "before"},
                    "order": {"field": "sales", "dir": "desc"},
                    "marks": [
                        {"mark": "segment", "colour": "muted", "size": {"field": "sales"}},
                        {"mark": "circle", "colour": "primary", "size": {"field": "sales"}},
                    ],
                },
                "needs": [
                    {"field": "region", "type": "text", "role": "dim", "label": "Category"},
                    {"field": "sales", "type": "number", "role": "measure", "label": "Value"},
                ],
                "binding_template": {"agg": "sum"},
            }
        }
    },
    # The four reading settings are optional (the SDK keeps the stored ones); one
    # changed alone is the call this command exists for.
    "dataset.file-settings.update": {"initial_skip_count": 2},
    "dataset.update-method.set": {"mode": "replace"},
    "automation.route.order": {"automation_ids": [12, 11]},
    "automation.route.preview": {"names": ["sales_2026-10.csv"]},
    "automation.runs": {"limit": 10},
    "connector.draft.create": {"origin": "connections", "connector_key": "hubspot"},
    "connector.draft.list": {"status": "all"},
    "connector.draft.update": {"title": "HubSpot deals"},
    "connector.draft.fill": {"column": "region", "file_object_id": 77},
    "connector.draft.open": {"ref": "sheet-ref", "name": "Sales 2026"},
    "connector.draft.save": {"refresh": "daily", "dataset_name": "HubSpot deals"},
    "connector.draft.source.preview": {"limit": 20},
    "topic.update": {"name": "Sales EU"},
    "room.rules.add": {"text": "Show money in EUR."},
    "room.rules.set": {"rules": ["Show money in EUR.", "Answer in plain words."]},
    "view.export.branch-view": {"target_dataview_id": 456, "selected_columns": ["column_ab12"]},
    "view.export.branch-view-update": {"selected_columns": ["column_ab12"]},
    "agent.access.settings.update": {"enabled": True},
    "agent.plan.edit-proposal": {"plan_id": "resource-123", "action": "rename", "key": "Status"},
    "agent.run.units.set": {
        "step": 1,
        "kind": "dataset",
        "units": [{"id": 12, "name": "Sales", "project_id": 3}],
    },
    "agent.access.grant.give": {
        "emails": ["analyst@example.com"],
        "level": "ask",
        "items": [{"project_id": 1}],
    },
    "agent.access.request.create": {"kind": "access", "text": "Please share the Sales project"},
    "agent.access.request.resolve": {"status": "done"},
    "agent.turn.rate": {"rating": "up"},
    "agent.session.set-visibility": {"visibility": "shared"},
    "dataset.download": {"resource_ids": [12, 13], "name": "sales", "file_type": "csv"},
    "dataset.download-plan": {"resource_ids": [12, 13]},
    "dataset.from-url.follow": {"follow": False},
    "ai.expression.generate": {"intent": "Summarize revenue by region", "mode": "math"},
    "annotation.create": {
        "target_type": "dataview",
        "target_id": 1,
        "body": "Quarterly revenue summary",
    },
    "annotation.update": {"status": "resolved"},
    "automation.create": {
        "description": "Quarterly revenue summary",
        "tasks": [{"task_type": "run_data_retrieval", "details": {"ds_details": [{"ds_id": 42}]}}],
    },
    # ``patches`` is optional beside the fields to change, so the signature alone names no input.
    "view.export.update": {"save_as_mode": "APPEND_TO_DS"},
    # The body and secret fields are optional or generic in the signature; a check needs both.
    "workflow.verify-callback": {
        "body_file": "./callback.json",
        "secret_file": "./callback-secret.txt",
    },
    "automation.update": {
        "patch": [{"op": "replace", "path": "details", "value": {"name": "Daily revenue export"}}]
    },
    "connector.ds-config.update": {
        "patch": [
            {
                "op": "replace",
                "path": "query",
                "value": {"query": "SELECT * FROM orders", "ds_id": 123},
            }
        ]
    },
    "dashboard.qa.session.set-visibility": {"body": {"params": {"visibility": "shared"}}},
    "dashboard.style.default.set": {"body": {"params": {"styleId": "default"}}},
    "file.extract-sheets": {"sheets": ["Sheet1"]},
    "file.update": {
        "patch_request": {"patch": [{"op": "replace", "path": "extract_sheets", "value": "Sheet1"}]}
    },
    "snippet.create": {"code": "SELECT * FROM orders", "language": "sql"},
    "support.billing.cancel-subscription": {"when": "period_end"},
    "support.billing.refund": {"amount": 500},
    "support.billing.start-trial": {"days": 14},
    "support.deal.create": {"base_plan_id": 3, "price": 1200.0},
    "support.deal.move-to-partner": {"price": 900.0, "billing_interval": "monthly"},
    "support.deal.opt-in": {"everything": True},
    "support.deal.update": {"notes": "Renewal agreed"},
    "support.partner.client.detach": {"price": 900.0, "contact_email": "owner@example.com"},
    "support.partner.update": {"notes": "Prefers invoices"},
    "support.workspace.archive": {
        "storage_class": "GLACIER_IR",
        "confirm_name": "Revenue report",
        "reason": "Customer left",
    },
    "support.template.export-dashboard": {"slug": "revenue-overview"},
    "support.workspace.create": {
        "user_email": "analyst@example.com",
        "payment_frequency": "monthly",
    },
    "support.workspace.update": {
        "name": "Revenue report",
        "payment_frequency": "monthly",
        "plan_id": 1,
    },
    "support.workspace.user.add": {"email": "analyst@example.com", "role": "workspace_member"},
    "support.workspace.user.transfer": {"role": "workspace_admin"},
    "view.draft.command": {"command": "enter"},
    "workflow.block.add": {"block_type": "source"},
    "workflow.block.type": {"connection_type": "postgres"},
    "workspace.invite.update-role": {"invite_id": 1, "role": "workspace_member"},
    "workspace.llm-task": {"task_type": "run_data_retrieval", "params": {"name": "Status"}},
    "workspace.update": {"patches": [{"op": "replace", "path": "name", "value": "Revenue team"}]},
    # Every field is optional; the useful call narrows to failures.
    "log.tail": {"errors_only": True, "limit": 20},
    "history.list": {"undoable_only": True},
    "recipe.run": {"inputs": {"view_id": 1, "dataset_id": 2}},
    # first_name/last_name are each individually optional (either one alone is
    # a valid update), so neither is `required`; show one so the example is a
    # real call rather than the bare command, which the handler rejects.
    "user.update": {"first_name": "Jane"},
    # The signature marks the target column and the condition optional, but a
    # SET with neither ``existing_column`` nor ``new_column`` has no target and
    # an unconditional SET rewrites every row; show the verified conditional form.
    "view.transform.set-values": {
        "values": [{"value": "Unknown"}],
        "existing_column": "Status",
        "condition": {"column": "Status", "operator": "IS_EMPTY"},
    },
    # Real column names, and the "one of new_column / existing_column" the lookup needs: the
    # generated placeholders grouped by a column called "sample" and ran no lookup at all.
    "view.transform.lookup": {
        "source": "Customer ID",
        "key": "Customer ID",
        "value": "Region",
        "new_column": "Region",
    },
    "view.transform.pivot": {
        "group_by": ["Region"],
        "aggregations": [{"column": "Revenue", "function": "SUM"}],
    },
    "view.transform.crosstab": {
        "rows": ["Region"],
        "pivot_column": "Product",
        "select": {"column": "Revenue", "function": "SUM"},
        "dataset_name": "Revenue by region",
    },
    "view.transform.join": {
        "on": [{"left": "Customer ID", "right": "Customer ID"}],
        "select": ["Region"],
    },
    # View display settings: real column names read better than sample keys.
    "view.transform.rename-columns": {"renames": {"cust_id": "Customer ID"}},
    "view.update": {"name": "Revenue report"},
    "dashboard.figure.add": {
        "dataview_id": 1,
        "figure": {
            "kind": "hbar",
            "title": "Revenue by region",
            "dim": "Region",
            "measure": "Revenue",
            "agg": "sum",
        },
    },
    "collection.update": {"name": "Q3 pack"},
    "dashboard.own-data.start": {"dataview_id": 1},
    "view.transform.sort": {"order_by": [["Revenue", "DESC"]]},
    # The backend requires integer resource ids ("resource_ids must be
    # comma-separated integers"); the SDK annotation is a plain list[str].
    "project.resource-dependencies": {"resource_ids": [456]},
    # ``rows`` are the set-aside lines as ``dataset broken-rows list`` returns them.
    "dataset.broken-rows.resolve": {
        "op": "add",
        "batch_id": 1,
        "rows": [{"line_num": 2, "line": "corrected,line,here"}],
    },
    # The server accepts only the formats it knows: dashboard, presentation, document, qa.
    "dashboard.format-preview": {"style": "presentation"},
    # ``task`` needs a task_id too; the whole-view scope is the one that stands alone.
    "view.impact": {"scope": "view"},
    "view.compare": {"pairs": [[1, 2]]},
    # One [type, id] pair per resource, as ``browse resources`` lists them.
    "browse.resources.bulk": {"items": [["dataview", 42]]},
    "view.export.azure-blob": {
        "storage_account_name": "storage-account",
        "tenant_id": "tenant-id",
        "client_id": "client-id",
        "client_secret": "replace-with-secret",
        "container_name": "exports",
    },
    "view.export.bigquery": {
        "selected_profile": {},
        "selected_identity": {},
        "table": "exports",
    },
    "view.export.elasticsearch": {
        "host": "elastic.example",
        "username": "agent",
        "password": "replace-with-secret",
        "index": "exports",
    },
    "view.export.email": {"emails": ["recipient@example.com"]},
    "view.export.ftp": {
        "domain": "ftp.example",
        "directory": "/exports",
        "file": "report.csv",
        "username": "agent",
        "password": "replace-with-secret",
    },
    "view.export.managed-s3": {"file_name": "report.csv"},
    "view.export.live-link": {"file_name": "report_share.csv"},
    "view.export.mssql": {
        "host": "db.example",
        "port": 1433,
        "database": "analytics",
        "table": "exports",
        "username": "agent",
        "password": "replace-with-secret",
    },
    "view.export.mysql": {
        "host": "db.example",
        "port": 3306,
        "database": "analytics",
        "table": "exports",
        "username": "agent",
        "password": "replace-with-secret",
    },
    "view.export.onedrive": {
        "tenant_id": "tenant-id",
        "client_id": "client-id",
        "client_secret": "replace-with-secret",
        "user_id": "user-id",
    },
    "view.export.postgres": {
        "host": "db.example",
        "port": 5432,
        "database": "analytics",
        "table": "exports",
        "username": "agent",
        "password": "replace-with-secret",
    },
    "view.export.powerbi": {
        "username": "agent",
        "password": "replace-with-secret",
        "client_id": "client-id",
        "dataset": "dataset",
        "table": "exports",
    },
    "view.export.redshift": {
        "host": "db.example",
        "port": 5439,
        "database": "analytics",
        "table": "exports",
        "username": "agent",
        "password": "replace-with-secret",
    },
    "view.export.rest": {"base_url": "https://api.example", "endpoint_path": "/records"},
    "view.export.sftp": {"host": "sftp.example", "username": "agent"},
    "view.export.sharepoint": {
        "tenant_id": "tenant-id",
        "client_id": "client-id",
        "client_secret": "replace-with-secret",
        "site_url": "https://sharepoint.example/site",
    },
    "view.export.tableau": {
        "server_url": "https://tableau.example",
        "token_name": "token",
        "token_secret": "replace-with-secret",
    },
    # AddonsAPI.add_connector/remove_connector require exactly one of
    # ``connector_id``/``connector_ids``; both are optional in the signature.
    "addon.connector.add": {"connector_id": 42},
    "addon.connector.remove": {"connector_id": 42},
    # The generic SDK types cannot express the creation-type-specific dataset
    # shape. Use the public sample CSV so help and generated references show a
    # request a new customer can understand and run.
    "dataset.create": {
        "ds_creation_type": "weburl",
        "dataset_spec": {"url": "https://sampledata.mammoth.io/Multi-Store_Retail_Sales.csv"},
    },
    # project user update targets a specific member: the handler requires ``role``
    # (auto-filled) plus one of ``user_id``/``invite_id`` to say *which* member.
    "project.user.update": {"user_id": 123},
    # Blank dashboard creation requires a typed params envelope. Keep the
    # generated destructive example runnable with the explicit approval flag.
    "dashboard.create-blank": {"params": {"dataview_id": 1}},
    "dashboard.generate": {"params": {"intent": "Weekly sales by region", "dataview_id": 1}},
    # The generator builds the dashboard from the intent: an example without one makes
    # a dashboard about nothing in particular.
    "dashboard.v3.generate": {
        "body": {"params": {"intent": "Weekly sales by region", "dataview_id": 1}}
    },
    # The draft/published data routes take a WidgetDataSpec keyed by the
    # widget UUID (read it from ``dashboard canvas get``), not a SQL string.
    "dashboard.data.draft": {"widget_id": "550e8400-e29b-41d4-a716-446655440000"},
    "dashboard.data.published": {"widget_id": "550e8400-e29b-41d4-a716-446655440000"},
    # ``descriptor`` is a baked/1 QueryDescriptor discriminated by ``kind``
    # (group | scalar | rate | detail | options | range); an empty object is
    # rejected. A scalar row count runs against any dashboard.
    "dashboard.query": {"body": {"params": {"descriptor": {"kind": "scalar", "agg": "count"}}}},
    # ``path`` is a bare field name (title | intent | theme | pages | filters),
    # not a JSON pointer, and an ``intent`` value must be at least 10 chars; a
    # title rename is the smallest patch that runs.
    "dashboard.update": {
        "patch": [{"op": "replace", "path": "title", "value": "Renamed dashboard"}]
    },
    # Contracts observed on release (write sweep 2026-09-18): the SQL route
    # requires dataset_id and dataview_id; conditional-format deletion is per rule; bulk
    # dataset deletion takes explicit ids; folder moves take integer resource
    # ids and a destination folder id or "root"; a project rename needs a field.
    "ai.sql.generate": {"dataset_id": 456, "dataview_id": 123},
    # UnifiedPromptSpec: the params shape follows suggestion_type.
    "ai.suggestion.list": {
        "suggestion_type": "generate_task",
        "params": {"prompt": "Filter rows where Price > 100"},
        "dataset_id": 456,
        "dataview_id": 123,
    },
    "view.ai.profile": {"dataset_id": 456, "action": "insights"},
    "connector.query.generate": {"query": "Total sales for January"},
    # One rule over many columns; the create response and ``conditional-format
    # list`` carry the generated rule_id that delete-all needs.
    "view.conditional-format.create": {
        "columns": ["Q1", "Q2", "Q3"],
        "operator": "<",
        "value": 55,
        "color": "red",
    },
    "view.conditional-format.delete-all": {"rule_id": "bca0ff33bd6f8ed1"},
    "view.conditional-format.replace": {
        "columns": ["Q1", "Q2", "Q3"],
        "operator": "<",
        "value": 55,
        "color": "red",
    },
    "view.column.format.set": {
        "formats": {"Admitted": {"date_format": "%d-%b-%Y"}, "Revenue": {"decimal_spec": 2}}
    },
    "dataset.bulk-delete": {"dataset_ids": [456, 457]},
    "batch.bulk-delete": {"ids": [11, 12]},
    "folder.move": {"resource_ids": [8024], "target_folder_resource_id": "root"},
    "project.update": {"name": "Renamed project"},
    # ProjectsPatch: role changes across explicitly named projects.
    "project.bulk-update": {
        "patch_data": {
            "patches": [
                {
                    "op": "add",
                    "path": "role",
                    "value": [
                        {
                            "project_id": 456,
                            "user_roles": [{"user_id": 123, "role": "project_analyst"}],
                        }
                    ],
                }
            ]
        }
    },
    "project.user.add": {"user_ids": [123], "role": "project_analyst"},
    "user.preference.update": {
        "patch": [{"op": "replace", "path": "GLOBAL.PREFERENCES.TOP_TABS", "value": []}]
    },
    # Release patch bodies observed on the write sweep; the generic list/dict
    # annotations would otherwise render a placeholder that the backend rejects.
    "view.pipeline.edit": {
        "patches": [{"op": "replace", "path": "auto_run", "value": True}],
    },
    "view.export.publish-db-update": {
        "patch": [{"op": "replace", "path": "credentials", "value": {"odbc_type": "postgres"}}],
    },
    # BatchesPostRequest items carry the expected destination type; the CLI
    # fills it from the destination's real schema, so the example omits it.
    "batch.create": {"mapping": {"column_1": "column_1"}},
    # The SQL task reads the view as the quoted table "view:<id>" (or its
    # quoted display name); placeholder names such as ``data`` are rejected.
    "view.transform.add-sql": {
        "query": 'SELECT region, SUM(revenue) AS revenue FROM "view:123" GROUP BY region'
    },
    "view.checkpoint.update": {
        "body": {"patches": [{"op": "command", "path": "approve", "value": None}]},
    },
    # Same placement rule as checkpoints ("Either task_sequence or
    # pinned_to_end must be set").
    "view.data-check.create": {
        "body": {
            "checks": [
                {
                    "check_type": "null_percentage",
                    "config": {"column": "Status", "condition": "lt"},
                }
            ],
            "name": "Revenue report",
            "pinned_to_end": True,
        },
    },
    # ``value`` is an AddDataCheckSpec or null; enable/disable take null.
    "view.data-check.update": {
        "body": {"patches": [{"op": "command", "path": "disable", "value": None}]},
    },
    # ARGUMENT is the column's *internal* name (metadata[].internal_name from
    # view get); a display name makes the backend fail with HTTP 500.
    "view.derivative.create": {
        "body": {
            "param": {
                "METRIC": {
                    "AS": "total",
                    "EXPRESSION": [
                        {
                            "TYPE": "FUNCTION",
                            "VALUE": {"ARGUMENT": "column_1", "FUNCTION": "SUM"},
                        }
                    ],
                }
            }
        },
    },
    # The web app posts {condition, limit: null}; an empty body is 4GENR007.
    "view.derivative.data": {"body": {"limit": None}},
    # pages[] takes PageAdd objects; the bare {} the schema suggests adds an
    # empty page. focus.kpis and charts use the canvas vocabulary.
    "dashboard.pages.add": {
        "body": {
            "params": {
                "pages": [
                    {
                        "title": "By region",
                        "focus": {
                            "measure": "Revenue",
                            "dim": "Region",
                            "kpis": [{"field": "Revenue", "agg": "sum", "label": "Revenue"}],
                        },
                        "charts": [
                            {
                                "kind": "hbar",
                                "title": "Revenue by region",
                                "dim": "Region",
                                "measure": "Revenue",
                                "agg": "sum",
                            }
                        ],
                    }
                ]
            }
        }
    },
    # Ids come from dashboard canvas get -> data.meta.figures; filter_state
    # keys are declared canvas filters (range control: [start, end]).
    "dashboard.descriptor-data": {
        "body": {
            "params": {
                "descriptor_ids": ["ef28f9bcc263c0f7"],
                "filter_state": {"Month": ["2025-01-01", "2025-03-31"]},
            }
        }
    },
    # The backend accepts NUMERIC, TEXT or DATE (4PARM008 otherwise).
    "parameter.create": {"param_type": "TEXT", "value": "Q3"},
    # The backend requires a placement ("Data check position must be given");
    # ``pinned_to_end`` is the placement that needs no sequence number.
    "view.checkpoint.create": {
        "body": {
            "checkpoint_name": "Revenue report",
            "checkpoint_type": "alert",
            "pinned_to_end": True,
        },
    },
    # Routes added from server master (2026-12-08): fields whose generated placeholder
    # would be a bare ``<field>``. Values are the ones the API documents.
    "agent.access.assistant.digest": {"hour": 9},
    "agent.access.assistant.person.digest": {"hour": 9},
    "agent.access.assistant.person.brief-update": {"shown_name": "Priya"},
    "agent.access.canvas.rename": {"name": "Q3 board"},
    "agent.access.menu.save": {"reset": True},
    "agent.access.my-agent.update": {"shown_name": "Revenue helper"},
    "agent.session.workflow.set": {"workflow_id": 52},
    "room.agent-settings.set": {"members_ask_by_email": True},
    "room.builders.set": {"everyone": True},
    "room.menu.set": {"today": True},
    "room.updates.set": {"email": True},
    "workflow.describe.merge-result": {"dataset_ids": [101, 102], "name": "All regions"},
    "workspace.email-group.update": {"name": "Finance leads"},
    "workspace.role.update": {"name": "Analyst"},
    "user.agent-email.link": {"code": "a1b2c3d4", "workspace_id": 4},
    "agent.access.alert.create": {"when": "Tell me if weekly revenue falls by 10%"},
    "agent.access.alert.update": {"when": "Tell me if weekly revenue falls by 15%"},
    "agent.access.analytics.unanswered.dismiss": {"reason": "hide"},
    "agent.access.announcement.change": {"subject": "New in Ask"},
    "agent.access.announcement.create": {"subject": "New in Ask"},
    "agent.access.assistant.person.preview-block": {"about": "Revenue this week"},
    "agent.access.canvas.tile-add": {"kind": "chart"},
    "agent.access.chat.chart.edit": {"chart": "msg-1:0"},
    "agent.access.chat.chart.undo": {"chart": "msg-1:0"},
    "agent.access.chat.share.set": {"access": "people"},
    "agent.access.explore.highlights": {"breakdown": "Region", "number": "Revenue"},
    "agent.access.report.act": {"action": "pause"},
    "agent.access.rules.save": {"rules": ["Show money in EUR."]},
    "agent.access.slack.resolve-waiting": {"action": "give"},
    "agent.access.today.block.check": {"about": "Revenue this month against last month"},
    "agent.access.today.block.follow-ups": {"about": "Revenue this month against last month"},
    "agent.access.today.block.preview": {"about": "Revenue this month against last month"},
    "automation.receipts.summary": {"since": "2026-12-01T00:00:00Z"},
    "connector.draft.source.interpretation-preview": {
        "user_instruction": "The header is on row 3; ignore the totals row"
    },
    "dashboard.published.explore.highlights": {"breakdown": "Region", "number": "Amount"},
    "dashboard.text-block.add": {"tile": "t-Eh6h-ImH"},
    "dataset.accounts.set": {"mode": "picked"},
    "dataset.check.answer": {"action": "leave", "fingerprint": "a1b2c3d4e5f6"},
    "dataset.check.rows": {"fingerprint": "a1b2c3d4e5f6"},
    "room.invite.set-mode": {"mode": "ask"},
    "room.person-alert.change": {"when": "Revenue falls by 20% in a week"},
    "room.rules.move": {"to": "every"},
    "room.rules.set-every": {"rules": ["Show money in EUR."]},
    "support.notification.route.save": {"detail": "full"},
    "support.workflow-template.review": {"decision": "approved"},
    "support.workspace.ai.set": {"mode": "off"},
    "user.agent-email.address.add": {"address": "me@example.com"},
    "user.agent-email.unlink": {"address": "me@example.com"},
    "view.export.published-table.drop": {"published_table": "sales_2026"},
    "workflow.approval.answer": {"decision": "approve"},
    "workflow.describe.kept": {"keep": "k-1"},
    "workflow.describe.report-build": {"folder": "Sales reports"},
    "workflow.describe.report-propose": {"samples": ["s-1"]},
    "workflow.email.sender-remove": {"sender": "ana@example.com"},
    "workflow.email.use": {"picks": [101]},
    "workflow.run.compare": {"a": "run-1"},
    "workflow.send.run-when-set": {"outcome": "failed"},
    "workflow.template.share": {"level": "project"},
    "workspace.join-request.decide": {"decision": "let_in"},
    "workspace.role.create": {"scope": "workspace"},
}


#: Command families whose ``--input`` admits the exact parent ``dataset_id`` as
#: resource identity. It is not a View method argument; the service uses it to
#: fetch the view from its exact parent instead of project-wide discovery,
#: which non-read view commands refuse.
_RESOURCE_DATASET_PREFIXES = ("view.transform.", "view.draft.", "view.column.")


def accepts_resource_dataset(command_id: str) -> bool:
    """Return True when ``dataset_id`` is admitted as resource context for ``command_id``."""
    return command_id.startswith(_RESOURCE_DATASET_PREFIXES)


#: Pipeline writes that admit ``expected_task_count``: the number of tasks the
#: caller last read on the view. The write is refused when the pipeline has a
#: different count, so an edit planned against a stale read cannot land on a
#: pipeline someone else changed (the "add-only to a shared pipeline" rule).
TASK_COUNT_FIELD = "expected_task_count"


def accepts_task_count_precondition(command_id: str) -> bool:
    """Return True when ``expected_task_count`` is admitted for ``command_id``."""
    return command_id.startswith("view.transform.") or command_id == "view.task.add"


def example_input_hints(command_id: str) -> dict[str, Any]:
    """Return extra ``--input`` fields to include in the generated example."""
    hints = dict(_EXAMPLE_INPUT_HINTS.get(command_id, {}))
    if accepts_resource_dataset(command_id) and command_id != "view.draft.status":
        # Non-read view commands refuse project-wide parent discovery, so a
        # runnable example must show the exact parent.
        hints.setdefault("dataset_id", 456)
    if command_id == "view.transform.join":
        hints.setdefault("foreign_dataset_id", 457)
    if command_id == "view.transform.lookup":
        hints.setdefault("lookup_dataset_id", 457)
    return hints


def excluded_input_fields(command_id: str) -> frozenset[str]:
    """Return SDK parameters that are not accepted from ``--input``."""
    context_fields = {"project_id", "workspace_id"}
    positional_fields: set[str] = set()
    for item in resolve_positionals(command_id):
        if item.falls_back_to_field is not None:
            # Dual-sourced: the field is still a legitimate --input key.
            continue
        positional_fields.add(item.name)
        if item.fills_sdk_param is not None:
            # The positional also supplies this (differently named) SDK argument.
            positional_fields.add(item.fills_sdk_param)
    return frozenset(context_fields | positional_fields) | _HANDLER_OWNED_FIELDS.get(
        command_id, frozenset()
    )


def handler_owned_fields(command_id: str) -> frozenset[str]:
    """Return only fields consumed, replaced, or intentionally omitted by a handler."""
    return _HANDLER_OWNED_FIELDS.get(command_id, frozenset())


def is_closed_zero_input(command_id: str) -> bool:
    """Whether a command has a reviewed closed, empty input document."""
    return command_id in _CLOSED_ZERO_INPUT_COMMANDS
