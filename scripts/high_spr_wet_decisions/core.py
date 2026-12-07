"""Exact seat-1 policy-difference attribution under a fixed opponent.

Each component uses DCFR reach and signed-policy continuation. Terminal payoffs
are seat-0 net chips, so the saved seat-1 hero receives their negative.
"""

from __future__ import annotations

import math
from typing import Any

from high_spr_fixed_returns.core import checked_game
from saved_policy_capability.spot import observation_actions

from poker_ai.cards import format_card
from poker_ai.postflop.tree import Policy, SpotTree

MASS_TOLERANCE = 1e-10
CHIP_TOLERANCE = 1e-9


def rank_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Rank the full diagnostic grid without choosing favorable examples."""
    nonzero = [row for row in rows if row["component_chips"] != 0]
    favorable = sorted(
        (row for row in nonzero if row["component_chips"] > 0),
        key=lambda row: (-row["component_chips"], row["info"]),
    )
    unfavorable = sorted(
        (row for row in nonzero if row["component_chips"] < 0),
        key=lambda row: (row["component_chips"], row["info"]),
    )
    negative_total = -math.fsum(row["component_chips"] for row in unfavorable)
    if negative_total:
        running = 0.0
        count_80: int | None = None
        for count, row in enumerate(unfavorable, 1):
            running -= float(row["component_chips"])
            if running / negative_total >= 0.8:
                count_80 = count
                break
        assert count_80 is not None
        share = (
            -math.fsum(row["component_chips"] for row in unfavorable[:5])
            / negative_total
        )
        top_five_share: float | None = share
        concentration = "concentrated" if share >= 0.8 else "diffuse"
    else:
        count_80 = None
        top_five_share = None
        concentration = "not_applicable"
    return {
        "absolute_top_ten": [
            row["info"]
            for row in sorted(
                nonzero, key=lambda row: (-abs(row["component_chips"]), row["info"])
            )[:10]
        ],
        "favorable_top_five": [row["info"] for row in favorable[:5]],
        "unfavorable_top_five": [row["info"] for row in unfavorable[:5]],
        "unfavorable_top_five_share": top_five_share,
        "unfavorable_rows_for_80_percent": count_80,
        "unfavorable_concentration": concentration,
    }


def decompose(
    tree: SpotTree,
    candidate: Policy,
    signed: Policy,
    *,
    spot_name: str,
    expected_candidate_chips: float,
    expected_signed_chips: float,
) -> dict[str, Any]:
    """Attribute D−S root chips to every seat-1 information row.

    DCFR root-to-node reach includes weighted private deals, chance and earlier
    DCFR actions. For each reached node, signed continuation values define
    conditional alternative-action values. The telescoping identity sums
    DCFR reach times (DCFR−signed) action probabilities times those values.
    The opponent's policy must be identical in both full strategies.
    """
    if spot_name not in ("high_wet_ip_a", "high_wet_ip_b"):
        raise ValueError("outside fixed known wet/IP game set")
    checked_game(tree, spot_name, 1)
    tree.validate_policy(candidate)
    tree.validate_policy(signed)
    if any(
        owner == 0 and d != s
        for owner, d, s in zip(tree.owners, candidate, signed, strict=True)
    ):
        raise ArithmeticError("fixed opponent policy differs between arms")
    candidate_values = tree.values(candidate)
    signed_values = tree.values(signed)
    candidate_reach = tree.reaches(candidate)
    signed_reach = tree.reaches(signed)
    masses = [
        math.fsum(reach[i] for i, state in enumerate(tree.states) if state.terminal)
        for reach in (candidate_reach, signed_reach)
    ]
    if any(abs(mass - 1) > MASS_TOLERANCE for mass in masses):
        raise ArithmeticError("terminal mass changed")
    rows: list[dict[str, Any]] = []
    for info, (owner, menu) in enumerate(zip(tree.owners, tree.menus, strict=True)):
        if owner != 1:
            continue
        state = tree.states[tree.representatives[info]]
        if state.dealer is None:
            raise ArithmeticError("missing decision dealer")
        observed = state.dealer.observe(1)
        street = {4: "turn", 5: "river"}.get(len(observed.board))
        if street is None:
            raise ArithmeticError("unsupported decision street")
        concrete = observation_actions(observed, tree.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != menu:
            raise ArithmeticError("legal action ordering changed")
        rows.append(
            {
                "info": info,
                "street": street,
                "hand": [format_card(card) for card in observed.hole_cards],
                "board": [format_card(card) for card in observed.board],
                "pot_chips": observed.pot,
                "call_amount_chips": observed.legal_actions.call_amount
                if observed.legal_actions is not None
                else None,
                "stacks_chips": observed.stacks,
                "actions": [
                    {"code": code, "kind": action.kind.value, "amount": action.amount}
                    for code, action in concrete
                ],
                "candidate_probabilities": candidate[info],
                "signed_probabilities": signed[info],
                "reach": 0.0,
                "weighted_action_values_chips": [0.0] * len(menu),
            }
        )
    by_info = {row["info"]: row for row in rows}
    for node, state in enumerate(tree.states):
        if state.terminal or state.chance or state.actor != 1:
            continue
        reach = candidate_reach[node]
        if reach == 0:
            continue
        row = by_info[tree.information[node]]
        row["reach"] += reach
        for column, child in enumerate(tree.children[node]):
            row["weighted_action_values_chips"][column] += reach * -signed_values[child]
    for row in rows:
        weighted = row.pop("weighted_action_values_chips")
        reach = row["reach"]
        row["conditional_action_values_chips"] = (
            [value / reach for value in weighted] if reach else [None] * len(weighted)
        )
        info = row["info"]
        row["component_chips"] = math.fsum(
            (d - s) * value
            for d, s, value in zip(candidate[info], signed[info], weighted, strict=True)
        )
    candidate_chips = -candidate_values[0]
    signed_chips = -signed_values[0]
    difference = candidate_chips - signed_chips
    components = math.fsum(row["component_chips"] for row in rows)
    streets = {
        street: math.fsum(
            row["component_chips"] for row in rows if row["street"] == street
        )
        for street in ("turn", "river")
    }
    forwards = [
        -math.fsum(
            reach[i] * state.payoff
            for i, state in enumerate(tree.states)
            if state.terminal
        )
        for reach in (candidate_reach, signed_reach)
    ]
    if (
        max(
            abs(components - difference),
            abs(math.fsum(streets.values()) - difference),
            abs(forwards[0] - candidate_chips),
            abs(forwards[1] - signed_chips),
            abs(candidate_chips - expected_candidate_chips),
            abs(signed_chips - expected_signed_chips),
        )
        >= CHIP_TOLERANCE
    ):
        raise ArithmeticError(
            "new diagnostic fails frozen root or additive reconciliation"
        )
    positive = math.fsum(
        row["component_chips"] for row in rows if row["component_chips"] > 0
    )
    negative = math.fsum(
        row["component_chips"] for row in rows if row["component_chips"] < 0
    )
    return {
        "spot": spot_name,
        "candidate_chips": candidate_chips,
        "signed_chips": signed_chips,
        "difference_chips": difference,
        "difference_initial_pots": difference / 4,
        "component_sum_chips": components,
        "street_components_chips": streets,
        "favorable_chips": positive,
        "unfavorable_chips": negative,
        "terminal_mass_candidate": masses[0],
        "terminal_mass_signed": masses[1],
        "forward_candidate_chips": forwards[0],
        "forward_signed_chips": forwards[1],
        "reached_rows": sum(row["reach"] > 0 for row in rows),
        "nonzero_rows": sum(row["component_chips"] != 0 for row in rows),
        "ranking": rank_rows(rows),
        "rows": rows,
    }
