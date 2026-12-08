"""Exact-source and history-preserving publication gates for issue #186."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from river_generalization.gate import require_archive

from medium_dcfr_new_cohort.plan import (
    EXCLUSIONS,
    OUTPUT,
    PROTOCOL,
    PROTOCOL_COMMIT,
    contract,
    digest,
)

SOURCE = OUTPUT / "source-checks"
SELECTION = OUTPUT / "selection"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
RETURN_PROFILE = OUTPUT / "return-profile"
RETURN_ADMISSION = OUTPUT / "return-admission"
RETURNS = OUTPUT / "returns"
NATIVE = OUTPUT / "native"
NATIVE_PROFILE = OUTPUT / "native-profile"
NATIVE_ADMISSION = OUTPUT / "native-admission"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"


def source_files(root: Path) -> dict[str, str]:
    """Bind only new isolated source/tests plus immutable predecessors."""
    contract(root)
    files = sorted((root / "scripts/medium_dcfr_new_cohort").glob("*.py"))
    files += sorted((root / "scripts").glob("*medium_dcfr_new_cohort*.py"))
    files += sorted((root / "tests").glob("test_medium_dcfr_new_cohort*.py"))
    if (
        len(files) < 5
        or len(files) != len(set(files))
        or any(not p.is_file() or p.is_symlink() for p in files)
    ):
        raise ArithmeticError("isolated source/test inventory incomplete")
    items = {p.relative_to(root).as_posix(): digest(p) for p in files}
    items["protocol_sha256"] = digest(root / PROTOCOL)
    items["exclusions_sha256"] = digest(root / EXCLUSIONS)
    items["lock_sha256"] = digest(root / "uv.lock")
    from medium_dcfr_new_cohort.plan import (
        DCFR_FINGERPRINT,
        SIGNED_FINGERPRINT,
    )

    items["signed_source_fingerprint"] = SIGNED_FINGERPRINT
    items["dcfr_source_fingerprint"] = DCFR_FINGERPRINT
    return items


def source_fingerprint(root: Path) -> str:
    """Stable across evidence-only commits while implementation stays exact."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean descendant of the prospective publication."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("issue186 stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective protocol publication missing")
    source_fingerprint(root)
    return head


def require_source(root: Path, fingerprint: str) -> None:
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)


def require_selection(root: Path, fingerprint: str) -> None:
    require_source(root, fingerprint)
    require_archive(root, root / SELECTION, "selected", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    require_selection(root, fingerprint)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_own(root: Path, fingerprint: str) -> None:
    require_admission(root, fingerprint)
    require_archive(root, root / OWN, "own_published", fingerprint)


def require_returns_admission(root: Path, fingerprint: str) -> None:
    require_own(root, fingerprint)
    for folder, status in (
        (RETURN_PROFILE, "profile_published"),
        (RETURN_ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)


def require_native_admission(root: Path, fingerprint: str) -> None:
    """Keep the comparison-only audit behind all published own evidence."""
    require_returns_admission(root, fingerprint)
    for folder, status in (
        (RETURNS, "returns_published"),
        (NATIVE_PROFILE, "profile_published"),
        (NATIVE_ADMISSION, "admitted"),
    ):
        require_archive(root, root / folder, status, fingerprint)
    classification = json.loads((root / RETURNS / "classification.json").read_bytes())
    if classification.get("status") == "negative":
        raise ArithmeticError("negative own result ends comparison before reference")
