"""Exact-source and ordered publication guards for the 80m study."""

import hashlib
import json
import subprocess
from pathlib import Path

from known_turn_collision_medium_transfer.gate import (
    source_fingerprint as control_fingerprint,
)
from known_turn_standard_dcfr.gate import source_fingerprint as dcfr_fingerprint
from river_generalization.gate import require_archive

from known_turn_dcfr_80m.plan import CONFIG, PROTOCOL, PROTOCOL_COMMIT, contract, digest

OUTPUT = Path("results/known-turn-dcfr-80m")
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
    """Bind only new adapters/tests and the unchanged historical source tree."""
    contract(root)
    paths = sorted((root / "scripts/known_turn_dcfr_80m").glob("*.py"))
    paths += sorted((root / "scripts").glob("*known_turn_dcfr_80m.py"))
    paths += sorted((root / "tests").glob("test_known_turn_dcfr_80m_*.py"))
    if (
        len(paths) < 6
        or len(paths) != len(set(paths))
        or any(not item.is_file() or item.is_symlink() for item in paths)
    ):
        raise ArithmeticError("isolated 80m source or synthetic tests incomplete")
    items = {item.relative_to(root).as_posix(): digest(item) for item in paths}
    items["control_source_fingerprint"] = control_fingerprint(root)
    items["dcfr_source_fingerprint"] = dcfr_fingerprint(root)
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
    """Require a clean normal clone descended from the prospective protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("80m study requires a clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("80m protocol was not published before source")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    """Require published exact-source base, optional, hooks and hosted gates."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    """Require the fictional proof after source qualification."""
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_profile(root: Path, fingerprint: str) -> None:
    """Require all 24 bounded profile paths before admission."""
    require_proof(root, fingerprint)
    require_archive(root, root / PROFILE, "profile_published", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    """Require a separately published conservative compute admission."""
    require_profile(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    """Require all own policies before a comparison-only reference call."""
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
