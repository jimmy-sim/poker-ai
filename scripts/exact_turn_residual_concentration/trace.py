"""One capped read-only trace of eight pinned saved-policy residual maps."""

import json
import math
import resource
import sys
import time
from pathlib import Path
from typing import Any, cast

import numpy as np
from known_turn_clipped_transfer.plan import context
from known_turn_clipped_transfer.report import observation
from medium_dry_b8.report import row_identity
from turn_exact_transfer.capture import replay_path
from turn_exact_transfer.report import trace

from exact_turn_residual_concentration.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from exact_turn_residual_concentration.math import (
    classify_signed,
    rank_street,
    validate_streets,
)
from exact_turn_residual_concentration.plan import ARMS, GAMES, contract
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.river_study import Deadline

OLD_REPORT = Path("results/known-turn-clipped-transfer/report/report.json")
TOLERANCE = 1e-9
POLICY_TOLERANCE = 1e-12
MAX_RSS = 1_500_000_000


def _rss_bytes() -> int:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def _case(report: dict[str, Any], game: str, arm: str) -> dict[str, Any]:
    rows = [
        row
        for row in report["cases"]
        if (row["game"], row["arm"], row["work_label"], row["readout"])
        == (game, arm, 40_000_000, "linear_average")
    ]
    if len(rows) != 1:
        raise ArithmeticError("fixed final-average case missing or duplicated")
    return cast(dict[str, Any], rows[0])


def _capture(
    root: Path, item: dict[str, Any], scoring: Any
) -> tuple[Path, dict[str, Any]]:
    folder = (root / item["summary"]).parent
    summary = replay_path(scoring, folder)
    captures = [
        row
        for row in summary["captures"]
        if row["metadata"]["work_label"] == 40_000_000
        and row["metadata"]["readout"] == "linear_average"
    ]
    if (
        len(captures) != 1
        or summary["path"]["game"] != item["game"]
        or summary["path"]["arm"] != item["arm"]
        or summary["path"]["seed"] != 0
        or summary["final_work"] != 40_205_562
        or captures[0]["receipt"]["policy_sha256"] != item["policy_sha256"]
        or folder / captures[0]["file"] != root / item["policy"]
    ):
        raise ArithmeticError("pinned policy capture identity changed")
    return folder, captures[0]


def _policy_valid(detail: dict[str, Any], tree: MatrixTree) -> None:
    expanded = detail["expanded"]
    if expanded.shape != tree.legal.shape or not np.isfinite(expanded).all():
        raise ArithmeticError("policy shape or finite check failed")
    legal = np.asarray(tree.legal, dtype=np.bool_)
    if np.any(expanded[legal] < 0) or np.any(expanded[~legal] != 0):
        raise ArithmeticError("illegal saved policy probability")
    if float(np.max(np.abs(np.sum(expanded, axis=1) - 1))) > POLICY_TOLERANCE:
        raise ArithmeticError("saved legal row normalization changed")


def _one_game(
    root: Path, report: dict[str, Any], data: dict[str, Any], game: str, index: int
) -> dict[str, Any]:
    scoring = context(root, game)
    tree = scoring.exact
    if not isinstance(tree, MatrixTree) or len(tree.keys) != 8340:
        raise ArithmeticError("fixed 8340-row exact game changed")
    details: dict[str, dict[str, Any]] = {}
    strata: list[dict[str, Any]] = []
    selected: set[int] = set()
    streets = [row_identity(tree, info)["street"] for info in range(len(tree.keys))]
    eligible = {
        street: [info for info, actual in enumerate(streets) if actual == street]
        for street in ("TURN", "RIVER")
    }
    for arm_index, arm in enumerate(ARMS):
        item = data["inputs"][2 * index + arm_index]
        case = _case(report, game, arm)
        folder, capture = _capture(root, item, scoring)
        if (
            case["policy_sha256"] != item["policy_sha256"]
            or case["actual_node_work"] != 40_205_562
            or case["recall_violations"] != 0
            or case["whole_coverage"] != 1.0
            or abs(
                case["exploitability_chips"]
                - capture["score"]["metrics"]["exact_exploitability_chips"]
            )
            > TOLERANCE
        ):
            raise ArithmeticError("published scalar, work or policy identity changed")
        turn = case["turn_row_contributions_chips"]
        river = case["river_row_contributions_chips"]
        validate_streets(turn, river, case["exploitability_chips"])
        detail = trace(scoring, folder, capture)
        _policy_valid(detail, tree)
        for info, (turn_gain, river_gain) in enumerate(zip(turn, river, strict=True)):
            if not math.isclose(
                float(detail["contribution"][info]),
                turn_gain + river_gain,
                rel_tol=0,
                abs_tol=TOLERANCE,
            ):
                raise ArithmeticError(
                    "saved reply trace differs from published all-row vector"
                )
        details[arm] = detail
        for street, values, total in (
            ("TURN", turn, case["turn_contribution_chips"]),
            ("RIVER", river, case["river_contribution_chips"]),
        ):
            ranked = rank_street(values, total, eligible[street])
            for info in ranked["top_infos"]:
                if row_identity(tree, info)["street"] != street:
                    raise ArithmeticError("ranked row street identity changed")
            selected.update(ranked["top_infos"])
            strata.append(dict(game=game, arm=arm, street=street, **ranked))
    rows = []
    for info in sorted(selected):
        identity = row_identity(tree, info)
        owner = int(tree.owners[info])
        if owner not in (0, 1) or owner != identity["seat"]:
            raise ArithmeticError("ranked exact row owner changed")
        rows.append(
            dict(
                game=game,
                **identity,
                observations=[
                    dict(
                        arm=arm,
                        seed=0,
                        work_label=40_000_000,
                        readout="linear_average",
                        policy_sha256=data["inputs"][2 * index + arm_index][
                            "policy_sha256"
                        ],
                        **observation(
                            details[arm], info, owner, len(tree.actions[info])
                        ),
                    )
                    for arm_index, arm in enumerate(ARMS)
                ],
            )
        )
    return dict(
        game=game,
        strata=strata,
        selected_rows=rows,
        selected_unique_count=len(rows),
        peak_rss_bytes=_rss_bytes(),
    )


def run(root: Path, output: Path) -> None:
    """Read all fixed cases once; fsync each completed game before the next."""
    from known_turn_clipped_transfer.native import save

    started = time.perf_counter()
    deadline = Deadline(780)
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    report: dict[str, Any] = json.loads((root / OLD_REPORT).read_bytes())
    if report["primary"]["classification"] != "negative" or len(report["cases"]) != 48:
        raise ArithmeticError("complete negative PR121 report required")
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            head=head,
            source_fingerprint=fingerprint,
            status="started",
            games=list(GAMES),
        ),
    )
    games: list[dict[str, Any]] = []
    try:
        for index, game in enumerate(GAMES):
            deadline.check()
            result = _one_game(root, report, data, game, index)
            if result["peak_rss_bytes"] >= MAX_RSS:
                raise MemoryError("strict diagnostic RSS cap reached")
            save(output / f"game{index:02d}.json", result)
            games.append(result)
        signed_shares = [
            stratum["top_five_share"]
            for game in games
            for stratum in game["strata"]
            if stratum["arm"] == ARMS[0]
        ]
        if len(signed_shares) != 8:
            raise ArithmeticError("eight signed concentration shares missing")
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                games=list(GAMES),
                classification=classify_signed(signed_shares),
                strata=[row for game in games for row in game["strata"]],
                selected_rows=[row for game in games for row in game["selected_rows"]],
                selected_unique_by_game=[
                    game["selected_unique_count"] for game in games
                ],
                peak_rss_bytes=max(game["peak_rss_bytes"] for game in games),
                seconds=time.perf_counter() - started,
                no_new_policy=True,
                no_reference_output=True,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                type=type(error).__name__,
                reason=str(error),
                completed_games=len(games),
                seconds=time.perf_counter() - started,
            ),
        )
        raise
