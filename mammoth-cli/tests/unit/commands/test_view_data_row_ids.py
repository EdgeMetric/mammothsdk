"""``with_row_ids`` keeps the hidden row id (``hash``) that a data read drops."""

from __future__ import annotations

from typing import Any

from mammoth_cli.commands.view import data_read
from mammoth_cli.output.normalize import DataRows

_PAGE: dict[str, Any] = {
    "data": [
        {"column_1": "ana", "hash": "h1"},
        {"column_1": "bob", "hash": "h2"},
    ]
}


def test_row_ids_are_read_only_when_asked_for() -> None:
    assert data_read._row_ids_of(_PAGE, {}) is None
    assert data_read._row_ids_of(_PAGE, {"with_row_ids": True}) == ["h1", "h2"]


def test_each_relabelled_row_gets_its_hash_back() -> None:
    relabelled = {"data": DataRows([{"Name": "ana"}, {"Name": "bob"}])}
    page = data_read._with_row_ids(relabelled, ["h1", "h2"])
    assert page["data"] == [{"Name": "ana", "hash": "h1"}, {"Name": "bob", "hash": "h2"}]


def test_a_trimmed_page_keeps_the_ids_of_the_rows_it_kept() -> None:
    page = data_read._with_row_ids({"data": DataRows([{"Name": "ana"}])}, ["h1", "h2"])
    assert page["data"] == [{"Name": "ana", "hash": "h1"}]


def test_a_page_without_any_hash_says_so() -> None:
    page = data_read._with_row_ids({"data": DataRows([{"Name": "ana"}])}, [None])
    assert page["data"] == [{"Name": "ana"}]
    assert "no hash" in page["row_ids_note"]


def test_the_page_is_unchanged_when_ids_were_not_asked_for() -> None:
    page = {"data": DataRows([{"Name": "ana"}])}
    assert data_read._with_row_ids(page, None) is page
