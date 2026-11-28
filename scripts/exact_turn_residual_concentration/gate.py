"""Exact-source and ordered archive gates for the read-only residual map."""

import hashlib
import json
import subprocess
from pathlib import Path

from known_turn_clipped_transfer.gate import source_fingerprint as parent_fingerprint
from river_generalization.gate import require_archive

from exact_turn_residual_concentration.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/exact-turn-residual-concentration")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"
PARENT_FINGERPRINT = "97db9310f7f0941111bce2c982fce455b94af3d1413f83703fde958bf9a21af8"


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint only new diagnostic code and immutable parent dependencies."""
    contract(root)
    package = sorted((root / "scripts/exact_turn_residual_concentration").glob("*.py"))
    tests = sorted((root / "tests").glob("test_exact_turn_residual_concentration_*.py"))
    entrypoints = sorted(
        (root / "scripts").glob("*exact_turn_residual_concentration.py")
    )
    paths = package + tests + entrypoints
    if (
        len(package) < 6
        or len(tests) < 2
        or len(entrypoints) < 1
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("closed diagnostic source incomplete")
    old = parent_fingerprint(root)
    if old != PARENT_FINGERPRINT:
        raise ArithmeticError("historical clipped-regret source changed")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["prior_pr121_fingerprint"] = old
    result["contract_sha256"] = digest(root / CONFIG)
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Remain stable over evidence and report-only commits."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean descendant of the published prospective contract."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("diagnostic stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective protocol absent from ancestry")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    """Demand published, exact-source local, optional and hosted receipt."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    """Require a published fictional-only proof before real input reading."""
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    """Recompute the fixed forecast from its published old report clock."""
    from exact_turn_residual_concentration.forecast import forecast

    require_proof(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if saved != forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("data-only admission changed")
