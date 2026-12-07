"""Bind the new reader to inherited qualified source and immutable inputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from high_spr_wet_decisions.gate import source_fingerprint as prior_fingerprint
from river_generalization.gate import require_archive

from high_spr_wet_row_recovery.plan import (
    CONFIG,
    PROTOCOL,
    SOURCE,
    contract,
    digest,
)


def source_files(root: Path) -> dict[str, str]:
    """Keep evidence-only commits from changing the tested source digest."""
    contract(root)
    files = sorted((root / "scripts/high_spr_wet_row_recovery").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_wet_row_recovery.py"))
    files += sorted((root / "tests").glob("test_high_spr_wet_row_recovery_*.py"))
    files += [root / PROTOCOL, root / CONFIG, root / "uv.lock"]
    if len(files) < 6 or len(files) != len(set(files)):
        raise ArithmeticError("isolated recovery source inventory incomplete")
    members = {path.relative_to(root).as_posix(): digest(path) for path in files}
    members["pr177_inherited_source_fingerprint"] = prior_fingerprint(root)
    return members


def source_fingerprint(root: Path) -> str:
    encoded = json.dumps(
        source_files(root), sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def require_source(root: Path) -> None:
    """Block actual saved-row parsing until exact source receipt is committed."""
    require_archive(root, root / SOURCE, "source_qualified", source_fingerprint(root))
