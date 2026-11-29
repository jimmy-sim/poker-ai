"""Exact-source and ordered publication guards for the fallback test."""

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive

from known_turn_zero_mass_anchor.plan import (
    CONFIG,
    PARENT_FINGERPRINT,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/known-turn-zero-mass-anchor")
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
    """Hash only isolated new code with immutable parent dependency pins."""
    contract(root)
    package = sorted((root / "scripts/known_turn_zero_mass_anchor").glob("*.py"))
    tests = sorted((root / "tests").glob("test_known_turn_zero_mass_anchor_*.py"))
    entries = sorted((root / "scripts").glob("*known_turn_zero_mass_anchor.py"))
    paths = package + tests + entries
    if (
        len(package) < 8
        or len(tests) < 2
        or len(entries) != 1
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("isolated fallback source incomplete")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["parent_pr124_fingerprint"] = PARENT_FINGERPRINT
    result["contract_sha256"] = digest(root / CONFIG)
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Stable across later evidence commits when qualified source is fixed."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require clean protocol ancestry before any outcome-producing stage."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("zero-mass anchor stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective fallback protocol absent")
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
    from known_turn_zero_mass_anchor.forecast import own_forecast

    require_profile(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if saved != own_forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("published fallback own admission changed")


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)


def require_audit_admission(root: Path, fingerprint: str) -> None:
    from known_turn_zero_mass_anchor.forecast import audit_forecast

    require_own(root, fingerprint)
    require_archive(root, root / AUDIT_ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / AUDIT_ADMISSION / "decision.json").read_bytes())
    if saved != audit_forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("published fallback audit admission changed")
