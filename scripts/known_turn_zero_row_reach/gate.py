"""PR126 prospective input, exact-source and publication guards."""

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from known_turn_zero_mass_anchor.gate import source_fingerprint as parent_source
from known_turn_zero_mass_anchor.plan import contract as parent_contract
from river_generalization.gate import require_archive

CONFIG = Path("configs/known-turn-zero-row-reach.json")
PROTOCOL = Path("docs/known-turn-zero-row-reach.md")
CONFIG_SHA256 = "b1403fb87de49327b2c73e97e47f4e080f2028792f44adc5a11fdb1248116597"
PROTOCOL_SHA256 = "0d60169a455ff57bea39dee0081664629df3af8cdb02d4dd06075f28f98524ed"
PROTOCOL_COMMIT = "2920c93da91b2efc0e1cb84d50c6c8d6502725d0"
PARENT_MERGE = "53cf910cb6458170ad59f1126f1df1bd0adb5c29"
PARENT_FINGERPRINT = "d403e5761931efbc673e9949add54e15186a623bcc976fe3c2aaf8ed2768d0b6"
OUTPUT = Path("results/known-turn-zero-row-reach")
SOURCE = OUTPUT / "source-checks"
PROOF = OUTPUT / "proof"
PROFILE = OUTPUT / "profile"
ADMISSION = OUTPUT / "admission"
OWN = OUTPUT / "own"
REPORT = OUTPUT / "report"
FINAL = OUTPUT / "final-checks"
GAMES = (
    "collision_medium_dry_oop_a",
    "collision_medium_wet_oop_a",
    "collision_medium_dry_oop_b",
    "collision_medium_wet_oop_b",
)


def digest(path: Path) -> str:
    """Hash a pinned published byte sequence without inspecting its outcome."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contract(root: Path) -> dict[str, Any]:
    """Bind all four saved pairs and the frozen diagnostic protocol."""
    if (
        digest(root / CONFIG) != CONFIG_SHA256
        or digest(root / PROTOCOL) != PROTOCOL_SHA256
    ):
        raise ArithmeticError("published zero-row reach protocol changed")
    for path in (CONFIG, PROTOCOL):
        published = subprocess.check_output(
            ["git", "show", f"{PROTOCOL_COMMIT}:{path.as_posix()}"], cwd=root
        )
        if published != (root / path).read_bytes():
            raise ArithmeticError(
                "zero-row reach protocol differs from Git publication"
            )
    data: dict[str, Any] = json.loads((root / CONFIG).read_bytes())
    compute = data["compute"]
    if (
        data["issue"] != 4
        or data["parent_merge"] != PARENT_MERGE
        or data["parent_source_fingerprint"] != PARENT_FINGERPRINT
        or data["no_training"] is not True
        or data["no_new_policy"] is not True
        or data["no_default_promotion"] is not True
        or len(data["inputs"]) != 4
        or compute["forecast_seconds"] != 336.84
        or compute["whole_cap_seconds"] != 900
        or compute["internal_stop_seconds"] != 780
        or compute["inside_cap_reserve_seconds"] != 120
        or compute["child_peak_rss_strict_bytes"] != 1_500_000_000
        or data["ranking"]["turn_per_game"] != 3
        or data["ranking"]["river_per_game"] != 5
        or data["metrics"]["reach_zero_tolerance"] != 1e-12
        or data["metrics"]["all_row_absolute_gain_tolerance_chips"] != 1e-9
        or parent_source(root) != PARENT_FINGERPRINT
    ):
        raise ArithmeticError("frozen zero-row reach contract changed")
    parent = parent_contract(root)
    for index, (game, item) in enumerate(zip(GAMES, data["inputs"], strict=True)):
        old = parent["inputs"][index]
        if (
            item["index"] != index
            or item["game"] != game
            or item["source_path_index"] != old["source_path_index"]
            or item["seed"] != 0
            or item["actual_work"] != 40_205_562
            or item["unanchored_policy_sha256"] != old["unanchored_policy_sha256"]
            or item["whole_control_policy_sha256"] != old["whole_control_policy_sha256"]
            or digest(root / item["candidate_policy_file"])
            != item["candidate_file_sha256"]
            or digest(root / item["unanchored_policy_file"])
            != item["unanchored_file_sha256"]
        ):
            raise ArithmeticError("fixed zero-row saved pair changed")
    base = root / "results/known-turn-zero-mass-anchor"
    for stage in ("source-checks", "own", "native", "report", "final-checks"):
        if (
            digest(base / stage / "manifest.json")
            != data["pins"][stage + "_manifest_sha256"]
        ):
            raise ArithmeticError(f"pinned PR125 {stage} manifest changed")
    if (
        digest(base / "report/report.json") != data["pins"]["report_json_sha256"]
        or digest(root / "configs/known-turn-zero-mass-anchor.json")
        != data["pins"]["pr125_contract_sha256"]
        or digest(root / "uv.lock") != data["pins"]["uv_lock_sha256"]
    ):
        raise ArithmeticError("pinned PR125 report, contract or lock changed")
    report: dict[str, Any] = json.loads((base / "report/report.json").read_bytes())
    if report["decision"]["classification"] != "negative" or len(report["cases"]) != 4:
        raise ArithmeticError("fixed negative PR125 parent result changed")
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PARENT_MERGE, "HEAD"],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("PR125 history-preserving merge absent")
    return data


def source_files(root: Path) -> dict[str, str]:
    """Pin only the new isolated executable and fictional test files."""
    contract(root)
    package = sorted((root / "scripts/known_turn_zero_row_reach").glob("*.py"))
    tests = sorted((root / "tests").glob("test_known_turn_zero_row_reach_*.py"))
    entries = sorted((root / "scripts").glob("*known_turn_zero_row_reach.py"))
    paths = package + tests + entries
    if (
        len(package) < 5
        or len(tests) < 2
        or len(entries) != 1
        or len(paths) != len(set(paths))
        or any(not path.is_file() or path.is_symlink() for path in paths)
    ):
        raise ArithmeticError("isolated zero-row reach source incomplete")
    result = {path.relative_to(root).as_posix(): digest(path) for path in paths}
    result["parent_pr125_fingerprint"] = PARENT_FINGERPRINT
    result["protocol_sha256"] = digest(root / PROTOCOL)
    result["contract_sha256"] = digest(root / CONFIG)
    result["uv_lock_sha256"] = digest(root / "uv.lock")
    return result


def source_fingerprint(root: Path) -> str:
    """Keep the tested source identity stable across evidence commits."""
    raw = json.dumps(source_files(root), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def clean_head(root: Path) -> str:
    """Require clean published ancestry before any outcome stage."""
    if subprocess.check_output(["git", "status", "--porcelain=v1"], cwd=root):
        raise RuntimeError("zero-row reach stage requires a clean checkout")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip()
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROTOCOL_COMMIT, head],
        cwd=root,
        check=False,
    ).returncode:
        raise ArithmeticError("prospective zero-row reach protocol absent")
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
