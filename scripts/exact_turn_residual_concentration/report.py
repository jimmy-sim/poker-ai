"""Fixed summary of the single published eight-policy diagnostic trace."""

import json
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from exact_turn_residual_concentration.gate import OWN, clean_head, source_fingerprint
from exact_turn_residual_concentration.math import classify_signed
from exact_turn_residual_concentration.plan import ARMS, GAMES, contract


def summarize(root: Path) -> dict[str, Any]:
    """Recheck all frozen strata and selected rows without reranking."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / OWN, "diagnosis_published", fingerprint)
    own: dict[str, Any] = json.loads((root / OWN / "result.json").read_bytes())
    strata = own["strata"]
    rows = own["selected_rows"]
    expected = {
        (game, arm, street)
        for game in GAMES
        for arm in ARMS
        for street in ("TURN", "RIVER")
    }
    actual = {(r["game"], r["arm"], r["street"]) for r in strata}
    if (
        own["status"] != "completed"
        or own["games"] != list(GAMES)
        or len(strata) != 16
        or actual != expected
        or len(rows) > 80
        or any(len(row["observations"]) != 2 for row in rows)
    ):
        raise ArithmeticError("complete fixed diagnostic trace required")
    shares = [
        next(
            r["top_five_share"]
            for r in strata
            if (r["game"], r["arm"], r["street"]) == (game, ARMS[0], street)
        )
        for game in GAMES
        for street in ("TURN", "RIVER")
    ]
    classification = classify_signed(shares)
    if own["classification"] != classification:
        raise ArithmeticError("signed concentration classification changed")
    paired = []
    for game in GAMES:
        for street in ("TURN", "RIVER"):
            signed = next(
                r
                for r in strata
                if (r["game"], r["arm"], r["street"]) == (game, ARMS[0], street)
            )
            clipped = next(
                r
                for r in strata
                if (r["game"], r["arm"], r["street"]) == (game, ARMS[1], street)
            )
            paired.append(
                dict(
                    game=game,
                    street=street,
                    signed_top_five_share=signed["top_five_share"],
                    clipped_top_five_share=clipped["top_five_share"],
                    top_five_overlap=len(
                        set(signed["top_infos"]) & set(clipped["top_infos"])
                    ),
                    signed_gain_chips=signed["street_total_chips"],
                    clipped_gain_chips=clipped["street_total_chips"],
                    clipped_minus_signed_gain_chips=clipped["street_total_chips"]
                    - signed["street_total_chips"],
                )
            )
    return dict(
        status="completed",
        head=head,
        source_fingerprint=fingerprint,
        classification=classification,
        signed_shares=shares,
        strata=strata,
        paired_streets=paired,
        selected_row_count=len(rows),
        selected_unique_by_game=own["selected_unique_by_game"],
        no_new_training=True,
        no_new_policy=True,
        no_new_reference_output=True,
        limitation=(
            "four known dependent games; own saved opponents and optimized reply "
            "continuations differ; no causal swap or unseen/full-game claim"
        ),
    )
