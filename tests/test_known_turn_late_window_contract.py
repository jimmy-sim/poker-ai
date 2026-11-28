"""Closed prospective source and immutable prerequisite guards."""

from pathlib import Path

import pytest
from known_turn_late_window.plan import GAMES, PATHS, contract, folder


def test_fixed_protocol_and_all_saved_input_digests() -> None:
    data = contract(Path.cwd())
    assert [row["game"] for row in data["inputs"]] == list(GAMES)
    assert [row["path_index"] for row in data["inputs"]] == list(PATHS)
    assert all(len(row["files"]) == 5 for row in data["inputs"])


def test_no_unregistered_source_path() -> None:
    with pytest.raises(ValueError, match="unregistered"):
        folder(Path.cwd(), 2)
