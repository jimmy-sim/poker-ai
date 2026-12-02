"""Fixed four-input high-SPR learner scores and exact decision traces."""

import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from dcfr_high_spr_accounting.capture import replay_path as replay_candidate
from dcfr_high_spr_physical_transfer.plan import spot_path
from medium_dry_b8.report import row_identity
from study_dcfr_high_spr_80m import save
from turn_exact_transfer.capture import replay_path as replay_control
from turn_exact_transfer.report import trace

from dcfr_high_spr_80m.gate import (
    NATIVE,
    OWN,
    SOURCE,
    clean_head,
    require_archive,
    source_fingerprint,
)
from dcfr_high_spr_80m.plan import (
    CANDIDATE,
    CONTROL,
    GAMES,
    LABELS,
    context,
    contract,
    paths,
)
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.matrix import MatrixTree

TOLERANCE = 1e-9


def decision(
    cases: list[dict[str, Any]], prior: list[dict[str, Any]]
) -> dict[str, Any]:
    """Apply the new budget rule without changing PR141 transfer acceptance."""
    final = [
        row
        for row in cases
        if row["work_label"] == LABELS[-1]
        and row["readout"]
        == ("average" if row["arm"] == CANDIDATE else "linear_average")
    ]
    previous = [
        row
        for row in prior
        if row["work_label"] == LABELS[0]
        and row["arm"] == CANDIDATE
        and row["readout"] == "average"
    ]
    if len(final) != 2 * len(GAMES) or len(previous) != len(GAMES):
        raise ArithmeticError("eight final and four published 40m policies required")
    by_game: dict[str, dict[str, Any]] = {}
    for game in GAMES:
        pair = [row for row in final if row["game"] == game and row["seed"] == 0]
        old = [row for row in previous if row["game"] == game]
        if (
            len(pair) != 2
            or {row["arm"] for row in pair} != {CONTROL, CANDIDATE}
            or len(old) != 1
        ):
            raise ArithmeticError("fixed 80m pair or published anchor changed")
        control, candidate = (
            next(row for row in pair if row["arm"] == arm)
            for arm in (CONTROL, CANDIDATE)
        )
        value = candidate["exploitability_fraction_initial_pot"]
        old_value = old[0]["exploitability_fraction_initial_pot"]
        absolute = (
            value <= 0.01
            and candidate["whole_coverage"] is not None
            and candidate["whole_coverage"] >= 0.95
            and candidate["recall_violations"] == 0
        )
        by_game[game] = dict(
            published_40m_candidate=old_value,
            fresh_80m_control=control["exploitability_fraction_initial_pot"],
            fresh_80m_candidate=value,
            candidate_80m_minus_published_40m=value - old_value,
            candidate_80m_minus_control_80m=(
                value - control["exploitability_fraction_initial_pot"]
            ),
            candidate_absolute_pass=absolute,
        )
    residual = ("high_dry_oop_b", "high_wet_ip_a")
    positive = (
        all(row["candidate_absolute_pass"] for row in by_game.values())
        and all(
            by_game[game]["candidate_80m_minus_published_40m"] <= -0.0005
            for game in residual
        )
        and all(
            row["candidate_80m_minus_published_40m"] <= 0.0002
            for row in by_game.values()
        )
        and all(
            row["candidate_80m_minus_control_80m"] <= 0.0 for row in by_game.values()
        )
    )
    negative = any(
        not row["candidate_absolute_pass"]
        or row["candidate_80m_minus_published_40m"] > 0.0002
        or row["candidate_80m_minus_control_80m"] > 0.0002
        for row in by_game.values()
    )
    texture = {}
    for name in ("dry", "wet"):
        values = [
            row["candidate_80m_minus_published_40m"]
            for game, row in by_game.items()
            if name in game
        ]
        texture[name] = dict(
            median=median(values), minimum=min(values), maximum=max(values), n=2
        )
    deltas = [row["candidate_80m_minus_published_40m"] for row in by_game.values()]
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        by_game=by_game,
        descriptive_by_texture=texture,
        descriptive_incremental=dict(
            median=median(deltas),
            minimum=min(deltas),
            maximum=max(deltas),
            sum=math.fsum(deltas),
            n=len(deltas),
        ),
    )


def paired(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep all sixteen matched-work/readout contrasts at seed zero."""
    result = []
    for game in GAMES:
        for work in LABELS:
            for readout in ("current", "average"):
                selected = [
                    row
                    for row in cases
                    if row["game"] == game
                    and row["work_label"] == work
                    and row["readout"]
                    == (
                        "linear_average"
                        if row["arm"] == CONTROL and readout == "average"
                        else readout
                    )
                ]
                if (
                    len(selected) != 2
                    or {row["arm"] for row in selected} != {CONTROL, CANDIDATE}
                    or len({row["actual_node_work"] for row in selected}) != 1
                ):
                    raise ArithmeticError("matched charged work pair changed")
                by_arm = {row["arm"]: row for row in selected}
                a, b = (
                    by_arm[arm]["exploitability_fraction_initial_pot"]
                    for arm in (CONTROL, CANDIDATE)
                )
                result.append(
                    dict(
                        game=game,
                        work_label=work,
                        readout=readout,
                        actual_node_work=selected[0]["actual_node_work"],
                        seed=0,
                        control=a,
                        candidate=b,
                        candidate_minus_control=b - a,
                    )
                )
    return result


def timing(record: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Bind the complete eight-path fixed worker grid and resources."""
    if (
        record.get("status") != "completed"
        or record.get("stage") != "study"
        or record.get("assignments")
        != [list(range(0, len(paths()), 2)), list(range(1, len(paths()), 2))]
        or record.get("worker_count") != 2
        or not 0 < record.get("seconds", -1) < 7200
    ):
        raise ArithmeticError("complete capped fixed own grid required")
    rows = [
        item
        for worker in record["workers"]
        for message in worker["messages"]
        if message["kind"] == "done"
        for item in message["summary"]["summaries"]
    ]
    by_index = {row["index"]: row for row in rows}
    if len(rows) != len(paths()) or set(by_index) != set(range(len(paths()))):
        raise ArithmeticError("eight distinct path resource records required")
    for spec in paths():
        row = by_index[spec.index]
        if (
            row["path"] != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or row["repeat"] != 0
            or row["captures"] != 4
            or set(row.get("replay_40m") or ())
            != {
                "current_maximum_probability_error",
                "current_scalar_error_chips",
                ("linear_average" if spec.arm == CONTROL else "average")
                + "_maximum_probability_error",
                ("linear_average" if spec.arm == CONTROL else "average")
                + "_scalar_error_chips",
            }
            or any(value > 1e-9 for value in row["replay_40m"].values())
            or row["final_work"] < LABELS[-1]
            or not 0 < row["whole_path_seconds"]
            or not 0 < row["worker_peak_rss_bytes"] < 1_500_000_000
        ):
            raise ArithmeticError("fixed own path identity/resource changed")
    return by_index


def report(root: Path, output: Path) -> None:
    """Report all thirty-two published own/native cases and fixed decision rows."""
    contract_data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    from dcfr_high_spr_80m.gate import require_admission

    require_admission(root, fingerprint)
    for stage, status in (
        (SOURCE, "source_qualified"),
        (OWN, "own_published"),
        (NATIVE, "native_audited"),
    ):
        require_archive(root, root / stage, status, fingerprint)
    native: dict[str, Any] = json.loads((root / NATIVE / "result.json").read_bytes())
    if (
        native["status"] != "completed"
        or len(native["rows"]) != 32
        or native["maximum_error_chips"] >= TOLERANCE
    ):
        raise ArithmeticError("complete thirty-two-case native audit required")
    audits = {
        (row["path_index"], row["work_label"], row["readout"]): row
        for row in native["rows"]
    }
    if len(audits) != 32:
        raise ArithmeticError("duplicate native case")
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    prior: dict[str, Any] = json.loads(
        (
            root / "results/dcfr-high-spr-physical-transfer/report/report.json"
        ).read_bytes()
    )
    resources = timing(own)
    cases: list[dict[str, Any]] = []
    traced: dict[tuple[int, int, str], dict[str, Any]] = {}
    identities: dict[str, list[dict[str, Any]]] = {}
    for spec in paths():
        scoring = context(root, spec.game)
        folder = root / OWN / "study" / f"path{spec.index:02d}"
        replay = replay_candidate if spec.arm == CANDIDATE else replay_control
        summary = replay(scoring, folder)
        if (
            summary["path"]
            != dict(index=spec.index, game=spec.game, arm=spec.arm, seed=0)
            or summary["labels"] != list(LABELS)
            or len(summary["captures"]) != 4
        ):
            raise ArithmeticError("fixed saved path changed")
        tree = scoring.exact
        if not isinstance(tree, MatrixTree):
            raise ArithmeticError("exact decision tree required")
        if spec.game not in identities:
            identities[spec.game] = [
                row_identity(tree, i) for i in range(len(tree.keys))
            ]
        streets = [row["street"] for row in identities[spec.game]]
        pot = load_spot(spot_path(root, spec.game)).pot
        for capture in summary["captures"]:
            meta = capture["metadata"]
            work, readout = meta["work_label"], meta["readout"]
            allowed = (
                ("current", "average")
                if spec.arm == CANDIDATE
                else ("current", "linear_average")
            )
            if work not in LABELS or readout not in allowed:
                raise ArithmeticError("unregistered work/readout")
            audit = audits[(spec.index, work, readout)]
            if (
                audit["own_policy_sha256"] != capture["receipt"]["policy_sha256"]
                or audit["native"]["maximum_error_chips"] >= TOLERANCE
            ):
                raise ArithmeticError("native scalar/policy mismatch")
            score = capture["score"]["metrics"]["exact_exploitability_chips"]
            support = capture["support"]
            case = dict(
                path_index=spec.index,
                game=spec.game,
                arm=spec.arm,
                seed=0,
                work_label=work,
                readout=readout,
                policy_sha256=capture["receipt"]["policy_sha256"],
                actual_node_work=meta["total_work"],
                overshoot=meta["overshoot"],
                exploitability_chips=score,
                exploitability_fraction_initial_pot=score / pot,
                whole_coverage=None
                if support is None
                else support["whole"]["all"]["uniform_reach_fraction"],
                post_initial_river_coverage=None
                if support is None
                else support["post_warm"]["river"]["uniform_reach_fraction"],
                recall_violations=summary["recall_violations"],
                exact_information_rows=len(tree.keys),
                information_rows=capture["information_rows"],
                table_bytes=2
                * 8
                * capture["information_rows"]
                * capture["padded_width"],
                whole_path_seconds=resources[spec.index]["whole_path_seconds"],
                worker_peak_rss_bytes=resources[spec.index]["worker_peak_rss_bytes"],
                native_maximum_error_chips=audit["native"]["maximum_error_chips"],
                accounting=capture.get("accounting"),
            )
            detail = trace(scoring, folder, capture)
            traced[(spec.index, work, readout)] = detail
            case["turn_row_contributions_chips"] = [
                float(value) if label == "TURN" else 0.0
                for value, label in zip(detail["contribution"], streets, strict=True)
            ]
            case["river_row_contributions_chips"] = [
                float(value) if label == "RIVER" else 0.0
                for value, label in zip(detail["contribution"], streets, strict=True)
            ]
            case["turn_contribution_chips"] = math.fsum(
                case["turn_row_contributions_chips"]
            )
            case["river_contribution_chips"] = math.fsum(
                case["river_row_contributions_chips"]
            )
            if abs(
                case["turn_contribution_chips"]
                + case["river_contribution_chips"]
                - score
            ) > TOLERANCE or any(value < -1e-12 for value in detail["contribution"]):
                raise ArithmeticError("nonnegative additive row accounting failed")
            cases.append(case)
    if len(cases) != 32 or len(traced) != 32:
        raise ArithmeticError("fixed case grid incomplete")
    diagnostics = []
    for game in GAMES:
        identities_for_game = identities[game]
        control_index = next(
            spec.index for spec in paths() if spec.game == game and spec.arm == CONTROL
        )
        candidate_index = control_index + 1
        ranked: dict[str, list[int]] = {}
        selected: set[int] = set()
        old_control = [
            row
            for row in prior["cases"]
            if row["game"] == game
            and row["arm"] == CONTROL
            and row["work_label"] == LABELS[0]
            and row["readout"] == "linear_average"
        ]
        if len(old_control) != 1:
            raise ArithmeticError("published PR141 control ranking anchor missing")
        for street in ("TURN", "RIVER"):
            vector = old_control[0][
                "turn_row_contributions_chips"
                if street == "TURN"
                else "river_row_contributions_chips"
            ]
            ranked[street] = sorted(
                (
                    i
                    for i, identity in enumerate(identities_for_game)
                    if identity["street"] == street
                ),
                key=lambda i: (-float(vector[i]), i),
            )[:3]
            if len(ranked[street]) != 3:
                raise ArithmeticError("fewer than three exact rows on street")
            prior_ranked = sorted(
                (
                    row
                    for row in prior["diagnostics"]
                    if row["game"] == game
                    and row["street"] == street
                    and row["control_final_rank_within_street"] is not None
                ),
                key=lambda row: row["control_final_rank_within_street"],
            )
            if [row["exact_info"] for row in prior_ranked] != ranked[street]:
                raise ArithmeticError("published PR141 control row ranking changed")
            selected.update(ranked[street])
        extra_key = (
            "high_dry_oop_b_turn"
            if game == "high_dry_oop_b"
            else "high_wet_ip_a_river"
            if game == "high_wet_ip_a"
            else None
        )
        if extra_key is not None:
            extra_street = "TURN" if "turn" in extra_key else "RIVER"
            old_candidate = [
                row
                for row in prior["cases"]
                if row["game"] == game
                and row["arm"] == CANDIDATE
                and row["work_label"] == LABELS[0]
                and row["readout"] == "average"
            ]
            if len(old_candidate) != 1:
                raise ArithmeticError(
                    "published PR141 candidate ranking anchor missing"
                )
            vector = old_candidate[0][
                "turn_row_contributions_chips"
                if extra_street == "TURN"
                else "river_row_contributions_chips"
            ]
            expected = sorted(
                (
                    i
                    for i, identity in enumerate(identities_for_game)
                    if identity["street"] == extra_street
                ),
                key=lambda i: (-float(vector[i]), i),
            )[:3]
            if expected != contract_data["metrics"]["candidate_fixed_rows"][extra_key]:
                raise ArithmeticError("published PR141 candidate ranking changed")
            selected.update(expected)
        for info in sorted(selected):
            identity = identities_for_game[info]
            owner = identity["seat"]
            observations = []
            for index in (control_index, candidate_index):
                for work in LABELS:
                    for normalized in ("current", "average"):
                        readout = (
                            "linear_average"
                            if index == control_index and normalized == "average"
                            else normalized
                        )
                        detail = traced[(index, work, readout)]
                        seat = detail["traces"][owner]
                        width = len(identity["legal_actions"])
                        observations.append(
                            dict(
                                arm=paths()[index].arm,
                                seed=0,
                                work_label=work,
                                readout=readout,
                                saved_probabilities=detail["expanded"][
                                    info, :width
                                ].tolist(),
                                counterfactual_reach=float(
                                    seat.counterfactual_mass[info]
                                ),
                                saved_prefix_reach=float(seat.saved_reach_mass[info]),
                                alternative_action_values_chips=seat.conditional_values[
                                    info, :width
                                ].tolist(),
                                additive_contribution_chips=float(
                                    seat.losses[info] / 2
                                ),
                            )
                        )
            diagnostics.append(
                dict(
                    game=game,
                    **identity,
                    control_final_rank_within_street=ranked[identity["street"]].index(
                        info
                    )
                    + 1
                    if info in ranked[identity["street"]]
                    else None,
                    candidate_prior_rank_within_street=(
                        contract_data["metrics"]["candidate_fixed_rows"][
                            extra_key
                        ].index(info)
                        + 1
                        if extra_key is not None
                        and info
                        in contract_data["metrics"]["candidate_fixed_rows"][extra_key]
                        else None
                    ),
                    observations=observations,
                )
            )
    started: dict[str, Any] = json.loads((root / OWN / "started.json").read_bytes())
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "report.json",
        dict(
            status="completed",
            scope=(
                "four already inspected physical inputs on known high-SPR "
                "dry/OOP and wet/IP public templates"
            ),
            protocol="docs/dcfr-high-spr-80m.md",
            head=head,
            source_fingerprint=fingerprint,
            runtime=started["runtime"],
            study_seconds=own["seconds"],
            cases=cases,
            checkpoint_contrasts=paired(cases),
            primary=decision(cases, prior["cases"]),
            diagnostics=diagnostics,
            native_maximum_error_chips=native["maximum_error_chips"],
            uncertainty=(
                "one deterministic path per arm/input; dependent previously "
                "inspected public templates, no seed confidence interval, "
                "population or unseen-template claim"
            ),
            decision_assumptions=(
                "fixed saved opponent and optimized reply continuation; local "
                "values are not causal action swaps or universal poker advice"
            ),
        ),
    )
