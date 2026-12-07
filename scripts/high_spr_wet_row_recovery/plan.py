"""Prospective input and historical-byte guards for issue #178."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

BASE_COMMIT = "2af4d478f8c78fbcfc363208732d6146c53fa3f0"
PROTOCOL_COMMIT = "b7a58e3e29cb55d60c55222f400fd1ff1df62fbf"
PROTOCOL = Path("docs/high-spr-wet-row-recovery.md")
CONFIG = Path("configs/high-spr-wet-row-recovery.json")
BASE = Path("results/high-spr-wet-row-recovery")
SOURCE = BASE / "source-checks"
SPOTS = ("high_wet_ip_a", "high_wet_ip_b")
STYLES = ("passive", "pressure", "uniform")
CHILD_INDICES = ((2, 3), (6, 7))


def digest(path: Path) -> str:
    """Hash without interpreting poker outcomes."""
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Require published rules and all original bytes from merged PR #177."""
    for path in (PROTOCOL, CONFIG):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if (root / path).read_bytes() != published:
            raise ArithmeticError("prospective recovery protocol changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", BASE_COMMIT, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("PR #177 merge is not an ancestor")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["issue"] != 178
        or data["base_commit"] != BASE_COMMIT
        or data["prior_result"] != "pr177_archive_failed_inconclusive"
        or data["pr175_result"] != "return_negative_unaudited"
        or data["spots"] != list(SPOTS)
        or data["styles"] != list(STYLES)
        or data["file_order"] != ["prior_path00", "prior_path01"]
        or data["starting_pot_chips"] != 4
        or data["caps"]["science_retries"] != 0
        or any(
            data[field] is not False
            for field in (
                "new_training",
                "policy_reload",
                "tree_root_re_evaluation",
                "new_random_deals",
                "reference_solver",
                "default_promotion",
            )
        )
    ):
        raise ArithmeticError("fixed recovery contract changed")
    for pin in data["source_pins"].values():
        path = root / pin["path"]
        if digest(path) != pin["sha256"]:
            raise ArithmeticError("historical saved byte pin changed")
        historical = subprocess.check_output(
            ["git", "show", f"{BASE_COMMIT}:{pin['path']}"], cwd=root
        )
        if hashlib.sha256(historical).hexdigest() != pin["sha256"]:
            raise ArithmeticError("normal-clone historical byte pin changed")
    return data
