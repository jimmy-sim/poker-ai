"""Exact isolated source and ordered archive guards for PR #152."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_river_loss_redistribution.plan import verify_manifest

from high_spr_splice_turn_loss.plan import OUTPUT_ROOT, PROTOCOL, require_inputs

SOURCE = OUTPUT_ROOT / "source-checks"
PROOF = OUTPUT_ROOT / "proof"
ADMISSION = OUTPUT_ROOT / "admission"
RAW = OUTPUT_ROOT / "raw"
REPORT = OUTPUT_ROOT / "report"
FINAL = OUTPUT_ROOT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint only new implementation/tests and the immutable protocol."""
    require_inputs(root)
    files = sorted((root / "scripts/high_spr_splice_turn_loss").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_splice_turn_loss.py"))
    files += sorted((root / "tests").glob("test_high_spr_splice_turn_loss_*.py"))
    if len(files) < 5 or any(not item.is_file() or item.is_symlink() for item in files):
        raise ArithmeticError("isolated PR152 source/test inventory incomplete")
    result = {
        item.relative_to(root).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in files
    }
    result["protocol_sha256"] = hashlib.sha256(
        (root / PROTOCOL).read_bytes()
    ).hexdigest()
    return result


def source_fingerprint(root: Path) -> str:
    """Bind every source-bound stage to unchanged tested source bytes."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean committed checkout and published prospective ancestry."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("PR152 stage requires clean committed checkout")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True)
    source_fingerprint(root)
    return head.strip()


def require_stage(root: Path, stage: Path, status: str, source: str) -> dict[str, Any]:
    """Authenticate every member of a published exact-source stage."""
    folder = root / stage
    manifest_path = folder / "manifest.json"
    raw = manifest_path.read_bytes()
    manifest = verify_manifest(folder, hashlib.sha256(raw).hexdigest(), status)
    if manifest.get("source_fingerprint") != source:
        raise ArithmeticError("PR152 stage source fingerprint changed")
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
        != raw
    ):
        raise ArithmeticError("PR152 archive not published at ancestor")
    return manifest
