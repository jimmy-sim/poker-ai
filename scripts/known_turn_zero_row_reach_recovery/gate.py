"""Exact-source and publication guards for the isolated PR128 recovery."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_zero_row_reach import gate as prior
from river_generalization.gate import require_archive

CONFIG = Path("configs/known-turn-zero-row-reach-recovery.json")
PROTOCOL = Path("docs/known-turn-zero-row-reach-recovery.md")
CONFIG_SHA256 = "f0340fae0fddc0846ebd96e4605b03d6c711e06c714ed93a69d3121d6f7a6698"
PROTOCOL_SHA256 = "9a7e80343cda34f47061ba6f86b8dbdde595b5ab835d39fb8499808087192258"
PROTOCOL_COMMIT = "8d9f1c8f0ffd2d92e383b8f3667d2a5be5b4960c"
PARENT_MERGE = "110386bdefbd70b7337edb0a67dc8ddce1827505"
PARENT_FINGERPRINT = prior.PARENT_FINGERPRINT
GAMES = prior.GAMES
OUTPUT = Path("results/known-turn-zero-row-reach-recovery")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"


def digest(path: Path) -> str:
    """Hash the exact published file bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Bind the new recovery to the unchanged failed study and four policies."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published zero-row recovery protocol changed")
    for path in (CONFIG, PROTOCOL):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if published != (root / path).read_bytes():
            raise ArithmeticError("zero-row recovery differs from Git publication")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    old = prior.contract(root)
    pins = data["pins"]
    for key, path in (
        ("pr126_contract_sha256", prior.CONFIG),
        ("pr126_protocol_sha256", prior.PROTOCOL),
        ("pr126_failure_manifest_sha256", prior.OUTPUT / "own-failure/manifest.json"),
        ("pr126_final_manifest_sha256", prior.FINAL / "manifest.json"),
        ("uv_lock_sha256", Path("uv.lock")),
    ):
        if digest(root / path) != pins[key]:
            raise ArithmeticError(f"pinned recovery input changed: {key}")
    require_archive(
        root,
        root / prior.OUTPUT / "own-failure",
        "failed_retained",
        prior.source_fingerprint(root),
    )
    require_archive(
        root, root / prior.FINAL, "final_qualified", prior.source_fingerprint(root)
    )
    failure: dict[str, Any] = json.loads(
        (root / prior.OUTPUT / "own-failure/result.json").read_bytes()
    )
    if (
        data["issue"] != 4
        or data["parent_merge"] != PARENT_MERGE
        or data["parent_source_fingerprint"] != prior.source_fingerprint(root)
        or data["inputs"]["order"] != list(GAMES)
        or data["inputs"]["training_work_per_saved_path"] != 40_205_562
        or data["inputs"]["new_training_work"] != 0
        or data["compute"] != old["compute"]
        or data["ranking"] != old["ranking"]
        or data["metrics"] != old["metrics"]
        or not all(
            data[key] is True
            for key in (
                "no_training",
                "no_new_policy",
                "no_new_reference_run",
                "no_unseen_transfer_claim",
                "no_default_promotion",
            )
        )
        or failure["status"] != "inconclusive_implementation_defect"
        or failure["completed_games"] != 0
        or failure["scientific_retry_allowed_under_pr126"] is not False
        or subprocess.run(
            ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
            cwd=root,
            check=False,
        ).returncode
    ):
        raise ArithmeticError("frozen zero-row recovery contract changed")
    return old


def source_files(root: Path) -> dict[str, str]:
    """Pin only the new adapter, its tests and its published prerequisites."""
    contract(root)
    package = sorted((root / "scripts/known_turn_zero_row_reach_recovery").glob("*.py"))
    tests = sorted((root / "tests").glob("test_zero_row_reach_recovery_*.py"))
    entry = root / "scripts/study_known_turn_zero_row_reach_recovery.py"
    paths = package + tests + [entry]
    if (
        len(package) < 6
        or len(tests) < 2
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("isolated recovery source incomplete")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["parent_pr126_fingerprint"] = prior.source_fingerprint(root)
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["contract_sha256"] = digest(root / CONFIG)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Keep the recovery source stable across evidence commits."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean descendant of the verified prospective protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("zero-row recovery requires a clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective zero-row recovery protocol absent")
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
