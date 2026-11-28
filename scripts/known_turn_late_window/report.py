"""Fixed four-game comparison and all preselected PR119 decision rows."""

import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from known_turn_clipped_transfer.native import save
from known_turn_clipped_transfer.report import observation
from medium_dry_b8.report import row_identity
from river_generalization.gate import require_archive
from turn_exact_transfer.report import trace

from known_turn_late_window.gate import (
    NATIVE,
    OWN,
    clean_head,
    require_audit_admission,
    source_fingerprint,
)
from known_turn_late_window.plan import GAMES, context, contract, folder
from poker_ai.postflop.matrix import MatrixTree

FIXED_ROWS = Path("results/known-mixture-residual-map/report/report.json")
TOLERANCE = 1e-9


def decision(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply exactly the four absolute and paired preregistered gates."""
    if len(cases) != 4 or [row["game"] for row in cases] != list(GAMES):
        raise ArithmeticError("four fixed ordered cases required")
    by_game: dict[str, dict[str, Any]] = {}
    for row in cases:
        game = row["game"]
        candidate = row["candidate_fraction_initial_pot"]
        control = row["control_fraction_initial_pot"]
        delta = candidate - control
        cover = row["suffix_support"]["all"]["uniform_reach_fraction"]
        absolute = (
            math.isfinite(candidate)
            and candidate <= 0.01
            and candidate <= 0.025
            and cover is not None
            and cover >= 0.95
            and row["recall_violations"] == 0
        )
        by_game[game] = dict(
            control=control,
            candidate=candidate,
            candidate_minus_control=delta,
            candidate_absolute_pass=absolute,
        )
    improved = [
        game
        for game, row in by_game.items()
        if row["candidate_minus_control"] <= -0.001
    ]
    negative = any(
        not row["candidate_absolute_pass"] or row["candidate_minus_control"] > 0.001
        for row in by_game.values()
    )
    positive = (
        not negative
        and len(improved) >= 3
        and any("dry" in game for game in improved)
        and any("wet" in game for game in improved)
    )
    deltas = [row["candidate_minus_control"] for row in by_game.values()]
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        by_game=by_game,
        paired_delta_min=min(deltas),
        paired_delta_median=median(deltas),
        paired_delta_max=max(deltas),
        candidate_worst=max(row["candidate"] for row in by_game.values()),
    )


def report(root: Path, output: Path) -> None:
    """Interpret only published own and comparison-only native evidence."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_audit_admission(root, fingerprint)
    require_archive(root, root / NATIVE, "native_audited", fingerprint)
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    native: dict[str, Any] = json.loads((root / NATIVE / "result.json").read_bytes())
    fixed: dict[str, Any] = json.loads((root / FIXED_ROWS).read_bytes())
    if (
        own["status"] != "completed"
        or native["status"] != "completed"
        or len(own["rows"]) != 4
        or len(native["rows"]) != 4
        or native["maximum_error_chips"] > TOLERANCE
    ):
        raise ArithmeticError("complete published own/reference grid required")
    cases: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    for index, (item, audit) in enumerate(
        zip(own["rows"], native["rows"], strict=True)
    ):
        game = GAMES[index]
        if (
            item["game"] != game
            or audit["game"] != game
            or audit["own_policy_sha256"]
            != item["candidate"]["receipt"]["policy_sha256"]
            or audit["native"]["maximum_error_chips"] > TOLERANCE
        ):
            raise ArithmeticError("fixed candidate/native identity changed")
        scoring = context(root, game)
        if not isinstance(scoring.exact, MatrixTree) or len(scoring.exact.keys) != 8340:
            raise ArithmeticError("fixed exact decision tree changed")
        control = item["control_score"]["metrics"]["exact_exploitability_chips"]
        candidate = item["candidate"]["score"]["metrics"]["exact_exploitability_chips"]
        chosen = next(
            row["selected_decisions"] for row in fixed["cases"] if row["game"] == game
        )
        if len(chosen) != (10, 10, 12, 10)[index]:
            raise ArithmeticError("fixed PR119 row count changed")
        control_capture = next(
            row
            for row in json.loads(
                (folder(root, item["source_path_index"]) / "summary.json").read_bytes()
            )["captures"]
            if row["metadata"]["work_label"] == 40_000_000
            and row["metadata"]["readout"] == "linear_average"
        )
        policies = (
            ("control", folder(root, item["source_path_index"]), control_capture),
            ("candidate", root / OWN / f"path{index:02d}", item["candidate"]),
        )
        traces = {
            name: trace(scoring, source, capture) for name, source, capture in policies
        }
        streets = [row_identity(scoring.exact, info)["street"] for info in range(8340)]
        turns: dict[str, float] = {}
        rivers: dict[str, float] = {}
        for name, detail in traces.items():
            contributions = detail["contribution"]
            turns[name] = math.fsum(
                float(value)
                for value, street in zip(contributions, streets, strict=True)
                if street == "TURN"
            )
            rivers[name] = math.fsum(
                float(value)
                for value, street in zip(contributions, streets, strict=True)
                if street == "RIVER"
            )
            expected = control if name == "control" else candidate
            if abs(turns[name] + rivers[name] - expected) > TOLERANCE:
                raise ArithmeticError("turn/river contribution identity failed")
        seen: set[int] = set()
        for row in chosen:
            info = row["exact_info"]
            if info in seen:
                raise ArithmeticError("duplicate fixed decision row")
            seen.add(info)
            identity = row_identity(scoring.exact, info)
            if any(
                identity[key] != row[key]
                for key in ("board", "hole", "seat", "street", "legal_actions")
            ):
                raise ArithmeticError("published fixed decision identity changed")
            diagnostics.append(
                dict(
                    game=game,
                    **identity,
                    control=observation(
                        traces["control"], info, row["seat"], len(row["legal_actions"])
                    ),
                    candidate=observation(
                        traces["candidate"],
                        info,
                        row["seat"],
                        len(row["legal_actions"]),
                    ),
                )
            )
        cases.append(
            dict(
                game=game,
                seed=0,
                actual_node_work=40_205_562,
                control_policy_sha256=item["control_policy_sha256"],
                candidate_policy_sha256=item["candidate"]["receipt"]["policy_sha256"],
                control_exploitability_chips=control,
                candidate_exploitability_chips=candidate,
                control_fraction_initial_pot=control / 36,
                candidate_fraction_initial_pot=candidate / 36,
                turn_contribution_chips=turns,
                river_contribution_chips=rivers,
                suffix_support=item["suffix_support"],
                recall_violations=item["recall_violations"],
                candidate_table_bytes=item["candidate_table_bytes"],
                peak_rss_bytes=item["peak_rss_bytes"],
                elapsed_seconds=item["elapsed_seconds"],
                independent_error_chips=audit["native"]["maximum_error_chips"],
            )
        )
    if len(diagnostics) != 42:
        raise ArithmeticError("all 42 fixed decision rows required")
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "report.json",
        dict(
            status="completed",
            head=head,
            source_fingerprint=fingerprint,
            cases=cases,
            decision=decision(cases),
            selected_decisions=diagnostics,
            own_seconds=own["seconds"],
            native_seconds=native["seconds"],
            own_peak_rss_bytes=own["peak_rss_bytes"],
            native_peak_rss_bytes=native["peak_rss_bytes"],
            scope=(
                "four already known dependent restricted games; "
                "no new training or seed replication"
            ),
            continuation=(
                "each policy has its own saved opponent, reach "
                "and optimized reply continuation"
            ),
            reference_comparison_only=True,
        ),
    )
