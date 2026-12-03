"""Fixed whole-score and decision readouts for two known gamma-one games."""

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
from medium_dry_b8.report import row_identity
from pr145_saved_decision_diagnosis import verify_members
from pr147_saved_checkpoint_persistence import TARGETS
from study_high_spr_dcfr_linear_average import rss_bytes, save
from turn_exact_transfer.report import trace

from high_spr_dcfr_linear_average.capture import replay_path
from high_spr_dcfr_linear_average.gate import (
    NATIVE,
    OWN,
    clean_head,
    require_archive,
    source_fingerprint,
)
from high_spr_dcfr_linear_average.plan import (
    ARM,
    GAMES,
    LABELS,
    MAX_RSS,
    context,
    require_control_archive,
)
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.river_study import Deadline

TOLERANCE = 1e-9
POT_CHIPS = 4.0


def decision(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify only the frozen two-known-case development criterion."""
    if len(cases) != 16:
        raise ArithmeticError("complete sixteen-case score grid required")
    keyed = {
        (row["game"], row["arm"], row["work_label"], row["readout"]): row
        for row in cases
    }
    expected = {
        (game, arm, work, readout)
        for game in GAMES
        for arm in ("gamma2_control", ARM)
        for work in LABELS
        for readout in ("current", "average")
    }
    if len(keyed) != 16 or set(keyed) != expected:
        raise ArithmeticError("fixed gamma-one case grid changed")
    pairs: dict[str, dict[str, Any]] = {}
    for game in GAMES:
        control = keyed[(game, "gamma2_control", 80_000_000, "average")]
        candidate = keyed[(game, ARM, 80_000_000, "average")]
        a = control["exploitability_chips"] / POT_CHIPS
        b = candidate["exploitability_chips"] / POT_CHIPS
        delta = b - a
        absolute = (
            b <= 0.01
            and candidate["whole_coverage"] is not None
            and candidate["whole_coverage"] >= 0.95
            and candidate["recall_violations"] == 0
        )
        pairs[game] = dict(
            control_pot_fraction=a,
            candidate_pot_fraction=b,
            candidate_minus_control_pots=delta,
            relative_reduction=(a - b) / a if a > 0 else None,
            candidate_absolute_pass=absolute,
        )
    values = list(pairs.values())
    positive = all(
        row["candidate_absolute_pass"]
        and row["candidate_minus_control_pots"] <= -0.00005
        and row["relative_reduction"] is not None
        and row["relative_reduction"] >= 0.10
        for row in values
    )
    negative = any(
        not row["candidate_absolute_pass"]
        or row["candidate_minus_control_pots"] > 0.00005
        for row in values
    )
    differences = [row["candidate_minus_control_pots"] for row in values]
    return dict(
        classification="positive"
        if positive
        else "negative"
        if negative
        else "inconclusive",
        known_development_only=True,
        by_game=pairs,
        paired_range_pots=[min(differences), max(differences)],
        worst_candidate_minus_control_pots=max(differences),
        independent_seed_interval=None,
    )


def _observe(detail: dict[str, Any], identity: dict[str, Any]) -> dict[str, Any]:
    info = identity["exact_info"]
    seat = detail["traces"][identity["seat"]]
    actions = len(identity["legal_actions"])
    return dict(
        saved_probabilities=detail["expanded"][info, :actions].tolist(),
        counterfactual_reach=float(seat.counterfactual_mass[info]),
        saved_prefix_reach=float(seat.saved_reach_mass[info]),
        alternative_action_values_chips=seat.conditional_values[
            info, :actions
        ].tolist(),
        additive_contribution_chips=float(seat.losses[info] / 2),
    )


def _case(
    root: Path,
    game: str,
    arm: str,
    folder: Path,
    capture: dict[str, Any],
    prior: dict[str, Any] | None,
) -> dict[str, Any]:
    scoring = context(root, game)
    detail = trace(scoring, folder, capture)
    tree = scoring.exact
    if not isinstance(tree, MatrixTree):
        raise ArithmeticError("fixed exact finite decision tree required")
    first = np.unique(scoring.exact_to_partition, return_index=True)[1]
    river = (scoring.river_masks[0] | scoring.river_masks[1])[first]
    contribution = detail["contribution"]
    turn = np.where(river, 0.0, contribution)
    river_values = np.where(river, contribution, 0.0)
    chips = float(capture["score"]["metrics"]["exact_exploitability_chips"])
    error = max(
        abs(math.fsum(float(value) for value in contribution) - chips),
        abs(
            math.fsum(float(value) for value in turn)
            + math.fsum(float(value) for value in river_values)
            - chips
        ),
    )
    if error >= TOLERANCE or float(np.min(contribution)) < -1e-12:
        raise ArithmeticError("full gamma-one exact-row additive accounting failed")
    if prior is not None and (
        prior["policy_sha256"] != capture["receipt"]["policy_sha256"]
        or abs(prior["exploitability_chips"] - chips) >= TOLERANCE
        or any(
            abs(a - b) >= TOLERANCE
            for old, now in (
                (prior["turn_row_contributions_chips"], turn),
                (prior["river_row_contributions_chips"], river_values),
            )
            for a, b in zip(old, now, strict=True)
        )
    ):
        raise ArithmeticError("published control scalar or exact-row vector changed")
    street, indices = TARGETS[game]
    selected = []
    for rank, info in enumerate(indices, 1):
        identity = row_identity(tree, info)
        if identity["street"] != street or identity["exact_info"] != info:
            raise ArithmeticError("fixed decision identity changed")
        selected.append(dict(rank=rank, **identity, **_observe(detail, identity)))
    support = capture["support"]
    return dict(
        game=game,
        arm=arm,
        seed=0,
        work_label=capture["metadata"]["work_label"],
        readout=capture["metadata"]["readout"],
        actual_node_work=capture["metadata"]["total_work"],
        policy_sha256=capture["receipt"]["policy_sha256"],
        exploitability_chips=chips,
        exploitability_fraction_initial_pot=chips / POT_CHIPS,
        turn_contribution_chips=float(math.fsum(float(value) for value in turn)),
        river_contribution_chips=float(
            math.fsum(float(value) for value in river_values)
        ),
        turn_row_contributions_chips=turn.tolist(),
        river_row_contributions_chips=river_values.tolist(),
        maximum_reconciliation_error_chips=error,
        whole_coverage=None
        if support is None
        else support["whole"]["all"]["uniform_reach_fraction"],
        post_initial_river_coverage=None
        if support is None
        else support["whole"]["river"]["uniform_reach_fraction"],
        information_rows=len(scoring.partition.keys),
        policy_bytes=(folder / capture["file"]).stat().st_size,
        recall_violations=0,
        fixed_rows=selected,
        fixed_group_chips=math.fsum(
            row["additive_contribution_chips"]
            for row in (selected[:26] if game == GAMES[1] else selected[:1])
        ),
    )


def report(root: Path, output: Path) -> None:
    """Reconcile all saved own/control policies after the independent audit."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / OWN, "own_published", fingerprint)
    require_archive(root, root / NATIVE, "native_audited", fingerprint)
    control_rows = require_control_archive(root)
    parent = root / "results/pr147-saved-checkpoint-persistence/raw"
    if verify_members(parent)["status"] != "completed_read_only":
        raise ArithmeticError("published fixed decision trace changed")
    parent_raw = json.loads((parent / "raw-trace.json").read_bytes())
    parent_cases = {
        (row["game"], row["work_label"], row["readout"]): row
        for row in parent_raw["cases"]
        if row["arm"] == "historical_dcfr_isolated_accounting_candidate"
        and row["game"] in GAMES
    }
    if len(parent_cases) != 8:
        raise ArithmeticError("eight published gamma-two trace cases missing")
    native = json.loads((root / NATIVE / "result.json").read_bytes())
    audits = {
        (row["game"], row["work_label"], row["readout"]): row for row in native["rows"]
    }
    if native["status"] != "completed" or len(audits) != 8:
        raise ArithmeticError("eight independent candidate scalars missing")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    deadline = Deadline(780)
    cases: list[dict[str, Any]] = []
    try:
        for game in GAMES:
            deadline.check()
            control_folder = (
                root
                / "results/dcfr-high-spr-80m-new-physical/own/study"
                / ("path01" if game == GAMES[0] else "path07")
            )
            control_summary = json.loads((control_folder / "summary.json").read_bytes())
            candidate_folder = (
                root / OWN / "study" / ("path00" if game == GAMES[0] else "path01")
            )
            candidate_summary = replay_path(context(root, game), candidate_folder)
            for work in LABELS:
                for readout in ("current", "average"):
                    deadline.check()
                    controls = [
                        row
                        for row in control_summary["captures"]
                        if row["metadata"]["work_label"] == work
                        and row["metadata"]["readout"] == readout
                    ]
                    candidates = [
                        row
                        for row in candidate_summary["captures"]
                        if row["metadata"]["work_label"] == work
                        and row["metadata"]["readout"] == readout
                    ]
                    if len(controls) != 1 or len(candidates) != 1:
                        raise ArithmeticError("fixed paired capture missing")
                    control = _case(
                        root,
                        game,
                        "gamma2_control",
                        control_folder,
                        controls[0],
                        control_rows[(game, work, readout)],
                    )
                    previous = parent_cases[(game, work, readout)]
                    if (
                        control["policy_sha256"] != previous["policy_sha256"]
                        or abs(
                            control["fixed_group_chips"] - previous["fixed_group_chips"]
                        )
                        >= TOLERANCE
                        or any(
                            any(
                                now[key] != old[key]
                                for key in (
                                    "exact_info",
                                    "seat",
                                    "street",
                                    "hole",
                                    "board",
                                    "pot_chips",
                                    "legal_actions",
                                )
                            )
                            for now, old in zip(
                                control["fixed_rows"], previous["rows"], strict=True
                            )
                        )
                    ):
                        raise ArithmeticError("published fixed control trace changed")
                    candidate = _case(
                        root, game, ARM, candidate_folder, candidates[0], None
                    )
                    audit = audits[(game, work, readout)]
                    if (
                        candidate["policy_sha256"] != audit["own_policy_sha256"]
                        or audit["native"]["maximum_error_chips"] >= TOLERANCE
                    ):
                        raise ArithmeticError("candidate independent audit mismatch")
                    cases.extend((control, candidate))
                    if rss_bytes() >= MAX_RSS:
                        raise MemoryError("strict gamma-one report RSS cap reached")
        if len(cases) != 16:
            raise ArithmeticError("complete gamma-one paired report grid missing")
        deadline.check()
        classification = decision(cases)
        save(
            output / "result.json",
            dict(
                status="completed",
                head=head,
                source_fingerprint=fingerprint,
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                assumptions=(
                    "Each snapshot fixes its own saved opponent and optimized "
                    "best-reply continuation; local values are descriptive, "
                    "not causal action swaps or universal poker advice."
                ),
                cases=cases,
                decision=classification,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                completed_cases=len(cases),
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
