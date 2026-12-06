"""Independent arithmetic audit of the published 220-world exact-value JSON."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

RAW = Path("results/dry-b-turn-value/raw/exact.json")
CONFIG = Path(
    "configs/known-turn-collision-medium-transfer-spots/collision_medium_dry_oop_b.json"
)
RAW_SHA256 = "e8dfdc7db5e62f745fa9db725f8da1327f10d6fa61d2d138ef1b1a24dd6e32ae"


def _close(actual: float, expected: float, label: str) -> None:
    if not math.isfinite(actual) or abs(actual - expected) > 1e-9:
        raise ArithmeticError(f"independent {label} mismatch")


def audit(raw: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    """Recompute chance, fold/call, mixture and root mass without study helpers."""
    board = tuple(config["board"])
    if board != ("5c", "8s", "Jh", "9c"):
        raise ArithmeticError("independent board changed")
    target = raw["target"]
    if tuple(target["board"]) != board or set(target["bot_cards"]) != {"5d", "Kh"}:
        raise ArithmeticError("independent target changed")
    if (
        target["node_pot_chips"] != 218
        or target["remaining_call_chips"] != 182
        or target["final_pot_chips"] != 400
    ):
        raise ArithmeticError("independent pot/call changed")
    bot = next(
        hand for hand in config["ranges"][1] if set(hand["cards"]) == {"5d", "Kh"}
    )
    total_joint = 0.0
    bot_joint = 0.0
    legal_indices: list[int] = []
    for first, other in enumerate(config["ranges"][0]):
        for own in config["ranges"][1]:
            cards = (*board, *other["cards"], *own["cards"])
            if len(set(cards)) != 8:
                continue
            weight = float(other["weight"]) * float(own["weight"])
            total_joint += weight
            if own is bot:
                bot_joint += weight
                legal_indices.append(first)
    root_hand_mass = bot_joint / total_joint
    _close(root_hand_mass, target["bot_hand_root_probability"], "root hand mass")
    weights = {i: float(config["ranges"][0][i]["weight"]) for i in legal_indices}
    denominator = math.fsum(weights.values())
    if denominator <= 0 or len(legal_indices) != 5:
        raise ArithmeticError("independent legal opponent range changed")
    worlds: dict[int, dict[str, int]] = defaultdict(dict)
    for row in raw["raw_worlds"]:
        index = row["opponent_index"]
        river = row["river"]
        if index not in weights or river in worlds[index]:
            raise ArithmeticError("duplicate or unsupported raw world")
        used = set((*board, *target["bot_cards"], *config["ranges"][0][index]["cards"]))
        if river in used or len(used) != 8:
            raise ArithmeticError("blocked raw river")
        fold, call = row["fold_chips"], row["call_chips"]
        if (
            type(fold) is not int
            or fold != -18
            or type(call) is not int
            or call not in (-200, 0, 200)
        ):
            raise ArithmeticError("independent terminal chip return changed")
        worlds[index][river] = call
    if len(raw["raw_worlds"]) != 220 or any(len(worlds[i]) != 44 for i in weights):
        raise ArithmeticError("missing opponent/river worlds")
    weighted_call = (
        math.fsum(
            weights[i] * math.fsum(worlds[i].values()) / 44 for i in legal_indices
        )
        / denominator
    )
    wins = math.fsum(
        weights[i] * sum(value == 200 for value in worlds[i].values())
        for i in legal_indices
    )
    ties = math.fsum(
        weights[i] * sum(value == 0 for value in worlds[i].values())
        for i in legal_indices
    )
    equity = (wins + ties / 2) / (denominator * 44)
    _close(weighted_call, -18 + (equity - 182 / 400) * 400, "pot odds")
    uniform = raw["models"]["uniform"]
    _close(uniform["fold_chips"], -18, "fold")
    _close(uniform["call_chips"], weighted_call, "uniform call")
    _close(uniform["showdown_equity"], equity, "uniform equity")
    _close(uniform["root_hand_and_action_mass"], root_hand_mass / 3, "node reach")
    fold_probabilities = raw["saved_bot_fold_probability"]
    audited_models: dict[str, dict[str, float]] = {}
    for name, model in raw["models"].items():
        posterior = {
            row["index"]: row["probability"] for row in model["opponent_hand_posterior"]
        }
        if set(posterior) != set(legal_indices):
            raise ArithmeticError("opponent posterior missing legal hand")
        _close(math.fsum(posterior.values()), 1.0, f"{name} posterior mass")
        call = math.fsum(
            posterior[i] * math.fsum(worlds[i].values()) / 44 for i in legal_indices
        )
        _close(call, model["call_chips"], f"{name} call")
        _close(model["fold_chips"], -18, f"{name} fold")
        mixes = {
            arm: probability * -18 + (1 - probability) * call
            for arm, probability in fold_probabilities.items()
        }
        for arm, value in mixes.items():
            _close(value, model["saved_mixture_chips"][arm], f"{name} {arm} mix")
        root_difference = model["root_hand_and_action_mass"] * (
            mixes["dcfr"] - mixes["signed"]
        )
        _close(
            root_difference, model["single_node_root_difference_chips"], f"{name} root"
        )
        audited_models[name] = {
            "fold_chips": -18.0,
            "call_chips": call,
            "dcfr_mixture_chips": mixes["dcfr"],
            "signed_mixture_chips": mixes["signed"],
            "root_difference_chips": root_difference,
        }
    return {
        "status": "independent_220_world_arithmetic_agrees",
        "worlds": 220,
        "legal_hands": 5,
        "root_hand_mass": root_hand_mass,
        "uniform_node_mass": root_hand_mass / 3,
        "uniform_equity": equity,
        "uniform_call_chips": weighted_call,
        "models": audited_models,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    raw_bytes = (root / RAW).read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != RAW_SHA256:
        raise ArithmeticError("published exact-value raw SHA-256 changed")
    result = audit(json.loads(raw_bytes), json.loads((root / CONFIG).read_bytes()))
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, sort_keys=True)
        out.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
