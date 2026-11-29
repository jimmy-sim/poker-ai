"""Fixed resource-only conclusion from four published unscored children."""

import json
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from river_generalization.gate import require_archive

from known_turn_streaming_preflight.gate import (
    OWN,
    clean_head,
    require_admission,
    source_fingerprint,
)
from known_turn_streaming_preflight.plan import contract

MAX_RSS = 1_500_000_000


def decision(rows: list[dict[str, Any]], whole_seconds: float) -> str:
    """Classify resource feasibility only; never classify poker strength."""
    if (
        len(rows) != 4
        or not 0 < whole_seconds < 900
        or any(
            row["index"] != index
            or row["status"] != "completed_unscored"
            or row["candidate_score_calls"] != 0
            or row["comparison_reference_calls"] != 0
            or row["recall_violations"] != 0
            or not 0 < row["peak_rss_bytes"] < MAX_RSS
            for index, row in enumerate(rows)
        )
    ):
        return "inconclusive_resource"
    return "resource_pass_only"


def report(root: Path, output: Path) -> None:
    """Summarize all cases with no candidate score or reference input."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    rows: list[dict[str, Any]] = own["rows"]
    if (
        own["status"] != "completed_unscored"
        or [row["game"] for row in rows] != data["known_games"]
        or decision(rows, own["whole_seconds"]) != "resource_pass_only"
    ):
        raise ArithmeticError("complete fixed serial resource result required")
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "report.json",
        dict(
            status="completed_resource_only",
            head=head,
            source_fingerprint=fingerprint,
            classification="resource_pass_only",
            cases=[
                dict(
                    index=row["index"],
                    game=row["game"],
                    peak_rss_bytes=row["peak_rss_bytes"],
                    elapsed_seconds=row["elapsed_seconds"],
                    policy_sha256=row["policy_receipt"]["policy_sha256"],
                    suffix_support=row["suffix_support"],
                    recall_violations=row["recall_violations"],
                    candidate_score_calls=0,
                )
                for row in rows
            ],
            whole_seconds=own["whole_seconds"],
            maximum_child_peak_rss_bytes=own["maximum_child_peak_rss_bytes"],
            prior_failed_observed_rss_lower_bound_bytes=1_608_187_904,
            prior_failed_wall_seconds=101.6106717090006,
            historical_control_is_unmatched=True,
            poker_strength_result=None,
            no_reference=True,
            no_default_promotion=True,
        ),
    )
