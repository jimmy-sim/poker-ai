"""Bind issue 174 to immutable published protocol and PR 141 saved evidence."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, cast

from dcfr_high_spr_physical_transfer.plan import context as original_context

from poker_ai.postflop.controlled_checkpoints import read_snapshot
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.tree import Policy, SpotTree

PROTOCOL_COMMIT = "0051de3b9e9bf66efd765c8e82ee987e6f94b973"
PROTOCOL = Path("docs/high-spr-fixed-returns.md")
CONFIG = Path("configs/high-spr-fixed-returns.json")
SOURCE = Path("results/high-spr-fixed-returns/source-checks")


def digest(path: Path) -> str:
    """Return the SHA-256 of an existing regular published file."""
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Reject changed prospective rules and any changed PR 141 evidence byte."""
    for path in (PROTOCOL, CONFIG):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if (root / path).read_bytes() != published:
            raise ArithmeticError("prospective issue-174 protocol changed")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 174
        or data["schema_version"] != 1
        or data["science_retries"] != 0
        or data["new_training"] is not False
        or data["default_promotion"] is not False
        or data["spot_order"]
        != ["high_dry_oop_a", "high_wet_ip_a", "high_dry_oop_b", "high_wet_ip_b"]
        or len(data["policies"]) != 8
        or data["opponents"] != ["passive", "pressure", "uniform"]
    ):
        raise ArithmeticError("issue-174 fixed contract invalid")
    for pin in data["source_pins"].values():
        if digest(root / pin["path"]) != pin["sha256"]:
            raise ArithmeticError("published PR-141 source/evidence changed")
    freeze = json.loads((root / data["source_pins"]["freeze"]["path"]).read_bytes())
    if [row["name"] for row in freeze["spots"]] != data["spot_order"]:
        raise ArithmeticError("published four-game freeze changed")
    for row in freeze["spots"]:
        if digest(root / row["path"]) != row["sha256"]:
            raise ArithmeticError("published physical game changed")
    for slot, saved in enumerate(data["policies"]):
        expected_game = data["spot_order"][slot // 2]
        expected_arm = "signed" if slot % 2 == 0 else "dcfr"
        expected_readout = "linear_average" if slot % 2 == 0 else "average"
        if (
            saved["path_index"] != slot
            or saved["spot"] != expected_game
            or saved["arm"] != expected_arm
            or saved["readout"] != expected_readout
            or saved["seed_label"] != 0
            or saved["work_label"] != 40_000_000
            or digest(root / saved["path"]) != saved["archive_sha256"]
        ):
            raise ArithmeticError("fixed saved-policy archive changed")
    return data


def load_policy(
    root: Path, data: dict[str, Any], index: int, *, with_published_score: bool = True
) -> tuple[SpotTree, Policy, float | None]:
    """Open one authenticated real policy only after the source gate permits it.

    This function itself requires the published exact-source receipt, then
    validates snapshot metadata, action order and policy bits.
    """
    from high_spr_fixed_returns.gate import require_source

    require_source(root)
    saved = data["policies"][index]
    game = saved["spot"]
    scoring = original_context(root, game)
    partition = cast(MatrixTree, scoring.partition)
    tree = partition.source
    if (
        partition.keys != tree.keys
        or partition.actions != tree.menus
        or tuple(int(owner) for owner in partition.owners) != tree.owners
    ):
        raise ArithmeticError("saved exact-turn information/action mapping changed")
    summary_path = (
        root
        / "results/dcfr-high-spr-physical-transfer/own/study"
        / f"path{index:02d}/summary.json"
    )
    summary = json.loads(summary_path.read_bytes())
    matches = [
        row
        for row in summary["captures"]
        if row["file"] == Path(saved["path"]).name
        and row["metadata"]["work_label"] == 40_000_000
        and row["metadata"]["readout"] == saved["readout"]
    ]
    if (
        len(matches) != 1
        or summary["path"]["index"] != index
        or summary["path"]["game"] != game
        or matches[0]["metadata"]["total_work"] != saved["actual_work"]
        or matches[0]["receipt"]["sha256"] != saved["archive_sha256"]
        or matches[0]["receipt"]["policy_sha256"] != saved["policy_sha256"]
    ):
        raise ArithmeticError("saved policy summary/receipt changed")
    capture = matches[0]
    array = read_snapshot(
        root / saved["path"],
        partition,
        capture["receipt"],
        capture["metadata"],
    )
    policy = tuple(
        tuple(float(value) for value in array[i, : len(menu)])
        for i, menu in enumerate(tree.menus)
    )
    tree.validate_policy(policy)
    score = (
        float(capture["score"]["metrics"]["exact_exploitability_chips"])
        if with_published_score
        else None
    )
    if score is not None and not 0 <= score < float("inf"):
        raise ArithmeticError("saved restricted exploitability invalid")
    return tree, policy, score
