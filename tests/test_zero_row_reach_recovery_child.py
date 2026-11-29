"""The exact duplicate-key serializer failure has a fictional regression."""

import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from known_turn_zero_row_reach import child as prior_child  # noqa: E402
from known_turn_zero_row_reach_recovery import child, gate  # noqa: E402


def test_selected_identity_removes_only_duplicate_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = {
        "exact_info": 7,
        "board": ["As", "Jc", "5d", "3h"],
        "legal_actions": ["fold", "call"],
        "seat": 0,
    }
    monkeypatch.setattr(child, "full_row_identity", lambda tree, info: original)
    selected = child.selected_identity(None, 7)  # type: ignore[arg-type]
    assert selected == {
        key: value for key, value in original.items() if key != "exact_info"
    }
    assert dict(exact_info=7, **selected) == original
    assert original["exact_info"] == 7


def test_selected_identity_rejects_wrong_index(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        child, "full_row_identity", lambda tree, info: {"exact_info": info + 1}
    )
    with pytest.raises(ArithmeticError, match="index changed"):
        child.selected_identity(None, 7)  # type: ignore[arg-type]


def test_adapter_binds_new_guards_and_restores_old_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    previous = (
        prior_child.row_identity,
        prior_child.clean_head,
        prior_child.source_fingerprint,
        prior_child.require_admission,
    )
    observed: list[dict[str, Any]] = []

    def fictional_run(root: Path, index: int, output: Path) -> None:
        observed.append(
            {
                "identity": prior_child.row_identity,
                "head": prior_child.clean_head,
                "source": prior_child.source_fingerprint,
                "admission": prior_child.require_admission,
                "index": index,
            }
        )

    monkeypatch.setattr(prior_child, "run", fictional_run)
    child.run(tmp_path, 0, tmp_path / "toy")
    assert observed == [
        {
            "identity": child.selected_identity,
            "head": gate.clean_head,
            "source": gate.source_fingerprint,
            "admission": gate.require_admission,
            "index": 0,
        }
    ]
    assert (
        prior_child.row_identity,
        prior_child.clean_head,
        prior_child.source_fingerprint,
        prior_child.require_admission,
    ) == previous
