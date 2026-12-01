"""Source and publication guards for the known-template survey."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive as require_archive

from dcfr_80m_template_survey.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/dcfr-80m-known-template-survey")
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
    """Bind new isolated adapters/tests and immutable historical sources."""
    data = contract(root)
    files = sorted((root / "scripts/dcfr_80m_template_survey").glob("*.py"))
    files += sorted((root / "scripts").glob("*dcfr_80m_template_survey.py"))
    files += sorted((root / "tests").glob("test_dcfr_80m_template_survey_*.py"))
    if (
        len(files) < 6
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated survey source or tests incomplete")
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
    """Stay stable over evidence-only commits on identical qualified code."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean clone descended from the published protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("known-template survey requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("survey protocol not published before source")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_profile(root: Path, fingerprint: str) -> None:
    require_proof(root, fingerprint)
    require_archive(root, root / PROFILE, "profile_published", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    require_profile(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
