"""Exact-source and ordered publication guards for physical transfer."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive as require_archive

from dcfr_high_spr_physical_transfer.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/dcfr-high-spr-physical-transfer")
SOURCE = OUTPUT / "source-checks"
SELECTION = OUTPUT / "selection"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
AUDIT_ADMISSION = OUTPUT / "audit-admission"
NATIVE = OUTPUT / "native"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Bind only new isolated source/tests plus immutable predecessors."""
    data = contract(root)
    files = sorted((root / "scripts/dcfr_high_spr_physical_transfer").glob("*.py"))
    files += sorted((root / "scripts").glob("*dcfr_high_spr_physical_transfer.py"))
    files += sorted((root / "tests").glob("test_dcfr_high_spr_physical_transfer_*.py"))
    if (
        len(files) < 8
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated physical-transfer source/tests incomplete")
    items = {path.relative_to(root).as_posix(): digest(path) for path in files}
    items["signed_source_fingerprint"] = data["historical_source_fingerprints"][
        "signed_control"
    ]
    items["dcfr_source_fingerprint"] = data["historical_source_fingerprints"][
        "dcfr_candidate"
    ]
    items["pr140_source_fingerprint"] = data["pr140_isolated_source_fingerprint"]
    items["protocol_sha256"] = digest(root / PROTOCOL)
    items["contract_sha256"] = digest(root / CONFIG)
    items["lock_sha256"] = digest(root / "uv.lock")
    return items


def source_fingerprint(root: Path) -> str:
    """Stay stable across selection and evidence-only commits."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean published-protocol descendant in a normal clone."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("physical transfer requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("physical-transfer protocol not published first")
    source_fingerprint(root)
    return head


def require_selection(root: Path, fingerprint: str) -> None:
    """Require source and score-free cohort publication before proof."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    require_archive(root, root / SELECTION, "selected", fingerprint)
    from dcfr_high_spr_physical_transfer.plan import frozen_spots

    frozen_spots(root)


def require_admission(root: Path, fingerprint: str) -> None:
    """Require all published pre-own checkpoints in their original order."""
    require_selection(root, fingerprint)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    """Require every own policy before comparison-only reference work."""
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
