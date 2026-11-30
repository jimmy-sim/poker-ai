"""Exact-source and publication guards for the isolated residual map."""

import hashlib
import json
import subprocess
from pathlib import Path

from known_mixture_residual_map.gate import source_fingerprint as prior_map_fingerprint
from known_turn_standard_dcfr.gate import source_fingerprint as prior_dcfr_fingerprint
from river_generalization.gate import require_archive

from dcfr_final_residual_map.plan import PROTOCOL_COMMIT, contract, digest

OUTPUT = Path("results/dcfr-final-residual-map")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
REPORT_SOURCE = OUTPUT / "report-source-checks"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"


def source_fingerprint(root: Path) -> str:
    """Bind only this adapter and its tests, stable across evidence commits."""
    contract(root)
    files = sorted((root / "scripts/dcfr_final_residual_map").glob("*.py"))
    tests = sorted((root / "tests").glob("test_dcfr_final_residual_map_*.py"))
    entrypoints = sorted((root / "scripts").glob("*dcfr_final_residual_map.py"))
    if len(files) < 4 or not tests or not entrypoints:
        raise ArithmeticError("isolated residual-map source incomplete")
    paths = files + tests + entrypoints
    if any(not path.is_file() or path.is_symlink() for path in paths):
        raise ArithmeticError("invalid residual-map source path")
    items = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    items["contract_sha256"] = digest(root / "configs/dcfr-final-residual-map.json")
    items["protocol_sha256"] = digest(root / "docs/dcfr-final-residual-map.md")
    items["lock_sha256"] = digest(root / "uv.lock")
    items["prior_map_source_fingerprint"] = prior_map_fingerprint(root)
    items["prior_dcfr_source_fingerprint"] = prior_dcfr_fingerprint(root)
    return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean normal clone descended from the prospective commit."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("residual-map measurement requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective protocol is not an ancestor")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    """Require published exact-source qualification."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    """Require fictional proof after source qualification."""
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    """Recompute the separately published conservative forecast."""
    require_proof(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    from dcfr_final_residual_map.admission import forecast

    saved = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if saved != forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("residual-map admission changed")
