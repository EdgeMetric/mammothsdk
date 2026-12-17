"""Read the rows a view holds, and the totals Mammoth works out from them.

The API answers both asynchronously: the request starts a job and the answer
arrives when the job finishes. The SDK waits, so the model gets its answer
from one call and never has to poll for itself.
"""

from mcp.server.mcpserver.exceptions import ToolError

from ..aggregate import Aggregation, DateGroup, build_query
from ..cli_bridge import run_command
from ..consts import (
    DATA_LIMIT_DEFAULT,
    DATA_LIMIT_MAX,
    GROUPS_LIMIT_DEFAULT,
    GROUPS_LIMIT_MAX,
    ApiFields,
)
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..shape import check_internal_names, condition_columns, not_found_message, read_rows
from ..tool_kinds import READS

LIMIT_TOO_LOW = "`limit` must be at least 1."
QUERY_STILL_GOING = (
    "Mammoth is still running the query. Do not send it again: call get_job in a while,"
    " and tell the user it is taking a while."
)


@mcp_server.tool(title="Read rows", annotations=READS)
async def get_data(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    limit: int = DATA_LIMIT_DEFAULT,
    offset: int = 0,
    columns: list[str] | None = None,
    condition: dict[str, JsonValue] | None = None,
) -> dict[str, JsonValue]:
    """Read rows from a view.

    Rows come back under the column names the user sees, with numeric columns
    as numbers. A numeric column the user has given a display format (currency,
    percentage, thousands separators) stays text. Call `get_view` first for
    the columns and their types. Ask for the columns you need rather than all
    of them.

    Rows show what the data looks like. `aggregate_data` works out totals,
    counts, averages and rankings. One page holds at most 400 rows, and rows
    come in no set order.

    Returns:
        `data`: the rows. `paging`: `total` rows in the view when it is known,
        and `next_offset` only when more rows follow — pass it as `offset` for
        the next page.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view to read.
        limit: How many rows to return. At most 400.
        offset: How many rows to skip, for paging: `next_offset`.
        columns: Internal column names to return, as `get_view` reports them.
            Omit for every column.
        condition: Filter the rows. One test reads
            `{"column_1": {"EQ": "paid"}}` — the operator is the only key
            inside, and it is upper case. Join tests with `{"AND": [...]}`,
            `{"OR": [...]}` or `{"NOT": ...}`. Operators: EQ, NE, GT, LT, GTE,
            LTE, CONTAINS, NOT_CONTAINS, ICONTAINS, STARTS_WITH, ENDS_WITH,
            NOT_STARTS_WITH, NOT_ENDS_WITH; IN_LIST and NOT_IN_LIST take a
            list; IS_EMPTY, IS_NOT_EMPTY, IS_MAXVAL, IS_MINVAL, IS_NOT_MAXVAL
            and IS_NOT_MINVAL take true.
    """
    page_size = min(limit, DATA_LIMIT_MAX)
    missing = not_found_message(workspace_id, project_id, dataset_id, view_id)
    async with build_client(workspace_id) as client:
        # The view is read first: a column it does not have is named before any
        # query, which the route would answer as a missing view.
        view = await read_sdk_errors(
            client.dataviews.get(
                dataset_id, view_id, project_id=project_id, fields=ApiFields.STANDARD
            ),
            missing,
        )
        check_internal_names(view, [*(columns or []), *condition_columns(condition)])
        answer = await read_sdk_errors(
            client.dataviews.query_data(
                dataset_id,
                view_id,
                # The route counts rows from 1.
                offset=offset + 1,
                limit=page_size,
                columns=columns,
                condition=condition,
                project_id=project_id,
            ),
            missing,
        )
    return read_rows(answer, view, offset, page_size, condition is not None)


@mcp_server.tool(title="Total and group rows", annotations=READS)
async def aggregate_data(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    aggregations: list[Aggregation],
    group_by: list[str | DateGroup] | None = None,
    condition: dict[str, JsonValue] | None = None,
    order_by: str | None = None,
    ascending: bool = False,
    limit: int = GROUPS_LIMIT_DEFAULT,
) -> dict[str, JsonValue]:
    """Have Mammoth work out totals, counts, averages, lows and highs over a view.

    Mammoth reads every row of the view, so the answer is exact; rows read with
    `get_data` are a page, not the whole view. Nothing is added to the view's
    pipeline.

    Returns:
        `data`: one row per group, under the group columns' names and the
        results' names. With no `group_by`, one row for the whole view. `note`
        when there may be more groups than came back.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view to read.
        aggregations: The numbers to work out, such as
            `[{"function": "SUM", "column": "Revenue"}]`.
        group_by: Columns to group by, by the names the user sees. Group a date
            by a period with `{"column": "Order Date", "truncate": "MONTH"}`.
            Omit for one total over the whole view.
        condition: Count only the rows that pass, written as `get_data` takes
            it, with internal column names.
        order_by: Rank the groups by this result's name, before `limit` cuts
            them. Without it, which groups come back is not defined.
        ascending: Rank from lowest to highest. Default: highest first.
        limit: How many groups to return. At least 1, at most 1000.
    """
    if limit < 1:
        raise ToolError(LIMIT_TOO_LOW)
    missing = not_found_message(workspace_id, project_id, dataset_id, view_id)
    page_size = min(limit, GROUPS_LIMIT_MAX)
    async with build_client(workspace_id) as client:
        view = await read_sdk_errors(
            client.dataviews.get(
                dataset_id, view_id, project_id=project_id, fields=ApiFields.STANDARD
            ),
            missing,
        )
        check_internal_names(view, condition_columns(condition))
        query = build_query(view, aggregations, group_by or [])
        answer = await read_sdk_errors(
            client.dataviews.aggregate(
                dataset_id,
                view_id,
                aggregations=list(query.aggregations),
                group_by=list(query.group_by) or None,
                condition=condition,
                limit=page_size,
                sort=query.sort(order_by, ascending),
                project_id=project_id,
            ),
            missing,
        )
    return query.read(answer, page_size, order_by)


@mcp_server.tool(title="Run SQL", annotations=READS)
async def query_sql(workspace_id: int, project_id: int, sql: str) -> dict[str, JsonValue]:
    """Run one read-only SQL SELECT over the project's views, joins included.

    Use `aggregate_data` for the totals, counts and rankings of one view. Use
    this for a join across views or SQL that `aggregate_data` cannot say. Each
    view is a table named `view_<id>`: take the ids from `list_views`, and the
    column names as `get_view` gives them (quote one that needs it, such as
    "Net Sales"). Nothing is changed.

    Mammoth accepts one SELECT or UNION, over at most 8 views, and refuses any
    other table, table function, write or second statement, saying which rule
    it broke: change the SQL to follow it. A query that runs longer than 20
    seconds is stopped: filter or aggregate more. At most 2 queries run at once.

    Results of up to 1,000 rows are a free preview. A larger result counts
    toward the workspace's results, so ask for the rows you need: filter,
    aggregate or `LIMIT`. At most 10,000 rows come back.

    If Mammoth answers that results are paused, stop: do not try another query
    or another tool. Show the user the link in the answer.

    Returns:
        `columns`: each column's `name` and `type`. `rows`: the rows, each a
        list of values in column order. `row_count`, and `truncated` true when
        more rows existed than came back. A query still running when the call
        ends returns `job_id`: call `get_job` for it, and do not send it again.

    Args:
        workspace_id: Which workspace the views are in.
        project_id: Which project the views are in.
        sql: One SELECT or UNION statement, up to 20,000 characters.
    """
    # The command takes the SQL as an argument, so a leading `--` comment would read as an option.
    text = f" {sql}" if sql.startswith("-") else sql
    return await run_command(
        ["sql", "query", text],
        workspace_id=workspace_id,
        project_id=project_id,
        still_going=QUERY_STILL_GOING,
    )
