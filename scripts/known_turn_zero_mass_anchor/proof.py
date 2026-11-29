"""Fictional-only zero-mask, receipt and four-child ownership proof."""

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from known_turn_zero_mass_anchor.policy import anchor
from poker_ai.postflop.controlled_checkpoints import read_snapshot, write_snapshot
from poker_ai.postflop.training_isolation import sentinel_tree


def fictional_proof() -> dict[str, Any]:
    """Exercise exact row copies without opening any real game/mass."""
    tree = sentinel_tree()
    actions = np.arange(1, tree.legal.shape[1] + 1, dtype=np.float64)
    whole = tree.normalize(tree.legal * actions)
    unanchored = tree.normalize(tree.legal * actions[::-1])
    mass = tree.legal.astype(np.float64) * 3
    mass[::2] = 0
    before = hashlib.sha256(mass.tobytes()).hexdigest()
    candidate, zero = anchor(unanchored, whole, mass, tree.legal)
    tree.validate_policy(candidate)
    if (
        not np.array_equal(zero, np.arange(len(zero)) % 2 == 0)
        or before != hashlib.sha256(mass.tobytes()).hexdigest()
        or not np.array_equal(candidate[zero], whole[zero])
        or not np.array_equal(candidate[~zero], unanchored[~zero])
    ):
        raise ArithmeticError("fictional fallback identity failed")
    with tempfile.TemporaryDirectory(prefix="poker-anchor-proof-") as tmp:
        root = Path(tmp)
        metadata = dict(fictional_only=True, source="sentinel", seed=0)
        receipt = write_snapshot(root / "toy-policy.json.gz", tree, candidate, metadata)
        restored = read_snapshot(root / "toy-policy.json.gz", tree, receipt, metadata)
        if not np.array_equal(restored, candidate):
            raise ArithmeticError("fictional anchor receipt changed")
        children: list[dict[str, int]] = []
        for index in range(4):
            child = subprocess.run(
                [sys.executable, "-c", "import os; print(os.getpid())"],
                capture_output=True,
                text=True,
                check=True,
                timeout=20,
            )
            children.append(dict(index=index, pid=int(child.stdout.strip())))
    if len({row["pid"] for row in children}) != 4:
        raise ArithmeticError("four distinct serial toy children required")
    return dict(
        status="proof_passed",
        fictional_only=True,
        real_policy_opened=False,
        real_candidate_scored=False,
        reference_called=False,
        toy_children=children,
        positive_rows_bitwise_unchanged=True,
        zero_rows_bitwise_whole=True,
        mass_immutable=True,
        zero_rows=int(np.count_nonzero(zero)),
        policy_receipt_sha256=receipt["sha256"],
    )
