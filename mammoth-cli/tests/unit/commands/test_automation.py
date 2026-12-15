"""Unit tests for the ``automation`` command handlers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mammoth_cli.commands import automation as automation_cmd
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.confirm import refuse_mismatched_confirm
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_LIST = "mammoth.api.automations.AutomationsAPI.list"
_GET = "mammoth.api.automations.AutomationsAPI.get"
_CREATE = "mammoth.api.automations.AutomationsAPI.create"
_UPDATE = "mammoth.api.automations.AutomationsAPI.update"
_DELETE = "mammoth.api.automations.AutomationsAPI.delete"
_RESTORE = "mammoth.api.automations.AutomationsAPI.restore"
_TRASH = "mammoth.api.automations.AutomationsAPI.trash"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    """Authenticate every test with a saved default profile."""
    login_default_profile()


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _write_doc(tmp_path: Path, payload: dict[str, object]) -> str:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(payload), encoding="utf-8")
    return str(doc)


# --- automation list -----------------------------------------------------


def test_list_passes_no_kwargs(fake_service: FakeMammothService) -> None:
    automation_cmd.automation_list(_inv("automation.list"))
    assert fake_service.call_log == [(_LIST, {})]


def _listed(fake_service: FakeMammothService, rows: object) -> list[dict[str, object]]:
    fake_service.responses[_LIST] = rows
    data, _meta = automation_cmd.automation_list(_inv("automation.list"))
    return data  # type: ignore[return-value]


def test_list_after_delete_does_not_show_the_deleted_automation(
    fake_service: FakeMammothService,
) -> None:
    # Backend: a permanent delete removes the row (api/api/automations/service.py:322),
    # so the real list never has it. A server (or proxy) that still returned the
    # record must not make a deleted automation look alive.
    rows = [
        {"id": 1, "name": "keep", "status": "active"},
        {"id": 2, "name": "gone", "status": "deleted"},
    ]
    assert [r["id"] for r in _listed(fake_service, rows)] == [1]


def test_list_hides_a_trashed_automation(fake_service: FakeMammothService) -> None:
    # Backend: the trash hook filters trashed_at IS NULL out of every list
    # (common/common/db/trash_filter.py:44-72, registered at automations/models.py:684).
    rows = [
        {"id": 1, "name": "keep", "status": "active", "trashed_at": None},
        {"id": 3, "name": "binned", "status": "active", "trashed_at": "2026-10-14T10:00:00Z"},
        {"id": 4, "name": "binned too", "status": "trashed"},
    ]
    assert [r["id"] for r in _listed(fake_service, rows)] == [1]


def test_list_keeps_suspended_and_every_live_automation(
    fake_service: FakeMammothService,
) -> None:
    rows = [
        {"id": 1, "status": "active"},
        {"id": 2, "status": "suspended"},
        {"id": 3},
    ]
    listed = _listed(fake_service, rows)
    assert [{k: v for k, v in r.items() if k != "summary"} for r in listed] == rows
    assert all(r["summary"]["runs"] == "manually" for r in listed)


def test_list_of_an_unexpected_shape_is_passed_through(
    fake_service: FakeMammothService,
) -> None:
    assert _listed(fake_service, {"automations": []}) == {"automations": []}  # type: ignore[comparison-overlap]


# --- automation get -------------------------------------------------------


def test_get_uses_positional_automation_id(fake_service: FakeMammothService) -> None:
    automation_cmd.automation_get(_inv("automation.get", extra_args=["7"]))
    assert fake_service.call_log == [(_GET, {"automation_id": 7})]


def test_get_without_id_is_missing_argument(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_get(_inv("automation.get"))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


def test_get_with_non_integer_id_is_invalid_argument(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_get(_inv("automation.get", extra_args=["abc"]))
    assert excinfo.value.code == "invalid_argument"
    assert fake_service.call_log == []


# --- automation trash / restore -------------------------------------------


def test_trash_passes_automation_id(fake_service: FakeMammothService) -> None:
    automation_cmd.automation_trash(_inv("automation.trash", extra_args=["9"]))
    assert fake_service.call_log == [(_TRASH, {"automation_id": 9})]


def test_restore_passes_automation_id(fake_service: FakeMammothService) -> None:
    automation_cmd.automation_restore(_inv("automation.restore", extra_args=["9"]))
    assert fake_service.call_log == [(_RESTORE, {"automation_id": 9})]


# --- automation delete -----------------------------------------------------


def test_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_delete(_inv("automation.delete", extra_args=["7"], output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


# --- automation run ---------------------------------------------------------


def test_run_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_run(_inv("automation.run", extra_args=["7"], output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_run_sends_the_run_command_patch(fake_service: FakeMammothService) -> None:
    """mammothsdk#486: run-now is the ``command`` / ``run`` patch of an automation update."""
    fake_service.responses[_UPDATE] = {"job_id": 11}
    data, _meta = automation_cmd.automation_run(
        _inv("automation.run", extra_args=["7"], yes=True, output="json")
    )
    assert fake_service.call_log == [
        (_UPDATE, {"automation_id": 7, "patch": [{"op": "command", "path": "run", "value": {}}]})
    ]
    assert data == {"job_id": 11}


# --- automation create -----------------------------------------------------


def test_create_requires_name(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, {"description": "d", "tasks": [{"task_type": "run_data_retrieval"}]})
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_create(_inv("automation.create", input_file=doc, yes=True))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


def test_create_defaults_description_to_empty(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # ``description`` is optional: when omitted it defaults to an empty string,
    # so the common quick case needs only a name and tasks.
    doc = _write_doc(tmp_path, {"name": "Nightly", "tasks": [{"task_type": "run_data_retrieval"}]})
    automation_cmd.automation_create(_inv("automation.create", input_file=doc, yes=True))
    assert fake_service.call_log == [
        (
            _CREATE,
            {
                "name": "Nightly",
                "description": "",
                "tasks": [{"task_type": "run_data_retrieval"}],
            },
        )
    ]


def test_create_requires_tasks(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, {"name": "Nightly", "description": "d"})
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_create(_inv("automation.create", input_file=doc, yes=True))
    assert excinfo.value.code == "missing_field"
    assert fake_service.call_log == []


def test_create_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(
        tmp_path,
        {
            "name": "Nightly",
            "description": "d",
            "tasks": [{"task_type": "run_data_retrieval"}],
        },
    )
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_create(_inv("automation.create", input_file=doc, output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


_RETENTION_NAME = "Per-pupil history retention (12 months)"
_UNATTENDED_DELETE = {
    "task_type": "apply_retention_policy",
    "details": {"rule_type": "time_based", "action": "delete", "require_approval": False},
}


def _create_as_the_cli_runs_it(**overrides: object) -> None:
    """Run ``automation create`` as the leaf does: the ``--confirm`` pre-check, then the handler."""
    invocation = _inv("automation.create", extra_args=[_RETENTION_NAME], **overrides)
    refuse_mismatched_confirm(invocation)
    automation_cmd.automation_create(invocation)


def test_an_unattended_delete_retention_is_created_with_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """mammothsdk#550: the name pre-check and the retention gate each wanted their own
    ``--confirm``, so no value passed both; ``unattended-delete`` alone now does."""
    doc = _write_doc(tmp_path, {"tasks": [_UNATTENDED_DELETE]})
    _create_as_the_cli_runs_it(input_file=doc, yes=True, confirm="unattended-delete")
    assert fake_service.call_log == [
        (_CREATE, {"name": _RETENTION_NAME, "description": "", "tasks": [_UNATTENDED_DELETE]})
    ]


@pytest.mark.parametrize("confirm", [None, _RETENTION_NAME, "unattended"])
def test_an_unattended_delete_retention_needs_exactly_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path, confirm: str | None
) -> None:
    doc = _write_doc(tmp_path, {"tasks": [_UNATTENDED_DELETE]})
    with pytest.raises(CliError) as excinfo:
        _create_as_the_cli_runs_it(input_file=doc, yes=True, confirm=confirm)
    assert excinfo.value.code == "confirmation_target_mismatch"
    assert excinfo.value.hint == "Pass --confirm unattended-delete."
    assert fake_service.call_log == []


@pytest.mark.parametrize("confirm", [None, _RETENTION_NAME])
def test_an_automation_with_no_unattended_delete_takes_yes_or_its_name(
    fake_service: FakeMammothService, tmp_path: Path, confirm: str | None
) -> None:
    doc = _write_doc(tmp_path, {"tasks": [{"task_type": "run_data_retrieval"}]})
    _create_as_the_cli_runs_it(input_file=doc, yes=True, confirm=confirm)
    assert [name for name, _kwargs in fake_service.call_log] == [_CREATE]


@pytest.mark.parametrize("confirm", ["unattended-delete", "Nightly"])
def test_a_confirm_that_names_nothing_here_is_still_refused(
    fake_service: FakeMammothService, tmp_path: Path, confirm: str
) -> None:
    """With no unattended delete, a ``--confirm`` that is not the name is a typo or stale."""
    doc = _write_doc(tmp_path, {"tasks": [{"task_type": "run_data_retrieval"}]})
    with pytest.raises(CliError) as excinfo:
        _create_as_the_cli_runs_it(input_file=doc, yes=True, confirm=confirm)
    assert excinfo.value.code == "confirmation_target_mismatch"
    assert fake_service.call_log == []


def test_create_uses_positional_name(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, {"description": "d", "tasks": [{"task_type": "run_data_retrieval"}]})
    automation_cmd.automation_create(
        _inv("automation.create", extra_args=["Nightly"], input_file=doc, yes=True)
    )
    assert fake_service.call_log == [
        (
            _CREATE,
            {
                "name": "Nightly",
                "description": "d",
                "tasks": [{"task_type": "run_data_retrieval"}],
            },
        )
    ]


def test_create_forwards_conditions_and_mode(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(
        tmp_path,
        {
            "name": "Nightly",
            "description": "d",
            "tasks": [{"task_type": "run_data_retrieval"}],
            "conditions": [{"condition_type": "at_specific_time", "details": {"interval": None}}],
            "condition_mode": "or",
        },
    )
    automation_cmd.automation_create(_inv("automation.create", input_file=doc, yes=True))
    assert fake_service.call_log == [
        (
            _CREATE,
            {
                "name": "Nightly",
                "description": "d",
                "tasks": [{"task_type": "run_data_retrieval"}],
                "conditions": [
                    {"condition_type": "at_specific_time", "details": {"interval": None}}
                ],
                "condition_mode": "or",
            },
        )
    ]


# --- automation update ------------------------------------------------------


def test_update_requires_patch(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_update(_inv("automation.update", extra_args=["7"], yes=True))
    assert excinfo.value.code == "missing_field"
    assert fake_service.call_log == []


def test_update_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"patch": [{"op": "command", "path": "run", "value": {}}]})
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_update(
            _inv("automation.update", extra_args=["7"], input_file=doc, output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_update_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, {"patch": [{"op": "command", "path": "run", "value": {}}]})
    automation_cmd.automation_update(
        _inv("automation.update", extra_args=["7"], input_file=doc, yes=True)
    )
    assert fake_service.call_log == [
        (_UPDATE, {"automation_id": 7, "patch": [{"op": "command", "path": "run", "value": {}}]})
    ]


# --- automation update: an unattended retention delete (mammothsdk#550 follow-up) ----------


def _details_patch(*tasks: object) -> list[dict[str, object]]:
    """The patch that replaces an automation's tasks."""
    return [{"op": "replace", "path": "details", "value": {"tasks": list(tasks)}}]


_UNATTENDED_PATCHES = {
    "unattended-task": _details_patch(_UNATTENDED_DELETE),
    "with-other-fields": [
        {
            "op": "replace",
            "path": "details",
            "value": {"name": "Nightly", "tasks": [_UNATTENDED_DELETE]},
        }
    ],
}


def _update_as_the_cli_runs_it(tmp_path: Path, patch: object, **overrides: object) -> None:
    """Run ``automation update 7`` as the leaf does: the ``--confirm`` pre-check, then the
    handler."""
    doc = _write_doc(tmp_path, {"patch": patch})
    invocation = _inv("automation.update", extra_args=["7"], input_file=doc, **overrides)
    refuse_mismatched_confirm(invocation)
    automation_cmd.automation_update(invocation)


def _with_approval(value: object) -> dict[str, object]:
    """The unattended retention task with ``require_approval`` set to *value*."""
    details = {**_UNATTENDED_DELETE["details"], "require_approval": value}  # type: ignore[dict-item]
    return {**_UNATTENDED_DELETE, "details": details}


#: Values the route's bool reads as false: each must be gated like a real false.
_FALSY_APPROVALS = ["false", 0, "no", "off"]


@pytest.mark.parametrize("approval", _FALSY_APPROVALS)
def test_a_create_with_a_falsy_require_approval_needs_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path, approval: object
) -> None:
    doc = _write_doc(tmp_path, {"tasks": [_with_approval(approval)]})
    with pytest.raises(CliError):
        _create_as_the_cli_runs_it(input_file=doc, yes=True)
    assert fake_service.call_log == []


@pytest.mark.parametrize("task_type", [None, "missing"])
def test_an_untyped_task_with_retention_details_is_gated(
    fake_service: FakeMammothService, tmp_path: Path, task_type: str | None
) -> None:
    """Fail closed: a task with no ``task_type`` but retention details counts as one."""
    task: dict[str, object] = {"details": _UNATTENDED_DELETE["details"]}
    if task_type is None:
        task["task_type"] = None
    with pytest.raises(CliError):
        _update_as_the_cli_runs_it(tmp_path, _details_patch(task), yes=True)
    assert fake_service.call_log == []


@pytest.mark.parametrize("approval", _FALSY_APPROVALS)
def test_an_update_with_a_falsy_require_approval_needs_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path, approval: object
) -> None:
    with pytest.raises(CliError):
        _update_as_the_cli_runs_it(tmp_path, _details_patch(_with_approval(approval)), yes=True)
    assert fake_service.call_log == []


@pytest.mark.parametrize("patch", list(_UNATTENDED_PATCHES.values()), ids=list(_UNATTENDED_PATCHES))
@pytest.mark.parametrize("confirm", [None, "7", "unattended"])
def test_an_update_that_may_delete_unattended_needs_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path, patch: object, confirm: str | None
) -> None:
    """``automation update`` switched a retention task to unattended deletes with ``--yes``
    alone, past the gate ``automation create`` has."""
    with pytest.raises(CliError) as excinfo:
        _update_as_the_cli_runs_it(tmp_path, patch, yes=True, confirm=confirm)
    assert excinfo.value.hint == "Pass --confirm unattended-delete."
    assert fake_service.call_log == []


@pytest.mark.parametrize("patch", list(_UNATTENDED_PATCHES.values()), ids=list(_UNATTENDED_PATCHES))
def test_an_update_that_may_delete_unattended_goes_through_with_confirm_unattended_delete(
    fake_service: FakeMammothService, tmp_path: Path, patch: object
) -> None:
    _update_as_the_cli_runs_it(tmp_path, patch, yes=True, confirm="unattended-delete")
    assert fake_service.call_log == [(_UPDATE, {"automation_id": 7, "patch": patch})]


_ATTENDED_TASK = {
    **_UNATTENDED_DELETE,
    "details": {**_UNATTENDED_DELETE["details"], "require_approval": True},  # type: ignore[dict-item]
}
_SUSPEND_TASK = {
    **_UNATTENDED_DELETE,
    "details": {**_UNATTENDED_DELETE["details"], "action": "suspend"},  # type: ignore[dict-item]
}
_ATTENDED_PATCHES = {
    "approval-required": _details_patch(_ATTENDED_TASK),
    "suspend-not-delete": _details_patch(_SUSPEND_TASK),
    "rename": [{"op": "replace", "path": "details", "value": {"name": "Nightly"}}],
    "run-now": [{"op": "command", "path": "run", "value": {}}],
}


@pytest.mark.parametrize("patch", list(_ATTENDED_PATCHES.values()), ids=list(_ATTENDED_PATCHES))
@pytest.mark.parametrize("confirm", [None, "7"])
def test_any_other_update_takes_yes_or_the_automation_id(
    fake_service: FakeMammothService, tmp_path: Path, patch: object, confirm: str | None
) -> None:
    _update_as_the_cli_runs_it(tmp_path, patch, yes=True, confirm=confirm)
    assert fake_service.call_log == [(_UPDATE, {"automation_id": 7, "patch": patch})]


def test_an_update_defaults_a_retention_task_to_require_approval(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """As on create: the route defaults ``require_approval`` to false, so the CLI sends true."""
    details = {k: v for k, v in _UNATTENDED_DELETE["details"].items() if k != "require_approval"}  # type: ignore[attr-defined]
    task = {**_UNATTENDED_DELETE, "details": details}
    _update_as_the_cli_runs_it(tmp_path, _details_patch(task), yes=True)
    sent = {**task, "details": {**details, "require_approval": True}}
    assert fake_service.call_log == [(_UPDATE, {"automation_id": 7, "patch": _details_patch(sent)})]


@pytest.mark.parametrize("confirm", ["unattended-delete", "8"])
def test_any_other_update_refuses_a_confirm_that_is_not_its_id(
    fake_service: FakeMammothService, tmp_path: Path, confirm: str
) -> None:
    with pytest.raises(CliError) as excinfo:
        _update_as_the_cli_runs_it(tmp_path, _ATTENDED_PATCHES["rename"], yes=True, confirm=confirm)
    assert excinfo.value.code == "confirmation_target_mismatch"
    assert fake_service.call_log == []


# --- automation update: add or remove datasets (issue #328) ---------------


def _refresh_automation() -> dict[str, object]:
    """An automation as ``automation get`` returns it: two datasets on a daily schedule."""
    return {
        "id": 7,
        "tasks": [
            {
                "task_type": "run_data_retrieval",
                "details": [
                    {"id": 1, "ds_details": {"ds_id": 11}},
                    {"id": 2, "ds_details": {"ds_id": 12}},
                ],
            },
            {"task_type": "send_an_alert", "details": [{"id": 3}]},
        ],
        "conditions": [
            {
                "condition_type": "at_specific_time",
                "details": {
                    "frequency": "daily",
                    "interval": 1,
                    "start_at": "2026-10-01T09:00:00Z",
                },
            }
        ],
        "condition_mode": "and",
    }


def _update_datasets(
    fake_service: FakeMammothService, tmp_path: Path, payload: dict[str, object]
) -> dict[str, object]:
    fake_service.responses[_GET] = _refresh_automation()
    automation_cmd.automation_update(
        _inv(
            "automation.update",
            extra_args=["7"],
            input_file=_write_doc(tmp_path, payload),
            yes=True,
        )
    )
    symbol, kwargs = fake_service.call_log[-1]
    assert symbol == _UPDATE
    assert [name for name, _ in fake_service.call_log] == [_GET, _UPDATE]
    return kwargs


def test_update_adds_a_dataset_to_a_data_refresh_automation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    kwargs = _update_datasets(fake_service, tmp_path, {"add_datasets": [13]})

    (patch,) = kwargs["patch"]  # type: ignore[misc]
    assert patch["op"] == "replace"
    assert patch["path"] == "details"
    value = patch["value"]
    assert value["tasks"] == [
        {
            "task_type": "run_data_retrieval",
            "details": {"ds_details": [{"ds_id": 11}, {"ds_id": 12}, {"ds_id": 13}]},
        }
    ]
    # The schedule goes back as it was, without starting a run by itself.
    assert value["conditions"] == [
        {
            "condition_type": "at_specific_time",
            "details": {
                "frequency": "daily",
                "interval": 1,
                "start_at": "2026-10-01T09:00:00Z",
                "start_now": False,
            },
        }
    ]
    assert value["condition_mode"] == "and"


def test_update_removes_a_dataset_and_keeps_the_rest(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    kwargs = _update_datasets(fake_service, tmp_path, {"remove_datasets": [11]})

    patch = kwargs["patch"][0]  # type: ignore[index]
    assert patch["value"]["tasks"][0]["details"]["ds_details"] == [{"ds_id": 12}]


def test_update_refuses_to_remove_every_dataset(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_GET] = _refresh_automation()
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_update(
            _inv(
                "automation.update",
                extra_args=["7"],
                input_file=_write_doc(tmp_path, {"remove_datasets": [11, 12]}),
                yes=True,
            )
        )
    assert excinfo.value.code == "invalid_argument"
    assert [name for name, _ in fake_service.call_log] == [_GET]


def test_update_datasets_needs_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_update(
            _inv(
                "automation.update",
                extra_args=["7"],
                input_file=_write_doc(tmp_path, {"add_datasets": [13]}),
                output="json",
            )
        )
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_update_refuses_patch_together_with_dataset_fields(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """The dataset fields used to be dropped and the plain patch sent, reporting ok."""
    payload = {
        "patch": [{"op": "command", "path": "run", "value": {}}],
        "add_datasets": [13],
        "remove_datasets": [11],
    }
    with pytest.raises(CliError) as excinfo:
        automation_cmd.automation_update(
            _inv(
                "automation.update",
                extra_args=["7"],
                input_file=_write_doc(tmp_path, payload),
                yes=True,
            )
        )
    assert excinfo.value.code == "invalid_argument"
    assert "add_datasets, remove_datasets" in excinfo.value.message
    assert "not both" in excinfo.value.message
    assert fake_service.call_log == []


def test_dry_run_of_a_dataset_change_previews_the_patch_it_would_send(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """The dry run used to refuse with "`patch` must be a non-empty list"."""
    from mammoth_cli.runtime.dryrun import DryRunStop, make_gate

    fake_service.gate = make_gate("automation.update")
    fake_service.responses[_GET] = _refresh_automation()
    with pytest.raises(DryRunStop) as stop:
        automation_cmd.automation_update(
            _inv(
                "automation.update",
                extra_args=["7"],
                input_file=_write_doc(tmp_path, {"add_datasets": [13], "remove_datasets": [11]}),
                yes=True,
            )
        )
    call = stop.value.record["would_call"]
    assert call["sdk_symbol"] == _UPDATE
    (patch,) = call["arguments"]["patch"]
    ids = [d["ds_id"] for d in patch["value"]["tasks"][0]["details"]["ds_details"]]
    assert ids == [12, 13]


def test_dry_run_gate_accepts_a_dataset_change_that_has_no_patch_yet() -> None:
    from mammoth_cli.runtime.dryrun import DryRunStop, make_gate

    with pytest.raises(DryRunStop):
        make_gate("automation.update")(_UPDATE, {"automation_id": 7, "add_datasets": [13]})
    with pytest.raises(Exception, match="non-empty list of patch operations"):
        make_gate("automation.update")(_UPDATE, {"automation_id": 7})
