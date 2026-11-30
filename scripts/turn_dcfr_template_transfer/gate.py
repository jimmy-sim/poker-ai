"""Exact-source and stage-publication guards for physical-input transfer."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_collision_medium_transfer.gate import (
    source_fingerprint as pr116_fingerprint,
)
from known_turn_standard_dcfr.gate import source_fingerprint as pr129_fingerprint
from river_generalization.gate import require_archive as require_archive
from turn_dcfr_physical_transfer.gate import source_fingerprint as pr130_fingerprint

from turn_dcfr_template_transfer.plan import (
    CONFIG,
    GAMES,
    PARENT,
    PROTOCOL,
    PROTOCOL_COMMIT,
    SPOTS,
    contract,
    digest,
)

OUTPUT = Path("results/turn-dcfr-template-transfer")
SOURCE = OUTPUT / "source-checks"
SCREEN = OUTPUT / "screen"
PROOF = OUTPUT / "own-proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
AUDIT_ADMISSION = OUTPUT / "audit-admission"
NATIVE = OUTPUT / "native"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"
FREEZE = Path("configs/turn-dcfr-template-transfer-freeze.json")
ENTRYPOINTS = (
    "scripts/prepare_turn_dcfr_template_transfer.py",
    "scripts/study_turn_dcfr_template_transfer.py",
    "scripts/audit_turn_dcfr_template_transfer.py",
    "scripts/report_turn_dcfr_template_transfer.py",
)
REUSED_SOURCES = (
    "scripts/turn_collision_transfer_selection.py",
    "scripts/river_generalization/selection.py",
    "scripts/river_strength/representation.py",
    "scripts/turn_exact_transfer/representation.py",
    "scripts/turn_exact_transfer/capture.py",
    "scripts/known_turn_standard_dcfr/learning.py",
    "scripts/known_turn_standard_dcfr/learning_kernel.py",
    "scripts/known_turn_standard_dcfr/capture.py",
    "scripts/known_turn_standard_dcfr/proof.py",
)
PR116_FINGERPRINT = "4ab36412d18231aada57b9cc4a4e96c9491f3e37418f8794e7768d3d19073eb0"
PR129_FINGERPRINT = "65e92eb5ee697e9391952b5b34a7fd4d612d2dc88000bde06f0b598ece732feb"
PR130_FINGERPRINT = "58e57e8f6d04b5585c592566cf06e754b70cb1bc7041a51b4f31455fbfff9476"


def clean_revision(root: Path) -> str:
    """Require a clean descendant of the exact published prospective protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("template-transfer stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    for ancestor in (PARENT, PROTOCOL_COMMIT):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ancestor, head],
            cwd=root,
            check=False,
        ).returncode:
            raise ArithmeticError("required template-transfer ancestor absent")
    contract(root)
    return head


def source_files(root: Path) -> dict[str, str]:
    """Fingerprint new isolated source/tests and frozen reused dependencies."""
    contract(root)
    if pr116_fingerprint(root) != PR116_FINGERPRINT:
        raise ArithmeticError("historical PR116 source pin changed")
    if pr129_fingerprint(root) != PR129_FINGERPRINT:
        raise ArithmeticError("historical PR129 source pin changed")
    if pr130_fingerprint(root) != PR130_FINGERPRINT:
        raise ArithmeticError("historical PR130 source pin changed")
    package = sorted((root / "scripts/turn_dcfr_template_transfer").glob("*.py"))
    tests = sorted((root / "tests").glob("test_turn_dcfr_template_transfer_*.py"))
    files = package + tests + [root / name for name in ENTRYPOINTS]
    files += [root / CONFIG, root / PROTOCOL, root / "uv.lock"]
    files += [root / name for name in REUSED_SOURCES]
    if (
        len(package) < 6
        or len(tests) < 2
        or len(files) != len(set(files))
        or any(not path.is_file() or path.is_symlink() for path in files)
    ):
        raise ArithmeticError("isolated template-transfer source incomplete")
    hashes = {path.relative_to(root).as_posix(): digest(path) for path in files}
    hashes["historical_pr116"] = PR116_FINGERPRINT
    hashes["historical_pr129"] = PR129_FINGERPRINT
    hashes["historical_pr130"] = PR130_FINGERPRINT
    return hashes


def source_fingerprint(root: Path) -> str:
    """Stay stable across subsequent evidence-only publication checkpoints."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def require_frozen(root: Path, fingerprint: str) -> dict[str, Any]:
    """Bind new template inputs to the full first-eligible screen archive."""
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    require_archive(root, root / SCREEN, "screen_selected", fingerprint)
    data: dict[str, Any] = json.loads((root / FREEZE).read_bytes())
    screen: dict[str, Any] = json.loads((root / SCREEN / "result.json").read_bytes())
    if (
        data["status"] != "frozen"
        or data["source_fingerprint"] != fingerprint
        or data["screen_result_sha256"] != digest(root / SCREEN / "result.json")
        or data["selected"] != screen["selected"]
        or len(data["spot_sha256"]) != len(GAMES)
        or set(data["spot_sha256"])
        != {(SPOTS / f"{game}.json").as_posix() for game in GAMES}
    ):
        raise ArithmeticError("published template-transfer cohort changed")
    for name, expected in data["spot_sha256"].items():
        if digest(root / name) != expected:
            raise ArithmeticError("frozen template input changed: " + name)
    return data


def require_admission(root: Path, fingerprint: str) -> dict[str, Any]:
    """Recompute strict admission from separately published full profile."""
    from turn_dcfr_template_transfer.forecast import forecast

    require_frozen(root, fingerprint)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    decision: dict[str, Any] = json.loads(
        (root / ADMISSION / "decision.json").read_bytes()
    )
    if forecast(profile) != decision or decision["status"] != "admitted":
        raise ArithmeticError("published template-transfer admission changed")
    return decision


def require_own(root: Path, fingerprint: str) -> None:
    """Keep all paired own policies published before any reference use."""
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)
