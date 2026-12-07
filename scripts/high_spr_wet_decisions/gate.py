"""Bind issue-176 isolated source and the inherited qualified evaluator."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from high_spr_fixed_returns.gate import source_fingerprint as prior_fingerprint
from high_spr_fixed_returns.plan import digest
from river_generalization.gate import require_archive

from high_spr_wet_decisions.plan import CONFIG, PROTOCOL, SOURCE, contract


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint every new source/test/protocol byte and inherited source."""
    contract(root)
    files = sorted((root / "scripts/high_spr_wet_decisions").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_wet_decisions.py"))
    files += sorted((root / "tests").glob("test_high_spr_wet_decisions_*.py"))
    files += [root / PROTOCOL, root / CONFIG, root / "uv.lock"]
    if len(files) < 6 or len(files) != len(set(files)):
        raise ArithmeticError("issue-176 isolated source/test inventory incomplete")
    members = {path.relative_to(root).as_posix(): digest(path) for path in files}
    members["pr175_inherited_source_fingerprint"] = prior_fingerprint(root)
    return members


def source_fingerprint(root: Path) -> str:
    """Remain stable across evidence-only commits after source qualification."""
    encoded = json.dumps(
        source_files(root), sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def require_source(root: Path) -> None:
    """Block all real policy loads until exact issue-176 source is published."""
    require_archive(root, root / SOURCE, "source_qualified", source_fingerprint(root))
