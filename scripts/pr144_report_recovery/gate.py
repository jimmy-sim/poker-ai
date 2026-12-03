"""Pin and authenticate PR #144's stopped, published evidence before replay."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m_new_physical.gate import (
    ADMISSION,
    AUDIT_ADMISSION,
    NATIVE,
    OWN,
    PROFILE,
    PROOF,
    SELECTION,
    SOURCE,
    clean_head,
    require_archive,
    source_fingerprint,
)

ORIGINAL_HEAD = "7357ab541a875667a61b29ff3ee51e72833fdb69"
ORIGINAL_FINGERPRINT = (
    "6a28a881ea54f0b7adcd0b6e7b423e32e715ca5bbcbef9b47a17285da4ec42c7"
)
PINNED = {
    "docs/dcfr-high-spr-80m-new-physical.md": (
        "515920b1bdf0ac25f54a87cc9d134646b73416defa36a2eb2e00c20d9144d05c"
    ),
    "scripts/dcfr_high_spr_80m_new_physical/report.py": (
        "83ae7e7c37707227ea36635d784019c445631f2dad4566f71da2739cf969ed79"
    ),
    "results/dcfr-high-spr-80m-new-physical/own/manifest.json": (
        "edc220e93c8809d9be7f203c71bf4bad335b5a4947baa84ea9c596cdcb789544"
    ),
    "results/dcfr-high-spr-80m-new-physical/native/manifest.json": (
        "427c7310890dfa1697d105856a4f9eceafef2ef13338670f89f4c3fc571979d8"
    ),
    "results/dcfr-high-spr-80m-new-physical/stop/manifest.json": (
        "e0de027b372371c8bd5d088c89042a45c7707ce86dd74ba227c929ba480a2e93"
    ),
    "results/dcfr-high-spr-80m-new-physical/own/raw/started.json": (
        "25a53709dae5bf9e85c6c63386315ad0b5fc697c9be825092418c7b54b438409"
    ),
}
STAGES = (
    (SOURCE, "source_qualified"),
    (SELECTION, "selected"),
    (PROOF, "proof_passed"),
    (PROFILE, "profile_published"),
    (ADMISSION, "admitted"),
    (OWN, "own_published"),
    (AUDIT_ADMISSION, "admitted"),
    (NATIVE, "native_audited"),
    (Path("results/dcfr-high-spr-80m-new-physical/stop"), "stopped_inconclusive"),
)


def digest(path: Path) -> str:
    """Hash exact bytes, failing closed for missing files."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_record(folder: Path, record: str, expected: str) -> None:
    """Reject missing, changed or unlisted immutable archive members."""
    manifest: dict[str, Any] = json.loads((folder / "manifest.json").read_bytes())
    rows = [row for row in manifest["files"] if row["file"] == record]
    if len(rows) != 1 or rows[0]["sha256"] != expected:
        raise ArithmeticError("required archive record absent or changed")
    path = folder / record
    if not path.is_file() or path.is_symlink():
        raise ArithmeticError("required archive record is missing or linked")
    if path.stat().st_size != rows[0]["bytes"] or digest(path) != expected:
        raise ArithmeticError("required archive record bytes changed")


def authenticate(root: Path) -> dict[str, str]:
    """Require exact published ancestors, complete archive inventories and pins."""
    head = clean_head(root)
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", ORIGINAL_HEAD, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("stopped PR144 source is not an ancestor")
    if source_fingerprint(root) != ORIGINAL_FINGERPRINT:
        raise ArithmeticError("original PR144 source fingerprint changed")
    for relative, expected in PINNED.items():
        if digest(root / relative) != expected:
            raise ArithmeticError(f"pinned historical evidence changed: {relative}")
    for folder, status in STAGES:
        require_archive(root, root / folder, status, ORIGINAL_FINGERPRINT)
    own = root / OWN
    check_record(
        own,
        "raw/started.json",
        PINNED[f"{OWN.as_posix()}/raw/started.json"],
    )
    stopped: dict[str, Any] = json.loads(
        (root / STAGES[-1][0] / "failure.json").read_bytes()
    )
    if (
        stopped["report_attempts"] != 1
        or stopped["report_exit_code"] != 1
        or stopped["source_fingerprint"] != ORIGINAL_FINGERPRINT
    ):
        raise ArithmeticError("original stopped attempt changed")
    return {"head": head, "source_fingerprint": ORIGINAL_FINGERPRINT}
