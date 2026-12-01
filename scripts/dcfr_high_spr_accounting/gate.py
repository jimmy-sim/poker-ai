"""Exact-source and ordered publication guards for the high-SPR study."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive as require_archive

from dcfr_high_spr_accounting.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/dcfr-high-spr-accounting-transfer")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
AUDIT_ADMISSION = OUTPUT / "audit-admission"
NATIVE = OUTPUT / "native"
REPORT = OUTPUT / "report"


def source_files(root: Path) -> dict[str, str]:
    """Bind new isolated code/tests, old learner pins and the frozen protocol."""
    data = contract(root)
    files = sorted((root / "scripts/dcfr_high_spr_accounting").glob("*.py"))
    files += sorted((root / "scripts").glob("*dcfr_high_spr_accounting.py"))
    files += sorted((root / "tests").glob("test_dcfr_high_spr_accounting_*.py"))
    if (
        len(files) < 7
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated high-SPR source or tests incomplete")
    items = {path.relative_to(root).as_posix(): digest(path) for path in files}
    items["signed_source_fingerprint"] = data["historical_source_fingerprints"][
        "signed_control"
    ]
    items["dcfr_source_fingerprint"] = data["historical_source_fingerprints"][
        "dcfr_candidate"
    ]
    items["protocol_sha256"] = digest(root / PROTOCOL)
    items["contract_sha256"] = digest(root / CONFIG)
    items["lock_sha256"] = digest(root / "uv.lock")
    return items


def source_fingerprint(root: Path) -> str:
    """Stay stable over evidence-only commits on identical tested code."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean normal clone descended from the published protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("high-SPR study requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("high-SPR protocol not published first")
    source_fingerprint(root)
    return head


def require_admission(root: Path, fingerprint: str) -> None:
    """Require all published pre-own checkpoints in their original order."""
    for folder, status in (
        (SOURCE, "source_qualified"),
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    """Require the own archive before comparison-only reference work."""
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
