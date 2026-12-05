"""Authenticated PR137 snapshot inference for one known restricted spot.

This adapter intentionally lives outside ``src/``: historical research receipts
hash every Python source file there. It never trains or loads reference outputs.
"""

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from numpy.random import Generator

from poker_ai.abstraction.actions import ActionAbstraction
from poker_ai.engine import Action, ActionKind, Observation
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.game import Spot, SpotState
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.training.holdem import exact_information

SOURCE_FINGERPRINT = "ad16e64a5bac9bc496c61bc46423b79bf5b2b53bc6b8738a0aada6d7c5601449"
POLICY_SHA256 = "754d8fece5b8742679c591c0e0162296da4839523c647ac0686d631a77269300"
GAME = "collision_medium_dry_oop_a"
ARM = "standard_dcfr_1p5_0_2_exact_turn_river"
PATH_INDEX = 2
WORK = 80_000_000
OWN_PATH = Path("results/known-turn-dcfr-80m/own")


class UnsupportedSpotState(ValueError):
    """The saved finite policy has no certified action for this observation."""


def observation_actions(
    observation: Observation, abstraction: ActionAbstraction
) -> tuple[tuple[int, Action], ...]:
    """Derive the frozen action menu from public legal data and own observation."""
    legal = observation.legal_actions
    if observation.terminal or observation.actor != observation.seat or legal is None:
        raise UnsupportedSpotState("saved policy requires an acting observation")
    actions: list[tuple[int, Action]] = []
    if not legal.can_check:
        if not legal.can_fold:
            raise UnsupportedSpotState("unsupported fold/call menu")
        actions.append((0, Action(ActionKind.FOLD)))
    actions.append(
        (
            1,
            Action(ActionKind.CHECK if legal.can_check else ActionKind.CALL),
        )
    )
    for index, amount in enumerate(abstraction.raises(observation), start=2):
        actions.append((index, Action(ActionKind.RAISE_TO, amount)))
    return tuple(actions)


@dataclass(frozen=True)
class SavedSpotPolicy:
    """Immutable acting-observation lookup; opponent cards never enter a key."""

    spot: Spot
    rows: Mapping[str, tuple[tuple[int, ...], tuple[float, ...]]]
    policy_sha256: str

    def action(self, observation: Observation, rng: Generator) -> tuple[int, Action]:
        if observation.seat != 1 or observation.actor != 1:
            raise UnsupportedSpotState("saved bot policy only acts from seat 1")
        if len(observation.board) not in (4, 5):
            raise UnsupportedSpotState("saved policy covers turn and river only")
        key = exact_information(observation)
        row = self.rows.get(key)
        if row is None:
            raise UnsupportedSpotState("observation is outside the saved spot tree")
        expected, probabilities = row
        concrete = observation_actions(observation, self.spot.rules.action_abstraction)
        if tuple(code for code, _ in concrete) != expected:
            raise UnsupportedSpotState("saved action order differs from legal menu")
        chosen = int(rng.choice(len(expected), p=probabilities))
        return concrete[chosen]


def load_pr137_dry_a(root: Path) -> SavedSpotPolicy:
    """Authenticate original published archives and decode exactly one policy."""
    scripts = str(root / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from known_turn_dcfr_80m.gate import FINAL, OWN, REPORT, source_fingerprint
    from known_turn_standard_dcfr.plan import context
    from river_generalization.gate import require_archive

    if source_fingerprint(root) != SOURCE_FINGERPRINT:
        raise ArithmeticError("PR137 historical source fingerprint changed")
    for folder, status in (
        (OWN, "own_published"),
        (REPORT, "report_published"),
        (FINAL, "final_qualified"),
    ):
        require_archive(root, root / folder, status, SOURCE_FINGERPRINT)
    tree = context(root, GAME).partition
    if not isinstance(tree, MatrixTree) or tree.encoding != "exact":
        raise ArithmeticError("published exact-turn representation changed")
    spot = tree.source.spot
    if spot.name != GAME or spot.hero != 0 or len(spot.board) != 4:
        raise ArithmeticError("published supported-spot identity changed")
    folder = root / OWN_PATH / f"study/path{PATH_INDEX:02d}"
    summary = json.loads((folder / "summary.json").read_bytes())
    if summary["path"] != dict(index=PATH_INDEX, game=GAME, arm=ARM, seed=0):
        raise ArithmeticError("published path identity changed")
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == WORK
        and row["metadata"]["readout"] == "average"
    ]
    if len(captures) != 1 or captures[0]["file"] != "80000000-average.json.gz":
        raise ArithmeticError("published final average missing or duplicated")
    capture = captures[0]
    if (
        capture["metadata"]["arm"] != ARM
        or capture["metadata"]["game"] != GAME
        or capture["receipt"]["policy_sha256"] != POLICY_SHA256
    ):
        raise ArithmeticError("published final average receipt changed")
    policy = read_snapshot(
        folder / capture["file"], tree, capture["receipt"], capture["metadata"]
    )
    rows = MappingProxyType(
        {
            key: (
                actions,
                tuple(float(v) for v in policy[i, : len(actions)]),
            )
            for i, (key, actions) in enumerate(
                zip(tree.keys, tree.actions, strict=True)
            )
        }
    )
    if len(rows) != len(tree.keys):
        raise ArithmeticError("duplicate saved acting information key")
    return SavedSpotPolicy(spot, rows, POLICY_SHA256)


def deal_supported_spot(spot: Spot, rng: Generator) -> SpotState:
    """Sample the published conditional physical ranges and future cards."""
    if spot.name != GAME:
        raise UnsupportedSpotState("only the published dry A spot is supported")
    state = SpotState(spot)
    while state.chance:
        actions = state.actions
        probabilities = state.chance_probabilities
        if not actions or len(actions) != len(probabilities):
            raise ArithmeticError("invalid saved-spot chance menu")
        action = int(rng.choice(actions, p=probabilities))
        state = state.child(action)
    if state.dealer is None or state.dealer.board != spot.board:
        raise ArithmeticError("chance deal did not reach the supported turn")
    return state
