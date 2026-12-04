"""Bind isolated source and ordered published evidence for PR151."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from high_spr_river_loss_redistribution.plan import verify_manifest

from high_spr_street_splice.plan import AMENDMENT, OUTPUT_ROOT, PROTOCOL, require_inputs

SOURCE = OUTPUT_ROOT / "source-checks"
PROOF = OUTPUT_ROOT / "proof"
ADMISSION = OUTPUT_ROOT / "admission"
OWN = OUTPUT_ROOT / "own"
AUDIT_ADMISSION = OUTPUT_ROOT / "audit-admission"
NATIVE = OUTPUT_ROOT / "native"
REPORT = OUTPUT_ROOT / "report"
FINAL = OUTPUT_ROOT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint only new implementation, tests and immutable protocol."""
    require_inputs(root)
    files = sorted((root / "scripts/high_spr_street_splice").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_street_splice.py"))
    files += sorted((root / "tests").glob("test_high_spr_street_splice_*.py"))
    if len(files) < 5 or any(not item.is_file() or item.is_symlink() for item in files):
        raise ArithmeticError("isolated PR151 source/test inventory incomplete")
    result = {
        item.relative_to(root).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in files
    }
    result["protocol_sha256"] = hashlib.sha256(
        (root / PROTOCOL).read_bytes()
    ).hexdigest()
    result["amendment_sha256"] = hashlib.sha256(
        (root / AMENDMENT).read_bytes()
    ).hexdigest()
    return result


def source_fingerprint(root: Path) -> str:
    """Keep source identity stable across evidence-only commits."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Reject dirty source and require published prospective ancestry."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("PR151 stage requires clean committed checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    source_fingerprint(root)
    return head


def require_stage(root: Path, stage: Path, status: str, source: str) -> dict[str, Any]:
    """Authenticate a committed ancestor archive and every member byte."""
    folder = root / stage
    manifest_path = folder / "manifest.json"
    digest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    manifest = verify_manifest(folder, digest, status)
    if manifest.get("source_fingerprint") != source:
        raise ArithmeticError("PR151 stage source fingerprint changed")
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
        != manifest_path.read_bytes()
    ):
        raise ArithmeticError("PR151 archive not published at ancestor")
    return manifest
