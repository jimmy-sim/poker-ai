"""Score-blind child loads and fixed conservative native audit admission."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from river_generalization.gate import require_archive

from medium_dcfr_new_cohort.gate import (
    NATIVE_PROFILE,
    RETURNS,
    clean_head,
    require_own,
    source_fingerprint,
)
from medium_dcfr_new_cohort.native_audit import peak_rss_bytes, write_once
from medium_dcfr_new_cohort.native_forecast import decision
from medium_dcfr_new_cohort.plan import GAMES, MAX_RSS, context
from medium_dcfr_new_cohort.returns import saved_average
from poker_ai.postflop.matrix import MatrixTree


def profile_arm(root: Path, index: int, output: Path) -> None:
    """Load one authenticated final average, without scoring or reference use."""
    clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURNS, "returns_published", fingerprint)
    if (
        json.loads((root / RETURNS / "classification.json").read_bytes()).get("status")
        == "negative"
    ):
        raise ArithmeticError("negative own result ends comparison before reference")
    if not 0 <= index < 8:
        raise ValueError("outside fixed eight-arm cohort")
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    try:
        game = GAMES[index // 2]
        scoring = context(root, game)
        matrix = scoring.partition
        if not isinstance(matrix, MatrixTree):
            raise ArithmeticError("exact-turn matrix required")
        policy, saved = saved_average(root, index // 2, index % 2, matrix)
        matrix.source.validate_policy(policy)
        seconds = time.perf_counter() - started
        rss = peak_rss_bytes()
        if seconds >= 180 or rss >= MAX_RSS:
            raise ArithmeticError("score-blind load profile cap reached")
        write_once(
            output / "result.json",
            {
                "status": "completed",
                "index": index,
                "game": game,
                "source_fingerprint": fingerprint,
                "load_seconds": seconds,
                "peak_rss_bytes": rss,
                "tree_nodes": len(matrix.source.states),
                "snapshot_sha256": saved["receipt"]["sha256"],
                "no_score_or_reference": True,
            },
        )
    except BaseException as error:
        write_once(
            output / "failure.json",
            {
                "status": "failed_retained",
                "index": index,
                "seconds": time.perf_counter() - started,
                "peak_rss_bytes": peak_rss_bytes(),
                "failure": {"type": type(error).__name__, "reason": str(error)},
            },
        )
        raise


def admit(root: Path, output: Path) -> None:
    """Admit only the complete published eight-child score-blind profile."""
    clean_head(root)
    fingerprint = source_fingerprint(root)
    require_own(root, fingerprint)
    require_archive(root, root / RETURNS, "returns_published", fingerprint)
    require_archive(root, root / NATIVE_PROFILE, "profile_published", fingerprint)
    profile: dict[str, Any] = json.loads(
        (root / NATIVE_PROFILE / "result.json").read_bytes()
    )
    result = decision(profile)
    output.mkdir(parents=True, exist_ok=False)
    write_once(output / "decision.json", result)
    if result["status"] != "admitted":
        raise ArithmeticError("strict eight-arm audit forecast rejected")
