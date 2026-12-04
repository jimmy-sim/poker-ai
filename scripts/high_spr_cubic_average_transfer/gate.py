"""Exact-source and ordered publication guards for the cubic experiment."""

import hashlib
import json
import subprocess
from pathlib import Path

from dcfr_high_spr_80m_new_physical.gate import source_fingerprint as prior_source
from river_generalization.gate import require_archive

from high_spr_cubic_average_transfer.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/high-spr-cubic-average-transfer")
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
    """Fingerprint isolated source/tests and every authenticated old dependency."""
    contract(root)
    files = sorted((root / "scripts/high_spr_cubic_average_transfer").glob("*.py"))
    files += sorted((root / "scripts").glob("*high_spr_cubic_average_transfer.py"))
    files += sorted((root / "tests").glob("test_high_spr_cubic_average_transfer_*.py"))
    if (
        len(files) < 8
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated cubic-average source/tests incomplete")
    items = {path.relative_to(root).as_posix(): digest(path) for path in files}
    items["prior_source_fingerprint"] = prior_source(root)
    items["protocol_sha256"] = digest(root / PROTOCOL)
    items["contract_sha256"] = digest(root / CONFIG)
    items["lock_sha256"] = digest(root / "uv.lock")
    return items


def source_fingerprint(root: Path) -> str:
    """Remain stable across evidence-only commits and selected physical inputs."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require clean published-protocol ancestry in a normal clone."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("cubic-average experiment requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("cubic-average protocol not published first")
    source_fingerprint(root)
    return head


def require_selection(root: Path, fingerprint: str) -> None:
    """Require qualified source and frozen score-free cohort before real paths."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    require_archive(root, root / SELECTION, "selected", fingerprint)
    from high_spr_cubic_average_transfer.plan import frozen_spots

    frozen_spots(root)


def require_admission(root: Path, fingerprint: str) -> None:
    require_selection(root, fingerprint)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
