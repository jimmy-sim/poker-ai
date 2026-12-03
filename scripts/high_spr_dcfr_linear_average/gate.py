"""Source identity and publication-order guards for gamma-one DCFR."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive as require_archive

from high_spr_dcfr_linear_average.plan import (
    OUTPUT_ROOT,
    PINS,
    PROTOCOL,
    require_protocol,
)

SOURCE = OUTPUT_ROOT / "corrected-source-checks"
PROOF = OUTPUT_ROOT / "proof"
PROFILE = OUTPUT_ROOT / "profile"
ADMISSION = OUTPUT_ROOT / "admission"
OWN = OUTPUT_ROOT / "own"
AUDIT_ADMISSION = OUTPUT_ROOT / "audit-admission"
NATIVE = OUTPUT_ROOT / "native"
REPORT = OUTPUT_ROOT / "report"
FINAL = OUTPUT_ROOT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Bind isolated implementation and tests without changing historical pins."""
    require_protocol(root)
    files = sorted((root / "scripts/high_spr_dcfr_linear_average").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_dcfr_linear_average.py"))
    files += sorted((root / "tests").glob("test_high_spr_dcfr_linear_average_*.py"))
    if (
        len(files) < 8
        or len(files) != len(set(files))
        or any(not file.is_file() or file.is_symlink() for file in files)
    ):
        raise ArithmeticError("gamma-one isolated source/test inventory incomplete")
    items = {
        file.relative_to(root).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in files
    }
    items["protocol_sha256"] = hashlib.sha256(
        (root / PROTOCOL).read_bytes()
    ).hexdigest()
    for relative, digest in PINS.items():
        items[f"prerequisite:{relative.as_posix()}"] = digest
    return items


def source_fingerprint(root: Path) -> str:
    """Stay constant across evidence-only commits at the same tested source."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require committed source and prospective protocol ancestry."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("gamma-one stage requires a clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    """Require published exact-source local and hosted qualification."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    require_proof(root, fingerprint)
    require_archive(root, root / PROFILE, "profile_published", fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
