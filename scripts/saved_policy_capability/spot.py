"""Authenticated PR137 snapshot inference for four known restricted spots.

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
CONTROL_ARM = "signed_full_exact_turn_river"
PATH_INDEX = 2
WORK = 80_000_000
OWN_PATH = Path("results/known-turn-dcfr-80m/own")


@dataclass(frozen=True)
class SpotSpec:
    """One pinned candidate/control pair from PR137's qualified archive."""

    game: str
    board: tuple[int, ...]
    candidate_index: int
    candidate_sha256: str
    control_index: int
    control_sha256: str


SPOTS: Mapping[str, SpotSpec] = MappingProxyType(
    {
        "dry-a": SpotSpec(
            GAME,
            (8, 47, 29, 35),
            2,
            POLICY_SHA256,
            0,
            "c9d12e8508e4e06c4e94e7a0864b5d70303c0b926ce58adb18c554a647f482e8",
        ),
        "wet-a": SpotSpec(
            "collision_medium_wet_oop_a",
            (23, 30, 19, 3),
            3,
            "f1024feee6a91a9674b0ffcfdb913c7382ef6ae8c004ee423bfe37185905a54a",
            1,
            "e4efbdfbe48450ed977c93ae761a132b78844c5a27fc16ff2122881b7e535ac4",
        ),
        "dry-b": SpotSpec(
            "collision_medium_dry_oop_b",
            (12, 27, 38, 28),
            6,
            "422a36e8ffe0634139768179d9160706b543aa1381a6baec8a81d7593fde5006",
            4,
            "f0113a7189d7af42c0f5048d410bbbdd171e686ce5248ec130b597144410f69e",
        ),
        "wet-b": SpotSpec(
            "collision_medium_wet_oop_b",
            (49, 44, 37, 31),
            7,
            "22c45899936f2e19aa971fb09c0a4da27dad3b5bf063f6d28bd8d256e9e4f116",
            5,
            "b7ca934eadba08c3e9a42a6677da7b582fec9fd945f50baacdab9fa8b4f209fd",
        ),
    }
)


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


def _authenticated_tree(root: Path, name: str) -> tuple[SpotSpec, MatrixTree]:
    """Require original archive/source/config bytes before building one tree."""
    spec = SPOTS.get(name)
    if spec is None:
        raise UnsupportedSpotState(f"unsupported saved spot: {name}")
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
    tree = context(root, spec.game).partition
    if not isinstance(tree, MatrixTree) or tree.encoding != "exact":
        raise ArithmeticError("published exact-turn representation changed")
    spot = tree.source.spot
    if (
        spot.name != spec.game
        or spot.board != spec.board
        or spot.hero != 0
        or spot.actor != 0
        or spot.pot != 36
        or spot.stacks != (182, 182)
        or spot.rules.button != 1
    ):
        raise ArithmeticError("published supported-spot identity changed")
    return spec, tree


def _read_policy(
    root: Path,
    tree: MatrixTree,
    spec: SpotSpec,
    index: int,
    arm: str,
    readout: str,
    policy_sha256: str,
) -> SavedSpotPolicy:
    """Decode one exact published row table with its original receipt."""
    folder = root / OWN_PATH / f"study/path{index:02d}"
    summary = json.loads((folder / "summary.json").read_bytes())
    if summary["path"] != dict(index=index, game=spec.game, arm=arm, seed=0):
        raise ArithmeticError("published path identity changed")
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == WORK
        and row["metadata"]["readout"] == readout
    ]
    if len(captures) != 1 or captures[0]["file"] != f"80000000-{readout}.json.gz":
        raise ArithmeticError("published final readout missing or duplicated")
    capture = captures[0]
    if (
        capture["metadata"]["arm"] != arm
        or capture["metadata"]["game"] != spec.game
        or capture["receipt"]["policy_sha256"] != policy_sha256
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
    return SavedSpotPolicy(tree.source.spot, rows, policy_sha256)


def load_pr137_spot(root: Path, name: str) -> SavedSpotPolicy:
    """Load only the requested PR137 DCFR 80m average for Terminal play."""
    spec, tree = _authenticated_tree(root, name)
    return _read_policy(
        root, tree, spec, spec.candidate_index, ARM, "average", spec.candidate_sha256
    )


def load_pr137_pair(root: Path, name: str) -> tuple[SavedSpotPolicy, SavedSpotPolicy]:
    """Load the matched DCFR/signed 80m pair against one authenticated tree."""
    spec, tree = _authenticated_tree(root, name)
    return (
        _read_policy(
            root,
            tree,
            spec,
            spec.candidate_index,
            ARM,
            "average",
            spec.candidate_sha256,
        ),
        _read_policy(
            root,
            tree,
            spec,
            spec.control_index,
            CONTROL_ARM,
            "linear_average",
            spec.control_sha256,
        ),
    )


def load_pr137_dry_a(root: Path) -> SavedSpotPolicy:
    """Preserve the original one-spot public entry point."""
    return load_pr137_spot(root, "dry-a")


def deal_supported_spot(spot: Spot, rng: Generator) -> SpotState:
    """Sample the published conditional physical ranges and future cards."""
    if not any(
        spec.game == spot.name and spec.board == spot.board for spec in SPOTS.values()
    ):
        raise UnsupportedSpotState("only the four published PR137 spots are supported")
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
