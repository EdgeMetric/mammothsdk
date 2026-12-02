"""What the automation routes take, held to the routes as they stand.

The SDK's automation models were written by hand against an earlier shape of
these routes and drifted from them: a whole task type went missing, the
status patch carried a word the route refuses, and two commands had no path.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from mammoth.api.automations import AutomationsAPI
from mammoth.exceptions import MammothValidationError
from mammoth.models.automations import (
    AutomationConditionSpec,
    AutomationConditionType,
    AutomationPatchItem,
    AutomationPatchOp,
    AutomationPatchPath,
    AutomationStatus,
    AutomationTaskSpec,
    AutomationTaskType,
    ConditionDetailsSpec,
    TaskDetailsSpec,
)


def _api() -> tuple[AutomationsAPI, MagicMock]:
    client = MagicMock()
    client.workspace_id = 3
    client.project_id = 5
    client._request_json = AsyncMock(return_value={"id": 9})
    return AutomationsAPI(client), client


async def _create(task: AutomationTaskSpec) -> dict:
    api, client = _api()
    await api.create("nightly", "", [task])
    return client._request_json.call_args.kwargs["json"]


async def test_an_automation_can_apply_a_retention_policy() -> None:
    # The route has taken this task type for a while; the SDK knew four types
    # and this was not one of them.
    body = await _create(
        AutomationTaskSpec(
            task_type=AutomationTaskType.APPLY_RETENTION_POLICY,
            details=TaskDetailsSpec(datasource_id=12, rule_type="count_based", keep_count=5),
        )
    )

    assert body["tasks"] == [
        {
            "task_type": "apply_retention_policy",
            "details": {"datasource_id": 12, "rule_type": "count_based", "keep_count": 5},
        }
    ]


async def test_a_retention_policy_with_no_rule_is_refused() -> None:
    api, client = _api()
    task = AutomationTaskSpec(
        task_type=AutomationTaskType.APPLY_RETENTION_POLICY,
        details=TaskDetailsSpec(datasource_id=12),
    )

    with pytest.raises(MammothValidationError, match="retention"):
        await api.create("nightly", "", [task])

    client._request_json.assert_not_called()


async def test_a_count_based_policy_must_say_how_many_to_keep() -> None:
    api, client = _api()
    task = AutomationTaskSpec(
        task_type=AutomationTaskType.APPLY_RETENTION_POLICY,
        details=TaskDetailsSpec(datasource_id=12, rule_type="count_based"),
    )

    with pytest.raises(MammothValidationError, match="retention"):
        await api.create("nightly", "", [task])

    client._request_json.assert_not_called()


async def test_appending_into_no_dataset_yet_reaches_the_route() -> None:
    # The route asks only that the field be there; an empty list is its
    # business, not the SDK's.
    body = await _create(
        AutomationTaskSpec(
            task_type=AutomationTaskType.APPEND_DATA,
            details=TaskDetailsSpec(destination_dataset_ids=[], source_dataset_id=4),
        )
    )

    assert body["tasks"][0]["details"]["destination_dataset_ids"] == []


async def test_a_top_level_watch_needs_no_folder_or_dataset() -> None:
    body = await _create(
        AutomationTaskSpec(
            task_type=AutomationTaskType.APPEND_DATA,
            details=TaskDetailsSpec(destination_dataset_ids=[1, 2], source_top_level=True),
        )
    )

    assert body["tasks"][0]["details"]["source_top_level"] is True


async def test_a_top_level_watch_refuses_a_second_source() -> None:
    api, client = _api()
    task = AutomationTaskSpec(
        task_type=AutomationTaskType.APPEND_DATA,
        details=TaskDetailsSpec(
            destination_dataset_ids=[1], source_top_level=True, source_dataset_id=4
        ),
    )

    with pytest.raises(MammothValidationError, match="source_top_level"):
        await api.create("x", "", [task])

    client._request_json.assert_not_called()


async def test_a_cloud_folder_may_be_named_by_more_than_a_path() -> None:
    # A connector that identifies a folder by id and path sends both.
    body = await _create(
        AutomationTaskSpec(
            task_type=AutomationTaskType.PULL_CLOUD_FILES,
            details=TaskDetailsSpec(
                connector_key="google_drive",
                connection_key="k",
                cloud_source_folder_path={"id": "abc", "path": "/Sales"},
                destination_folder_resource_id=7,
            ),
        )
    )

    assert body["tasks"][0]["details"]["cloud_source_folder_path"] == {
        "id": "abc",
        "path": "/Sales",
    }


async def test_starting_a_suspended_automation_again_says_restore() -> None:
    # The route takes "suspend" or "restore". "resume" is what the SDK sent,
    # and the route has never accepted it.
    api, client = _api()

    await api.update(
        9,
        [
            AutomationPatchItem(
                op=AutomationPatchOp.REPLACE,
                path=AutomationPatchPath.STATUS,
                value=AutomationStatus.RESTORE.value,
            )
        ],
    )

    assert client._request_json.call_args.kwargs["json"] == {
        "patch": [{"op": "replace", "path": "status", "value": "restore"}]
    }


@pytest.mark.parametrize(
    "path", [AutomationPatchPath.APPROVE_RETENTION, AutomationPatchPath.REJECT_RETENTION]
)
async def test_a_retention_run_is_approved_or_rejected_by_command(
    path: AutomationPatchPath,
) -> None:
    api, client = _api()

    await api.update(9, [AutomationPatchItem(op=AutomationPatchOp.COMMAND, path=path, value="")])

    assert client._request_json.call_args.kwargs["json"] == {
        "patch": [{"op": "command", "path": path.value, "value": {}}]
    }


async def test_a_condition_cannot_ask_for_an_execution_mode_the_route_refuses() -> None:
    with pytest.raises(ValueError, match="execution_mode"):
        ConditionDetailsSpec(execution_mode="whenever")


async def test_a_condition_keeps_the_route_s_own_defaults() -> None:
    api, client = _api()
    condition = AutomationConditionSpec(
        condition_type=AutomationConditionType.RUN_CONFIG, details=ConditionDetailsSpec()
    )

    await api.create(
        "nightly",
        "",
        [
            AutomationTaskSpec(
                task_type=AutomationTaskType.RUN_DATA_RETRIEVAL,
                details=TaskDetailsSpec(ds_details=[{"ds_id": 1}]),
            )
        ],
        conditions=[condition],
    )

    # Nothing was set, so nothing is sent and the route applies its own.
    assert client._request_json.call_args.kwargs["json"]["conditions"] == [
        {"condition_type": "run_config", "details": {}}
    ]


async def test_a_refresh_task_as_get_shows_it_writes_back() -> None:
    # mammothsdk#366: `automation get` lists one item per dataset under details.
    api, client = _api()
    item = AutomationPatchItem.model_validate(
        {
            "op": "replace",
            "path": "details",
            "value": {
                "tasks": [
                    {
                        "task_type": "run_data_retrieval",
                        "details": [
                            {"ds_details": {"ds_id": 1}, "last_run": "2026-11-01"},
                            {"ds_details": {"ds_id": 2}},
                        ],
                    }
                ]
            },
        }
    )

    await api.update(7, patch=[item])

    value = client._request_json.call_args.kwargs["json"]["patch"][0]["value"]
    assert value["tasks"][0]["details"] == {"ds_details": [{"ds_id": 1}, {"ds_id": 2}]}


async def test_an_append_task_as_get_shows_it_writes_back() -> None:
    # Live check on vega, 2026-11-30: `get` returns an append_data task's details as a
    # one-item list holding read-only fields and the shared schema's nulls.
    api, client = _api()
    item = AutomationPatchItem.model_validate(
        {
            "op": "replace",
            "path": "details",
            "value": {
                "tasks": [
                    {
                        "task_type": "append_data",
                        "details": [
                            {
                                "id": 444,
                                "destination_dataset_ids": [6],
                                "source_top_level": True,
                                "source_dataset_id": None,
                                "status": "idle",
                                "last_run": None,
                                "last_run_result": {},
                            }
                        ],
                    }
                ]
            },
        }
    )

    await api.update(7, patch=[item])

    value = client._request_json.call_args.kwargs["json"]["patch"][0]["value"]
    details = value["tasks"][0]["details"]
    assert details["destination_dataset_ids"] == [6]
    assert details["source_top_level"] is True
    assert not {"id", "status", "last_run", "last_run_result"} & set(details)


async def test_a_details_value_with_a_bad_task_names_the_field() -> None:
    api, client = _api()
    item = AutomationPatchItem.model_validate(
        {
            "op": "replace",
            "path": "details",
            "value": {"tasks": [{"task_type": "nope"}]},
        }
    )

    with pytest.raises(MammothValidationError, match=r"tasks\.0\.task_type"):
        await api.update(7, patch=[item])

    client._request_json.assert_not_called()


async def test_a_details_value_of_unknown_keys_says_they_are_ignored() -> None:
    api, client = _api()
    item = AutomationPatchItem.model_validate(
        {"op": "replace", "path": "details", "value": {"ds_details": {"ds_id": 1}}}
    )

    with pytest.raises(MammothValidationError, match="add_datasets"):
        await api.update(7, patch=[item])

    client._request_json.assert_not_called()
