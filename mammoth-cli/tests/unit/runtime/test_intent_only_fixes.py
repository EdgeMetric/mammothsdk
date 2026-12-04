"""In-product advice names only commands the in-product agent may run (A218)."""

from __future__ import annotations

import pytest

from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.intent_only import mode_allowed_fixes

_WARNINGS = [
    {"issue": "a", "fix": "mammoth dashboard create-blank --input '{}' --yes"},
    {"issue": "b", "fix": "mammoth dashboard canvas save 7 --input x.json --yes"},
    {"issue": "c", "fix": 'mammoth dashboard action 7 --input \'{"action": "sync"}\' --yes'},
    {"issue": "d", "fix": "mammoth view transform math 3 --input '{}'"},
]


def test_in_product_a_hand_crafting_fix_is_dropped_with_a_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(embedded, "active", lambda: True)
    out = mode_allowed_fixes(_WARNINGS)
    assert ["fix" in warning for warning in out] == [False, False, True, True]
    assert "dashboard chat edit" in out[0]["fix_hint"]


def test_outside_the_product_every_fix_stays(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(embedded, "active", lambda: False)
    assert mode_allowed_fixes(_WARNINGS) == _WARNINGS
