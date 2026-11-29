"""Fixed interpretation of the published four-game zero-row trace."""

import json
import math
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from river_generalization.gate import require_archive

from known_turn_zero_row_reach_recovery.gate import (
    GAMES,
    OWN,
    clean_head,
    contract,
    require_admission,
    source_fingerprint,
)


def run(root: Path, output: Path) -> None:
    """Report every preregistered known game without selecting favorable rows."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
    raw: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    if raw["status"] != "completed" or len(raw["rows"]) != 4 or raw["seconds"] >= 900:
        raise ArithmeticError("fixed four-game diagnostic incomplete")
    cases: list[dict[str, Any]] = []
    labels: list[str] = []
    for index, (game, item, row) in enumerate(
        zip(GAMES, data["inputs"], raw["rows"], strict=True)
    ):
        if (
            row["index"] != index
            or row["game"] != game
            or row["source_fingerprint"] != fingerprint
            or row["policy_hashes"]["candidate"] != item["candidate_policy_sha256"]
            or row["policy_hashes"]["unanchored"] != item["unanchored_policy_sha256"]
            or row["independent_maximum_error_chips"] >= 1e-9
            or row["peak_rss_bytes"] >= 1_500_000_000
            or row["recall_violations"] != 0
        ):
            raise ArithmeticError("fixed published child metric or scalar gate changed")
        own: dict[str, Any] = json.loads(
            (root / OWN / f"game{index:02d}.json").read_bytes()
        )
        if own != row:
            raise ArithmeticError("published child row differs from parent")
        total = math.fsum(
            row["street_metrics"][street]["changed_rows"]
            for street in ("turn", "river")
        )
        if (
            total != row["changed_rows"]
            or row["zero_rows"] != item["zero_rows_published"]
        ):
            raise ArithmeticError("changed-row street accounting failed")
        labels.append(row["class_label"])
        cases.append(row)
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "report.json",
        dict(
            status="completed",
            head=head,
            source_fingerprint=fingerprint,
            cases=cases,
            labels=labels,
            scope=(
                "four dependent already inspected known restricted games; "
                "deterministic seed 0 only"
            ),
            interpretation=(
                "fixed-policy opponent/reach and optimized best-reply "
                "continuation; not causal local advice"
            ),
            no_new_policy=True,
            no_training=True,
            no_reference_run=True,
            no_default_promotion=True,
        ),
    )
