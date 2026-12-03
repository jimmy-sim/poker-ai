"""Read-only candidate-ranked traces from authenticated PR #144 saved policies.

Contributions are restricted-game unilateral best-response gains in chips.
Each arm fixes its own saved opponent and optimized reply continuation; local
conditional action values are neither causal swaps nor general poker advice.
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
from pr145_saved_decision_diagnosis import authenticate as authenticate_parent
from pr145_saved_decision_diagnosis import verify_members
from turn_exact_transfer.capture import replay_path as replay_control
from turn_exact_transfer.report import trace

from poker_ai.postflop.matrix import MatrixTree

PLAN_HEAD = "780a69ec6ca2ac987eb5c63928a56f720191d2e7"
PARENT_HEAD = "dbfb9d4e5804c132c1f205d8fdc5ac13260f7eeb"
OWN = Path("results/dcfr-high-spr-80m-new-physical/own")
RAW = Path("results/pr144-report-recovery/report/raw-report.json.gz")
PR146 = Path("results/pr145-saved-decision-diagnosis/analysis")
SOURCE_RECEIPT = Path("results/pr146-candidate-ranked-trace/source-checks")
PINS = {
    RAW: "379c35442ea0274c628ae04cbabbe3df039026dded10807e060950ce9d3ddcc3",
    PR146 / "manifest.json": (
        "37d85aa17fb0897837b391962169bdeb0777693b00451b700eb6d017a54437a1"
    ),
    PR146 / "raw-analysis.json.gz": (
        "e35719d6fef7da4e6818018041d4bbed89e20d61ed2c4ace56dad6b70a49ed51"
    ),
    OWN / "manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544"
    ),
    Path("uv.lock"): (
        "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c"
    ),
}
TARGETS = (("high_dry_oop_a", "TURN", 3), ("high_wet_ip_b", "RIVER", 32))
WORK = 80_000_000
TOLERANCE = 1e-9


def sha256(raw: bytes) -> str:
    """Hash exact archive bytes, never decoded or rewritten evidence."""
    return hashlib.sha256(raw).hexdigest()


def authenticate(root: Path) -> str:
    """Require clean published ancestry, fixed plan and all saved evidence."""
    head = authenticate_parent(root)
    for ancestor in (PARENT_HEAD, PLAN_HEAD):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, head],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("published trace ancestry missing")
    plan = Path("docs/pr146-candidate-ranked-trace.md")
    if (root / plan).read_bytes() != subprocess.check_output(
        ["git", "show", f"{PLAN_HEAD}:{plan.as_posix()}"], cwd=root
    ):
        raise ArithmeticError("prospective trace plan changed")
    for relative, expected in PINS.items():
        if sha256((root / relative).read_bytes()) != expected:
            raise ArithmeticError(f"saved trace pin changed: {relative}")
    if verify_members(root / PR146)["status"] != "completed_read_only":
        raise ArithmeticError("PR146 raw analysis incomplete")
    receipt = verify_members(root / SOURCE_RECEIPT)
    script = Path("scripts/pr146_candidate_ranked_trace.py")
    test = Path("tests/test_pr146_candidate_ranked_trace.py")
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
        raise ArithmeticError("new trace source qualification missing")
    return head


def cases_by_key(report: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    """Require exactly the two registered saved 80m average arm pairs."""
    rows = [
        row
        for row in report["cases"]
        if row["game"] in {item[0] for item in TARGETS}
        and row["work_label"] == WORK
        and row["readout"]
        == ("average" if row["arm"] == CANDIDATE else "linear_average")
    ]
    by_key = {(row["game"], row["arm"]): row for row in rows}
    expected = {(game, arm) for game, _, _ in TARGETS for arm in (CONTROL, CANDIDATE)}
    if len(rows) != 4 or set(by_key) != expected:
        raise ArithmeticError("fixed four-case saved grid changed")
    return by_key


def rank_rows(values: list[float], count: int) -> list[int]:
    """Descending positive additive chips, exact row index breaking ties."""
    if count < 1 or any(not math.isfinite(v) or v < -1e-12 for v in values):
        raise ArithmeticError("invalid additive candidate vector")
    ranked = sorted(
        (i for i, value in enumerate(values) if value > 0),
        key=lambda i: (-values[i], i),
    )
    if len(ranked) < count:
        raise ArithmeticError("fewer positive candidate rows than fixed selection")
    return ranked[:count]


def reconcile(saved: dict[str, Any], computed: list[float], street: str) -> float:
    """Check every exact row, street sum and scalar against published chips."""
    turn = saved["turn_row_contributions_chips"]
    river = saved["river_row_contributions_chips"]
    if len(computed) != len(turn) or len(computed) != len(river):
        raise ArithmeticError("exact information-row count changed")
    expected = [a + b for a, b in zip(turn, river, strict=True)]
    error = max(
        (abs(a - b) for a, b in zip(expected, computed, strict=True)), default=0.0
    )
    total = math.fsum(computed)
    if (
        error >= TOLERANCE
        or abs(math.fsum(turn) - saved["turn_contribution_chips"]) >= TOLERANCE
        or abs(math.fsum(river) - saved["river_contribution_chips"]) >= TOLERANCE
        or abs(total - saved["exploitability_chips"]) >= TOLERANCE
        or min(computed, default=0) < -1e-12
        or street not in ("TURN", "RIVER")
    ):
        raise ArithmeticError("saved and recomputed additive accounting differ")
    return max(error, abs(total - float(saved["exploitability_chips"])))


def require_identity(identity: dict[str, Any], street: str, info: int) -> None:
    """Reject a different exact decision at a published candidate row index."""
    if identity["street"] != street or identity["exact_info"] != info:
        raise ArithmeticError("selected row identity changed")
    if (
        not identity["legal_actions"]
        or len(identity["hole"]) != 2
        or len(identity["board"]) != (4 if street == "TURN" else 5)
    ):
        raise ArithmeticError("selected row cards or actions incomplete")


def analyze(root: Path) -> dict[str, Any]:
    """Reconstruct only the four fixed saved policy traces and 35 row details."""
    head = authenticate(root)
    report: dict[str, Any] = json.loads(gzip.decompress((root / RAW).read_bytes()))
    previous: dict[str, Any] = json.loads(
        gzip.decompress((root / PR146 / "raw-analysis.json.gz").read_bytes())
    )
    if report["status"] != "completed" or previous["status"] != "completed_read_only":
        raise ArithmeticError("saved reports incomplete")
    published = cases_by_key(report)
    prior_spots = {spot["game"]: spot for spot in previous["spots"]}
    output: list[dict[str, Any]] = []
    for game, street, count in TARGETS:
        scoring = context(root, game)
        if not isinstance(scoring.exact, MatrixTree):
            raise ArithmeticError("exact matrix tree required")
        tree = scoring.exact
        candidate = published[(game, CANDIDATE)]
        vector = candidate[
            "turn_row_contributions_chips"
            if street == "TURN"
            else "river_row_contributions_chips"
        ]
        selected = rank_rows(vector, count)
        if (
            selected[:3]
            != prior_spots[game]["streets"][street]["candidate_top_three_indices"]
        ):
            raise ArithmeticError("published candidate ranking changed")
        traces: dict[str, dict[str, Any]] = {}
        max_error = 0.0
        for arm in (CONTROL, CANDIDATE):
            spec = next(p for p in paths() if p.game == game and p.arm == arm)
            folder = root / OWN / "raw" / "study" / f"path{spec.index:02d}"
            replay = replay_control if arm == CONTROL else replay_candidate
            summary = replay(scoring, folder)
            if summary["path"] != {
                "index": spec.index,
                "game": game,
                "arm": arm,
                "seed": 0,
            }:
                raise ArithmeticError("saved path identity changed")
            captures = [
                row
                for row in summary["captures"]
                if row["metadata"]["work_label"] == WORK
                and row["metadata"]["readout"]
                == ("linear_average" if arm == CONTROL else "average")
            ]
            if len(captures) != 1:
                raise ArithmeticError("one fixed saved average required")
            capture = captures[0]
            saved = published[(game, arm)]
            if capture["receipt"]["policy_sha256"] != saved["policy_sha256"]:
                raise ArithmeticError("saved policy snapshot differs from report")
            if saved["native_maximum_error_chips"] >= TOLERANCE:
                raise ArithmeticError("published independent scalar mismatch")
            detail = trace(scoring, folder, capture)
            computed = [float(value) for value in detail["contribution"]]
            max_error = max(max_error, reconcile(saved, computed, street))
            traces[arm] = detail
        rows: list[dict[str, Any]] = []
        for rank, info in enumerate(selected, start=1):
            identity = row_identity(tree, info)
            require_identity(identity, street, info)
            width = len(identity["legal_actions"])
            observations: list[dict[str, Any]] = []
            for arm in (CONTROL, CANDIDATE):
                detail = traces[arm]
                owner = identity["seat"]
                seat = detail["traces"][owner]
                contribution = float(seat.losses[info] / 2)
                saved = published[(game, arm)]
                expected = (
                    saved["turn_row_contributions_chips"][info]
                    if street == "TURN"
                    else saved["river_row_contributions_chips"][info]
                )
                if abs(contribution - expected) >= TOLERANCE:
                    raise ArithmeticError("selected row additive chips changed")
                observations.append(
                    dict(
                        arm=arm,
                        saved_probabilities=detail["expanded"][info, :width].tolist(),
                        counterfactual_reach=float(seat.counterfactual_mass[info]),
                        saved_prefix_reach=float(seat.saved_reach_mass[info]),
                        alternative_action_values_chips=seat.conditional_values[
                            info, :width
                        ].tolist(),
                        additive_contribution_chips=contribution,
                    )
                )
            rows.append(dict(rank=rank, **identity, observations=observations))
        total = float(candidate["exploitability_chips"])
        street_total = float(candidate[f"{street.lower()}_contribution_chips"])
        selected_chips = math.fsum(vector[i] for i in selected)
        output.append(
            dict(
                game=game,
                street=street,
                selected_count=count,
                selected_indices=selected,
                selected_contribution_chips=selected_chips,
                selected_fraction_of_street=selected_chips / street_total,
                selected_fraction_of_whole=selected_chips / total,
                candidate_street_chips=street_total,
                candidate_total_chips=total,
                control_total_chips=published[(game, CONTROL)]["exploitability_chips"],
                maximum_reconciliation_error_chips=max_error,
                rows=rows,
            )
        )
    return dict(
        status="completed",
        head=head,
        plan=PLAN_HEAD,
        source_report_sha256=PINS[RAW],
        source_analysis_sha256=PINS[PR146 / "raw-analysis.json.gz"],
        assumptions=(
            "Each arm fixes its own saved opponent and optimized best-reply "
            "continuation; conditional local values are not causal action swaps."
        ),
        inputs=output,
    )


def main() -> None:
    """Write one raw JSON result to an unused persistent output path."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    output: Path = args.output.resolve()
    if output.exists():
        raise FileExistsError("retain existing trace output")
    result = analyze(root)
    output.write_text(
        json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
