"""One bounded, read-only selected-row replay from authenticated saved policies."""

import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from high_spr_dcfr_linear_average.capture import replay_path
from high_spr_dcfr_linear_average.plan import context
from medium_dry_b8.report import row_identity
from turn_exact_transfer.report import trace

from high_spr_river_loss_redistribution.analysis import TOLERANCE, reconcile_pair
from high_spr_river_loss_redistribution.gate import (
    ADMISSION,
    SOURCE,
    clean_head,
    require_stage,
    source_fingerprint,
)
from high_spr_river_loss_redistribution.plan import (
    CAP_SECONDS,
    FIXED_IDS,
    GAMES,
    MAX_RSS_BYTES,
    forecast_from_prior,
)
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.river_study import Deadline

REPORT = Path("results/known-high-spr-dcfr-linear-average/report/result.json")
CONTROL = Path("results/dcfr-high-spr-80m-new-physical/own/study")
CANDIDATE = Path("results/known-high-spr-dcfr-linear-average/own/study")


def _save(path: Path, value: dict[str, Any]) -> None:
    if path.exists():
        raise FileExistsError("retain prior diagnostic record")
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w") as stream:
        stream.write(
            json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def _rss() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def _case_grid(root: Path) -> dict[tuple[str, str, int], dict[str, Any]]:
    raw = json.loads((root / REPORT).read_bytes())
    rows = [row for row in raw["cases"] if row["readout"] == "average"]
    grid = {(row["game"], row["arm"], row["work_label"]): row for row in rows}
    expected = {
        (game, arm, work)
        for game in GAMES
        for arm in ("gamma2_control", "dcfr_1p5_0_1_linear_average")
        for work in (40_000_000, 80_000_000)
    }
    if raw["status"] != "completed" or len(rows) != 8 or set(grid) != expected:
        raise ArithmeticError("published eight average cases changed")
    return grid


def _capture(summary: dict[str, Any], work: int, expected_sha: str) -> dict[str, Any]:
    matches = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == work
        and row["metadata"]["readout"] == "average"
    ]
    if len(matches) != 1 or matches[0]["receipt"]["policy_sha256"] != expected_sha:
        raise ArithmeticError("published saved average policy identity changed")
    capture: dict[str, Any] = matches[0]
    return capture


def _selected(
    detail: dict[str, Any],
    tree: MatrixTree,
    published: dict[str, Any],
    ids: list[int],
) -> list[dict[str, Any]]:
    observations = []
    for info in ids:
        identity = row_identity(tree, info)
        if identity["exact_info"] != info or identity["street"] != "RIVER":
            raise ArithmeticError("selected river row identity changed")
        seat = detail["traces"][identity["seat"]]
        count = len(identity["legal_actions"])
        contribution = float(seat.losses[info] / 2)
        expected = published["river_row_contributions_chips"][info]
        if abs(contribution - expected) >= TOLERANCE:
            raise ArithmeticError(
                "selected replay differs from published exact-row loss"
            )
        observations.append(
            dict(
                **identity,
                saved_probabilities=detail["expanded"][info, :count].tolist(),
                counterfactual_reach=float(seat.counterfactual_mass[info]),
                saved_prefix_reach=float(seat.saved_reach_mass[info]),
                alternative_action_values_chips=seat.conditional_values[
                    info, :count
                ].tolist(),
                additive_contribution_chips=contribution,
            )
        )
    return observations


def run(root: Path, output: Path) -> None:
    """Rank all published river rows, then replay only fixed selected IDs."""
    head = clean_head(root)
    source = source_fingerprint(root)
    require_stage(root, SOURCE, "source_qualified", source)
    require_stage(root, ADMISSION, "admitted", source)
    if forecast_from_prior(root)["status"] != "admitted":
        raise ArithmeticError("conservative data-only forecast rejected")
    if output.exists():
        raise FileExistsError("retain existing diagnostic trace")
    output.mkdir(parents=True)
    started = time.perf_counter()
    deadline = Deadline(CAP_SECONDS - 120)
    pairs: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    progress = output / "progress.jsonl"
    try:
        grid = _case_grid(root)
        for game in GAMES:
            deadline.check()
            scoring = context(root, game)
            tree = scoring.exact
            if not isinstance(tree, MatrixTree):
                raise ArithmeticError("exact finite tree required")
            first = np.unique(scoring.exact_to_partition, return_index=True)[1]
            river = (scoring.river_masks[0] | scoring.river_masks[1])[first].tolist()
            ranked: dict[int, dict[str, Any]] = {}
            for work in (80_000_000, 40_000_000):
                control = grid[(game, "gamma2_control", work)]
                candidate = grid[(game, "dcfr_1p5_0_1_linear_average", work)]
                pair = reconcile_pair(
                    game,
                    control,
                    candidate,
                    river,
                    FIXED_IDS[game],
                    require_known_80m_delta=work == 80_000_000,
                )
                ranked[work] = pair
                pairs.append(pair)
            selected_ids = ranked[80_000_000]["ranking"]["selected_ids"]
            if selected_ids != list(dict.fromkeys(selected_ids)):
                raise ArithmeticError("selected exact-row IDs repeated")
            for arm, base, path in (
                ("gamma2_control", CONTROL, "path01" if game == GAMES[0] else "path07"),
                (
                    "dcfr_1p5_0_1_linear_average",
                    CANDIDATE,
                    "path00" if game == GAMES[0] else "path01",
                ),
            ):
                folder = root / base / path
                summary = (
                    json.loads((folder / "summary.json").read_bytes())
                    if arm == "gamma2_control"
                    else replay_path(scoring, folder)
                )
                for work in (80_000_000, 40_000_000):
                    deadline.check()
                    published = grid[(game, arm, work)]
                    capture = _capture(summary, work, published["policy_sha256"])
                    detail = trace(scoring, folder, capture)
                    score = float(
                        capture["score"]["metrics"]["exact_exploitability_chips"]
                    )
                    if abs(score - published["exploitability_chips"]) >= TOLERANCE:
                        raise ArithmeticError(
                            "replayed scalar differs from published score"
                        )
                    rows = _selected(detail, tree, published, selected_ids)
                    for old in observations:
                        if old["game"] != game or old["exact_info"] not in selected_ids:
                            continue
                        matching = next(
                            (
                                row
                                for row in rows
                                if row["exact_info"] == old["exact_info"]
                            ),
                            None,
                        )
                        if matching is None or any(
                            old[key] != matching[key]
                            for key in (
                                "seat",
                                "street",
                                "hole",
                                "board",
                                "pot_chips",
                                "legal_actions",
                            )
                        ):
                            raise ArithmeticError(
                                "selected row identity differs across policies"
                            )
                    for row in rows:
                        observations.append(
                            dict(game=game, arm=arm, work_label=work, **row)
                        )
                    with progress.open("a") as stream:
                        stream.write(
                            json.dumps(dict(game=game, arm=arm, work=work, rows=rows))
                            + "\n"
                        )
                        stream.flush()
                        os.fsync(stream.fileno())
                    if _rss() >= MAX_RSS_BYTES:
                        raise MemoryError("strict diagnostic RSS cap reached")
        if len(pairs) != 4:
            raise ArithmeticError("complete four paired case grid required")
        expected_observations = 4 * sum(
            len(pair["ranking"]["selected_ids"])
            for pair in pairs
            if pair["work_label"] == 80_000_000
        )
        if len(observations) != expected_observations:
            raise ArithmeticError("complete selected replay grid required")
        deadline.check()
        _save(
            output / "result.json",
            dict(
                status="completed_read_only",
                source_head=head,
                source_fingerprint=source,
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=_rss(),
                assumptions=(
                    "Each saved snapshot has its own fixed opponent and optimized "
                    "best-reply continuation; cross-arm rows are descriptive, "
                    "not causal action swaps or universal poker advice."
                ),
                pairs=pairs,
                observations=observations,
            ),
        )
    except BaseException as error:
        _save(
            output / "failure.json",
            dict(
                status="failed_retained",
                source_head=head,
                source_fingerprint=source,
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=_rss(),
                type=type(error).__name__,
                reason=str(error),
                completed_pairs=len(pairs),
                completed_observations=len(observations),
                progress=str(progress),
            ),
        )
        raise
