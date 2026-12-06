"""Published input and exact-source gates for issue #172."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.gate import source_fingerprint as base_fingerprint
from river_generalization.gate import require_archive

PROTOCOL = Path("docs/medium-audit-memory.md")
CONFIG = Path("configs/medium-audit-memory.json")
PROTOCOL_COMMIT = "16cb4e8cce809263b08a7b9803a90c45da5ccd79"
PROTOCOL_SHA = "c9f64652f209086bf0427e0744efa8b5b06d6c1d1b3df54c4d9db9974be53711"
CONFIG_SHA = "be73cfe0a7bb4e329937aa76a7cea7b47f7fe8facb3858870d4a0edb0bef5b93"
OUTPUT = Path("results/medium-audit-memory")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
AUDIT = OUTPUT / "audit"


def digest(path: Path) -> str:
    """Hash actual bytes, rejecting symlinks and missing files."""
    if not path.is_file() or path.is_symlink():
        raise ArithmeticError(f"missing or linked input: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Authenticate the prospectively published plan and all prior evidence."""
    if digest(root / PROTOCOL) != PROTOCOL_SHA or digest(root / CONFIG) != CONFIG_SHA:
        raise ArithmeticError("issue172 published plan or contract changed")
    for path in (PROTOCOL, CONFIG):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("issue172 publication bytes changed")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["schema"] != "medium-audit-memory-v1"
        or data["base_commit"] != "646e83f23f5abb2bca68eb617eb5d99e6498d04b"
        or data["source_fingerprint"] != base_fingerprint(root)
        or data["lock_sha256"] != digest(root / "uv.lock")
    ):
        raise ArithmeticError("issue172 source or lock identity changed")
    for name, expected in data["archive_sha256"].items():
        if digest(root / name) != expected:
            raise ArithmeticError(f"published predecessor bytes changed: {name}")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective issue172 publication missing")
    return data


def source_fingerprint(root: Path) -> str:
    """Bind new adapters/tests and immutable protocol; exclude evidence-only commits."""
    data = contract(root)
    files = sorted((root / "scripts/medium_audit_memory").glob("*.py"))
    files += sorted((root / "scripts").glob("*medium_audit_memory*.py"))
    files += sorted((root / "tests").glob("test_medium_audit_memory*.py"))
    if len(files) < 4 or len(files) != len(set(files)):
        raise ArithmeticError("issue172 source inventory incomplete")
    items = {p.relative_to(root).as_posix(): digest(p) for p in files}
    items.update(
        protocol_sha256=PROTOCOL_SHA,
        config_sha256=CONFIG_SHA,
        base_source_fingerprint=data["source_fingerprint"],
        lock_sha256=data["lock_sha256"],
    )
    return hashlib.sha256(
        json.dumps(items, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("issue172 stage requires a clean checkout")
    source_fingerprint(root)
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()


def require_stage(root: Path, folder: Path, status: str, fingerprint: str) -> None:
    require_archive(root, root / folder, status, fingerprint)


def require_source(root: Path, fingerprint: str) -> None:
    require_stage(root, SOURCE, "source_qualified", fingerprint)


def require_admission(root: Path, fingerprint: str) -> None:
    """Recompute the published bound before any reference comparison."""
    from medium_audit_memory.math import forecast

    for folder, status in (
        (PROOF, "proof_passed"),
        (PROFILE, "profile_published"),
        (ADMISSION, "admitted"),
    ):
        require_stage(root, folder, status, fingerprint)
    settings = contract(root)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    decision: dict[str, Any] = json.loads(
        (root / ADMISSION / "decision.json").read_bytes()
    )
    cases = [(g, a) for g in settings["games"] for a in settings["arms"]]
    if (
        profile["status"] != "profile_complete"
        or [(row["game"], row["arm"]) for row in profile["rows"]] != cases
        or any(
            not row["score_blind"]
            or row["peak_rss_bytes"] >= settings["rss_cap_bytes_strict"]
            or row["highest_sampled_rss_bytes"] >= settings["rss_cap_bytes_strict"]
            for row in profile["rows"]
        )
        or profile["seconds"] >= settings["score_blind_profile_cap_seconds"]
        or profile["parent_peak_rss_bytes"] >= settings["rss_cap_bytes_strict"]
    ):
        raise ArithmeticError("complete capped cold-load profile changed")
    calculated = forecast([float(row["seconds"]) for row in profile["rows"]], settings)
    if (
        decision["status"] != "admitted"
        or calculated != {key: decision[key] for key in calculated}
        or decision["source_fingerprint"] != fingerprint
        or calculated["strict_bound_seconds"] >= settings["audit_whole_cap_seconds"]
    ):
        raise ArithmeticError("published issue172 admission no longer follows protocol")
