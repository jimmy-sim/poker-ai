"""Fixed interpretation of published own DCFR row vectors."""

import json
from pathlib import Path
from typing import Any

from known_turn_standard_dcfr.plan import GAMES
from river_generalization.gate import require_archive

from dcfr_final_residual_map.gate import (
    ADMISSION,
    OWN,
    PROOF,
    SOURCE,
    clean_head,
    source_fingerprint,
)
from dcfr_final_residual_map.own import save
from dcfr_final_residual_map.plan import contract


def report(root: Path, output: Path) -> None:
    """Read only published vectors and apply the frozen routing labels."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    for stage, status in (
        (SOURCE, "source_qualified"),
        (PROOF, "proof_passed"),
        (ADMISSION, "admitted"),
        (OWN, "own_published"),
    ):
        require_archive(root, root / stage, status, fingerprint)
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    if (
        own["status"] != "completed"
        or own["games"] != list(GAMES)
        or own["seconds"] >= data["own_cap_seconds"]
        or own["peak_rss_bytes"] >= data["peak_rss_bytes_exclusive"]
    ):
        raise ArithmeticError("incomplete or over-cap own row map")
    rows: list[dict[str, Any]] = []
    for index, game in enumerate(GAMES):
        item: dict[str, Any] = json.loads(
            (root / OWN / f"game{index:02d}.json").read_bytes()
        )
        if (
            item["game"] != game
            or item["index"] != index
            or len(item["candidate_row_gains_chips"]) != data["exact_rows_per_game"]
            or item["summary"]["street_label"]
            not in ("turn-dominant", "river-dominant", "split")
        ):
            raise ArithmeticError("fixed candidate row map incomplete")
        rows.append(
            {
                "game": game,
                "exploitability_chips": item["published_exploitability_chips"],
                "street_label": item["summary"]["street_label"],
                "turn": item["summary"]["streets"]["TURN"],
                "river": item["summary"]["streets"]["RIVER"],
                "selected_decisions": item["decisions"],
            }
        )
    if output.exists():
        raise FileExistsError("retain prior final residual report")
    output.mkdir(parents=True)
    save(
        output / "report.json",
        {
            "status": "informative",
            "head": head,
            "source_fingerprint": fingerprint,
            "scope": (
                "four dependent known medium OOP restricted games; "
                "no strength or unseen-transfer claim"
            ),
            "estimator": "exact NashConv/2 additive best-response gain, chips",
            "own_opponent_and_optimized_continuation": True,
            "causal_action_swap": False,
            "rows": rows,
        },
    )
