"""Fixed, local PR137 policy-versus-observation-only opponent evaluation.

Run as ``python -m scripts.saved_policy_capability.evaluate`` from the repo root.
No training, reference solver, or alternate strategy fallback is reachable here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import subprocess
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
from numpy.random import Generator, SeedSequence, default_rng

from poker_ai.engine import ActionKind
from poker_ai.postflop.game import SpotState

from .admit import require_admission, source_digest
from .spot import (
    SPOTS,
    SavedSpotPolicy,
    UnsupportedSpotState,
    deal_supported_spot,
    load_pr137_pair,
    observation_actions,
)

Style = Literal["passive", "pressure", "uniform"]
STYLES: tuple[Style, ...] = ("passive", "pressure", "uniform")
BLOCKS = (20261251, 20261252, 20261253, 20261254)
PROFILE_SEED = 20261250
EVALUATION_DEALS = 128
PROFILE_DEALS = 16
MAX_RSS_BYTES = 1_500_000_000
PROFILE_CAP_SECONDS = 180.0
EVALUATION_CAP_SECONDS = 900.0


class PairRecord(TypedDict):
    """One chance-matched candidate/control return in chips."""

    spot: str
    style: Style
    block_seed: int
    deal_index: int
    first: int
    second: int
    future: list[int]
    candidate_chips: int
    control_chips: int
    difference_chips: int
    candidate_actions: list[int]
    control_actions: list[int]


def _rss_bytes() -> int:
    """Peak child-process RSS; macOS reports bytes, Linux reports KiB."""
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    return value * 1024 if platform.system() == "Linux" else value


def _guard(started: float, cap: float) -> None:
    if time.monotonic() - started >= cap:
        raise TimeoutError("fixed whole-run wall cap reached")
    if _rss_bytes() >= MAX_RSS_BYTES:
        raise MemoryError("fixed peak RSS cap reached")


def opponent_action(state: SpotState, style: Style, rng: Generator) -> int:
    """Choose from seat 0's exact menu using only its private observation."""
    dealer = state.dealer
    if dealer is None or state.actor != 0:
        raise UnsupportedSpotState("opponent requires seat-0 decision")
    observation = dealer.observe(0)
    concrete = observation_actions(observation, state.spot.rules.action_abstraction)
    if tuple(code for code, _ in concrete) != state.actions:
        raise UnsupportedSpotState("opponent menu differs from saved tree")
    if style == "uniform":
        return concrete[int(rng.integers(len(concrete)))][0]
    if style == "pressure":
        raises = [
            (code, action)
            for code, action in concrete
            if action.kind == ActionKind.RAISE_TO
        ]
        if raises:
            return max(raises, key=lambda item: item[1].amount or 0)[0]
    if style not in ("passive", "pressure"):
        raise ValueError(f"unknown fixed opponent style: {style}")
    for code, action in concrete:
        if action.kind in (ActionKind.CHECK, ActionKind.CALL):
            return code
    raise UnsupportedSpotState("fixed opponent cannot check or call")


def play_to_terminal(
    initial: SpotState,
    policy: SavedSpotPolicy,
    style: Style,
    policy_rng: Generator,
    opponent_rng: Generator,
    *,
    started: float | None = None,
    cap: float = EVALUATION_CAP_SECONDS,
) -> tuple[SpotState, list[int]]:
    """Play a certified finite subgame without reading the other seat's cards."""
    if initial.spot != policy.spot or initial.dealer is None:
        raise UnsupportedSpotState("policy and chance world are different spots")
    state = initial
    actions: list[int] = []
    while not state.terminal:
        if started is not None:
            _guard(started, cap)
        dealer = state.dealer
        if dealer is None:
            raise UnsupportedSpotState("incomplete chance world")
        if state.actor == 0:
            chosen = opponent_action(state, style, opponent_rng)
        elif state.actor == 1:
            chosen, concrete = policy.action(dealer.observe(1), policy_rng)
            if (chosen, concrete) not in observation_actions(
                dealer.observe(1), state.spot.rules.action_abstraction
            ):
                raise UnsupportedSpotState("saved action differs from legal menu")
        else:
            raise UnsupportedSpotState("unexpected actor")
        actions.append(chosen)
        state = state.child(chosen)
    if state.dealer is None:
        raise UnsupportedSpotState("terminal spot lost its dealer")
    return state, actions


def root_return(state: SpotState) -> int:
    """Seat-1 chips relative to 182 behind plus half the 36-chip root pot."""
    dealer = state.dealer
    if not state.terminal or dealer is None:
        raise UnsupportedSpotState("root return requires a terminal hand")
    spot = state.spot
    if spot.stacks != (182, 182) or spot.pot != 36:
        raise UnsupportedSpotState("unexpected root chip accounting")
    seat_one = dealer.stacks[1] - spot.stacks[1] - spot.pot // 2
    seat_zero = dealer.stacks[0] - spot.stacks[0] - spot.pot // 2
    if (
        seat_one + seat_zero != 0
        or seat_one != dealer.net_payoffs[1]
        or seat_zero != dealer.net_payoffs[0]
    ):
        raise ArithmeticError("subgame chip returns do not conserve value")
    return seat_one


def _rng(
    seed: int, spot_index: int, style_index: int, deal: int, stream: int
) -> Generator:
    return default_rng(SeedSequence([seed, spot_index, style_index, deal, stream]))


def pair(
    name: str,
    style: Style,
    seed: int,
    deal: int,
    candidate: SavedSpotPolicy,
    control: SavedSpotPolicy,
    *,
    started: float | None = None,
    cap: float = EVALUATION_CAP_SECONDS,
) -> PairRecord:
    """Replay one original chance world under both fixed policy arms."""
    spot_index, style_index = tuple(SPOTS).index(name), STYLES.index(style)
    if candidate.spot != control.spot:
        raise UnsupportedSpotState("matched policies use different spots")
    initial = deal_supported_spot(
        candidate.spot, _rng(seed, spot_index, style_index, deal, 0)
    )
    finals: list[SpotState] = []
    actions: list[list[int]] = []
    for policy in (candidate, control):
        terminal, sequence = play_to_terminal(
            initial,
            policy,
            style,
            _rng(seed, spot_index, style_index, deal, 1),
            _rng(seed, spot_index, style_index, deal, 2),
            started=started,
            cap=cap,
        )
        finals.append(terminal)
        actions.append(sequence)
    candidate_chips, control_chips = (root_return(state) for state in finals)
    if initial.first is None or initial.second is None:
        raise UnsupportedSpotState("sampled chance world lacks physical hands")
    return PairRecord(
        spot=name,
        style=style,
        block_seed=seed,
        deal_index=deal,
        first=initial.first,
        second=initial.second,
        future=list(initial.future),
        candidate_chips=candidate_chips,
        control_chips=control_chips,
        difference_chips=candidate_chips - control_chips,
        candidate_actions=actions[0],
        control_actions=actions[1],
    )


def _metadata(root: Path) -> dict[str, object]:
    return {
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root)
        .decode()
        .strip(),
        "dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=root)
        ),
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.platform(),
        "source_sha256": source_digest(root),
    }


def run_stage(root: Path, stage: Literal["profile", "evaluate"], output: Path) -> None:
    """Run the single fixed profile or evaluation, retaining partial failures."""
    started = time.monotonic()
    metadata = _metadata(root)
    output.mkdir(parents=True, exist_ok=False)
    cap = PROFILE_CAP_SECONDS if stage == "profile" else EVALUATION_CAP_SECONDS
    count = 0
    try:
        if metadata["dirty"]:
            raise ArithmeticError("evaluation source must be clean")
        if stage == "evaluate":
            require_admission(root, str(metadata["source_sha256"]))
        load_started = time.monotonic()
        policies = {name: load_pr137_pair(root, name) for name in SPOTS}
        load_seconds = time.monotonic() - load_started
        _guard(started, cap)
        hand_started = time.monotonic()
        raw_path = output / "pairs.jsonl"
        with raw_path.open("x", encoding="utf-8") as raw:
            for name in SPOTS:
                candidate, control = policies[name]
                for style in STYLES:
                    for seed in (PROFILE_SEED,) if stage == "profile" else BLOCKS:
                        count_per_block = (
                            PROFILE_DEALS if stage == "profile" else EVALUATION_DEALS
                        )
                        for deal in range(count_per_block):
                            _guard(started, cap)
                            if stage == "profile":
                                # Exercise both paths but never read or record a return.
                                spot_index, style_index = (
                                    tuple(SPOTS).index(name),
                                    STYLES.index(style),
                                )
                                initial = deal_supported_spot(
                                    candidate.spot,
                                    _rng(seed, spot_index, style_index, deal, 0),
                                )
                                for policy in (candidate, control):
                                    play_to_terminal(
                                        initial,
                                        policy,
                                        style,
                                        _rng(seed, spot_index, style_index, deal, 1),
                                        _rng(seed, spot_index, style_index, deal, 2),
                                        started=started,
                                        cap=cap,
                                    )
                            else:
                                raw.write(
                                    json.dumps(
                                        pair(
                                            name,
                                            style,
                                            seed,
                                            deal,
                                            candidate,
                                            control,
                                            started=started,
                                            cap=cap,
                                        ),
                                        sort_keys=True,
                                    )
                                    + "\n"
                                )
                                raw.flush()
                            count += 1
        hand_seconds = time.monotonic() - hand_started
        _guard(started, cap)
        result = {
            "stage": stage,
            "status": "complete",
            "pairs": count,
            "load_seconds": load_seconds,
            "hand_seconds": hand_seconds,
            "whole_seconds": time.monotonic() - started,
            "peak_rss_bytes": _rss_bytes(),
            "metadata": metadata,
            "raw_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
        }
        (output / "result.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n"
        )
        _guard(started, cap)
    except BaseException as error:
        failure = {
            "stage": stage,
            "status": "failed",
            "completed_pairs": count,
            "whole_seconds": time.monotonic() - started,
            "peak_rss_bytes": _rss_bytes(),
            "metadata": metadata,
            "error": repr(error),
        }
        (output / "failure.json").write_text(
            json.dumps(failure, indent=2, sort_keys=True) + "\n"
        )
        raise


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("profile", "evaluate"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[2]
    run_stage(root, args.stage, args.output)


if __name__ == "__main__":
    main()
