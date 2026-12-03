"""Selected-row replay checks use only fictional synthetic arrays."""

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from high_spr_river_loss_redistribution import trace as stage  # noqa: E402

from poker_ai.postflop.matrix import MatrixTree  # noqa: E402


def test_selected_replay_uses_published_row_and_rejects_mismatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    identity = dict(
        exact_info=1,
        seat=0,
        street="RIVER",
        hole=["Ah", "Kh"],
        board=["2c", "3d", "4s", "5h", "6c"],
        pot_chips=4,
        legal_actions=["check", "raise_to 4"],
    )
    monkeypatch.setattr(stage, "row_identity", lambda _tree, _info: identity)
    seat = SimpleNamespace(
        losses=np.array([0.0, 0.5]),
        counterfactual_mass=np.array([0.0, 0.2]),
        saved_reach_mass=np.array([0.0, 0.1]),
        conditional_values=np.array([[0.0, 0.0], [1.0, 2.0]]),
    )
    detail: dict[str, Any] = dict(
        traces=[seat, seat], expanded=np.array([[1.0, 0.0], [0.75, 0.25]])
    )
    published: dict[str, Any] = dict(river_row_contributions_chips=[0.0, 0.25])
    tree = cast(MatrixTree, object())
    rows = stage._selected(detail, tree, published, [1])
    assert rows[0]["saved_probabilities"] == [0.75, 0.25]
    assert rows[0]["counterfactual_reach"] == 0.2
    assert rows[0]["saved_prefix_reach"] == 0.1
    assert rows[0]["alternative_action_values_chips"] == [1.0, 2.0]
    assert rows[0]["additive_contribution_chips"] == 0.25
    published["river_row_contributions_chips"] = [0.0, 0.3]
    with pytest.raises(ArithmeticError, match="differs"):
        stage._selected(detail, tree, published, [1])
