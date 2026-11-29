"""Fixed three-policy, four-known-game comparison and 42 decision rows."""

import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from known_turn_clipped_transfer.native import save
from known_turn_clipped_transfer.report import observation
from known_turn_late_window.plan import context, folder
from known_turn_late_window.policy import _capture
from medium_dry_b8.report import row_identity
from river_generalization.gate import require_archive
from turn_exact_transfer.report import trace

from known_turn_zero_mass_anchor.gate import (
    NATIVE,
    OWN,
    clean_head,
    require_audit_admission,
    source_fingerprint,
)
from known_turn_zero_mass_anchor.plan import contract
from poker_ai.postflop.matrix import MatrixTree

FIXED_ROWS = Path("results/known-mixture-residual-map/report/report.json")
TOLERANCE = 1e-9


def decision(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply the preregistered absolute and two-control paired rule."""
    if len(cases) != 4:
        raise ArithmeticError("four fixed paired cases required")
    by_game: dict[str, dict[str, Any]] = {}
    negative = False
    for row in cases:
        game = row["game"]
        candidate = row["candidate_fraction_initial_pot"]
        controls = {
            name: row[f"{name}_fraction_initial_pot"]
            for name in ("unanchored", "whole")
        }
        deltas = {name: candidate - value for name, value in controls.items()}
        absolute = (
            math.isfinite(candidate)
            and candidate <= 0.01
            and candidate <= 0.025
            and row["candidate_coverage"]["all"] >= 0.95
            and row["recall_violations"] == 0
        )
        if game in by_game:
            raise ArithmeticError("duplicate fixed game")
        by_game[game] = dict(
            candidate=candidate,
            controls=controls,
            candidate_minus_control=deltas,
            candidate_absolute_pass=absolute,
        )
        if not absolute or any(value > 0.001 for value in deltas.values()):
            negative = True
    improved: dict[str, list[str]] = {
        name: [
            game
            for game, row in by_game.items()
            if row["candidate_minus_control"][name] <= -0.001
        ]
        for name in ("unanchored", "whole")
    }
    positive = not negative and all(
        len(games) >= 3
        and any("dry" in game for game in games)
        and any("wet" in game for game in games)
        for games in improved.values()
    )
    summaries = {}
    for name in ("unanchored", "whole"):
        values = [row["candidate_minus_control"][name] for row in by_game.values()]
        summaries[name] = dict(
            min=min(values),
            median=median(values),
            max=max(values),
            improved_games=improved[name],
        )
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        by_game=by_game,
        paired=summaries,
        worst_candidate_fraction=max(row["candidate"] for row in by_game.values()),
    )


def report(root: Path, output: Path) -> None:
    """Read only published own/audit evidence and fixed PR119 rows."""
    data = contract(root)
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
        or len(native["rows"]) != 8
        or native["maximum_error_chips"] >= TOLERANCE
    ):
        raise ArithmeticError("complete strict own/native grid required")
    cases: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    for index, item in enumerate(data["inputs"]):
        saved = own["rows"][index]
        audit = native["rows"][2 * index : 2 * index + 2]
        game = item["game"]
        if (
            saved["index"] != index
            or saved["game"] != game
            or [row["arm"] for row in audit] != ["unanchored", "candidate"]
            or any(
                row["game"] != game
                or row["index"] != index
                or row["native"]["maximum_error_chips"] >= TOLERANCE
                for row in audit
            )
            or audit[0]["policy_sha256"] != item["unanchored_policy_sha256"]
            or audit[1]["policy_sha256"] != saved["candidate_receipt"]["policy_sha256"]
            or not saved["positive_rows_bitwise_unchanged"]
            or not saved["zero_rows_bitwise_whole"]
        ):
            raise ArithmeticError("fixed own/native policy identity changed")
        scoring = context(root, game)
        if not isinstance(scoring.exact, MatrixTree) or len(scoring.exact.keys) != 8340:
            raise ArithmeticError("fixed exact decision tree changed")
        parent: dict[str, Any] = json.loads(
            (
                root
                / "results/known-turn-streaming-preflight/own"
                / f"game{index:02d}.json"
            ).read_bytes()
        )
        source = folder(root, item["source_path_index"])
        summary: dict[str, Any] = json.loads((source / "summary.json").read_bytes())
        whole_capture = _capture(summary, 40_000_000)
        unanchored_capture = dict(
            file=item["unanchored_policy_file"],
            receipt=parent["policy_receipt"],
            metadata=parent["policy_metadata"],
            score=saved["unanchored_score"],
        )
        candidate_capture = dict(
            file=saved["candidate_file"],
            receipt=saved["candidate_receipt"],
            metadata=saved["candidate_metadata"],
            score=saved["candidate_score"],
        )
        captures = dict(
            unanchored=(root, unanchored_capture),
            whole=(source, whole_capture),
            candidate=(root / OWN / f"path{index:02d}", candidate_capture),
        )
        traces = {
            name: trace(scoring, base, capture)
            for name, (base, capture) in captures.items()
        }
        chips = dict(
            unanchored=saved["unanchored_score"]["metrics"][
                "exact_exploitability_chips"
            ],
            whole=item["published_whole_exploitability_chips"],
            candidate=saved["candidate_score"]["metrics"]["exact_exploitability_chips"],
        )
        streets = [row_identity(scoring.exact, info)["street"] for info in range(8340)]
        street_gains: dict[str, dict[str, float]] = {}
        for name, detail in traces.items():
            contributions = detail["contribution"]
            street_gains[name] = {
                street.lower(): math.fsum(
                    float(value)
                    for value, label in zip(contributions, streets, strict=True)
                    if label == street
                )
                for street in ("TURN", "RIVER")
            }
            if abs(sum(street_gains[name].values()) - chips[name]) > TOLERANCE:
                raise ArithmeticError("turn/river contribution identity failed")
        chosen = next(
            row["selected_decisions"] for row in fixed["cases"] if row["game"] == game
        )
        if len(chosen) != (10, 10, 12, 10)[index]:
            raise ArithmeticError("fixed PR119 decision count changed")
        seen: set[int] = set()
        for row in chosen:
            info = row["exact_info"]
            if info in seen:
                raise ArithmeticError("duplicate fixed decision")
            seen.add(info)
            identity = row_identity(scoring.exact, info)
            if any(
                identity[key] != row[key]
                for key in ("board", "hole", "seat", "street", "legal_actions")
            ):
                raise ArithmeticError("fixed PR119 decision identity changed")
            diagnostics.append(
                dict(
                    game=game,
                    **identity,
                    **{
                        name: observation(
                            detail, info, row["seat"], len(row["legal_actions"])
                        )
                        for name, detail in traces.items()
                    },
                )
            )
        support = saved["suffix_support"]
        candidate_coverage = dict(all=1.0, river=1.0)
        cases.append(
            dict(
                index=index,
                game=game,
                seed=0,
                actual_work=item["actual_work"],
                unanchored_policy_sha256=item["unanchored_policy_sha256"],
                whole_policy_sha256=item["whole_control_policy_sha256"],
                candidate_policy_sha256=saved["candidate_receipt"]["policy_sha256"],
                unanchored_exploitability_chips=chips["unanchored"],
                whole_exploitability_chips=chips["whole"],
                candidate_exploitability_chips=chips["candidate"],
                unanchored_fraction_initial_pot=chips["unanchored"] / 36,
                whole_fraction_initial_pot=chips["whole"] / 36,
                candidate_fraction_initial_pot=chips["candidate"] / 36,
                turn_river_gain_chips=street_gains,
                positive_late_mass_coverage=support,
                candidate_coverage=candidate_coverage,
                zero_rows=saved["zero_rows"],
                information_rows=saved["information_rows"],
                recall_violations=saved["recall_violations"],
                peak_rss_bytes=saved["peak_rss_bytes"],
                elapsed_seconds=saved["elapsed_seconds"],
                independent_error_chips={
                    row["arm"]: row["native"]["maximum_error_chips"] for row in audit
                },
            )
        )
    if len(diagnostics) != 42:
        raise ArithmeticError("all fixed decision rows required")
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
            scope=(
                "four previously inspected dependent known restricted games; "
                "no seed replication or unseen transfer"
            ),
            continuation=(
                "each saved policy has its own opponent, reach and optimized "
                "best-reply continuation"
            ),
            reference_comparison_only=True,
            no_default_promotion=True,
        ),
    )
