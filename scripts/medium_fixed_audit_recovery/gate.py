"""Exact-source and immutable archive gates for the separate issue #184 audit."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from medium_fixed_audit_recovery.plan import (
    ADMISSION,
    HISTORICAL_SHA256,
    INPUT,
    LOCK_SHA256,
    PROFILE,
    PROOF,
    PROTOCOL,
    PROTOCOL_COMMIT,
    SOURCE,
    digest,
    original_input_paths,
)


def clean_head(root: Path) -> str:
    """Require a clean descendant of the separately published protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("issue184 stage requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective issue184 protocol publication missing")
    return head


def source_files(root: Path) -> dict[str, str]:
    """Bind new isolated code/tests and unchanged historical learner files."""
    source = sorted((root / "scripts/medium_fixed_audit_recovery").glob("*.py"))
    tests = sorted((root / "tests").glob("test_medium_fixed_audit_recovery*.py"))
    if len(source) < 3 or not tests:
        raise ArithmeticError("isolated audit source/test inventory incomplete")
    files = source + tests
    if any(not path.is_file() or path.is_symlink() for path in files):
        raise ArithmeticError("isolated audit source file missing or linked")
    items = {
        path.relative_to(root).as_posix(): digest(path.read_bytes()) for path in files
    }
    items["protocol_sha256"] = digest((root / PROTOCOL).read_bytes())
    items["lock_sha256"] = digest((root / "uv.lock").read_bytes())
    if items["lock_sha256"] != LOCK_SHA256:
        raise ArithmeticError("locked dependencies changed")
    for name, expected in HISTORICAL_SHA256.items():
        if digest((root / name).read_bytes()) != expected:
            raise ArithmeticError(f"historical learner source changed: {name}")
        items[name] = expected
    return items


def source_fingerprint(root: Path) -> str:
    """Hash only exact new code/tests and frozen dependencies, not result files."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def require_source(root: Path) -> str:
    """Reject real-policy work before a complete published source receipt."""
    clean_head(root)
    fingerprint = source_fingerprint(root)
    folder = root / SOURCE
    manifest_path = folder / "manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise FileNotFoundError("published issue184 source receipt missing")
    manifest = json.loads(manifest_path.read_bytes())
    if (
        manifest.get("status") != "source_qualified"
        or manifest.get("source_fingerprint") != fingerprint
    ):
        raise ArithmeticError("issue184 source qualification changed")
    for row in manifest["files"]:
        path = folder / row["file"]
        if (
            not path.is_file()
            or path.is_symlink()
            or digest(path.read_bytes()) != row["sha256"]
        ):
            raise ArithmeticError("issue184 source receipt file changed")
    if manifest_path.read_bytes() != subprocess.check_output(
        ["git", "show", f"HEAD:{SOURCE.as_posix()}/manifest.json"], cwd=root
    ):
        raise ArithmeticError("source receipt not published at current head")
    return fingerprint


def require_input(root: Path) -> dict[str, str]:
    """Authenticate exactly the 32 copied PR #171 files before policy load."""
    clean_head(root)
    fingerprint = require_source(root)
    folder = root / INPUT
    index_path = folder / "index.json"
    if not index_path.is_file() or index_path.is_symlink():
        raise FileNotFoundError("published input copy missing")
    if index_path.read_bytes() != subprocess.check_output(
        ["git", "show", f"HEAD:{INPUT.as_posix()}/index.json"], cwd=root
    ):
        raise ArithmeticError("input index not published at current head")
    index = json.loads(index_path.read_bytes())
    if (
        index.get("status") != "authenticated_copied"
        or index.get("source_fingerprint") != fingerprint
    ):
        raise ArithmeticError("copied input binding changed")
    items = index.get("files")
    if not isinstance(items, list) or len(items) != 32:
        raise ArithmeticError("copied input count changed")
    paths = original_input_paths()
    if [row["path"] for row in items] != list(paths):
        raise ArithmeticError("copied input order changed")
    hashes: dict[str, str] = {}
    for row in items:
        name = row["path"]
        path = folder / name
        if (
            not path.is_file()
            or path.is_symlink()
            or path.stat().st_size != row["bytes"]
            or digest(path.read_bytes()) != row["sha256"]
        ):
            raise ArithmeticError(f"copied input changed: {name}")
        hashes[name] = row["sha256"]
    return hashes


def require_stage(root: Path, folder: Path, status: str, fingerprint: str) -> None:
    """Verify a committed, sealed stage before crossing the next boundary."""
    path = root / folder / "manifest.json"
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError(f"required published {folder} manifest missing")
    if path.read_bytes() != subprocess.check_output(
        ["git", "show", f"HEAD:{folder.as_posix()}/manifest.json"], cwd=root
    ):
        raise ArithmeticError("stage manifest not published at current head")
    manifest = json.loads(path.read_bytes())
    if (
        manifest.get("status") != status
        or manifest.get("source_fingerprint") != fingerprint
    ):
        raise ArithmeticError("stage status or source binding changed")
    for row in manifest["files"]:
        item = root / folder / row["file"]
        if (
            not item.is_file()
            or item.is_symlink()
            or digest(item.read_bytes()) != row["sha256"]
        ):
            raise ArithmeticError("sealed stage member changed")


def require_admission(root: Path) -> str:
    """Require source, copied inputs, proof, profile and strict forecast."""
    clean_head(root)
    fingerprint = require_source(root)
    require_input(root)
    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_stage(root, folder, status, fingerprint)
    decision = json.loads((root / ADMISSION / "decision.json").read_bytes())
    if decision.get("status") != "admitted" or not (
        0 < decision.get("strict_bound_seconds", 0) < 900
    ):
        raise ArithmeticError("strict audit forecast not admitted")
    return fingerprint
