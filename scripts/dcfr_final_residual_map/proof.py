"""Fictional-only accounting and fixed-selection proof."""

from pathlib import Path

import numpy as np
from known_mixture_residual_map.math import summarize
from known_turn_standard_dcfr.plan import GAMES

from dcfr_final_residual_map.gate import clean_head, require_source, source_fingerprint
from dcfr_final_residual_map.own import fixed_rows, save


def run(root: Path, output: Path) -> None:
    """Prove two-street accounting without opening a real policy."""
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    if output.exists():
        raise FileExistsError("retain prior fictional proof")
    output.mkdir(parents=True)
    values = np.array([0.6, 0.2, 0.1, 0.1], dtype=np.float64)
    routing = summarize(values, ("TURN", "TURN", "RIVER", "RIVER"), 1.0)
    synthetic = {
        "diagnostics": [{"game": GAMES[0], "exact_info": index} for index in range(10)]
    }
    if routing["street_label"] != "turn-dominant" or fixed_rows(
        synthetic, GAMES[0]
    ) != set(range(10)):
        raise ArithmeticError("fictional routing or fixed union failed")
    rejected = False
    try:
        summarize(values, ("TURN", "TURN", "RIVER", "RIVER"), 0.9)
    except ArithmeticError:
        rejected = True
    if not rejected:
        raise ArithmeticError("fictional scalar mismatch accepted")
    save(
        output / "proof.json",
        {
            "status": "proof_passed",
            "head": head,
            "source_fingerprint": fingerprint,
            "fictional_only": True,
            "real_policy_opened": False,
            "mismatch_rejected": rejected,
            "turn_rank": routing["streets"]["TURN"]["top_five_indices"],
        },
    )
