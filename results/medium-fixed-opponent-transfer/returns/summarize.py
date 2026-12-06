"""Independently sum all published issue #170 own return components."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

FOLDER = Path(__file__).resolve().parent
GAMES = (
    "medium_dry_oop_a",
    "medium_wet_oop_a",
    "medium_dry_oop_b",
    "medium_wet_oop_b",
)
STYLES = ("passive", "pressure", "uniform")
POT = 36
TOL = 1e-9


def representative(row: dict[str, Any]) -> dict[str, Any]:
    """Retain the original saved decision context, not a tactical recommendation."""
    return {
        name: row[name]
        for name in (
            "info",
            "street",
            "hand",
            "board",
            "pot",
            "call_amount",
            "actions",
            "candidate_probabilities",
            "signed_probabilities",
            "reach",
            "conditional_action_values",
            "component_chips",
        )
    }


def main() -> None:
    classification = json.loads((FOLDER / "classification.json").read_text())
    if len(classification["cells"]) != 12:
        raise ArithmeticError("incomplete fixed 12-cell grid")
    cells = []
    for game in GAMES:
        published = json.loads((FOLDER / f"{game}.json").read_text())
        if published["game"] != game or len(published["opponents"]) != 3:
            raise ArithmeticError("frozen game or opponent count changed")
        for style, outcome in zip(STYLES, published["opponents"], strict=True):
            if outcome["opponent"] != style:
                raise ArithmeticError("frozen opponent order changed")
            rows = outcome["rows"]
            if not rows or any(row["street"] not in ("turn", "river") for row in rows):
                raise ArithmeticError("missing or invalid decision components")
            for row in rows:
                if (
                    len(row["actions"])
                    != len(row["candidate_probabilities"])
                    != len(row["signed_probabilities"])
                    != len(row["conditional_action_values"])
                    or not 0 <= row["reach"] <= 1
                    or abs(math.fsum(row["candidate_probabilities"]) - 1) > TOL
                    or abs(math.fsum(row["signed_probabilities"]) - 1) > TOL
                ):
                    raise ArithmeticError("invalid saved decision distribution")
            difference = outcome["candidate_chips"] - outcome["signed_chips"]
            component_sum = math.fsum(row["component_chips"] for row in rows)
            streets = {
                street: math.fsum(
                    row["component_chips"] for row in rows if row["street"] == street
                )
                for street in ("turn", "river")
            }
            if (
                abs(difference - outcome["difference_chips"]) > TOL
                or abs(component_sum - difference) > TOL
                or abs(math.fsum(streets.values()) - difference) > TOL
                or abs(outcome["forward_candidate_chips"] - outcome["candidate_chips"])
                > TOL
                or abs(outcome["forward_signed_chips"] - outcome["signed_chips"]) > TOL
                or abs(outcome["terminal_mass_candidate"] - 1) > 1e-10
                or abs(outcome["terminal_mass_signed"] - 1) > 1e-10
            ):
                raise ArithmeticError("root, forward or component accounting failed")
            favorable = sorted(
                (row for row in rows if row["component_chips"] > 0),
                key=lambda row: (-row["component_chips"], row["info"]),
            )[:3]
            unfavorable = sorted(
                (row for row in rows if row["component_chips"] < 0),
                key=lambda row: (row["component_chips"], row["info"]),
            )[:3]
            cells.append(
                {
                    "game": game,
                    "opponent": style,
                    "signed_chips": outcome["signed_chips"],
                    "candidate_chips": outcome["candidate_chips"],
                    "difference_chips": difference,
                    "difference_initial_pots": difference / POT,
                    "decision_rows": len(rows),
                    "component_sum_chips": component_sum,
                    "street_components_chips": streets,
                    "top_favorable": [representative(row) for row in favorable],
                    "top_unfavorable": [representative(row) for row in unfavorable],
                    "terminal_mass_candidate": outcome["terminal_mass_candidate"],
                    "terminal_mass_signed": outcome["terminal_mass_signed"],
                }
            )
    mean = math.fsum(cell["difference_initial_pots"] for cell in cells) / 12
    if abs(mean - classification["equal_weight_mean_difference_pots"]) > TOL:
        raise ArithmeticError("fixed equal-weight mean changed")
    result = {
        "status": classification["status"],
        "initial_pot_chips": POT,
        "payoff": "seat-1 net final stack minus 200 chips; opponent is seat 0",
        "decomposition": (
            "D reach, S continuation; local action values condition on fixed "
            "opponent and S downstream"
        ),
        "interpretation": (
            "four dependent trained physical-card development games, "
            "not unseen transfer"
        ),
        "equal_weight_mean_difference_pots": mean,
        "cells": cells,
    }
    with (FOLDER / "summary.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["status"], "cells", len(cells), "mean pots", mean)


if __name__ == "__main__":
    main()
