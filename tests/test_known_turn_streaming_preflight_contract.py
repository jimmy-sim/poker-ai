"""Prospective serial resource pins and conservative admission arithmetic."""

from pathlib import Path

from known_turn_streaming_preflight.forecast import forecast
from known_turn_streaming_preflight.plan import contract


def test_fixed_four_known_paths_and_parent_hashes() -> None:
    data = contract(Path.cwd())
    assert [row["source_path_index"] for row in data["inputs"]] == [1, 3, 5, 7]
    assert [row["seed"] for row in data["inputs"]] == [0] * 4
    assert data["no_candidate_strength_score"] is True
    assert data["compute"]["strict_child_rss_bytes"] == 1_500_000_000


def test_failed_clock_conservatively_admits_only_resource_preflight() -> None:
    result = forecast(Path.cwd())
    assert result["status"] == "admitted"
    assert result["strict_bound_seconds"] == 526.444
    assert result["resource_only"] is True
