"""Bind PR150's isolated diagnostic source and ordered evidence stages."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_river_loss_redistribution.plan import (
    OUTPUT_ROOT,
    PINS,
    PROTOCOL,
    require_inputs,
    verify_manifest,
)

SOURCE = OUTPUT_ROOT / "source-checks"
ADMISSION = OUTPUT_ROOT / "admission"
RAW = OUTPUT_ROOT / "raw"
FINAL = OUTPUT_ROOT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint only new isolated code, tests and immutable protocol pins."""
    require_inputs(root)
    files = sorted((root / "scripts/high_spr_river_loss_redistribution").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_river_loss_redistribution.py"))
    files += sorted(
        (root / "tests").glob("test_high_spr_river_loss_redistribution_*.py")
    )
    if (
        len(files) < 7
        or len(files) != len(set(files))
        or any(not item.is_file() or item.is_symlink() for item in files)
    ):
        raise ArithmeticError("isolated diagnostic code/test inventory incomplete")
    inventory = {
        item.relative_to(root).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in files
    }
    inventory["protocol_sha256"] = hashlib.sha256(
        (root / PROTOCOL).read_bytes()
    ).hexdigest()
    inventory.update({f"prerequisite:{name}": digest for name, digest in PINS.items()})
    return inventory


def source_fingerprint(root: Path) -> str:
    """Keep identity stable across evidence-only commits."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Reject unpublished source and require the prospective protocol ancestor."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("PR150 stage requires clean committed checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    source_fingerprint(root)
    return head


def require_stage(root: Path, stage: Path, status: str, source: str) -> dict[str, Any]:
    """Authenticate a published archive and its exact isolated source."""
    folder = root / stage
    digest = hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest()
    manifest = verify_manifest(folder, digest, status)
    if manifest.get("source_fingerprint") != source:
        raise ArithmeticError("PR150 stage source fingerprint changed")
    relative = (stage / "manifest.json").as_posix()
    introducing = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", relative], cwd=root, text=True
    ).strip()
    if (
        not introducing
        or subprocess.run(
            ["git", "merge-base", "--is-ancestor", introducing, "HEAD"],
            cwd=root,
            check=False,
        ).returncode
        or subprocess.check_output(
            ["git", "show", f"{introducing}:{relative}"], cwd=root
        )
        != (folder / "manifest.json").read_bytes()
    ):
        raise ArithmeticError("PR150 archive not published at ancestor")
    return manifest
