"""One fixed known-game anchored fallback and both own scores per child."""

import json
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from known_turn_clipped_transfer.native import save
from known_turn_late_window.plan import context, folder
from known_turn_late_window.plan import contract as parent_contract
from known_turn_late_window.policy import _capture, _mass, suffix
from turn_exact_transfer.capture import replay_path

from known_turn_zero_mass_anchor.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from known_turn_zero_mass_anchor.plan import contract
from known_turn_zero_mass_anchor.policy import anchor
from poker_ai.evaluation.averaging_history_math import window_mass
from poker_ai.postflop.controlled_checkpoints import read_snapshot, write_snapshot
from poker_ai.postflop.learning_training import score_data
from poker_ai.postflop.matrix import MatrixTree

MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """Peak resident bytes in this child (Darwin ru_maxrss is bytes)."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def check_memory() -> int:
    """Enforce the same strict 1.5-billion-byte per-child stop."""
    peak = rss_bytes()
    if peak >= MAX_RSS:
        raise MemoryError(f"strict anchored child RSS cap reached: {peak} bytes")
    return peak


def run(root: Path, index: int, output: Path) -> None:
    """Score both fixed saved-policy arms once, retaining any partial failure."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    if index not in range(4):
        raise ValueError("outside fixed anchor game grid")
    item: dict[str, Any] = data["inputs"][index]
    parent_item: dict[str, Any] = parent_contract(root)["inputs"][index]
    if (
        item["game"] != parent_item["game"]
        or item["source_path_index"] != parent_item["path_index"]
    ):
        raise ArithmeticError("fixed anchor source path changed")
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(index=index, game=item["game"], head=head, source_fingerprint=fingerprint),
    )
    try:
        scoring = context(root, item["game"])
        if not isinstance(scoring.partition, MatrixTree):
            raise ArithmeticError("fixed exact-turn matrix partition changed")
        check_memory()
        source = folder(root, item["source_path_index"])
        summary = replay_path(scoring, source)
        check_memory()
        recalculated, whole, support, capture = suffix(
            root, scoring, parent_item, summary
        )
        saved: dict[str, Any] = json.loads(
            (
                root
                / "results/known-turn-streaming-preflight/own"
                / f"game{index:02d}.json"
            ).read_bytes()
        )
        if (
            saved["game"] != item["game"]
            or saved["policy_receipt"]["policy_sha256"]
            != item["unanchored_policy_sha256"]
            or capture["receipt"]["policy_sha256"]
            != item["whole_control_policy_sha256"]
            or abs(
                capture["score"]["metrics"]["exact_exploitability_chips"]
                - item["published_whole_exploitability_chips"]
            )
            > 1e-9
            or support != saved["suffix_support"]
            or summary["recall_violations"] != 0
        ):
            raise ArithmeticError("fixed suffix/control/source receipts changed")
        unanchored = read_snapshot(
            root / item["unanchored_policy_file"],
            scoring.partition,
            saved["policy_receipt"],
            saved["policy_metadata"],
        )
        if not np.array_equal(unanchored, recalculated):
            raise ArithmeticError("published unanchored suffix differs from mass")
        events = [
            json.loads(line)
            for line in (source / "events.jsonl").read_text().splitlines()
        ]
        earlier = _capture(summary, 10_000_000)
        later = _capture(summary, 40_000_000)
        mass = window_mass(
            scoring.partition,
            _mass(source, scoring.partition, events, earlier),
            _mass(source, scoring.partition, events, later),
        )
        candidate, zero = anchor(unanchored, whole, mass, scoring.partition.legal)
        scoring.partition.validate_policy(candidate)
        check_memory()
        metadata = dict(
            game=item["game"],
            seed=0,
            source_path_index=item["source_path_index"],
            actual_work=40_205_562,
            readout="late_linear_zero_mass_whole_anchor",
            unanchored_policy_sha256=item["unanchored_policy_sha256"],
            whole_control_policy_sha256=item["whole_control_policy_sha256"],
            source_fingerprint=fingerprint,
        )
        receipt = write_snapshot(
            output / "candidate.json.gz", scoring.partition, candidate, metadata
        )
        check_memory()
        control_score = score_data(scoring, scoring.score(unanchored))
        check_memory()
        save(output / "unanchored-score.json", control_score)
        candidate_score = score_data(scoring, scoring.score(candidate))
        peak = check_memory()
        save(output / "candidate-score.json", candidate_score)
        control_chips = control_score["metrics"]["exact_exploitability_chips"]
        candidate_chips = candidate_score["metrics"]["exact_exploitability_chips"]
        if (
            not np.isfinite(control_chips)
            or not np.isfinite(candidate_chips)
            or control_chips < 0
            or candidate_chips < 0
        ):
            raise ArithmeticError("invalid fixed own exact exploitability")
        save(
            output / "result.json",
            dict(
                status="completed",
                index=index,
                game=item["game"],
                seed=0,
                head=head,
                source_fingerprint=fingerprint,
                actual_work=40_205_562,
                unanchored_policy_sha256=item["unanchored_policy_sha256"],
                whole_control_policy_sha256=item["whole_control_policy_sha256"],
                whole_control_chips=item["published_whole_exploitability_chips"],
                unanchored_score=control_score,
                candidate_score=candidate_score,
                candidate_file="candidate.json.gz",
                candidate_metadata=metadata,
                candidate_receipt=receipt,
                suffix_support=support,
                zero_rows=int(np.count_nonzero(zero)),
                information_rows=len(scoring.partition.keys),
                positive_rows_bitwise_unchanged=bool(
                    np.array_equal(candidate[~zero], unanchored[~zero])
                ),
                zero_rows_bitwise_whole=bool(
                    np.array_equal(candidate[zero], whole[zero])
                ),
                recall_violations=summary["recall_violations"],
                peak_rss_bytes=peak,
                elapsed_seconds=time.perf_counter() - started,
                reference_calls=0,
                no_new_training=True,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                index=index,
                game=item["game"],
                head=head,
                source_fingerprint=fingerprint,
                error=dict(type=type(error).__name__, reason=str(error)),
                peak_rss_bytes=rss_bytes(),
                elapsed_seconds=time.perf_counter() - started,
            ),
        )
        raise
