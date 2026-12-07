"""Exact own saved-policy returns for the four fixed issue #170 games."""

from __future__ import annotations

import json
import math
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

from exact_dry_b_full_uniform import decompose
from public_allin_switch.evaluate import checked_game, fixed_opponent_policy
from public_allin_switch.policy import Style
from river_generalization.gate import require_archive

from medium_fixed_opponent_transfer.gate import (
    OWN,
    RETURN_ADMISSION,
    RETURN_PROFILE,
    clean_head,
    require_own,
    source_fingerprint,
)
from medium_fixed_opponent_transfer.plan import (
    GAMES,
    LABELS,
    MAX_RSS,
    context,
    contract,
)
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.tree import Policy, SpotTree
from poker_ai.reproducibility import runtime_environment

STYLES: tuple[Style, ...] = ("passive", "pressure", "uniform")
TOLERANCE = 1e-9


def peak_rss() -> int:
    """Return process peak resident bytes on macOS and Linux."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def save(path: Path, value: dict[str, Any]) -> None:
    """Create one durable record; never replace an earlier result."""
    if path.exists() or path.with_suffix(path.suffix + ".tmp").exists():
        raise FileExistsError("retain original return attempt")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("x") as stream:
        stream.write(
            json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def saved_average(
    root: Path, game_index: int, arm_offset: int, matrix: MatrixTree
) -> tuple[Policy, dict[str, Any]]:
    """Load the exact final average and verify its path and snapshot receipt."""
    index = 2 * game_index + arm_offset
    folder = root / OWN / "study" / f"path{index:02d}"
    summary: dict[str, Any] = json.loads((folder / "summary.json").read_bytes())
    expected_game = GAMES[game_index]
    expected_readout = "linear_average" if arm_offset == 0 else "average"
    from medium_fixed_opponent_transfer.plan import paths

    if (
        summary["path"]
        != dict(index=index, game=expected_game, arm=paths()[index].arm, seed=0)
        or summary["labels"] != list(LABELS)
        or len(summary["captures"]) != 4
    ):
        raise ArithmeticError("own path identity or checkpoints changed")
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == LABELS[-1]
        and row["metadata"]["readout"] == expected_readout
    ]
    if len(captures) != 1:
        raise ArithmeticError("one authenticated final average required")
    saved = captures[0]
    policy = read_snapshot(
        folder / saved["file"], matrix, saved["receipt"], saved["metadata"]
    )
    if saved["metadata"]["binding"] != summary["binding"]:
        raise ArithmeticError("saved snapshot source binding changed")
    return matrix.exact_policy(policy), saved


def load_pair(
    root: Path, game_index: int
) -> tuple[SpotTree, Policy, Policy, list[dict[str, Any]]]:
    """Use only own published D/S archives on the selected physical game."""
    scoring = context(root, GAMES[game_index])
    matrix = scoring.partition
    if not isinstance(matrix, MatrixTree):
        raise ArithmeticError("expected exact-turn MatrixTree")
    signed, s_meta = saved_average(root, game_index, 0, matrix)
    candidate, d_meta = saved_average(root, game_index, 1, matrix)
    tree = matrix.source
    checked_game(tree)
    tree.validate_policy(signed)
    tree.validate_policy(candidate)
    return tree, candidate, signed, [s_meta, d_meta]


def exact_game(root: Path, game_index: int) -> dict[str, Any]:
    """Calculate all three frozen opponents and reconciled D-reach terms."""
    tree, candidate, signed, snapshots = load_pair(root, game_index)
    rows: list[dict[str, Any]] = []
    for style in STYLES:
        d = fixed_opponent_policy(tree, candidate, style)
        s = fixed_opponent_policy(tree, signed, style)
        detail = decompose(tree, d, s, require_pr161=False)
        if (
            abs(detail["terminal_mass_candidate"] - 1) > 1e-10
            or abs(detail["terminal_mass_signed"] - 1) > 1e-10
            or abs(detail["component_sum_chips"] - detail["difference_chips"])
            > TOLERANCE
        ):
            raise ArithmeticError("exact root mass or attribution failed")
        rows.append(dict(opponent=style, **detail))
    return dict(
        game=GAMES[game_index],
        source="own_final_80m_averages",
        snapshots=snapshots,
        joint_pairs=len(tree.spot.joint),
        river_worlds=tree.spot.worlds,
        tree_nodes=len(tree.states),
        opponents=rows,
    )


def load_profile(root: Path, output: Path) -> None:
    """Time four tree/snapshot loads without evaluating a single return."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    rows = []
    try:
        for index, game in enumerate(GAMES):
            tree, candidate, signed, _ = load_pair(root, index)
            tree.validate_policy(candidate)
            tree.validate_policy(signed)
            rows.append(dict(game=game, tree_nodes=len(tree.states)))
            if time.perf_counter() - start >= 120 or peak_rss() >= MAX_RSS:
                raise ArithmeticError("score-blind load profile cap failed")
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                seconds=time.perf_counter() - start,
                peak_rss_bytes=peak_rss(),
                no_fixed_opponent_score=True,
                rows=rows,
                runtime=runtime_environment(),
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                failure=dict(type=type(error).__name__, reason=str(error)),
                rows=rows,
            ),
        )
        raise


def admit(root: Path, output: Path) -> None:
    """Apply the frozen strict 900-second exact-return admission formula."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURN_PROFILE, "profile_published", fingerprint)
    row: dict[str, Any] = json.loads(
        (root / RETURN_PROFILE / "result.json").read_bytes()
    )
    seconds, rss = row["seconds"], row["peak_rss_bytes"]
    if (
        row["status"] != "completed"
        or len(row["rows"]) != 4
        or not row["no_fixed_opponent_score"]
        or not math.isfinite(seconds)
        or seconds <= 0
        or seconds >= 120
        or rss >= MAX_RSS
    ):
        raise ArithmeticError("complete capped score-blind load profile missing")
    bound = 2 * (seconds + 12 * 10) + 120
    decision = dict(
        status="admitted" if bound < 900 else "rejected",
        strict_bound_seconds=bound,
        cap_seconds=900,
        load_profile_seconds=seconds,
        pairs=12,
        setup_per_pair_seconds=10,
        reserve_seconds=120,
        head=head,
        source_fingerprint=fingerprint,
    )
    output.mkdir(parents=True, exist_ok=False)
    save(output / "decision.json", decision)
    if decision["status"] != "admitted":
        raise ArithmeticError("strict exact-return forecast rejected")


def evaluate(root: Path, output: Path) -> None:
    """One complete exact pass; retain each game before opening the next."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURN_PROFILE, "profile_published", fingerprint)
    require_archive(root, root / RETURN_ADMISSION, "admitted", fingerprint)
    decision = json.loads((root / RETURN_ADMISSION / "decision.json").read_bytes())
    if decision["status"] != "admitted" or decision["strict_bound_seconds"] >= 900:
        raise ArithmeticError("published exact-return admission changed")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    rows = []
    try:
        for index, game in enumerate(GAMES):
            if time.perf_counter() - started >= 780 or peak_rss() >= MAX_RSS:
                raise ArithmeticError("exact-return cap reached before next game")
            result = exact_game(root, index)
            save(output / f"{game}.json", result)
            rows.append(
                dict(
                    game=game,
                    differences_chips=[
                        row["difference_chips"] for row in result["opponents"]
                    ],
                )
            )
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=peak_rss(),
                runtime=runtime_environment(),
                rows=rows,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                rows=rows,
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
