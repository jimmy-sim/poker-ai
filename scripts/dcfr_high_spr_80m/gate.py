"""Exact-source and publication-order guards for the high-SPR 80m study."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive as require_archive

from dcfr_high_spr_80m.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/dcfr-high-spr-80m")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
AUDIT_ADMISSION = OUTPUT / "audit-admission"
NATIVE = OUTPUT / "native"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Bind isolated code/tests and immutable earlier learner dependencies."""
    data = contract(root)
    files = sorted((root / "scripts/dcfr_high_spr_80m").glob("*.py"))
    files += sorted((root / "scripts").glob("*dcfr_high_spr_80m.py"))
    files += sorted((root / "tests").glob("test_dcfr_high_spr_80m_*.py"))
    if (
        len(files) < 8
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated high-SPR 80m source/tests incomplete")
    items = {path.relative_to(root).as_posix(): digest(path) for path in files}
    items.update(data["historical_source_fingerprints"])
    items["protocol_sha256"] = digest(root / PROTOCOL)
    items["contract_sha256"] = digest(root / CONFIG)
    items["lock_sha256"] = digest(root / "uv.lock")
    return items


def source_fingerprint(root: Path) -> str:
    """Stay stable across evidence-only commits after source qualification."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean descendant of the published protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("high-SPR 80m stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("80m protocol must be published first")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    """Block real proof and profile work before qualified-source receipt."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    """Require every independently published predecessor to own work."""
    require_source(root, fingerprint)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    """Require published own policies before reference comparison."""
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
