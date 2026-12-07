"""Capped fictional proof; never opens a saved research policy."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from medium_fixed_opponent_transfer.returns import peak_rss, save

from medium_audit_memory.gate import (
    clean_head,
    contract,
    require_source,
    source_fingerprint,
)
from medium_audit_memory.ledger import forward_return
from medium_audit_memory.math import forecast, reconcile
from poker_ai.postflop.game import load_spot
from poker_ai.postflop.tree import SpotTree


def prove(root: Path, output: Path) -> None:
    """Check weighted forward arithmetic and strict fixed formula on a test spot."""
    settings = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_source(root, fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    try:
        tree = SpotTree.build(
            load_spot(root / "configs/learning-spots/dev_low_oop.json")
        )
        policy = tree.uniform()
        forward, mass = forward_return(tree, policy)
        backward = -tree.values(policy)[0]
        if abs(forward - backward) >= settings["absolute_error_tolerance_chips_strict"]:
            raise ArithmeticError("fictional forward/backward chip return mismatch")
        cases: list[dict[str, Any]] = [
            dict(
                game=game,
                arm=arm,
                scalar_error_chips=0.0,
                peak_rss_bytes=peak_rss(),
                returns=[
                    dict(opponent=style, error_chips=0.0)
                    for style in settings["opponents"]
                ],
            )
            for game in settings["games"]
            for arm in settings["arms"]
        ]
        checked = reconcile(cases, settings)
        admitted = forecast([1.0] * settings["native_case_count"], settings)
        seconds = time.perf_counter() - started
        rss = peak_rss()
        if (
            abs(mass - 1) > settings["probability_tolerance"]
            or admitted["status"] != "admitted"
            or seconds >= settings["fictional_proof_cap_seconds"]
            or rss >= settings["rss_cap_bytes_strict"]
        ):
            raise ArithmeticError(
                "fictional proof probability, forecast, time or RSS gate"
            )
        save(
            output / "result.json",
            dict(
                status="proof_passed",
                head=head,
                source_fingerprint=fingerprint,
                fictional_game="dev_low_oop",
                uniform_forward_chips=forward,
                independent_backward_chips=backward,
                terminal_mass=mass,
                reconciliation=checked,
                admission_fixture=admitted,
                seconds=seconds,
                peak_rss_bytes=rss,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=peak_rss(),
                error=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
