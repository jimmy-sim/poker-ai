"""Fixed 40m/80m matched-work scores and candidate-ranked decisions."""

import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from known_turn_standard_dcfr.plan import context
from known_turn_standard_dcfr.report import observation
from medium_dry_b8.report import row_identity
from river_generalization.gate import require_archive
from turn_exact_transfer.report import trace

from known_turn_dcfr_80m.gate import (
    NATIVE,
    OWN,
    clean_head,
    require_own,
    source_fingerprint,
)
from known_turn_dcfr_80m.plan import (
    ACTUAL_WORK,
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    MAX_RSS,
    contract,
    paths,
)
from known_turn_dcfr_80m.study import replay, save
from poker_ai.postflop.matrix import MatrixTree

PRIOR_REPORT = Path("results/known-turn-standard-dcfr/report/report.json")


def resources(record: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Bind the complete capped eight-path, two-worker own study."""
    if (
        record.get("status") != "completed"
        or record.get("stage") != "study"
        or record.get("worker_count") != 2
        or record.get("assignments") != [list(range(0, 8, 2)), list(range(1, 8, 2))]
        or not 0 < record.get("seconds", -1) < 7200
    ):
        raise ArithmeticError("complete capped 80m own grid required")
    rows = [
        row
        for worker in record["workers"]
        for message in worker["messages"]
        if message["kind"] == "done"
        for row in message["summary"]["summaries"]
    ]
    by_index = {row["index"]: row for row in rows}
    if len(rows) != 8 or set(by_index) != set(range(8)):
        raise ArithmeticError("eight resource records required")
    for spec in paths():
        row = by_index[spec.index]
        if (
            row["path"] != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or row["repeat"] != 0
            or row["captures"] != 4
            or row["final_work"] != ACTUAL_WORK[-1]
            or row["replay_40m"] is None
            or not 0 < row["whole_path_seconds"]
            or not 0 < row["worker_peak_rss_bytes"] < MAX_RSS
        ):
            raise ArithmeticError("80m path resource identity changed")
    return by_index


def paired_decision(
    cases: list[dict[str, Any]], prior: dict[str, Any]
) -> dict[str, Any]:
    """Apply the preregistered absolute, incremental, matched and turn gates."""
    old = {
        row["game"]: row
        for row in prior["cases"]
        if row["arm"] == CANDIDATE
        and row["work_label"] == LABELS[0]
        and row["readout"] == "average"
    }
    if len(old) != 4:
        raise ArithmeticError("four published 40m candidate anchors required")
    by_game: dict[str, dict[str, Any]] = {}
    for game in GAMES:
        final = [
            row
            for row in cases
            if row["game"] == game
            and row["work_label"] == LABELS[-1]
            and row["readout"] == "average"
        ]
        if len(final) != 2 or {row["arm"] for row in final} != {CONTROL, CANDIDATE}:
            raise ArithmeticError("matched 80m average pair missing")
        by_arm = {row["arm"]: row for row in final}
        control, candidate = by_arm[CONTROL], by_arm[CANDIDATE]
        incremental = (
            candidate["exploitability_fraction_initial_pot"]
            - old[game]["exploitability_fraction_initial_pot"]
        )
        matched = (
            candidate["exploitability_fraction_initial_pot"]
            - control["exploitability_fraction_initial_pot"]
        )
        turn = (
            candidate["turn_contribution_chips"] - old[game]["turn_contribution_chips"]
        )
        absolute = (
            candidate["exploitability_fraction_initial_pot"] <= 0.01
            and candidate["exploitability_fraction_initial_pot"] <= 0.025
            and candidate["whole_coverage"] is not None
            and candidate["whole_coverage"] >= 0.95
            and candidate["recall_violations"] == 0
        )
        by_game[game] = dict(
            published_40m_candidate_fraction=old[game][
                "exploitability_fraction_initial_pot"
            ],
            candidate_80m_fraction=candidate["exploitability_fraction_initial_pot"],
            signed_80m_fraction=control["exploitability_fraction_initial_pot"],
            incremental_delta_fraction=incremental,
            matched_delta_fraction=matched,
            published_40m_turn_chips=old[game]["turn_contribution_chips"],
            candidate_80m_turn_chips=candidate["turn_contribution_chips"],
            turn_delta_chips=turn,
            candidate_absolute_pass=absolute,
        )

    def qualified(field: str, limit: float) -> bool:
        improved = [game for game in GAMES if by_game[game][field] <= limit]
        return (
            len(improved) >= 3
            and any("dry" in g for g in improved)
            and any("wet" in g for g in improved)
        )

    positive = (
        all(row["candidate_absolute_pass"] for row in by_game.values())
        and qualified("incremental_delta_fraction", -0.001)
        and qualified("matched_delta_fraction", -0.001)
        and qualified("turn_delta_chips", -0.005)
        and all(row["incremental_delta_fraction"] <= 0.001 for row in by_game.values())
        and all(row["matched_delta_fraction"] <= 0.001 for row in by_game.values())
        and all(row["turn_delta_chips"] <= 0.005 for row in by_game.values())
    )
    negative = any(
        not row["candidate_absolute_pass"]
        or row["incremental_delta_fraction"] > 0.001
        or row["matched_delta_fraction"] > 0.001
        or row["turn_delta_chips"] > 0.005
        for row in by_game.values()
    )
    if positive and negative:
        raise ArithmeticError("inconsistent frozen decision rule")
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        by_game=by_game,
        candidate_80m_median_fraction=median(
            row["candidate_80m_fraction"] for row in by_game.values()
        ),
        incremental_median_delta_fraction=median(
            row["incremental_delta_fraction"] for row in by_game.values()
        ),
        matched_median_delta_fraction=median(
            row["matched_delta_fraction"] for row in by_game.values()
        ),
    )


def report(root: Path, output: Path) -> None:
    """Read only published own/native bytes and all fixed rows once."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / NATIVE, "native_audited", fingerprint)
    native: dict[str, Any] = json.loads((root / NATIVE / "result.json").read_bytes())
    if (
        native["status"] != "completed"
        or len(native["rows"]) != 32
        or native["maximum_error_chips"] >= 1e-9
    ):
        raise ArithmeticError("complete 32-case strict scalar audit required")
    audits = {
        (row["path_index"], row["work_label"], row["readout"]): row
        for row in native["rows"]
    }
    if len(audits) != 32:
        raise ArithmeticError("duplicate independent scalar case")
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    timing = resources(own)
    prior: dict[str, Any] = json.loads((root / PRIOR_REPORT).read_bytes())
    cases: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    for spec in paths():
        scoring = context(root, spec.game)
        exact = scoring.exact
        if not isinstance(exact, MatrixTree) or len(exact.keys) != 8340:
            raise ArithmeticError("fixed exact tree changed")
        folder = root / OWN / "study" / f"path{spec.index:02d}"
        summary = replay(scoring, spec, folder)
        if (
            summary["path"]
            != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or summary["labels"] != list(LABELS)
            or len(summary["captures"]) != 4
        ):
            raise ArithmeticError("fixed saved 80m path changed")
        fixed = data["metrics"]["fixed_decision_rows"][spec.game]
        infos = fixed["turn"] + fixed["river"]
        if len(infos) != 10 or len(set(infos)) != 10:
            raise ArithmeticError("fixed 40m candidate-ranked rows changed")
        selected = {
            info: dict(game=spec.game, **row_identity(exact, info), observations=[])
            for info in infos
        }
        streets = [row_identity(exact, info)["street"] for info in range(8340)]
        for saved in summary["captures"]:
            meta = saved["metadata"]
            label, readout = meta["work_label"], meta["readout"]
            normalized = "average" if readout == "linear_average" else readout
            if label not in LABELS or normalized not in ("current", "average"):
                raise ArithmeticError("unregistered 80m policy capture")
            audit = audits[(spec.index, label, readout)]
            if (
                audit["own_policy_sha256"] != saved["receipt"]["policy_sha256"]
                or audit["native"]["maximum_error_chips"] >= 1e-9
            ):
                raise ArithmeticError("native case/policy mismatch")
            detail = trace(scoring, folder, saved)
            contributions = detail["contribution"]
            chips = saved["score"]["metrics"]["exact_exploitability_chips"]
            turn = math.fsum(
                float(value)
                for value, street in zip(contributions, streets, strict=True)
                if street == "TURN"
            )
            river = math.fsum(
                float(value)
                for value, street in zip(contributions, streets, strict=True)
                if street == "RIVER"
            )
            if abs(turn + river - chips) > 1e-9 or min(contributions) < -1e-12:
                raise ArithmeticError("80m exact row accounting failed")
            support = saved["support"]
            cases.append(
                dict(
                    path_index=spec.index,
                    game=spec.game,
                    arm=spec.arm,
                    seed=0,
                    work_label=label,
                    readout=normalized,
                    policy_sha256=saved["receipt"]["policy_sha256"],
                    actual_node_work=meta["total_work"],
                    overshoot=meta["overshoot"],
                    exploitability_chips=chips,
                    exploitability_fraction_initial_pot=chips / 36,
                    whole_coverage=None
                    if support is None
                    else support["whole"]["all"]["uniform_reach_fraction"],
                    post_initial_river_coverage=None
                    if support is None
                    else support["post_warm"]["river"]["uniform_reach_fraction"],
                    recall_violations=summary["recall_violations"],
                    information_rows=saved["information_rows"],
                    table_bytes=2
                    * 8
                    * saved["information_rows"]
                    * saved["padded_width"],
                    whole_path_seconds=timing[spec.index]["whole_path_seconds"],
                    worker_peak_rss_bytes=timing[spec.index]["worker_peak_rss_bytes"],
                    native_maximum_error_chips=audit["native"]["maximum_error_chips"],
                    turn_contribution_chips=turn,
                    river_contribution_chips=river,
                    row_contributions_chips=contributions.tolist(),
                )
            )
            if normalized == "average":
                for info in infos:
                    identity = selected[info]
                    identity["observations"].append(
                        dict(
                            arm=spec.arm,
                            seed=0,
                            work_label=label,
                            readout="average",
                            **observation(
                                detail,
                                info,
                                identity["seat"],
                                len(identity["legal_actions"]),
                            ),
                        )
                    )
        diagnostics.extend(selected[info] for info in infos)
    if len(cases) != 32 or len(diagnostics) != 80:
        raise ArithmeticError("fixed scalar or row grid incomplete")
    by_row: dict[tuple[str, int], dict[str, Any]] = {}
    for item in diagnostics:
        key = item["game"], item["exact_info"]
        if key not in by_row:
            by_row[key] = item
        else:
            prior_identity = by_row[key]
            for field in ("board", "hole", "seat", "street", "legal_actions"):
                if prior_identity[field] != item[field]:
                    raise ArithmeticError("fixed row identity differs by arm")
            prior_identity["observations"].extend(item["observations"])
    if len(by_row) != 40 or any(
        len(item["observations"]) != 4 for item in by_row.values()
    ):
        raise ArithmeticError("fixed four-observation row grid incomplete")
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "report.json",
        dict(
            status="completed",
            scope="four dependent already inspected medium OOP games",
            protocol="docs/known-turn-dcfr-80m.md",
            head=head,
            source_fingerprint=fingerprint,
            study_seconds=own["seconds"],
            cases=cases,
            primary=paired_decision(cases, prior),
            diagnostics=list(by_row.values()),
            native_maximum_error_chips=native["maximum_error_chips"],
            uncertainty=(
                "deterministic paths on dependent known games; "
                "no seed interval or unseen transfer"
            ),
            decision_assumptions=(
                "each saved policy has its own opponent and optimized reply "
                "continuation; not causal action swaps or universal advice"
            ),
        ),
    )
