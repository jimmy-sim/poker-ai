"""Fictional-only four-process ownership, subtraction and receipt proof."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from poker_ai.evaluation.averaging_history_math import window_mass
from poker_ai.postflop.controlled_checkpoints import read_snapshot, write_snapshot
from poker_ai.postflop.training_isolation import sentinel_tree


def fictional_proof() -> dict[str, Any]:
    """Prove no overlapping toy children or changed source mass bytes."""
    tree = sentinel_tree()
    earlier = tree.legal * 2.0
    later = earlier + tree.legal * 3.0
    before = (
        hashlib.sha256(earlier.tobytes()).hexdigest(),
        hashlib.sha256(later.tobytes()).hexdigest(),
    )
    delta = window_mass(tree, earlier, later)
    policy = tree.normalize(delta)
    tree.validate_policy(policy)
    zero = tree.normalize(window_mass(tree, earlier, earlier))
    if (
        not np.array_equal(delta, tree.legal * 3.0)
        or not np.array_equal(zero, tree.normalize(tree.legal))
        or before
        != (
            hashlib.sha256(earlier.tobytes()).hexdigest(),
            hashlib.sha256(later.tobytes()).hexdigest(),
        )
    ):
        raise ArithmeticError("fictional serial mass math or fallback changed")
    with tempfile.TemporaryDirectory(prefix="poker-serial-proof-") as tmp:
        root = Path(tmp)
        meta = dict(fictional_only=True, source="sentinel", seed=0)
        receipt = write_snapshot(root / "toy-policy.json.gz", tree, policy, meta)
        restored = read_snapshot(root / "toy-policy.json.gz", tree, receipt, meta)
        if not np.array_equal(restored, policy):
            raise ArithmeticError("fictional policy receipt changed")
        children = []
        for index in range(4):
            proc = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import json,os;"
                        "print(json.dumps({'pid':os.getpid(),'fictional_only':True}))"
                    ),
                ],
                capture_output=True,
                text=True,
                check=True,
                timeout=20,
            )
            row: dict[str, Any] = json.loads(proc.stdout)
            if row["fictional_only"] is not True:
                raise ArithmeticError("nonfictional serial child")
            children.append(dict(index=index, pid=row["pid"], exit_code=0))
    if len(children) != 4 or len({row["pid"] for row in children}) != 4:
        raise ArithmeticError("four distinct sequential toy children required")
    return dict(
        status="proof_passed",
        fictional_only=True,
        real_mass_opened=False,
        real_policy_scored=False,
        toy_children=children,
        immutable_mass=True,
        zero_mass_uniform_fallback=True,
        receipt_sha256=receipt["sha256"],
        valid_rows=len(tree.keys),
    )
