"""Data-only conservative admission for the one fixed opponent comparison."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

PROFILE = Path("results/saved-policy-multispot/profile/result.json")
PROFILE_RAW = PROFILE.parent / "pairs.jsonl"
ADMISSION = Path("results/saved-policy-multispot/admission/result.json")
SOURCE_FILES = (
    Path("scripts/saved_policy_capability/spot.py"),
    Path("scripts/saved_policy_capability/evaluate.py"),
    Path("scripts/saved_policy_capability/admit.py"),
    Path("scripts/saved_policy_capability/report.py"),
)


def source_digest(root: Path) -> str:
    """Bind all inference, sampling and admission code used by the evaluation."""
    digest = hashlib.sha256()
    for name in SOURCE_FILES:
        digest.update(name.as_posix().encode())
        digest.update(b"\0")
        digest.update((root / name).read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _published(root: Path, name: Path) -> bytes:
    """Require current bytes equal the normal-clone Git publication."""
    path = root / name
    value = path.read_bytes()
    original = subprocess.check_output(
        ["git", "show", f"HEAD:{name.as_posix()}"], cwd=root
    )
    if value != original:
        raise ArithmeticError(f"published evidence changed: {name}")
    return value


def forecast(profile: dict[str, Any], source_sha256: str) -> float:
    """Double setup and 32-fold hand extrapolation, then add 120 seconds."""
    if (
        profile.get("stage") != "profile"
        or profile.get("status") != "complete"
        or profile.get("pairs") != 192
        or profile.get("metadata", {}).get("source_sha256") != source_sha256
        or profile.get("peak_rss_bytes", 1_500_000_000) >= 1_500_000_000
        or profile.get("whole_seconds", 180) >= 180
    ):
        raise ArithmeticError("fixed profile completeness/source/resource gate failed")
    load = profile["load_seconds"]
    hands = profile["hand_seconds"]
    if not isinstance(load, (float, int)) or not isinstance(hands, (float, int)):
        raise ArithmeticError("profile timing fields are not numeric")
    if not math.isfinite(load) or not math.isfinite(hands) or load < 0 or hands < 0:
        raise ArithmeticError("profile timings must be finite and nonnegative")
    result = 2 * load + 64 * hands + 120
    if result >= 900:
        raise ArithmeticError(f"conservative forecast rejected: {result} >= 900")
    return float(result)


def verify_profile_raw(profile: dict[str, Any], raw: bytes) -> None:
    """Require the published timing probe to contain no policy outcomes."""
    if raw or profile.get("raw_sha256") != hashlib.sha256(raw).hexdigest():
        raise ArithmeticError("score-blind profile archive is missing or changed")


def admit(root: Path) -> dict[str, object]:
    """Read only the published score-blind profile and prepare one decision."""
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root):
        raise ArithmeticError("admission requires a clean source checkout")
    if (root / PROFILE.parent / "failure.json").exists():
        raise ArithmeticError("profile retained a failure")
    profile_bytes = _published(root, PROFILE)
    profile: dict[str, Any] = json.loads(profile_bytes)
    verify_profile_raw(profile, _published(root, PROFILE_RAW))
    source_sha = source_digest(root)
    bound = forecast(profile, source_sha)
    result: dict[str, object] = {
        "status": "admitted",
        "source_sha256": source_sha,
        "profile_sha256": hashlib.sha256(profile_bytes).hexdigest(),
        "forecast_seconds": bound,
        "cap_seconds": 900,
        "profile_pairs": 192,
    }
    return result


def require_admission(root: Path, current_source_sha256: str) -> None:
    """Guard the one evaluation with committed profile and admission bytes."""
    admission_bytes = _published(root, ADMISSION)
    admission: dict[str, Any] = json.loads(admission_bytes)
    profile_bytes = _published(root, PROFILE)
    profile: dict[str, Any] = json.loads(profile_bytes)
    verify_profile_raw(profile, _published(root, PROFILE_RAW))
    calculated = forecast(profile, current_source_sha256)
    if (
        admission.get("status") != "admitted"
        or admission.get("source_sha256") != current_source_sha256
        or admission.get("profile_sha256") != hashlib.sha256(profile_bytes).hexdigest()
        or admission.get("forecast_seconds") != calculated
        or admission.get("cap_seconds") != 900
        or admission.get("profile_pairs") != 192
    ):
        raise ArithmeticError("published admission does not bind this evaluation")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[2]
    result = admit(root)
    args.output.parent.mkdir(parents=True, exist_ok=False)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
