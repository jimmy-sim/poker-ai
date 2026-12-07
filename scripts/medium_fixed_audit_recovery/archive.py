"""Copy only the fixed published PR #171 inputs after source qualification."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from medium_fixed_audit_recovery.gate import clean_head, require_source
from medium_fixed_audit_recovery.plan import (
    GAMES,
    INPUT,
    ORIGINAL_COMMIT,
    ORIGINAL_SHA256,
    digest,
    manifest_entries,
    original_input_paths,
)

PREFIX = "results/medium-fixed-opponent-transfer"
OWN_MANIFEST = f"{PREFIX}/own/manifest.json"
RETURNS_MANIFEST = f"{PREFIX}/returns/manifest.json"
FREEZE = "configs/medium-fixed-opponent-transfer-freeze.json"


def original_file(root: Path, name: str) -> bytes:
    """Read immutable published Git bytes, never a mutable draft worktree."""
    if name not in original_input_paths():
        raise ValueError("outside fixed input inventory")
    return subprocess.check_output(
        ["git", "show", f"{ORIGINAL_COMMIT}:{name}"], cwd=root
    )


def expected_hash(
    name: str,
    raw: bytes,
    own: dict[str, str],
    returns: dict[str, str],
    spot_hashes: dict[str, str],
) -> str:
    """Check a byte copy against the original frozen manifest or spot freeze."""
    actual = digest(raw)
    expected: str | None
    if name in ORIGINAL_SHA256:
        expected = ORIGINAL_SHA256[name]
    elif name.startswith(f"{PREFIX}/own/"):
        expected = own.get(name.removeprefix(f"{PREFIX}/own/"))
    elif name.startswith(f"{PREFIX}/returns/"):
        expected = returns.get(name.removeprefix(f"{PREFIX}/returns/"))
    elif name.startswith("configs/medium-fixed-opponent-transfer-spots/"):
        expected = spot_hashes.get(name)
    elif name == FREEZE:
        expected = actual  # The original Git blob is the exact pinned commit's file.
    else:
        raise ArithmeticError("unrecognized fixed input path")
    if expected is None or actual != expected:
        raise ArithmeticError(f"published input hash changed: {name}")
    return actual


def prepare(root: Path) -> Path:
    """Make one authenticated byte copy; retain a partial folder on failure."""
    head = clean_head(root)
    fingerprint = require_source(root)
    if subprocess.run(
        ["git", "cat-file", "-e", f"{ORIGINAL_COMMIT}^{{commit}}"],
        cwd=root,
        check=False,
    ).returncode:
        raise FileNotFoundError("pinned PR171 commit unavailable in this clone")
    folder = root / INPUT
    folder.mkdir(parents=True, exist_ok=False)
    copied: list[dict[str, str | int]] = []
    try:
        own_raw = original_file(root, OWN_MANIFEST)
        returns_raw = original_file(root, RETURNS_MANIFEST)
        if (
            digest(own_raw) != ORIGINAL_SHA256[OWN_MANIFEST]
            or digest(returns_raw) != ORIGINAL_SHA256[RETURNS_MANIFEST]
        ):
            raise ArithmeticError("original own/return manifest pin changed")
        own = manifest_entries(own_raw)
        returns = manifest_entries(returns_raw)
        freeze_raw = original_file(root, FREEZE)
        freeze: dict[str, Any] = json.loads(freeze_raw)
        if (
            freeze.get("status") != "selected"
            or freeze.get("selection_seed") != 20261705
            or [row["name"] for row in freeze["spots"]] != list(GAMES)
        ):
            raise ArithmeticError("original four-spot freeze changed")
        spot_hashes = {row["path"]: row["sha256"] for row in freeze["spots"]}
        if len(spot_hashes) != 4:
            raise ArithmeticError("original spot freeze incomplete")
        for name in original_input_paths():
            raw = original_file(root, name)
            sha = expected_hash(name, raw, own, returns, spot_hashes)
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            copied.append({"path": name, "bytes": len(raw), "sha256": sha})
        index = {
            "status": "authenticated_copied",
            "source_head": head,
            "source_fingerprint": fingerprint,
            "original_commit": ORIGINAL_COMMIT,
            "files": copied,
        }
        with (folder / "index.json").open("x") as stream:
            json.dump(index, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException as error:
        with (folder / "failure.json").open("x") as stream:
            json.dump(
                {
                    "status": "failed_retained",
                    "copied": copied,
                    "error": {"type": type(error).__name__, "reason": str(error)},
                },
                stream,
                indent=2,
            )
            stream.write("\n")
        raise
    return folder
