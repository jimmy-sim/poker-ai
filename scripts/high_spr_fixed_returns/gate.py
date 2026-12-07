"""Exact isolated-source fingerprint and publication gate for issue 174."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from dcfr_high_spr_physical_transfer.gate import (
    source_fingerprint as historical_fingerprint,
)
from river_generalization.gate import require_archive

from high_spr_fixed_returns.plan import CONFIG, PROTOCOL, SOURCE, contract, digest


def source_files(root: Path) -> dict[str, str]:
    """Bind every new isolated source/test plus prospective and locked bytes."""
    contract(root)
    files = sorted((root / "scripts/high_spr_fixed_returns").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_fixed_returns.py"))
    files += sorted((root / "tests").glob("test_high_spr_fixed_returns_*.py"))
    files += [root / PROTOCOL, root / CONFIG, root / "uv.lock"]
    if len(files) < 6 or len(files) != len(set(files)):
        raise ArithmeticError("isolated source/test inventory incomplete")
    members = {path.relative_to(root).as_posix(): digest(path) for path in files}
    members["pr141_historical_source_fingerprint"] = historical_fingerprint(root)
    return members


def source_fingerprint(root: Path) -> str:
    """Remain stable across later evidence-only commits."""
    encoded = json.dumps(
        source_files(root), sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def require_source(root: Path) -> None:
    """Block real saved-policy loading until exact-source receipt is committed."""
    require_archive(root, root / SOURCE, "source_qualified", source_fingerprint(root))
