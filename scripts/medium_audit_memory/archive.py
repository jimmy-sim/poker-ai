"""Complete, immutable stage manifests bound to issue #172 tested source."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from medium_audit_memory.gate import digest, source_fingerprint


def package(root: Path, folder: Path, status: str) -> dict[str, Any]:
    """Enumerate every retained stage file without overwriting an earlier receipt."""
    if (
        folder.is_symlink()
        or not folder.is_dir()
        or (folder / "manifest.json").exists()
    ):
        raise ArithmeticError("missing, linked or already packaged stage")
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    if not files:
        raise ArithmeticError("empty stage cannot be published")
    record = dict(
        status=status,
        source_fingerprint=source_fingerprint(root),
        files=[
            dict(
                file=path.relative_to(folder).as_posix(),
                bytes=path.stat().st_size,
                sha256=digest(path),
            )
            for path in files
        ],
    )
    with (folder / "manifest.json").open("x") as stream:
        stream.write(json.dumps(record, sort_keys=True, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return record
