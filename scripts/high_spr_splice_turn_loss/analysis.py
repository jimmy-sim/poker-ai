"""Exact saved-policy row reconciliation before any decision replay."""

import math
from typing import Any

from high_spr_splice_turn_loss.rank import rank_turn

TOLERANCE = 1e-9


def reconcile_case(
    gamma_two: dict[str, Any],
    gamma_one: dict[str, Any],
    splice: dict[str, Any],
    turn_mask: list[bool],
    fixed_ids: tuple[int, ...],
) -> dict[str, Any]:
    """Reconcile three published NashConv/2 row vectors, in chips.

    The three policies each have their own fixed opponent and optimized
    best-reply continuation. Row differences describe their saved snapshots;
    they are not causal values for swapping a local action.
    """
    labels = {
        (row["game"], row["work_label"]) for row in (gamma_two, gamma_one, splice)
    }
    if len(labels) != 1:
        raise ArithmeticError("game/work labels differ across saved policies")
    if gamma_two.get("arm") != "gamma2_control":
        raise ArithmeticError("gamma-two control arm changed")
    if gamma_one.get("arm") != "dcfr_1p5_0_1_linear_average":
        raise ArithmeticError("gamma-one parent arm changed")
    n = len(turn_mask)
    if n == 0 or sum(turn_mask) == 0 or sum(turn_mask) == n:
        raise ArithmeticError("exact turn/river mask incomplete")
    policies = (gamma_two, gamma_one)
    for policy in policies:
        turn = policy["turn_row_contributions_chips"]
        river = policy["river_row_contributions_chips"]
        if len(turn) != n or len(river) != n:
            raise ArithmeticError("published exact-row length differs")
        if any(not math.isfinite(value) or value < -1e-12 for value in (*turn, *river)):
            raise ArithmeticError("invalid saved parent exact-row loss")
        if any(
            (not is_turn and turn[index] != 0) or (is_turn and river[index] != 0)
            for index, is_turn in enumerate(turn_mask)
        ):
            raise ArithmeticError("saved parent street vector misclassified")
        if (
            abs(math.fsum(turn) + math.fsum(river) - policy["exploitability_chips"])
            >= TOLERANCE
        ):
            raise ArithmeticError("saved parent rows do not reconcile to scalar")
    exact = splice["exact_row_contributions_chips"]
    if len(exact) != n or any(
        not math.isfinite(value) or value < -1e-12 for value in exact
    ):
        raise ArithmeticError("invalid splice exact-row vector")
    splice_turn = math.fsum(
        exact[index] for index, flag in enumerate(turn_mask) if flag
    )
    splice_river = math.fsum(
        exact[index] for index, flag in enumerate(turn_mask) if not flag
    )
    if (
        abs(splice_turn + splice_river - splice["exploitability_chips"]) >= TOLERANCE
        or abs(splice_turn - splice["turn_contribution_chips"]) >= TOLERANCE
        or abs(splice_river - splice["river_contribution_chips"]) >= TOLERANCE
        or abs(
            gamma_two["exploitability_chips"] - splice["control_exploitability_chips"]
        )
        >= TOLERANCE
        or abs(
            gamma_one["exploitability_chips"]
            - splice["linear_parent_exploitability_chips"]
        )
        >= TOLERANCE
    ):
        raise ArithmeticError("splice rows or parent scalar identities changed")
    rank = rank_turn(
        gamma_one["turn_row_contributions_chips"], exact, turn_mask, fixed_ids
    )
    turn_gamma_one = math.fsum(gamma_one["turn_row_contributions_chips"])
    turn_gamma_two = math.fsum(gamma_two["turn_row_contributions_chips"])
    if abs(rank["net_chips"] - (splice_turn - turn_gamma_one)) >= TOLERANCE:
        raise ArithmeticError("ranked turn deltas do not reconcile to subtotals")
    return dict(
        game=splice["game"],
        work_label=splice["work_label"],
        gamma_two_exploitability_chips=gamma_two["exploitability_chips"],
        gamma_one_exploitability_chips=gamma_one["exploitability_chips"],
        splice_exploitability_chips=splice["exploitability_chips"],
        gamma_two_turn_chips=turn_gamma_two,
        gamma_one_turn_chips=turn_gamma_one,
        splice_turn_chips=splice_turn,
        gamma_two_river_chips=math.fsum(gamma_two["river_row_contributions_chips"]),
        gamma_one_river_chips=math.fsum(gamma_one["river_row_contributions_chips"]),
        splice_river_chips=splice_river,
        splice_minus_gamma_two_turn_chips=splice_turn - turn_gamma_two,
        ranking=rank,
        max_reconciliation_error_chips=max(
            abs(rank["net_chips"] - (splice_turn - turn_gamma_one)),
            abs(splice_turn + splice_river - splice["exploitability_chips"]),
        ),
    )
