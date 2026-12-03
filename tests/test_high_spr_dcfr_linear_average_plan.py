"""Pinned control identity and fictional proof without candidate outcomes."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_dcfr_linear_average.plan import (  # noqa: E402
    CONTROL_POLICIES,
    GAMES,
    LABELS,
    require_control_archive,
)
from high_spr_dcfr_linear_average.proof import fictional_math  # noqa: E402


def test_all_eight_original_control_snapshots_are_authenticated() -> None:
    rows = require_control_archive(ROOT)
    assert len(rows) == 8
    for game in GAMES:
        for work in LABELS:
            for readout in ("current", "average"):
                assert (
                    rows[(game, work, readout)]["policy_sha256"]
                    == CONTROL_POLICIES[(game, work, readout)]
                )


def test_fictional_only_manual_mass_and_current_proof() -> None:
    result = fictional_math()
    assert result["status"] == "proof_passed"
    assert result["real_policy_opened"] is False
    assert result["mass_error"] == 0
    assert result["regret_error"] == 0
