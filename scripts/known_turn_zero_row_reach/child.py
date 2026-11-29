"""One fixed PR126 known-game read-only saved-policy trace per child."""

import gzip
import json
import math
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from known_turn_clipped_transfer.native import save
from known_turn_clipped_transfer.report import observation
from known_turn_late_window.plan import context, folder
from known_turn_late_window.policy import _capture, _mass
from medium_dry_b8.report import row_identity
from river_generalization.gate import require_archive
from turn_exact_transfer.capture import replay_path
from turn_exact_transfer.report import trace

from known_turn_zero_row_reach.gate import (
    GAMES,
    PARENT_FINGERPRINT,
    clean_head,
    contract,
    require_admission,
    source_fingerprint,
)
from known_turn_zero_row_reach.math import (
    changed_rows,
    descriptive_class,
    fixed_selection,
    legal_row_vectors,
)
from poker_ai.evaluation.averaging_history_math import window_mass
from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.matrix import MatrixTree

MAX_RSS = 1_500_000_000
PARENT = Path("results/known-turn-zero-mass-anchor")


def peak_rss_bytes() -> int:
    """Darwin ru_maxrss is bytes; Linux ru_maxrss is kilobytes."""
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value * (1 if sys.platform == "darwin" else 1024))


def check_memory() -> int:
    peak = peak_rss_bytes()
    if peak >= MAX_RSS:
        raise MemoryError(f"strict zero-row child RSS cap reached: {peak}")
    return peak


def _record(detail: dict[str, Any], owners: list[int], field: str) -> np.ndarray:
    return np.asarray(
        [
            float(getattr(detail["traces"][owner], field)[i])
            for i, owner in enumerate(owners)
        ],
        dtype=np.float64,
    )


def run(root: Path, index: int, output: Path) -> None:
    """Retain complete/partial fixed-policy row evidence without training."""
    start = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(output / "started.json", dict(index=index, started_ns=time.time_ns()))
    try:
        data = contract(root)
        head = clean_head(root)
        fingerprint = source_fingerprint(root)
        require_admission(root, fingerprint)
        if index not in range(4):
            raise ValueError("outside fixed four-game grid")
        item: dict[str, Any] = data["inputs"][index]
        game = item["game"]
        if game != GAMES[index]:
            raise ArithmeticError("fixed game order changed")
        for stage, status in (
            ("own", "own_published"),
            ("native", "native_audited"),
            ("report", "report_published"),
            ("final-checks", "final_qualified"),
        ):
            require_archive(root, root / PARENT / stage, status, PARENT_FINGERPRINT)
        native: dict[str, Any] = json.loads(
            (root / PARENT / "native/result.json").read_bytes()
        )
        if native["maximum_error_chips"] >= 1e-9:
            raise ArithmeticError("published independent scalar gate changed")
        saved: dict[str, Any] = json.loads(
            (root / PARENT / "own" / f"game{index:02d}.json").read_bytes()
        )
        parent: dict[str, Any] = json.loads(
            (
                root
                / "results/known-turn-streaming-preflight/own"
                / f"game{index:02d}.json"
            ).read_bytes()
        )
        if (
            saved["game"] != game
            or saved["zero_rows"] != item["zero_rows_published"]
            or saved["candidate_receipt"]["policy_sha256"]
            != item["candidate_policy_sha256"]
            or saved["unanchored_score"]["metrics"]["exact_exploitability_chips"]
            != item["published_unanchored_exploitability_chips"]
            or saved["candidate_score"]["metrics"]["exact_exploitability_chips"]
            != item["published_candidate_exploitability_chips"]
            or saved["recall_violations"] != 0
        ):
            raise ArithmeticError("published PR125 pair or recall changed")
        scoring = context(root, game)
        if (
            not isinstance(scoring.partition, MatrixTree)
            or not isinstance(scoring.exact, MatrixTree)
            or len(scoring.partition.keys) != 8340
            or scoring.partition.keys != scoring.exact.keys
        ):
            raise ArithmeticError("fixed exact acting information rows changed")
        check_memory()
        source = folder(root, item["source_path_index"])
        summary = replay_path(scoring, source)
        if summary["recall_violations"] != 0:
            raise ArithmeticError("fixed source recall changed")
        whole_capture = _capture(summary, 40_000_000)
        control_capture = dict(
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
        control = read_snapshot(
            root / item["unanchored_policy_file"],
            scoring.partition,
            parent["policy_receipt"],
            parent["policy_metadata"],
        )
        candidate = read_snapshot(
            root / item["candidate_policy_file"],
            scoring.partition,
            saved["candidate_receipt"],
            saved["candidate_metadata"],
        )
        whole = read_snapshot(
            source / whole_capture["file"],
            scoring.partition,
            whole_capture["receipt"],
            whole_capture["metadata"],
        )
        events = [
            json.loads(line)
            for line in (source / "events.jsonl").read_text().splitlines()
        ]
        earlier = _capture(summary, 10_000_000)
        later = _capture(summary, 40_000_000)
        mass = window_mass(
            scoring.partition,
            _mass(source, scoring.partition, events, earlier),
            _mass(source, scoring.partition, events, later),
        )
        changed, zero, tv = changed_rows(
            control, candidate, whole, mass, scoring.partition.legal
        )
        if int(np.count_nonzero(zero)) != item["zero_rows_published"]:
            raise ArithmeticError("published zero-row count changed")
        scoring.partition.validate_policy(control)
        scoring.partition.validate_policy(candidate)
        check_memory()
        details = {
            "unanchored": trace(scoring, root, control_capture),
            "candidate": trace(
                scoring, root / PARENT / "own" / f"path{index:02d}", candidate_capture
            ),
        }
        if not np.array_equal(
            details["unanchored"]["expanded"], control
        ) or not np.array_equal(details["candidate"]["expanded"], candidate):
            raise ArithmeticError("expanded exact policy differs from pinned snapshot")
        check_memory()
        identities = [row_identity(scoring.exact, i) for i in range(8340)]
        owners = [int(row["seat"]) for row in identities]
        streets = [str(row["street"]) for row in identities]
        widths = [len(row["legal_actions"]) for row in identities]
        prefix = {
            arm: _record(detail, owners, "saved_reach_mass")
            for arm, detail in details.items()
        }
        counterfactual = {
            arm: _record(detail, owners, "counterfactual_mass")
            for arm, detail in details.items()
        }
        gain = {
            arm: np.asarray(detail["contribution"], dtype=np.float64)
            for arm, detail in details.items()
        }
        for arm in ("unanchored", "candidate"):
            if (
                len(gain[arm]) != 8340
                or abs(
                    math.fsum(float(x) for x in gain[arm])
                    - item[f"published_{arm}_exploitability_chips"]
                )
                > 1e-9
            ):
                raise ArithmeticError("published score and complete row gains disagree")
        selected, extra = fixed_selection(
            changed,
            streets,
            tv,
            prefix["candidate"],
            prefix["unanchored"],
            counterfactual["candidate"],
            counterfactual["unanchored"],
        )
        examples = []
        for info in selected + extra:
            identity = identities[info]
            examples.append(
                dict(
                    exact_info=info,
                    selection="fixed_reach_weighted"
                    if info in selected
                    else "counterfactual_completeness",
                    **identity,
                    total_variation=float(tv[info]),
                    unanchored=observation(
                        details["unanchored"],
                        info,
                        owners[info],
                        len(identity["legal_actions"]),
                    ),
                    candidate=observation(
                        details["candidate"],
                        info,
                        owners[info],
                        len(identity["legal_actions"]),
                    ),
                )
            )
        delta = gain["candidate"] - gain["unanchored"]
        rows = dict(
            exact_info_count=8340,
            street=streets,
            legal_action_count=widths,
            changed=changed.tolist(),
            zero=zero.tolist(),
            total_variation=tv.tolist(),
            saved_probabilities={
                arm: legal_row_vectors(detail["expanded"], widths)
                for arm, detail in details.items()
            },
            alternative_action_values_chips={
                arm: legal_row_vectors(
                    np.asarray(
                        [
                            detail["traces"][owner].conditional_values[info]
                            for info, owner in enumerate(owners)
                        ],
                        dtype=np.float64,
                    ),
                    widths,
                )
                for arm, detail in details.items()
            },
            saved_prefix_reach={arm: values.tolist() for arm, values in prefix.items()},
            counterfactual_reach={
                arm: values.tolist() for arm, values in counterfactual.items()
            },
            additive_gain_chips={arm: values.tolist() for arm, values in gain.items()},
        )
        with gzip.open(output / "rows.json.gz", "wt", encoding="utf-8") as stream:
            json.dump(rows, stream, sort_keys=True, separators=(",", ":"))
        save(output / "examples.json", dict(rows=examples))
        metrics: dict[str, Any] = {}
        for street in ("TURN", "RIVER"):
            mask = (
                np.asarray([label == street for label in streets], dtype=np.bool_)
                & changed
            )
            metrics[street.lower()] = dict(
                changed_rows=int(np.count_nonzero(mask)),
                changed_positive_saved_reach=int(
                    np.count_nonzero(
                        mask
                        & (
                            (prefix["candidate"] > 1e-12)
                            | (prefix["unanchored"] > 1e-12)
                        )
                    )
                ),
                total_variation=float(math.fsum(float(x) for x in tv[mask])),
                max_saved_prefix_reach={
                    arm: float(np.max(values[mask])) if bool(np.any(mask)) else 0.0
                    for arm, values in prefix.items()
                },
                sum_saved_prefix_reach={
                    arm: float(math.fsum(float(x) for x in values[mask]))
                    for arm, values in prefix.items()
                },
                max_counterfactual_reach={
                    arm: float(np.max(values[mask])) if bool(np.any(mask)) else 0.0
                    for arm, values in counterfactual.items()
                },
                sum_counterfactual_reach={
                    arm: float(math.fsum(float(x) for x in values[mask]))
                    for arm, values in counterfactual.items()
                },
                reach_weighted_tv=float(
                    math.fsum(
                        float(x)
                        for x in np.maximum(
                            prefix["candidate"][mask], prefix["unanchored"][mask]
                        )
                        * tv[mask]
                    )
                ),
                signed_changed_gain_delta_chips=float(
                    math.fsum(float(x) for x in delta[mask])
                ),
                absolute_changed_gain_delta_chips=float(
                    math.fsum(abs(float(x)) for x in delta[mask])
                ),
                gain_chips={
                    arm: float(
                        math.fsum(
                            float(x)
                            for x in values[
                                np.asarray([label == street for label in streets])
                            ]
                        )
                    )
                    for arm, values in gain.items()
                },
            )
        result = dict(
            status="completed",
            index=index,
            game=game,
            head=head,
            source_fingerprint=fingerprint,
            seed=0,
            actual_work=item["actual_work"],
            policy_hashes={
                arm: item[f"{arm}_policy_sha256"] for arm in ("candidate", "unanchored")
            },
            published_scores_chips={
                arm: item[f"published_{arm}_exploitability_chips"]
                for arm in ("candidate", "unanchored")
            },
            independent_maximum_error_chips=native["maximum_error_chips"],
            zero_rows=int(np.count_nonzero(zero)),
            changed_rows=int(np.count_nonzero(changed)),
            all_row_signed_gain_delta_chips=float(math.fsum(float(x) for x in delta)),
            all_row_absolute_gain_delta_chips=float(
                math.fsum(abs(float(x)) for x in delta)
            ),
            class_label=descriptive_class(
                changed,
                prefix["candidate"],
                prefix["unanchored"],
                gain["candidate"],
                gain["unanchored"],
            ),
            street_metrics=metrics,
            selected_count=len(selected),
            completeness_count=len(extra),
            legal_policy_coverage={"candidate": 1.0, "unanchored": 1.0},
            recall_violations=0,
            peak_rss_bytes=check_memory(),
            elapsed_seconds=time.perf_counter() - start,
        )
        save(output / "result.json", result)
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                index=index,
                error_type=type(error).__name__,
                reason=str(error),
                elapsed_seconds=time.perf_counter() - start,
                peak_rss_bytes=peak_rss_bytes(),
            ),
        )
        raise
