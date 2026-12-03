"""Read-only, fixed-grid diagnosis of PR #145's saved high-SPR report.

Exploitability is restricted-game NashConv/2 in chips, or divided by the
four-chip initial pot. Positive gain means lower candidate exploitability.
Additive row values use a saved opponent and optimized best-reply continuation;
they are not causal one-action swaps or universal poker advice.
"""

import argparse
import gzip
import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any

from pr144_report_recovery.gate import authenticate as authenticate_original

BASE = Path("results/pr144-report-recovery")
OWN = Path("results/dcfr-high-spr-80m-new-physical/own")
NATIVE = Path("results/dcfr-high-spr-80m-new-physical/native")
SOURCE_HEAD = "da4b00d215f4cedb75ed76996ce8e913407a9f37"
PLAN_HEAD = "3a5a1dedfba1bb829d51697a74d13cd940347991"
GAMES = ("high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b")
CONTROL = "historical_signed_linear_control"
CANDIDATE = "historical_dcfr_isolated_accounting_candidate"
WORK = (40_000_000, 80_000_000)
THRESHOLD = 0.001
TOLERANCE = 1e-9
PINS = {
    "results/pr144-report-recovery/report/raw-report.json.gz": (
        "379c35442ea0274c628ae04cbabbe3df039026dded10807e060950ce9d3ddcc3"
    ),
    "results/pr144-report-recovery/report/manifest.json": (
        "2cc5fcec7fb2644e73bdb0fb5fea96d989ba18e8daaa44f5f05ae75f2db57fc9"
    ),
    "results/pr144-report-recovery/source-checks/manifest.json": (
        "5e99921ea4f83a02878eb88beb029056c903dc4c763f4fdef5eb9e7a311e84a0"
    ),
    "results/pr144-report-recovery/final-checks/manifest.json": (
        "bfb329c1b8e99d491cc85ac6ed8e28f8f5dcb1a59a0975ff50671a8479724869"
    ),
    "results/dcfr-high-spr-80m-new-physical/own/manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544"
    ),
    "results/dcfr-high-spr-80m-new-physical/native/manifest.json": (
        "427c7310890dfa1697d105856a4f9eceafef2ef13338670f89f4c3fc571979d8"
    ),
    "uv.lock": "db5529861ae56225daaf8a18513013e52bee88ef667227855b719a7e1364250c",
}


def sha256(raw: bytes) -> str:
    """Hash saved bytes without changing archive files."""
    return hashlib.sha256(raw).hexdigest()


def verify_members(folder: Path) -> dict[str, Any]:
    """Reject missing, extra, duplicate or altered archive members."""
    manifest: dict[str, Any] = json.loads((folder / "manifest.json").read_bytes())
    rows = manifest["files"]
    names = [row["file"] for row in rows]
    present = [
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    ]
    if len(names) != len(set(names)) or sorted(names) != sorted(present):
        raise ArithmeticError("archive inventory changed")
    for row in rows:
        path = folder / row["file"]
        if path.is_symlink():
            raise ArithmeticError("archive member is linked")
        raw = path.read_bytes()
        if len(raw) != row["bytes"] or sha256(raw) != row["sha256"]:
            raise ArithmeticError("archive member bytes changed")
    return manifest


def authenticate(root: Path) -> str:
    """Require clean published ancestry and all pinned PR #144/#145 evidence."""
    identity = authenticate_original(root)
    head = identity["head"]
    for ancestor in (SOURCE_HEAD, PLAN_HEAD):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, head],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("published diagnostic ancestry missing")
    if (root / "docs/pr145-saved-decision-diagnosis.md").read_bytes() != (
        subprocess.check_output(
            ["git", "show", f"{PLAN_HEAD}:docs/pr145-saved-decision-diagnosis.md"],
            cwd=root,
        )
    ):
        raise ArithmeticError("prospective diagnostic plan changed")
    for relative, expected in PINS.items():
        if sha256((root / relative).read_bytes()) != expected:
            raise ArithmeticError(f"pinned saved evidence changed: {relative}")
    for stage, expected in (
        ("source-checks", "source_qualified"),
        ("report", "verified_data_only"),
        ("final-checks", "final_qualified"),
    ):
        folder = root / BASE / stage
        manifest = verify_members(folder)
        relative = (folder / "manifest.json").relative_to(root).as_posix()
        introducing = subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", relative],
            cwd=root,
            text=True,
        ).strip()
        if (
            manifest["status"] != expected
            or subprocess.run(
                ["git", "merge-base", "--is-ancestor", introducing, head],
                cwd=root,
                check=False,
            ).returncode
            or subprocess.check_output(
                ["git", "show", f"{introducing}:{relative}"], cwd=root
            )
            != (folder / "manifest.json").read_bytes()
        ):
            raise ArithmeticError("recovery archive publication changed")
    receipt = root / "results/pr145-saved-decision-diagnosis/source-checks"
    if verify_members(receipt)["status"] != "source_qualified":
        raise ArithmeticError("diagnostic source qualification missing")
    return head


def grid(
    cases: list[dict[str, Any]],
) -> dict[tuple[str, str, int, str], dict[str, Any]]:
    """Require every fixed arm, work and readout exactly once."""
    expected = {
        (game, arm, work, readout)
        for game in GAMES
        for arm in (CONTROL, CANDIDATE)
        for work in WORK
        for readout in ("current", "linear_average" if arm == CONTROL else "average")
    }
    rows = {
        (row["game"], row["arm"], row["work_label"], row["readout"]): row
        for row in cases
    }
    if len(cases) != 32 or len(rows) != 32 or set(rows) != expected:
        raise ArithmeticError("saved 32-case grid changed")
    return rows


def compare(control: float, candidate: float) -> dict[str, float | bool]:
    """Use frozen 0.001-pot practical gain and nonnegative headroom."""
    if not all(math.isfinite(x) for x in (control, candidate)) or control <= 0:
        raise ArithmeticError("invalid control or candidate exploitability")
    if candidate < 0:
        raise ArithmeticError("negative candidate exploitability")
    gain = control - candidate
    return {
        "absolute_gain_initial_pots": gain,
        "relative_reduction": gain / control,
        "practical_shortfall_initial_pots": THRESHOLD - gain,
        "maximum_possible_gain_initial_pots": control,
        "baseline_floor_precludes_threshold": control < THRESHOLD,
        "practical_gain_pass": gain >= THRESHOLD,
    }


def ranked(values: list[float], count: int = 3) -> list[int]:
    """Rank descending additive chips; exact row index breaks ties."""
    if count < 1 or any(not math.isfinite(x) or x < -1e-12 for x in values):
        raise ArithmeticError("invalid additive rows")
    return sorted(range(len(values)), key=lambda i: (-values[i], i))[:count]


def positive_ranked(values: list[float]) -> list[int]:
    """Require three positive street rows; zero-masked other streets cannot rank."""
    indices = ranked(values)
    if len(indices) != 3 or values[indices[-1]] <= 0:
        raise ArithmeticError("fewer than three identifiable positive street rows")
    return indices


def reconcile(case: dict[str, Any]) -> dict[str, float | None]:
    """Check exact turn/river row sums against saved scalar, in chips."""
    turn = math.fsum(case["turn_row_contributions_chips"])
    river = math.fsum(case["river_row_contributions_chips"])
    score = float(case["exploitability_chips"])
    if (
        abs(turn - case["turn_contribution_chips"]) >= TOLERANCE
        or abs(river - case["river_contribution_chips"]) >= TOLERANCE
        or abs(turn + river - score) >= TOLERANCE
        or any(
            value < -1e-12
            for value in (
                *case["turn_row_contributions_chips"],
                *case["river_row_contributions_chips"],
            )
        )
    ):
        raise ArithmeticError("saved additive accounting changed")
    return {
        "turn_chips": turn,
        "river_chips": river,
        "total_chips": score,
        "turn_fraction": turn / score if score > 0 else None,
        "river_fraction": river / score if score > 0 else None,
        "reconciliation_error_chips": abs(turn + river - score),
    }


def published_representative(
    detail: list[dict[str, Any]], values: list[float]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Choose a fixed published row; fail if its saved details are absent."""
    if len(detail) != 3 or {
        row["control_final_rank_within_street"] for row in detail
    } != {1, 2, 3}:
        raise ArithmeticError("fixed published node details incomplete")
    if len({row["exact_info"] for row in detail}) != 3:
        raise ArithmeticError("duplicate published node detail")
    if any(row["exact_info"] < 0 or row["exact_info"] >= len(values) for row in detail):
        raise ArithmeticError("published node index outside candidate rows")
    representative = min(
        detail,
        key=lambda row: (-values[row["exact_info"]], row["exact_info"]),
    )
    observations = [
        row
        for row in representative["observations"]
        if row["work_label"] == WORK[-1]
        and row["readout"] == ("linear_average" if row["arm"] == CONTROL else "average")
    ]
    if len(observations) != 2 or {row["arm"] for row in observations} != {
        CONTROL,
        CANDIDATE,
    }:
        raise ArithmeticError("representative saved observations incomplete")
    return representative, observations


def analyze(report: dict[str, Any], native: dict[str, Any]) -> dict[str, Any]:
    """Compute fixed readouts only from authenticated saved report/audit bytes."""
    if report["status"] != "completed" or len(report["diagnostics"]) != 24:
        raise ArithmeticError("complete recovered report required")
    rows = grid(report["cases"])
    audit = {
        (row["game"], row["arm"], row["work_label"], row["readout"]): row
        for row in native["rows"]
    }
    if len(audit) != 32 or set(audit) != set(rows):
        raise ArithmeticError("complete fixed native audit required")
    maximum_reconciliation = 0.0
    for key, case in rows.items():
        other = audit[key]
        if (
            case["policy_sha256"] != other["own_policy_sha256"]
            or abs(
                case["exploitability_chips"]
                - other["native"]["native_metrics"]["exact_exploitability_chips"]
            )
            >= TOLERANCE
        ):
            raise ArithmeticError("saved own/native scalar identity changed")
        error = reconcile(case)["reconciliation_error_chips"]
        if error is None:
            raise ArithmeticError("missing reconciliation error")
        maximum_reconciliation = max(maximum_reconciliation, error)
    spots: list[dict[str, Any]] = []
    for game in GAMES:
        control = rows[(game, CONTROL, WORK[-1], "linear_average")]
        candidate = rows[(game, CANDIDATE, WORK[-1], "average")]
        primary = compare(
            control["exploitability_fraction_initial_pot"],
            candidate["exploitability_fraction_initial_pot"],
        )
        checkpoints = []
        for arm in (CONTROL, CANDIDATE):
            average = "linear_average" if arm == CONTROL else "average"
            for work in WORK:
                current = rows[(game, arm, work, "current")]
                averaged = rows[(game, arm, work, average)]
                checkpoints.append(
                    {
                        "arm": arm,
                        "work_label": work,
                        "current_initial_pots": current[
                            "exploitability_fraction_initial_pot"
                        ],
                        "average_initial_pots": averaged[
                            "exploitability_fraction_initial_pot"
                        ],
                        "current_minus_average_initial_pots": current[
                            "exploitability_fraction_initial_pot"
                        ]
                        - averaged["exploitability_fraction_initial_pot"],
                    }
                )
        for arm in (CONTROL, CANDIDATE):
            arm_rows = [x for x in checkpoints if x["arm"] == arm]
            for label in ("current", "average"):
                field = f"{label}_initial_pots"
                for row in arm_rows:
                    row[f"{label}_80m_minus_40m_initial_pots"] = (
                        arm_rows[1][field] - arm_rows[0][field]
                    )
        streets: dict[str, Any] = {}
        representatives = []
        for street, field in (
            ("TURN", "turn_row_contributions_chips"),
            ("RIVER", "river_row_contributions_chips"),
        ):
            values = candidate[field]
            ids = positive_ranked(values)
            detail = [
                row
                for row in report["diagnostics"]
                if row["game"] == game and row["street"] == street
            ]
            representative, observations = published_representative(detail, values)
            total = math.fsum(values)
            streets[street] = {
                "control_residual_chips": math.fsum(control[field]),
                "candidate_residual_chips": total,
                "candidate_top_three_indices": ids,
                "candidate_top_three_chips": [values[i] for i in ids],
                "candidate_top_three_fraction_of_street": (
                    math.fsum(values[i] for i in ids) / total if total > 0 else None
                ),
                "published_control_top_three_indices": [
                    row["exact_info"]
                    for row in sorted(
                        detail, key=lambda x: x["control_final_rank_within_street"]
                    )
                ],
                "candidate_top_three_with_published_detail": [
                    i for i in ids if i in {row["exact_info"] for row in detail}
                ],
                "published_detail_fraction_of_candidate_street": (
                    math.fsum(values[row["exact_info"]] for row in detail) / total
                    if total > 0
                    else None
                ),
            }
            representatives.append(
                {
                    "street": street,
                    "selection": "largest candidate row among fixed control top three",
                    "global_candidate_top_three": representative["exact_info"] in ids,
                    **{
                        key: representative[key]
                        for key in (
                            "exact_info",
                            "board",
                            "hole",
                            "seat",
                            "pot_chips",
                            "legal_actions",
                            "control_final_rank_within_street",
                        )
                    },
                    "observations": observations,
                }
            )
        spots.append(
            {
                "game": game,
                "control_80m_average_initial_pots": control[
                    "exploitability_fraction_initial_pot"
                ],
                "candidate_80m_average_initial_pots": candidate[
                    "exploitability_fraction_initial_pot"
                ],
                **primary,
                "candidate_absolute_pass": candidate[
                    "exploitability_fraction_initial_pot"
                ]
                <= 0.01,
                "control_information_rows": control["information_rows"],
                "candidate_information_rows": candidate["information_rows"],
                "control_exact_information_rows": control["exact_information_rows"],
                "candidate_exact_information_rows": candidate["exact_information_rows"],
                "control_accounting": reconcile(control),
                "candidate_accounting": reconcile(candidate),
                "checkpoints": checkpoints,
                "streets": streets,
                "representatives": representatives,
            }
        )
    return {
        "status": "completed_read_only",
        "scope": "four dependent known-template inputs; deterministic paths",
        "original_pr144_outcome": "stopped_inconclusive_before_strength_classification",
        "pr145_recovery_outcome": "verified_data_only_inconclusive",
        "unchanged_practical_gain_initial_pots": THRESHOLD,
        "maximum_reconciliation_error_chips": maximum_reconciliation,
        "native_maximum_error_chips": native["maximum_error_chips"],
        "spots": spots,
        "published_control_ranked_nodes": report["diagnostics"],
        "assumptions": (
            "Each trace uses that arm's saved opponent and optimized best-reply "
            "continuation; local values are conditional diagnostics, not causal "
            "swaps or universal advice. The two arms need not share the same reply."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain earlier diagnostic output")
    head = authenticate(root)
    raw = gzip.decompress((root / BASE / "report/raw-report.json.gz").read_bytes())
    if (
        sha256(raw)
        != "fa860e33bdf50050b0d0ad0be0f2903ccfe11e1e4921e32e16e9145759cc3d75"
    ):
        raise ArithmeticError("decompressed saved report changed")
    report: dict[str, Any] = json.loads(raw)
    native: dict[str, Any] = json.loads((root / NATIVE / "result.json").read_bytes())
    result = analyze(report, native)
    result["head"] = head
    result["input_sha256"] = PINS
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "analysis.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
