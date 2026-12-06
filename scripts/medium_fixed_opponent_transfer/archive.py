"""Build byte-complete stage manifests without replacing existing evidence."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.gate import source_fingerprint
from medium_fixed_opponent_transfer.plan import digest


def manifest(root: Path, folder: Path, status: str) -> dict[str, Any]:
    """Describe every retained stage member for git/remote byte verification."""
    if (
        folder.is_symlink()
        or not folder.is_dir()
        or (folder / "manifest.json").exists()
    ):
        raise ArithmeticError("missing, linked or already packaged stage")
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    if not files or any(path.is_symlink() for path in files):
        raise ArithmeticError("stage has no files or includes a linked member")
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
    target = folder / "manifest.json"
    with target.open("x") as stream:
        stream.write(json.dumps(record, sort_keys=True, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return record
