"""Fictional proof checks with no saved policy or real game open."""

from high_spr_street_splice.proof import fictional


def test_fictional_street_selection_and_rejection() -> None:
    result = fictional()
    assert result["status"] == "proved"
    assert result["turn_rows"] == 1
    assert result["river_rows"] == 2
    assert result["invalid_parent_rejected"] is True
    assert result["real_policy_opened"] is False
