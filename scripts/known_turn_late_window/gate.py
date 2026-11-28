"""Exact-source, ordered-publication and no-retry gates for the suffix readout."""

import hashlib
import json
import subprocess
from pathlib import Path

from known_turn_collision_medium_transfer.gate import (
    source_fingerprint as parent_fingerprint,
)
from river_generalization.gate import require_archive

from known_turn_late_window.plan import (
    CONFIG,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

OUTPUT = Path("results/known-turn-late-window-readout")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
AUDIT_ADMISSION = OUTPUT / "audit-admission"
NATIVE = OUTPUT / "native"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"
PARENT_FINGERPRINT = "4ab36412d18231aada57b9cc4a4e96c9491f3e37418f8794e7768d3d19073eb0"


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint only isolated reader code plus immutable parent source."""
    contract(root)
    package = sorted((root / "scripts/known_turn_late_window").glob("*.py"))
    tests = sorted((root / "tests").glob("test_known_turn_late_window_*.py"))
    entrypoints = sorted((root / "scripts").glob("*known_turn_late_window.py"))
    paths = package + tests + entrypoints
    if (
        len(package) < 6
        or len(tests) < 2
        or len(entrypoints) < 1
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("closed late-window source incomplete")
    old = parent_fingerprint(root)
    if old != PARENT_FINGERPRINT:
        raise ArithmeticError("historical PR116 exact-turn source changed")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["prior_pr116_fingerprint"] = old
    result["contract_sha256"] = digest(root / CONFIG)
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Stay stable over evidence-only commits and historical source pins."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean published protocol descendant at every stage."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("late-window stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective late-window protocol absent")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    from known_turn_late_window.forecast import own_forecast

    require_proof(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if saved != own_forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("published own admission changed")


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)


def require_audit_admission(root: Path, fingerprint: str) -> None:
    from known_turn_late_window.forecast import audit_forecast

    require_own(root, fingerprint)
    require_archive(root, root / AUDIT_ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / AUDIT_ADMISSION / "decision.json").read_bytes())
    if saved != audit_forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("published reference admission changed")
