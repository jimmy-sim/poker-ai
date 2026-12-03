"""Read-only fixed-row comparison of sixteen authenticated saved policies.

Each row's additive chips use that snapshot's own saved opponent and an
optimized best-reply continuation. Contrasts are descriptive, not causal swaps.
"""

import argparse
import gzip
import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m_new_physical.plan import CANDIDATE, CONTROL, context, paths
from dcfr_high_spr_accounting.capture import replay_path as replay_candidate
from medium_dry_b8.report import row_identity
from pr145_saved_decision_diagnosis import verify_members
from pr146_candidate_ranked_trace import authenticate as authenticate_parent
from pr146_candidate_ranked_trace import reconcile
from turn_exact_transfer.capture import replay_path as replay_control
from turn_exact_transfer.report import trace

from poker_ai.postflop.matrix import MatrixTree

PLAN_HEAD = "469d468303f64dca3eb7cfbf85f8ab30875bb12f"
PARENT_HEAD = "e2abde92e4b5010aecd865001ab23a5901f10a08"
RAW_PARENT = Path("results/pr146-candidate-ranked-trace/raw")
FINAL_PARENT = Path("results/pr146-candidate-ranked-trace/final-checks")
REPORT = Path("results/pr144-report-recovery/report/raw-report.json.gz")
OWN = Path("results/dcfr-high-spr-80m-new-physical/own")
FIRST_SOURCE_RECEIPT = Path("results/pr147-saved-checkpoint-persistence/source-checks")
FAILED_TRACE = Path("results/pr147-saved-checkpoint-persistence/failed-trace")
SOURCE_RECEIPT = Path(
    "results/pr147-saved-checkpoint-persistence/corrected-source-checks"
)
PINS = {
    FIRST_SOURCE_RECEIPT / "manifest.json": (
        "a50291f7b1a187de158f52d2242e48ae4f8d7b1fe3e9f4d8c66bb4bc4bffe6ab"
    ),
    FAILED_TRACE / "manifest.json": (
        "2696680627aae8a5b15cb9652eb9b827804c70a084df206891f44f78d3dc2368"
    ),
    RAW_PARENT / "manifest.json": (
        "b15c518dd99015b80a3d804341ddbd6c8f21ba197f0e80eea36171766f138703"
    ),
    RAW_PARENT / "raw-trace.json": (
        "e7a7285fbfc2556c4efd1bdc0121d1e4be5f2d5418eaa306ff8addfc66813183"
    ),
    FINAL_PARENT / "manifest.json": (
        "37a8a07f1bfcd3d6f5fa0f57cc31fadf3ee83094eee4be30f6fda06ef6625501"
    ),
    REPORT: "379c35442ea0274c628ae04cbabbe3df039026dded10807e060950ce9d3ddcc3",
    OWN / "manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544"
    ),
    Path("uv.lock"): (
        "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"
    ),
}
TARGETS = {
    "high_dry_oop_a": ("TURN", (71, 0, 6730)),
    "high_wet_ip_b": (
        "RIVER",
        (
            2,
            71,
            131,
            191,
            491,
            551,
            611,
            671,
            731,
            791,
            851,
            911,
            971,
            1331,
            1391,
            1451,
            1511,
            1571,
            1631,
            1691,
            1751,
            2051,
            2111,
            2291,
            2351,
            2411,
            3165,
            3195,
            3795,
            3825,
            5420,
            4035,
        ),
    ),
}
LABELS = (40_000_000, 80_000_000)
TOLERANCE = 1e-9


def sha256(raw: bytes) -> str:
    """Hash exact evidence bytes."""
    return hashlib.sha256(raw).hexdigest()


def authenticate(root: Path) -> str:
    """Require published ancestry, complete parents and exact qualified source."""
    head = authenticate_parent(root)
    for ancestor in (PLAN_HEAD, PARENT_HEAD):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, head],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("published checkpoint ancestry missing")
    plan = Path("docs/pr147-saved-checkpoint-persistence.md")
    if (root / plan).read_bytes() != subprocess.check_output(
        ["git", "show", f"{PLAN_HEAD}:{plan.as_posix()}"], cwd=root
    ):
        raise ArithmeticError("prospective checkpoint protocol changed")
    for relative, expected in PINS.items():
        if sha256((root / relative).read_bytes()) != expected:
            raise ArithmeticError(f"checkpoint pin changed: {relative}")
    if (
        verify_members(root / RAW_PARENT)["status"] != "completed_read_only"
        or verify_members(root / FINAL_PARENT)["status"] != "final_qualified"
        or verify_members(root / FIRST_SOURCE_RECEIPT)["status"] != "source_qualified"
        or verify_members(root / FAILED_TRACE)["status"] != "failed_before_policy_trace"
    ):
        raise ArithmeticError(
            "published diagnosis or failed correction evidence incomplete"
        )
    receipt = verify_members(root / SOURCE_RECEIPT)
    script = Path("scripts/pr147_saved_checkpoint_persistence.py")
    test = Path("tests/test_pr147_saved_checkpoint_persistence.py")
    source_commit = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", script.as_posix(), test.as_posix()],
        cwd=root,
        text=True,
    ).strip()
    if (
        receipt["status"] != "source_qualified"
        or receipt["source_commit"] != source_commit
        or receipt["script_sha256"] != sha256((root / script).read_bytes())
        or receipt["test_sha256"] != sha256((root / test).read_bytes())
    ):
        raise ArithmeticError("checkpoint reader source qualification missing")
    return head


def fixed_rows(raw: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Require exactly the thirty-five published IDs and card identities."""
    inputs = raw["inputs"]
    if len(inputs) != 2 or {row["game"] for row in inputs} != set(TARGETS):
        raise ArithmeticError("fixed parent input grid changed")
    result: dict[str, list[dict[str, Any]]] = {}
    for spot in inputs:
        game = spot["game"]
        street, indices = TARGETS[game]
        rows: list[dict[str, Any]] = spot["rows"]
        if (
            spot["street"] != street
            or tuple(spot["selected_indices"]) != indices
            or len(rows) != len(indices)
            or any(
                row["rank"] != rank or row["exact_info"] != info
                for rank, (row, info) in enumerate(zip(rows, indices, strict=True), 1)
            )
        ):
            raise ArithmeticError("fixed parent row selection changed")
        if game == "high_wet_ip_b" and (
            any(row["hole"] != ["8c", "8d"] for row in rows[:26])
            or any(row["hole"] == ["8c", "8d"] for row in rows[26:])
        ):
            raise ArithmeticError("fixed wet subgroup changed")
        result[game] = rows
    return result


def grid(
    cases: list[dict[str, Any]],
) -> dict[tuple[str, str, int, str], dict[str, Any]]:
    """Require the complete published 32-case report before taking 16 cases."""
    expected = {
        (game, arm, work, "current" if current else average)
        for game in (
            "high_dry_oop_a",
            "high_wet_ip_a",
            "high_dry_oop_b",
            "high_wet_ip_b",
        )
        for arm, average in ((CONTROL, "linear_average"), (CANDIDATE, "average"))
        for work in LABELS
        for current in (True, False)
    }
    result = {
        (row["game"], row["arm"], row["work_label"], row["readout"]): row
        for row in cases
    }
    if len(cases) != 32 or len(result) != 32 or set(result) != expected:
        raise ArithmeticError("published 32-case saved grid changed")
    return {key: value for key, value in result.items() if key[0] in TARGETS}


def ratio(later: float, earlier: float) -> float | None:
    """Undefined when the prior additive chips do not exceed one picoclip."""
    return later / earlier if earlier > 1e-12 else None


def persistence(later: float, earlier: float) -> bool:
    """Apply only the prospective descriptive fixed-group threshold."""
    return bool(
        later > 1e-6 and ratio(later, earlier) is not None and later >= earlier / 2
    )


def require_identity(actual: dict[str, Any], prior: dict[str, Any]) -> None:
    """Reject changed cards, seat, action menu or physical decision index."""
    if any(
        name not in actual or name not in prior or actual[name] != prior[name]
        for name in (
            "exact_info",
            "street",
            "seat",
            "hole",
            "board",
            "pot_chips",
            "legal_actions",
        )
    ):
        raise ArithmeticError("fixed saved decision identity changed")


def require_capture(capture: dict[str, Any], saved: dict[str, Any]) -> float:
    """Bind one snapshot to its previously published policy and native scalar."""
    chips = float(capture["score"]["metrics"]["exact_exploitability_chips"])
    if (
        capture["receipt"]["policy_sha256"] != saved["policy_sha256"]
        or abs(chips - saved["exploitability_chips"]) >= TOLERANCE
        or saved["native_maximum_error_chips"] >= TOLERANCE
    ):
        raise ArithmeticError("saved policy or independent scalar changed")
    return chips


def observe(detail: dict[str, Any], identity: dict[str, Any]) -> dict[str, Any]:
    """Read one exact row under this snapshot's own opponent and reply."""
    info = int(identity["exact_info"])
    seat = detail["traces"][identity["seat"]]
    count = len(identity["legal_actions"])
    return {
        "saved_probabilities": detail["expanded"][info, :count].tolist(),
        "counterfactual_reach": float(seat.counterfactual_mass[info]),
        "saved_prefix_reach": float(seat.saved_reach_mass[info]),
        "alternative_action_values_chips": seat.conditional_values[
            info, :count
        ].tolist(),
        "additive_contribution_chips": float(seat.losses[info] / 2),
    }


def comparisons(cases: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Prescribed fixed-group contrasts; preserve all arms and readouts."""
    by_key = {
        (row["game"], row["arm"], row["work_label"], row["readout"]): row
        for row in cases
    }
    if len(cases) != 16 or len(by_key) != 16:
        raise ArithmeticError("sixteen fixed cases required for contrasts")
    across_work = []
    current_average = []
    paired = []
    for game in TARGETS:
        for arm in (CONTROL, CANDIDATE):
            average = "linear_average" if arm == CONTROL else "average"
            first = by_key[(game, arm, LABELS[0], average)]
            last = by_key[(game, arm, LABELS[1], average)]
            a, b = first["fixed_group_chips"], last["fixed_group_chips"]
            across_work.append(
                dict(
                    game=game,
                    arm=arm,
                    group_40m_chips=a,
                    group_80m_chips=b,
                    group_change_chips=b - a,
                    group_80m_over_40m=ratio(b, a),
                    descriptively_persistent=persistence(b, a),
                    whole_40m_chips=first["exploitability_chips"],
                    whole_80m_chips=last["exploitability_chips"],
                )
            )
            for work in LABELS:
                current = by_key[(game, arm, work, "current")]
                avg = by_key[(game, arm, work, average)]
                current_average.append(
                    dict(
                        game=game,
                        arm=arm,
                        work_label=work,
                        current_group_chips=current["fixed_group_chips"],
                        average_group_chips=avg["fixed_group_chips"],
                        current_minus_average_group_chips=(
                            current["fixed_group_chips"] - avg["fixed_group_chips"]
                        ),
                        current_whole_chips=current["exploitability_chips"],
                        average_whole_chips=avg["exploitability_chips"],
                    )
                )
        for work in LABELS:
            for readout_kind in ("current", "average"):
                control = by_key[
                    (
                        game,
                        CONTROL,
                        work,
                        "current" if readout_kind == "current" else "linear_average",
                    )
                ]
                candidate = by_key[(game, CANDIDATE, work, readout_kind)]
                paired.append(
                    dict(
                        game=game,
                        work_label=work,
                        readout_kind=readout_kind,
                        control_group_chips=control["fixed_group_chips"],
                        candidate_group_chips=candidate["fixed_group_chips"],
                        candidate_minus_control_group_chips=(
                            candidate["fixed_group_chips"]
                            - control["fixed_group_chips"]
                        ),
                        control_whole_chips=control["exploitability_chips"],
                        candidate_whole_chips=candidate["exploitability_chips"],
                    )
                )
    return dict(across_work=across_work, current_average=current_average, paired=paired)


def analyze(root: Path) -> dict[str, Any]:
    """Trace exactly sixteen saved captures and all fixed rows once."""
    head = authenticate(root)
    parent: dict[str, Any] = json.loads(
        (root / RAW_PARENT / "raw-trace.json").read_bytes()
    )
    selected = fixed_rows(parent)
    published: dict[str, Any] = json.loads(
        gzip.decompress((root / REPORT).read_bytes())
    )
    if published["status"] != "completed":
        raise ArithmeticError("published source report incomplete")
    cases = grid(published["cases"])
    output: list[dict[str, Any]] = []
    for game in TARGETS:
        scoring = context(root, game)
        tree = scoring.exact
        if not isinstance(tree, MatrixTree):
            raise ArithmeticError("exact saved game required")
        identities = []
        for prior in selected[game]:
            identity = row_identity(tree, prior["exact_info"])
            require_identity(identity, prior)
            identities.append(identity)
        street = TARGETS[game][0]
        for arm in (CONTROL, CANDIDATE):
            spec = next(p for p in paths() if p.game == game and p.arm == arm)
            folder = root / OWN / "raw" / "study" / f"path{spec.index:02d}"
            summary = (replay_control if arm == CONTROL else replay_candidate)(
                scoring, folder
            )
            average = "linear_average" if arm == CONTROL else "average"
            expected = {
                (work, readout) for work in LABELS for readout in ("current", average)
            }
            captures = {
                (row["metadata"]["work_label"], row["metadata"]["readout"]): row
                for row in summary["captures"]
            }
            if (
                summary["path"] != dict(index=spec.index, game=game, arm=arm, seed=0)
                or summary["labels"] != list(LABELS)
                or len(summary["captures"]) != 4
                or set(captures) != expected
            ):
                raise ArithmeticError("saved path or capture grid changed")
            for work in LABELS:
                for readout in ("current", average):
                    capture = captures[(work, readout)]
                    saved = cases[(game, arm, work, readout)]
                    chips = require_capture(capture, saved)
                    detail = trace(scoring, folder, capture)
                    computed = [float(value) for value in detail["contribution"]]
                    error = reconcile(saved, computed, street)
                    vector = saved[
                        "turn_row_contributions_chips"
                        if street == "TURN"
                        else "river_row_contributions_chips"
                    ]
                    rows = []
                    for prior, identity in zip(selected[game], identities, strict=True):
                        observation = observe(detail, identity)
                        info = identity["exact_info"]
                        if (
                            abs(
                                observation["additive_contribution_chips"]
                                - vector[info]
                            )
                            >= TOLERANCE
                        ):
                            raise ArithmeticError("fixed row contribution changed")
                        rows.append(dict(rank=prior["rank"], **identity, **observation))
                    selected_chips = math.fsum(
                        row["additive_contribution_chips"] for row in rows
                    )
                    group_chips = (
                        math.fsum(
                            row["additive_contribution_chips"] for row in rows[:26]
                        )
                        if game == "high_wet_ip_b"
                        else rows[0]["additive_contribution_chips"]
                    )
                    street_chips = float(saved[f"{street.lower()}_contribution_chips"])
                    output.append(
                        dict(
                            game=game,
                            arm=arm,
                            seed=0,
                            work_label=work,
                            readout=readout,
                            policy_sha256=saved["policy_sha256"],
                            exploitability_chips=chips,
                            exploitability_fraction_initial_pot=chips / 4,
                            target_street=street,
                            target_street_chips=street_chips,
                            selected_chips=selected_chips,
                            selected_fraction_of_street=ratio(
                                selected_chips, street_chips
                            ),
                            selected_fraction_of_whole=ratio(selected_chips, chips),
                            fixed_group_chips=group_chips,
                            maximum_reconciliation_error_chips=error,
                            rows=rows,
                        )
                    )
    if len(output) != 16:
        raise ArithmeticError("complete fixed sixteen-trace output required")
    return {
        "status": "completed_read_only",
        "head": head,
        "plan": PLAN_HEAD,
        "source_report_sha256": PINS[REPORT],
        "parent_raw_sha256": PINS[RAW_PARENT / "raw-trace.json"],
        "assumptions": (
            "Each snapshot fixes its own saved opponent and optimized best "
            "reply; local values are descriptive, not causal swaps."
        ),
        "cases": output,
        "comparisons": comparisons(output),
    }


def main() -> None:
    """Write one complete raw result to an unused persistent path."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output: Path = args.output.resolve()
    if output.exists():
        raise FileExistsError("retain existing checkpoint output")
    result = analyze(args.root.resolve())
    output.write_text(
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
