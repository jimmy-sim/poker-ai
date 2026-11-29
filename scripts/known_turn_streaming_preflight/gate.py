"""Ordered exact-source and no-retry resource-stage guards."""

import hashlib
import json
import subprocess
from pathlib import Path

from known_turn_late_window.plan import digest
from river_generalization.gate import require_archive

from known_turn_streaming_preflight.plan import (
    CONFIG,
    PARENT_FINGERPRINT,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
)

OUTPUT = Path("results/known-turn-streaming-preflight")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
REPORT = OUTPUT / "report"


def source_files(root: Path) -> dict[str, str]:
    """Bind only new isolated code while preserving PR123's fingerprint."""
    contract(root)
    package = sorted((root / "scripts/known_turn_streaming_preflight").glob("*.py"))
    tests = sorted((root / "tests").glob("test_known_turn_streaming_preflight_*.py"))
    entrypoints = sorted((root / "scripts").glob("*known_turn_streaming_preflight.py"))
    paths = package + tests + entrypoints
    if (
        len(package) < 6
        or len(tests) < 2
        or len(entrypoints) != 1
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("closed serial resource source incomplete")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["prior_pr123_fingerprint"] = PARENT_FINGERPRINT
    result["contract_sha256"] = digest(root / CONFIG)
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Remain stable across evidence-only commits on identical source."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean published protocol descendant at each real stage."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("serial resource stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("serial resource protocol absent")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_proof(root: Path, fingerprint: str) -> None:
    require_source(root, fingerprint)
    require_archive(root, root / PROOF, "proof_passed", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    from known_turn_streaming_preflight.forecast import forecast

    require_proof(root, fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    saved = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if saved != forecast(root) or saved["status"] != "admitted":
        raise ArithmeticError("published serial resource admission changed")
