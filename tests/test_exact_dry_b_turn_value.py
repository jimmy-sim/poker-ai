"""Mathematical and fail-closed checks for the bounded exact turn analysis."""

import importlib.util
import math
import sys
from pathlib import Path
from types import MappingProxyType, ModuleType

import pytest

from poker_ai.evaluator import evaluate_best
from poker_ai.postflop.game import RangeHand

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from saved_policy_capability.spot import SavedSpotPolicy, load_pr137_pair  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "exact_dry_b_turn_value", ROOT / "scripts/exact_dry_b_turn_value.py"
)
assert SPEC is not None and SPEC.loader is not None
E: ModuleType = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = E
SPEC.loader.exec_module(E)


def test_conditional_weights_remove_blocked_cards_and_apply_action_reach() -> None:
    opponents = (
        RangeHand((6, 7), 2.0),
        RangeHand((4, 8), 100.0),  # bot's card 4 is blocked
        RangeHand((9, 10), 1.0),
    )
    posterior = E.conditional_weights((0, 1, 2, 3), (4, 5), opponents, {0: 0.5, 2: 1.0})
    assert posterior.indices == (0, 2)
    assert posterior.prior_weight == 3.0
    assert posterior.action_weight == 2.0
    assert posterior.probabilities == (0.5, 0.5)


@pytest.mark.parametrize(
    ("reach", "match"),
    [({0: 0.0}, "zero"), ({}, "missing"), ({0: float("nan")}, "invalid")],
)
def test_conditional_weights_reject_missing_zero_or_bad_mass(
    reach: dict[int, float], match: str
) -> None:
    with pytest.raises(ArithmeticError, match=match):
        E.conditional_weights((0, 1, 2, 3), (4, 5), (RangeHand((6, 7), 1.0),), reach)


def test_conditional_weights_reject_duplicate_known_cards_and_bad_range() -> None:
    with pytest.raises(ArithmeticError, match="invalid public"):
        E.conditional_weights((0, 1, 2, 2), (4, 5), (), {})
    with pytest.raises(ArithmeticError, match="invalid original"):
        E.conditional_weights(
            (0, 1, 2, 3), (4, 5), (RangeHand((6, 7), -1.0),), {0: 1.0}
        )


def test_independently_solvable_pot_odds_and_signed_mixture() -> None:
    posterior = E.Posterior((0, 1), (0.5, 0.5), 2.0, 2.0)
    hands = {
        0: {
            "fold_mean_chips": -18,
            "call_mean_chips": 200,
            "equity": 1.0,
            "rivers": 44,
        },
        1: {
            "fold_mean_chips": -18,
            "call_mean_chips": -200,
            "equity": 0.0,
            "rivers": 44,
        },
    }
    result = E._model("toy", posterior, 0.1, hands, {"dcfr": 0.25, "signed": 0.75})
    assert result["fold_chips"] == -18
    assert result["call_chips"] == 0
    assert result["break_even_equity"] == 182 / 400
    assert result["saved_mixture_chips"] == {"dcfr": -4.5, "signed": -13.5}
    assert result["single_node_root_difference_chips"] == pytest.approx(0.9)
    assert E.mixture_value(1.0, -18, 200) == -18
    with pytest.raises(ArithmeticError, match="pot-odds"):
        E._model(
            "bad",
            posterior,
            0.1,
            {**hands, 1: {**hands[1], "call_mean_chips": -199}},
            {"dcfr": 0.25, "signed": 0.75},
        )
    with pytest.raises(ArithmeticError, match="fold probability"):
        E.mixture_value(math.nan, -18, 200)


@pytest.fixture(scope="module")
def real_pair() -> tuple[SavedSpotPolicy, SavedSpotPolicy]:
    return load_pr137_pair(ROOT, "dry-b")


def test_authenticated_target_is_the_published_immediate_all_in(
    real_pair: tuple[SavedSpotPolicy, SavedSpotPolicy],
) -> None:
    candidate, control = real_pair
    spot = candidate.spot
    assert spot == control.spot
    second = next(i for i, h in enumerate(spot.ranges[1]) if h.cards == E.BOT_HAND)
    first = next(
        i
        for i, h in enumerate(spot.ranges[0])
        if len(set((*E.BOARD, *E.BOT_HAND, *h.cards))) == 8
    )
    root = E._state(
        spot, first, second, E._legal_rivers(spot, spot.ranges[0][first])[0]
    )
    node = E._node(root)
    assert node.actions == (0, 1)
    assert E.checked_row(candidate, node)[1][0] == pytest.approx(0.3000588911863172)
    assert E.checked_row(control, node)[1][0] == pytest.approx(1.100085806692922e-05)


def test_saved_row_rejects_corrupt_action_and_probability(
    real_pair: tuple[SavedSpotPolicy, SavedSpotPolicy],
) -> None:
    candidate, _ = real_pair
    spot = candidate.spot
    second = next(i for i, h in enumerate(spot.ranges[1]) if h.cards == E.BOT_HAND)
    first = next(
        i
        for i, h in enumerate(spot.ranges[0])
        if len(set((*E.BOARD, *E.BOT_HAND, *h.cards))) == 8
    )
    root = E._state(
        spot, first, second, E._legal_rivers(spot, spot.ranges[0][first])[0]
    )
    node = E._node(root)
    rows = dict(candidate.rows)
    rows[node.information] = ((1, 0), (0.5, 0.5))
    corrupted = SavedSpotPolicy(spot, MappingProxyType(rows), candidate.policy_sha256)
    with pytest.raises(ArithmeticError, match="action order"):
        E.checked_row(corrupted, node)
    rows[node.information] = ((0, 1), (0.2, 0.2))
    with pytest.raises(ArithmeticError, match="probability") as invalid:
        E.checked_row(corrupted, node)
    assert not isinstance(invalid.value, E.MissingSavedOpponentRow)
    rows.pop(node.information)
    with pytest.raises(E.MissingSavedOpponentRow, match="missing"):
        E.checked_row(corrupted, node)


def test_real_terminal_payout_and_independent_showdown_sign(
    real_pair: tuple[SavedSpotPolicy, SavedSpotPolicy],
) -> None:
    spot = real_pair[0].spot
    second = next(i for i, h in enumerate(spot.ranges[1]) if h.cards == E.BOT_HAND)
    first = next(
        i
        for i, h in enumerate(spot.ranges[0])
        if len(set((*E.BOARD, *E.BOT_HAND, *h.cards))) == 8
    )
    river = E._legal_rivers(spot, spot.ranges[0][first])[0]
    node = E._node(E._state(spot, first, second, river))
    fold, call, pot, to_call, final_pot = E._payoffs(node)
    assert (fold, pot, to_call, final_pot) == (-18, 218, 182, 400)
    board = (*E.BOARD, river)
    own = evaluate_best((*E.BOT_HAND, *board))
    other = evaluate_best((*spot.ranges[0][first].cards, *board))
    assert call == (200 if own > other else -200 if own < other else 0)
