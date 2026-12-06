"""Enumerate the frozen dry-B K♥5♦ turn all-in decision; no sampling/training."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import resource
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from poker_ai.cards import format_card, parse_card
from poker_ai.engine import ActionKind
from poker_ai.evaluator import evaluate_best
from poker_ai.postflop.game import RangeHand, Spot, SpotState

sys.path.insert(0, str(Path(__file__).resolve().parent))

from saved_policy_capability.evaluate import root_return  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    SavedSpotPolicy,
    load_pr137_pair,
    observation_actions,
)

BOT_HAND = tuple(sorted((parse_card("5d"), parse_card("Kh"))))
BOARD = tuple(parse_card(card) for card in ("5c", "8s", "Jh", "9c"))
ALL_IN_CODE = 3
FOLD_CODE = 0
CALL_CODE = 1
MAX_SECONDS = 180.0
MAX_RSS_BYTES = 1_500_000_000
MASS_TOLERANCE = 1e-10
CHIP_TOLERANCE = 1e-9


class MissingSavedOpponentRow(ArithmeticError):
    """The secondary saved-opponent posterior has no archived row."""


class ZeroActionMass(ArithmeticError):
    """A valid opponent puts zero probability on the observed action."""


@dataclass(frozen=True)
class Posterior:
    """Seat-0 combo probabilities after bot cards and action reach are known."""

    indices: tuple[int, ...]
    probabilities: tuple[float, ...]
    prior_weight: float
    action_weight: float


def conditional_weights(
    board: Sequence[int],
    bot_hand: Sequence[int],
    opponents: Sequence[RangeHand],
    reach: Mapping[int, float],
) -> Posterior:
    """Normalize original physical weights times Pr(observed action | hand).

    The bot's own range weight is constant at this information set, so it
    cancels. Card removal happens before action-reach normalization.
    """
    known = tuple(board) + tuple(bot_hand)
    if len(known) != len(set(known)) or len(board) != 4 or len(bot_hand) != 2:
        raise ArithmeticError("invalid public/bot cards")
    indices: list[int] = []
    weights: list[float] = []
    prior = 0.0
    for index, hand in enumerate(opponents):
        if len(set((*known, *hand.cards))) != len(known) + 2:
            continue
        if index not in reach:
            raise ArithmeticError("missing action reach for legal hand")
        probability = reach[index]
        if not math.isfinite(hand.weight) or hand.weight <= 0:
            raise ArithmeticError("invalid original opponent range weight")
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ArithmeticError("invalid action reach probability")
        prior += hand.weight
        indices.append(index)
        weights.append(hand.weight * probability)
    total = math.fsum(weights)
    if not math.isfinite(total) or not math.isfinite(prior):
        raise ArithmeticError("nonfinite conditional action mass")
    if total <= 0:
        raise ZeroActionMass("zero conditional action mass")
    normalized = tuple(weight / total for weight in weights)
    if abs(math.fsum(normalized) - 1.0) > MASS_TOLERANCE:
        raise ArithmeticError("conditional hand probabilities do not normalize")
    return Posterior(tuple(indices), normalized, prior, total)


def checked_row(
    policy: SavedSpotPolicy, state: SpotState
) -> tuple[tuple[int, ...], tuple[float, ...]]:
    """Read one authenticated saved row against the live legal action order."""
    dealer = state.dealer
    if dealer is None:
        raise ArithmeticError("policy row requires a complete chance world")
    row = policy.rows.get(state.information)
    if row is None:
        raise MissingSavedOpponentRow("saved information row missing")
    actions, probabilities = row
    concrete = observation_actions(
        dealer.observe(state.actor), state.spot.rules.action_abstraction
    )
    if actions != state.actions or actions != tuple(code for code, _ in concrete):
        raise ArithmeticError("saved action order differs from live menu")
    if (
        len(probabilities) != len(actions)
        or any(not math.isfinite(p) or p < 0 or p > 1 for p in probabilities)
        or abs(math.fsum(probabilities) - 1.0) > MASS_TOLERANCE
    ):
        raise ArithmeticError("saved probability vector is invalid")
    return row


def mixture_value(
    fold_probability: float, fold_chips: float, call_chips: float
) -> float:
    """Signed seat-1 chips for the existing fold/call action mixture."""
    if not math.isfinite(fold_probability) or not 0 <= fold_probability <= 1:
        raise ArithmeticError("invalid fold probability")
    return fold_probability * fold_chips + (1 - fold_probability) * call_chips


def _rss_bytes() -> int:
    rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return rss if platform.system() == "Darwin" else rss * 1024


def _guard(started: float) -> None:
    if time.monotonic() - started >= MAX_SECONDS:
        raise TimeoutError("fixed whole calculation cap reached")
    if _rss_bytes() >= MAX_RSS_BYTES:
        raise MemoryError("fixed peak RSS cap reached")


def _legal_rivers(spot: Spot, opponent: RangeHand) -> tuple[int, ...]:
    used = set((*spot.board, *BOT_HAND, *opponent.cards))
    if len(used) != 8:
        raise ArithmeticError("blocked or duplicated opponent cards")
    rivers = tuple(card for card in range(52) if card not in used)
    if len(rivers) != 44:
        raise ArithmeticError("incorrect number of legal rivers")
    return rivers


def _state(spot: Spot, first: int, second: int, river: int) -> SpotState:
    state = SpotState(spot).child(first).child(second).child(river)
    if state.dealer is None or state.dealer.board != BOARD or state.actor != 0:
        raise ArithmeticError("authenticated root state changed")
    return state


def _node(state: SpotState) -> SpotState:
    dealer = state.dealer
    if dealer is None or state.actions != (1, 2, ALL_IN_CODE):
        raise ArithmeticError("immediate turn root action menu changed")
    menu = observation_actions(dealer.observe(0), state.spot.rules.action_abstraction)
    if tuple(code for code, _ in menu) != state.actions:
        raise ArithmeticError("opponent observation menu changed")
    action = dict(menu)[ALL_IN_CODE]
    if action.kind != ActionKind.RAISE_TO or action.amount != dealer.stacks[0]:
        raise ArithmeticError("target action is no longer the immediate all-in")
    node = state.child(ALL_IN_CODE)
    if node.dealer is None or node.actor != 1 or node.actions != (0, 1):
        raise ArithmeticError("target fold/call menu changed")
    return node


def _payoffs(node: SpotState) -> tuple[int, int, int, int, int]:
    dealer = node.dealer
    if dealer is None:
        raise ArithmeticError("target node has no dealer")
    legal = dealer.observe(1).legal_actions
    if legal is None or legal.call_amount <= 0 or legal.call_amount != 182:
        raise ArithmeticError("remaining call amount changed")
    fold, call = node.child(FOLD_CODE), node.child(CALL_CODE)
    if not fold.terminal or not call.terminal:
        raise ArithmeticError("all-in action is not terminal after fold/call")
    fold_chips, call_chips = root_return(fold), root_return(call)
    if fold_chips != -18:
        raise ArithmeticError("fold return differs from root contribution")
    for terminal in (fold, call):
        terminal_dealer = terminal.dealer
        if terminal_dealer is None or sum(terminal_dealer.net_payoffs) != 0:
            raise ArithmeticError("terminal chips do not conserve")
    final_pot = dealer.pot + legal.call_amount
    if dealer.pot != 218 or final_pot != 400 or call_chips not in (-200, 0, 200):
        raise ArithmeticError("all-in payout or pot changed")
    return fold_chips, call_chips, dealer.pot, legal.call_amount, final_pot


def _saved_reach(
    policy: SavedSpotPolicy, roots: Mapping[int, SpotState]
) -> dict[int, float]:
    reaches: dict[int, float] = {}
    for index, root in roots.items():
        actions, probabilities = checked_row(policy, root)
        reaches[index] = probabilities[actions.index(ALL_IN_CODE)]
    return reaches


def _model(
    name: str,
    posterior: Posterior,
    joint_mass: float,
    hand_results: Mapping[int, Mapping[str, Any]],
    fold_probabilities: Mapping[str, float],
) -> dict[str, Any]:
    fold_ev = math.fsum(
        p * float(hand_results[i]["fold_mean_chips"])
        for i, p in zip(posterior.indices, posterior.probabilities, strict=True)
    )
    call_ev = math.fsum(
        p * float(hand_results[i]["call_mean_chips"])
        for i, p in zip(posterior.indices, posterior.probabilities, strict=True)
    )
    equity = math.fsum(
        p * float(hand_results[i]["equity"])
        for i, p in zip(posterior.indices, posterior.probabilities, strict=True)
    )
    if abs(call_ev - (fold_ev + (equity - 182 / 400) * 400)) > CHIP_TOLERANCE:
        raise ArithmeticError("independent pot-odds value differs from replay")
    mixes = {
        arm: mixture_value(probability, fold_ev, call_ev)
        for arm, probability in fold_probabilities.items()
    }
    return {
        "name": name,
        "legal_opponent_hands": len(posterior.indices),
        "river_worlds": sum(int(hand_results[i]["rivers"]) for i in posterior.indices),
        "prior_weight": posterior.prior_weight,
        "action_weight": posterior.action_weight,
        "normalized_mass": math.fsum(posterior.probabilities),
        "root_hand_and_action_mass": joint_mass,
        "fold_chips": fold_ev,
        "call_chips": call_ev,
        "fold_root_pots": fold_ev / 36,
        "call_root_pots": call_ev / 36,
        "showdown_equity": equity,
        "break_even_equity": 182 / 400,
        "fold_better_than_call_chips": fold_ev - call_ev,
        "saved_mixture_chips": mixes,
        "saved_mixture_root_pots": {arm: value / 36 for arm, value in mixes.items()},
        "single_node_root_contribution_chips": {
            arm: joint_mass * value for arm, value in mixes.items()
        },
        "single_node_root_difference_chips": joint_mass
        * (mixes["dcfr"] - mixes["signed"]),
        "opponent_hand_posterior": [
            {"index": i, "probability": p}
            for i, p in zip(posterior.indices, posterior.probabilities, strict=True)
        ],
    }


def calculate(root: Path) -> dict[str, Any]:
    """One authenticated complete exact readout under the frozen 180s/1.5GB cap."""
    started = time.monotonic()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root):
        raise ArithmeticError("calculation source must be clean")
    candidate, control = load_pr137_pair(root, "dry-b")
    _guard(started)
    spot = candidate.spot
    if spot != control.spot or spot.board != BOARD:
        raise ArithmeticError("dry-B policy game/board mismatch")
    bot_indices = [i for i, hand in enumerate(spot.ranges[1]) if hand.cards == BOT_HAND]
    if len(bot_indices) != 1:
        raise ArithmeticError("target bot hand missing or duplicated")
    second = bot_indices[0]
    opponents = spot.ranges[0]
    legal = [
        i
        for i, hand in enumerate(opponents)
        if len(set((*BOARD, *BOT_HAND, *hand.cards))) == 8
    ]
    roots = {
        i: _state(spot, i, second, _legal_rivers(spot, opponents[i])[0]) for i in legal
    }
    if not roots:
        raise ArithmeticError("no legal original opponent hands")
    uniform = {i: 1 / len(root_state.actions) for i, root_state in roots.items()}
    posteriors: dict[str, Posterior] = {
        "uniform": conditional_weights(BOARD, BOT_HAND, opponents, uniform)
    }
    secondary_gap: str | None = None
    try:
        posteriors["saved_dcfr_opponent"] = conditional_weights(
            BOARD, BOT_HAND, opponents, _saved_reach(candidate, roots)
        )
        posteriors["saved_signed_opponent"] = conditional_weights(
            BOARD, BOT_HAND, opponents, _saved_reach(control, roots)
        )
    except (MissingSavedOpponentRow, ZeroActionMass) as exc:
        secondary_gap = str(exc)
        posteriors = {"uniform": posteriors["uniform"]}
    joint_bot_mass = math.fsum(p for _, j, p in spot.joint if j == second)
    if not 0 < joint_bot_mass <= 1:
        raise ArithmeticError("invalid original root bot-hand mass")
    for name, posterior in posteriors.items():
        action_reach = (
            uniform
            if name == "uniform"
            else _saved_reach(
                candidate if name == "saved_dcfr_opponent" else control, roots
            )
        )
        joint_mass = math.fsum(
            p * action_reach[i] for i, j, p in spot.joint if j == second
        )
        if joint_mass <= 0:
            raise ArithmeticError("zero original root action mass")
        for i, normalized in zip(
            posterior.indices, posterior.probabilities, strict=True
        ):
            original = (
                math.fsum(
                    p * action_reach[i]
                    for first, j, p in spot.joint
                    if first == i and j == second
                )
                / joint_mass
            )
            if abs(original - normalized) > MASS_TOLERANCE:
                raise ArithmeticError("original joint and range posterior disagree")
    bot_row: dict[str, tuple[tuple[int, ...], tuple[float, ...]]] = {}
    hand_results: dict[int, dict[str, Any]] = {}
    raw_worlds: list[dict[str, Any]] = []
    for i in legal:
        _guard(started)
        rivers = _legal_rivers(spot, opponents[i])
        calls: list[int] = []
        folds: list[int] = []
        wins = ties = losses = 0
        for river in rivers:
            _guard(started)
            state = _state(spot, i, second, river)
            node = _node(state)
            for arm, policy in (("dcfr", candidate), ("signed", control)):
                row = checked_row(policy, node)
                if row[0] != (FOLD_CODE, CALL_CODE):
                    raise ArithmeticError("bot fold/call order changed")
                if arm in bot_row and bot_row[arm] != row:
                    raise ArithmeticError("bot information leaked opponent/river")
                bot_row[arm] = row
            fold, call, node_pot, to_call, final_pot = _payoffs(node)
            board = (*BOARD, river)
            own_rank = evaluate_best((*BOT_HAND, *board))
            other_rank = evaluate_best((*opponents[i].cards, *board))
            direct = (
                200 if own_rank > other_rank else -200 if own_rank < other_rank else 0
            )
            if call != direct:
                raise ArithmeticError("independent showdown payout differs")
            wins += call == 200
            ties += call == 0
            losses += call == -200
            calls.append(call)
            folds.append(fold)
            raw_worlds.append(
                {
                    "opponent_index": i,
                    "river": format_card(river),
                    "fold_chips": fold,
                    "call_chips": call,
                }
            )
        hand_results[i] = {
            "opponent_cards": [format_card(card) for card in opponents[i].cards],
            "original_weight": opponents[i].weight,
            "rivers": len(rivers),
            "win_tie_loss": [wins, ties, losses],
            "equity": (wins + ties / 2) / len(rivers),
            "fold_mean_chips": math.fsum(folds) / len(folds),
            "call_mean_chips": math.fsum(calls) / len(calls),
        }
    fold_probabilities = {
        arm: row[1][row[0].index(FOLD_CODE)] for arm, row in bot_row.items()
    }
    models: dict[str, dict[str, Any]] = {}
    for name, posterior in posteriors.items():
        action_reach = (
            uniform
            if name == "uniform"
            else _saved_reach(
                candidate if name == "saved_dcfr_opponent" else control, roots
            )
        )
        joint_mass = math.fsum(
            p * action_reach[i] for i, j, p in spot.joint if j == second
        )
        models[name] = _model(
            name, posterior, joint_mass, hand_results, fold_probabilities
        )
    uniform_model = models["uniform"]
    if (
        abs(float(uniform_model["root_hand_and_action_mass"]) - joint_bot_mass / 3)
        > MASS_TOLERANCE
    ):
        raise ArithmeticError(
            "uniform node reach differs from independent root calculation"
        )
    _guard(started)
    return {
        "status": "complete_exact_enumeration",
        "target": {
            "spot": "dry-b",
            "board": [format_card(c) for c in BOARD],
            "bot_cards": [format_card(c) for c in BOT_HAND],
            "prefix_actions": [ALL_IN_CODE],
            "seat": 1,
            "node_pot_chips": node_pot,
            "remaining_call_chips": to_call,
            "final_pot_chips": final_pot,
            "root_pot_chips": 36,
            "bot_hand_root_probability": joint_bot_mass,
        },
        "saved_bot_fold_probability": fold_probabilities,
        "models": models,
        "saved_opponent_comparison_gap": secondary_gap,
        "per_opponent_hand": hand_results,
        "raw_worlds": raw_worlds,
        "metadata": {
            "head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=root, text=True
            ).strip(),
            "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
            "python": platform.python_version(),
            "numpy": __import__("numpy").__version__,
            "platform": platform.platform(),
            "elapsed_seconds": time.monotonic() - started,
            "peak_rss_bytes": _rss_bytes(),
            "training": False,
            "new_random_deals": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate(Path(__file__).resolve().parents[1])
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        json.dumps({"status": result["status"], "uniform": result["models"]["uniform"]})
    )


if __name__ == "__main__":
    main()
