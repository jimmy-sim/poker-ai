"""Authenticate issue-176 prospective rules and immutable saved evidence."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_fixed_returns.plan import (
    contract as prior_contract,
)
from high_spr_fixed_returns.plan import digest, load_policy

from poker_ai.postflop.tree import Policy, SpotTree

PROTOCOL_COMMIT = "c5923da60951612ab3d71ce4cadc75f4dafb27ac"
PROTOCOL = Path("docs/high-spr-wet-decisions.md")
CONFIG = Path("configs/high-spr-wet-decisions.json")
SOURCE = Path("results/high-spr-wet-decisions/source-checks")
BASE = Path("results/high-spr-wet-decisions")
INDICES = (2, 3, 6, 7)
SPOTS = ("high_wet_ip_a", "high_wet_ip_b")
STYLES = ("passive", "pressure", "uniform")


def contract(root: Path) -> dict[str, Any]:
    """Reject altered protocol, historical bytes, policy selection or old verdict."""
    for path in (PROTOCOL, CONFIG):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if (root / path).read_bytes() != published:
            raise ArithmeticError("issue-176 prospective protocol changed")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 176
        or data["base_commit"] != "b8dab2e0eec2f99efe3b3a62a3d64207613aeb12"
        or data["spots"] != list(SPOTS)
        or data["path_indices"] != list(INDICES)
        or data["opponents"] != list(STYLES)
        or data["hero_seat"] != 1
        or data["new_training"] is not False
        or data["new_random_deals"] is not False
        or data["default_promotion"] is not False
        or data["gates"]["science_retries"] != 0
    ):
        raise ArithmeticError("issue-176 fixed contract invalid")
    for pin in data["source_pins"].values():
        if digest(root / pin["path"]) != pin["sha256"]:
            raise ArithmeticError("published historical source/evidence changed")
    original = prior_contract(root)
    if data["policies"] != [original["policies"][i] for i in INDICES]:
        raise ArithmeticError("fixed wet policy selection changed")
    own = json.loads(
        (root / data["source_pins"]["prior_own_result"]["path"]).read_bytes()
    )
    if own["classification"] != "return_negative" or len(own["children"]) != 8:
        raise ArithmeticError("prior negative own evidence changed")
    return data


def load_saved(
    root: Path, historical_index: int, *, with_published_score: bool = False
) -> tuple[SpotTree, Policy, float | None]:
    """Open only one pinned PR-141 checkpoint after both source gates pass."""
    from high_spr_wet_decisions.gate import require_source

    require_source(root)
    if historical_index not in INDICES:
        raise ValueError("outside frozen four-policy selection")
    contract(root)
    return load_policy(
        root,
        prior_contract(root),
        historical_index,
        with_published_score=with_published_score,
    )
