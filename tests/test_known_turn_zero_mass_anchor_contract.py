"""Frozen four-case protocol and conservative data-only admission."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_zero_mass_anchor.forecast import (  # noqa: E402
    audit_forecast,
    own_forecast,
    prior_profile,
)
from known_turn_zero_mass_anchor.plan import contract  # noqa: E402


def test_fixed_paths_controls_and_caps() -> None:
    data = contract(Path.cwd())
    assert [row["source_path_index"] for row in data["inputs"]] == [1, 3, 5, 7]
    assert [row["seed"] for row in data["inputs"]] == [0] * 4
    assert data["no_default_promotion"] is True
    assert data["compute"]["strict_child_rss_bytes"] == 1_500_000_000


def test_published_clocks_admit_only_fixed_bounded_stages() -> None:
    root = Path.cwd()
    profile = prior_profile(root)
    assert profile["data_only"] is True
    assert profile["new_policy_scored"] is False
    assert own_forecast(root)["strict_bound_seconds"] == 412.92
    assert audit_forecast(root)["strict_bound_seconds"] == 326.324
