"""Fictional subtraction and frozen four-game decision boundary checks."""

from typing import Any

from known_turn_late_window.plan import GAMES
from known_turn_late_window.proof import fictional_proof
from known_turn_late_window.report import decision


def _cases(
    values: tuple[float, ...], covers: tuple[float, ...]
) -> list[dict[str, Any]]:
    return [
        dict(
            game=game,
            candidate_fraction_initial_pot=value,
            control_fraction_initial_pot=value + 0.002,
            suffix_support={"all": {"uniform_reach_fraction": cover}},
            recall_violations=0,
        )
        for game, value, cover in zip(GAMES, values, covers, strict=True)
    ]


def test_fictional_suffix_and_zero_row_fallback() -> None:
    proof = fictional_proof()
    assert proof["status"] == "proof_passed"
    assert proof["zero_mass_uniform_fallback"] is True


def test_frozen_positive_negative_and_inconclusive_edges() -> None:
    cases = _cases((0.005,) * 4, (1.0,) * 4)
    assert decision(cases)["classification"] == "positive"
    cases[0]["candidate_fraction_initial_pot"] = 0.011
    assert decision(cases)["classification"] == "negative"
    cases[0]["candidate_fraction_initial_pot"] = 0.005
    cases[0]["control_fraction_initial_pot"] = 0.005
    cases[1]["control_fraction_initial_pot"] = 0.005
    assert decision(cases)["classification"] == "inconclusive"
    cases[0]["suffix_support"]["all"]["uniform_reach_fraction"] = 0.94
    assert decision(cases)["classification"] == "negative"
