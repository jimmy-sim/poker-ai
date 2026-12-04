"""Fixed interpretation gate for one published read-only turn trace."""

import json
import math
import os
from pathlib import Path
from typing import Any

from high_spr_splice_turn_loss.analysis import TOLERANCE
from high_spr_splice_turn_loss.gate import (
    RAW,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_splice_turn_loss.plan import GAMES, WORK_LABELS


def decision(raw: dict[str, Any]) -> dict[str, Any]:
    """Apply only the frozen descriptive dry-80m top-three rule."""
    cases = raw["cases"]
    grid = {(case["game"], case["work_label"]): case for case in cases}
    if (
        raw["status"] != "completed_read_only"
        or len(cases) != 4
        or set(grid) != {(game, work) for game in GAMES for work in WORK_LABELS}
    ):
        raise ArithmeticError("complete fixed four-case raw trace required")
    primary = grid[(GAMES[0], 80_000_000)]
    ranking = primary["ranking"]
    if (
        ranking["turn_rows"] != 40
        or primary["max_reconciliation_error_chips"] >= TOLERANCE
        or not math.isfinite(ranking["net_chips"])
    ):
        raise ArithmeticError("primary turn-row accounting incomplete")
    expected_keys = {
        (game, arm, work, info)
        for game in GAMES
        for info in dict.fromkeys(
            [
                *grid[(game, 80_000_000)]["ranking"]["selected_ids"],
                *((71, 0, 6730) if game == GAMES[0] else ()),
            ]
        )
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average", "street_splice")
        for work in WORK_LABELS
    }
    observed_keys = [
        (row["game"], row["arm"], row["work_label"], row["exact_info"])
        for row in raw["observations"]
    ]
    if len(observed_keys) != len(expected_keys) or set(observed_keys) != expected_keys:
        raise ArithmeticError("fixed selected decision observations incomplete")
    readouts = raw["policy_readouts"]
    expected_readouts = {
        (game, arm, work)
        for game in GAMES
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average", "street_splice")
        for work in WORK_LABELS
    }
    readout_keys = [(row["game"], row["arm"], row["work_label"]) for row in readouts]
    if (
        len(readout_keys) != len(expected_readouts)
        or set(readout_keys) != expected_readouts
    ):
        raise ArithmeticError("fixed policy context readouts incomplete")
    for row in readouts:
        gains = row["best_reply_gains_chips"]
        if len(gains) != 2 or any(not math.isfinite(value) for value in gains):
            raise ArithmeticError("two finite best-reply seat gains required")
        case = grid[(row["game"], row["work_label"])]
        field = {
            "gamma2_control": "gamma_two_exploitability_chips",
            "dcfr_1p5_0_1_linear_average": "gamma_one_exploitability_chips",
            "street_splice": "splice_exploitability_chips",
        }[row["arm"]]
        if abs(math.fsum(gains) / 2 - case[field]) >= TOLERANCE:
            raise ArithmeticError("policy seat gains do not reconcile")
    for case in cases:
        if case["max_reconciliation_error_chips"] >= TOLERANCE:
            raise ArithmeticError("context case accounting incomplete")
    concentration = ranking["concentration"]
    if concentration not in (
        "top_three_concentrated",
        "not_top_three_concentrated",
        "none",
    ):
        raise ArithmeticError("unregistered concentration label")
    return dict(
        classification="inconclusive" if concentration == "none" else concentration,
        top_three_share=ranking["top3_positive_share"],
        top_ten_share=ranking["top10_positive_share"],
        primary_net_chips=ranking["net_chips"],
        primary_ranking=ranking,
        policy_readouts=readouts,
        selected_observations=raw["observations"],
        case_summaries=[
            dict(
                game=case["game"],
                work_label=case["work_label"],
                gamma_two_chips=case["gamma_two_exploitability_chips"],
                gamma_one_chips=case["gamma_one_exploitability_chips"],
                splice_chips=case["splice_exploitability_chips"],
                turn_delta_chips=case["ranking"]["net_chips"],
                river_chips=case["splice_river_chips"],
                concentration=case["ranking"]["concentration"],
            )
            for case in cases
        ],
    )


def run(root: Path, output: Path) -> None:
    """Interpret exactly one authenticated raw archive; do not rescore."""
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, RAW, "completed_read_only", source)
    if output.exists():
        raise FileExistsError("retain any prior PR152 report attempt")
    output.mkdir(parents=True)
    raw = json.loads((root / RAW / "result.json").read_bytes())
    result = decision(raw)
    with (output / "result.json").open("x") as stream:
        json.dump(
            dict(
                status="report_published",
                head=head,
                source_fingerprint=source,
                **result,
            ),
            stream,
            sort_keys=True,
            indent=2,
            allow_nan=False,
        )
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
