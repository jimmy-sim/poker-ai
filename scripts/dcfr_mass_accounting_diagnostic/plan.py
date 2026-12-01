"""Bind the published numerical diagnostic and its immutable inputs."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

PROTOCOL = Path("docs/dcfr-mass-accounting-diagnostic.md")
CONFIG = Path("configs/dcfr-mass-accounting-diagnostic.json")
PROTOCOL_COMMIT = "4ddf9a48b35e699894d125fe1646cb98ff042758"
PARENT = "6905a66d27b4eb614f1662e5a21d5c95d31041a9"
OUTPUT = Path("results/dcfr-mass-accounting-diagnostic")
SOURCE = OUTPUT / "source-checks"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
MAX_RSS = 1_500_000_000


def digest(path: Path) -> str:
    """SHA-256 of one pinned byte input."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Require the exact pre-outcome protocol and historical source bytes."""
    for path in (PROTOCOL, CONFIG):
        if (root / path).read_bytes() != subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        ):
            raise ArithmeticError("numerical diagnostic protocol changed")
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    if (
        data["schema_version"] != 1
        or data["issue"] != 4
        or data["parent_merge"] != PARENT
        or data["archive"]["member_prefix"] != "study/path01/"
        or data["archive"]["iteration"] != 6669
        or data["archive"]["expected_legal_entries"] != 752
        or data["archive"]["known_control_over_tolerance"] != 5
        or data["archive"]["known_control_max_residual"] != 2.2737367544323206e-12
        or data["archive"]["previously_inspected"] is not True
        or data["synthetic"]["warm"] != [[0.25, 0.25], [0.5, 0.5]]
        or data["synthetic"]["iterations"] != 7000
        or data["synthetic"]["checkpoints"] != [2, 100, 1000, 6669, 7000]
        or data["synthetic"]["seed_label"] != 0
        or data["synthetic"]["stochastic_rng_used"] is not False
        or data["gates"]
        != {
            "historical_absolute_tolerance": 1e-12,
            "historical_relative_tolerance": 0,
            "policy_max_absolute_difference_exclusive": 1e-12,
            "synthetic_decimal_mass_max_absolute_difference_inclusive": 1e-9,
            "whole_cap_seconds": 120,
            "failure_save_reserve_seconds_within_cap": 30,
            "max_process_rss_bytes_exclusive": MAX_RSS,
            "forecast_seconds": 70,
        }
        or data["poker_training"] is not False
        or data["reference_solver_call"] is not False
        or data["default_promotion"] is not False
    ):
        raise ArithmeticError("fixed numerical diagnostic contract changed")
    pinned = {data["archive"]["path"]: data["archive"]["sha256"]}
    pinned.update(data["historical_source_sha256"])
    if len(pinned) != 3:
        raise ArithmeticError("numerical diagnostic input inventory changed")
    for path, expected in pinned.items():
        if digest(root / path) != expected:
            raise ArithmeticError(f"pinned numerical input changed: {path}")
    return data


def source_files(root: Path) -> dict[str, str]:
    """Bind only new isolated source/tests plus the frozen protocol and lock."""
    contract(root)
    files = sorted((root / "scripts/dcfr_mass_accounting_diagnostic").glob("*.py"))
    files += [root / "scripts/run_dcfr_mass_accounting_diagnostic.py"]
    files += sorted((root / "tests").glob("test_dcfr_mass_accounting_diagnostic_*.py"))
    if (
        len(files) < 5
        or len(files) != len(set(files))
        or any(not item.is_file() or item.is_symlink() for item in files)
    ):
        raise ArithmeticError("isolated numerical source/tests incomplete")
    items = {item.relative_to(root).as_posix(): digest(item) for item in files}
    for path in (PROTOCOL, CONFIG, Path("uv.lock")):
        items[path.as_posix()] = digest(root / path)
    return items


def source_fingerprint(root: Path) -> str:
    """Stay stable over evidence-only commits on unchanged tested code."""
    return hashlib.sha256(
        json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def clean_head(root: Path) -> str:
    """Require a clean normal clone descended from the prospective protocol."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("numerical diagnostic requires clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("numerical protocol not published first")
    source_fingerprint(root)
    return head
