"""Isolated repair of PR126's selected-row identity serialization."""

from pathlib import Path
from typing import Any
from unittest.mock import patch

from known_turn_zero_row_reach import child as prior_child
from medium_dry_b8.report import row_identity as full_row_identity

from known_turn_zero_row_reach_recovery import gate
from poker_ai.postflop.matrix import MatrixTree


def selected_identity(tree: MatrixTree, info: int) -> dict[str, Any]:
    """Pass the old serializer every identity field except its duplicated key."""
    identity: dict[str, Any] = full_row_identity(tree, info)
    if identity.get("exact_info") != info:
        raise ArithmeticError("selected row identity index changed")
    return {key: value for key, value in identity.items() if key != "exact_info"}


def run(root: Path, index: int, output: Path) -> None:
    """Use the unchanged historical trace with explicit new guards and fix."""
    with (
        patch.object(prior_child, "row_identity", selected_identity),
        patch.object(prior_child, "clean_head", gate.clean_head),
        patch.object(prior_child, "source_fingerprint", gate.source_fingerprint),
        patch.object(prior_child, "require_admission", gate.require_admission),
    ):
        prior_child.run(root, index, output)
