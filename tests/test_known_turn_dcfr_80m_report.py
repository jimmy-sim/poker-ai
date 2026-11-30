"""Fictional classification checks for the preregistered 80m gates."""

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_dcfr_80m.plan import CANDIDATE, CONTROL, GAMES  # noqa: E402
from known_turn_dcfr_80m.report import paired_decision  # noqa: E402


def fictional(benefit: float = 0.002) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Create four dependent fictional pairs without loading a poker policy."""
    cases: list[dict[str, Any]] = []
    prior: dict[str, Any] = {"cases": []}
    for game in GAMES:
        old = 0.004
        current = old - benefit
        prior["cases"].append(
            dict(
                game=game,
                arm=CANDIDATE,
                work_label=40_000_000,
                readout="average",
                exploitability_fraction_initial_pot=old,
                turn_contribution_chips=0.06,
            )
        )
        cases.append(
            dict(
                game=game,
                arm=CONTROL,
                work_label=80_000_000,
                readout="average",
                exploitability_fraction_initial_pot=0.004,
            )
        )
        cases.append(
            dict(
                game=game,
                arm=CANDIDATE,
                work_label=80_000_000,
                readout="average",
                exploitability_fraction_initial_pot=current,
                turn_contribution_chips=0.04,
                whole_coverage=1.0,
                recall_violations=0,
            )
        )
    return cases, prior


def test_positive_requires_extra_work_matched_work_and_turn() -> None:
    """Each fixed axis must improve; no one favorable pair can substitute."""
    cases, prior = fictional()
    assert paired_decision(cases, prior)["classification"] == "positive"
    cases[1]["turn_contribution_chips"] = 0.07
    assert paired_decision(cases, prior)["classification"] == "negative"


def test_small_nonregressing_benefit_is_inconclusive() -> None:
    """A complete but subthreshold gain cannot be relabeled positive."""
    cases, prior = fictional(benefit=0.0005)
    for row in cases:
        if row["arm"] == CANDIDATE:
            row["turn_contribution_chips"] = 0.058
    assert paired_decision(cases, prior)["classification"] == "inconclusive"
