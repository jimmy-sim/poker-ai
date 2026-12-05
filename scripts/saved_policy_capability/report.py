"""Reconcile all published paired hands and classify the fixed evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import subprocess
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .admit import _published, source_digest
from .evaluate import BLOCKS, EVALUATION_DEALS, STYLES
from .spot import SPOTS

EVALUATION = Path("results/saved-policy-multispot/evaluation")
T3_95 = 3.182446


def interval(block_means: Sequence[float]) -> tuple[float, float]:
    """Conditional two-sided 95% t interval over exactly four seed blocks."""
    if len(block_means) != 4 or not all(math.isfinite(v) for v in block_means):
        raise ArithmeticError("exactly four finite seed block means required")
    center = statistics.mean(block_means)
    half_width = T3_95 * statistics.stdev(block_means) / math.sqrt(4)
    return center - half_width, center + half_width


def summarize(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Require the complete prospective grid before computing any summary."""
    expected = {
        (name, style, seed, deal)
        for name in SPOTS
        for style in STYLES
        for seed in BLOCKS
        for deal in range(EVALUATION_DEALS)
    }
    by_key: dict[tuple[str, str, int, int], dict[str, Any]] = {}
    for row in rows:
        key = (row["spot"], row["style"], row["block_seed"], row["deal_index"])
        if key in by_key or key not in expected:
            raise ArithmeticError("duplicate or unregistered paired deal")
        candidate = row["candidate_chips"]
        control = row["control_chips"]
        if (
            type(candidate) is not int
            or type(control) is not int
            or row["difference_chips"] != candidate - control
            or not isinstance(row["candidate_actions"], list)
            or not isinstance(row["control_actions"], list)
        ):
            raise ArithmeticError("invalid paired chip/action record")
        by_key[key] = row
    if set(by_key) != expected:
        raise ArithmeticError(
            f"incomplete fixed evaluation: {len(by_key)}/{len(expected)}"
        )

    cells: list[dict[str, Any]] = []
    aggregate_blocks: dict[int, list[float]] = defaultdict(list)
    for name in SPOTS:
        for style in STYLES:
            subset = [
                by_key[(name, style, seed, deal)]
                for seed in BLOCKS
                for deal in range(EVALUATION_DEALS)
            ]
            block_means = [
                statistics.mean(
                    by_key[(name, style, seed, deal)]["difference_chips"] / 36
                    for deal in range(EVALUATION_DEALS)
                )
                for seed in BLOCKS
            ]
            for seed, value in zip(BLOCKS, block_means, strict=True):
                aggregate_blocks[seed].append(value)
            lower, upper = interval(block_means)
            candidate_chips = statistics.mean(row["candidate_chips"] for row in subset)
            control_chips = statistics.mean(row["control_chips"] for row in subset)
            cells.append(
                {
                    "spot": name,
                    "style": style,
                    "pairs": len(subset),
                    "candidate_mean_chips": candidate_chips,
                    "control_mean_chips": control_chips,
                    "candidate_mean_pots": candidate_chips / 36,
                    "control_mean_pots": control_chips / 36,
                    "difference_mean_pots": statistics.mean(block_means),
                    "block_difference_means_pots": dict(
                        zip(BLOCKS, block_means, strict=True)
                    ),
                    "difference_95_interval_pots": [lower, upper],
                    "candidate_win_tie_loss": [
                        sum(
                            (row["candidate_chips"] > 0) - (row["candidate_chips"] < 0)
                            == sign
                            for row in subset
                        )
                        for sign in (1, 0, -1)
                    ],
                    "control_win_tie_loss": [
                        sum(
                            (row["control_chips"] > 0) - (row["control_chips"] < 0)
                            == sign
                            for row in subset
                        )
                        for sign in (1, 0, -1)
                    ],
                    "paired_better_equal_worse": [
                        sum(
                            (row["difference_chips"] > 0)
                            - (row["difference_chips"] < 0)
                            == sign
                            for row in subset
                        )
                        for sign in (1, 0, -1)
                    ],
                }
            )
    aggregate_by_seed = {
        seed: statistics.mean(aggregate_blocks[seed]) for seed in BLOCKS
    }
    aggregate_mean = statistics.mean(aggregate_by_seed.values())
    aggregate_interval = interval(list(aggregate_by_seed.values()))
    favorable_cells = sum(cell["difference_mean_pots"] > 0 for cell in cells)
    cell_regression = any(
        cell["difference_95_interval_pots"][1] < -0.01 for cell in cells
    )
    if (
        aggregate_mean >= 0.01
        and aggregate_interval[0] > 0
        and favorable_cells >= 9
        and not cell_regression
    ):
        classification = "positive_conditional"
    elif aggregate_mean <= -0.01 and aggregate_interval[1] < 0:
        classification = "negative_aggregate"
    else:
        classification = "inconclusive"
    return {
        "pairs": len(rows),
        "cells": cells,
        "aggregate_equal_weight_mean_pots": aggregate_mean,
        "aggregate_block_means_pots": aggregate_by_seed,
        "aggregate_95_interval_pots": aggregate_interval,
        "favorable_cell_means": favorable_cells,
        "cell_upper_below_negative_0p01": cell_regression,
        "classification": classification,
    }


def report(root: Path) -> dict[str, Any]:
    """Read only published own evidence; preserve every cell in the result."""
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root):
        raise ArithmeticError("report requires clean published evaluation evidence")
    if (root / EVALUATION / "failure.json").exists():
        raise ArithmeticError("evaluation retained a failure")
    summary_bytes = _published(root, EVALUATION / "result.json")
    raw_bytes = _published(root, EVALUATION / "pairs.jsonl")
    summary = json.loads(summary_bytes)
    if (
        summary.get("stage") != "evaluate"
        or summary.get("status") != "complete"
        or summary.get("pairs") != 6144
        or summary.get("metadata", {}).get("source_sha256") != source_digest(root)
        or summary.get("raw_sha256") != hashlib.sha256(raw_bytes).hexdigest()
        or summary.get("whole_seconds", 900) >= 900
        or summary.get("peak_rss_bytes", 1_500_000_000) >= 1_500_000_000
    ):
        raise ArithmeticError(
            "published evaluation source/resource/archive gate failed"
        )
    rows = [json.loads(line) for line in raw_bytes.splitlines()]
    result = summarize(rows)
    result["evaluation_sha256"] = hashlib.sha256(raw_bytes).hexdigest()
    result["evaluation_metadata"] = summary
    return result


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[2]
    result = report(root)
    args.output.parent.mkdir(parents=True, exist_ok=False)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
