"""Fictional proof, score-blind saved-policy loads and strict admission."""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from medium_fixed_audit_recovery.audit import (
    context,
    independent_forward,
    load_arm,
    peak_rss_bytes,
    write_once,
)
from medium_fixed_audit_recovery.forecast import decision
from medium_fixed_audit_recovery.gate import (
    clean_head,
    require_input,
    require_source,
    require_stage,
)
from medium_fixed_audit_recovery.plan import (
    GAMES,
    PROFILE,
    PROOF,
    RSS_CAP_BYTES,
)
from poker_ai.postflop.matrix import MatrixTree
from poker_ai.postflop.tree import Policy, SpotTree


class _FictionalTree:
    """Two terminal outcomes with seat-1 chip returns +4 and -2."""

    def __init__(self) -> None:
        self.states = (
            SimpleNamespace(terminal=False, chance=False, dealer=None, payoff=0),
            SimpleNamespace(
                terminal=True,
                chance=False,
                dealer=SimpleNamespace(net_payoffs=(-4, 4)),
                payoff=-4,
            ),
            SimpleNamespace(
                terminal=True,
                chance=False,
                dealer=SimpleNamespace(net_payoffs=(2, -2)),
                payoff=2,
            ),
        )
        self.children = ((1, 2), (), ())
        self.chance_probabilities = ((), (), ())
        self.information = (0, -1, -1)

    def validate_policy(self, policy: Policy) -> None:
        if len(policy) != 1:
            raise ArithmeticError("fictional policy row missing")


def proof(root: Path, output: Path) -> None:
    """Check signs and mass on fabricated data without scoring a real policy."""
    clean_head(root)
    fingerprint = require_source(root)
    require_input(root)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    observed = independent_forward(cast(SpotTree, _FictionalTree()), ((0.25, 0.75),))
    seconds = time.perf_counter() - started
    rss = peak_rss_bytes()
    if observed != -0.5 or seconds >= 180 or rss >= RSS_CAP_BYTES:
        write_once(
            output / "failure.json",
            {
                "status": "failed_retained",
                "fictional_chips": observed,
                "seconds": seconds,
                "peak_rss_bytes": rss,
            },
        )
        raise ArithmeticError("fictional proof or resource cap failed")
    write_once(
        output / "result.json",
        {
            "status": "proof_passed",
            "source_fingerprint": fingerprint,
            "fictional_chips": observed,
            "seconds": seconds,
            "peak_rss_bytes": rss,
            "real_policy_loaded": False,
        },
    )


def profile_arm(root: Path, index: int, output: Path) -> None:
    """Load one published policy with no own or reference score."""
    clean_head(root)
    fingerprint = require_source(root)
    require_input(root)
    require_stage(root, PROOF, "proof_passed", fingerprint)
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
        _, policy, saved = load_arm(root, index, scoring)
        matrix.source.validate_policy(policy)
        seconds = time.perf_counter() - started
        rss = peak_rss_bytes()
        if seconds >= 180 or rss >= RSS_CAP_BYTES:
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
    """Apply the published strict formula to a complete committed profile."""
    clean_head(root)
    fingerprint = require_source(root)
    require_input(root)
    require_stage(root, PROOF, "proof_passed", fingerprint)
    require_stage(root, PROFILE, "profile_published", fingerprint)
    profile: dict[str, Any] = json.loads((root / PROFILE / "result.json").read_bytes())
    result = decision(profile)
    output.mkdir(parents=True, exist_ok=False)
    write_once(output / "decision.json", result)
    if result["status"] != "admitted":
        raise ArithmeticError("strict eight-arm audit forecast rejected")
