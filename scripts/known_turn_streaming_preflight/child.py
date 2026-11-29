"""One isolated, unscored fixed-path policy construction per process."""

import resource
import sys
import time
from pathlib import Path
from typing import Any

from known_turn_clipped_transfer.native import save
from known_turn_late_window.plan import GAMES, PATHS, context, folder
from known_turn_late_window.plan import contract as parent_contract
from known_turn_late_window.policy import suffix
from turn_exact_transfer.capture import replay_path

from known_turn_streaming_preflight.gate import (
    clean_head,
    require_admission,
    source_fingerprint,
)
from known_turn_streaming_preflight.plan import contract
from poker_ai.postflop.controlled_checkpoints import write_snapshot

MAX_RSS = 1_500_000_000


def rss_bytes() -> int:
    """Peak process RSS in bytes (Darwin ru_maxrss already uses bytes)."""
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(peak * (1 if sys.platform == "darwin" else 1024))


def check_memory() -> int:
    """Stop and retain a strict per-child resource failure."""
    peak = rss_bytes()
    if peak >= MAX_RSS:
        raise MemoryError(f"strict serial child RSS cap reached: {peak} bytes")
    return peak


def run(root: Path, index: int, output: Path) -> None:
    """Verify one prior path and save a policy; never score its suffix."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_admission(root, fingerprint)
    if index not in range(4):
        raise ValueError("outside fixed serial child grid")
    item: dict[str, Any] = data["inputs"][index]
    game = GAMES[index]
    if item["game"] != game or item["source_path_index"] != PATHS[index]:
        raise ArithmeticError("fixed serial child identity changed")
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            status="started",
            head=head,
            source_fingerprint=fingerprint,
            index=index,
            game=game,
        ),
    )
    try:
        scoring = context(root, game)
        check_memory()
        summary = replay_path(scoring, folder(root, item["source_path_index"]))
        check_memory()
        old_item: dict[str, Any] = parent_contract(root)["inputs"][index]
        policy, control, support, capture = suffix(root, scoring, old_item, summary)
        scoring.partition.validate_policy(control)
        scoring.partition.validate_policy(policy)
        if capture["receipt"]["policy_sha256"] != old_item["control_policy_sha256"]:
            raise ArithmeticError("fixed serial source/control changed")
        check_memory()
        metadata = dict(
            game=game,
            source_path_index=item["source_path_index"],
            seed=0,
            prefix_work=10_117_956,
            final_work=40_205_562,
            readout="unscored_late_linear_10m_40m",
            source_fingerprint=fingerprint,
        )
        receipt = write_snapshot(
            output / "policy.json.gz", scoring.partition, policy, metadata
        )
        peak = check_memory()
        save(
            output / "result.json",
            dict(
                status="completed_unscored",
                head=head,
                source_fingerprint=fingerprint,
                index=index,
                game=game,
                seed=0,
                source_path_index=item["source_path_index"],
                prefix_actual_work=10_117_956,
                final_actual_work=40_205_562,
                control_policy_sha256=old_item["control_policy_sha256"],
                policy_file="policy.json.gz",
                policy_metadata=metadata,
                policy_receipt=receipt,
                suffix_support=support,
                recall_violations=summary["recall_violations"],
                information_rows=len(scoring.partition.keys),
                peak_rss_bytes=peak,
                elapsed_seconds=time.perf_counter() - started,
                candidate_score_calls=0,
                comparison_reference_calls=0,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                index=index,
                game=game,
                error=dict(type=type(error).__name__, reason=str(error)),
                peak_rss_bytes=rss_bytes(),
                elapsed_seconds=time.perf_counter() - started,
            ),
        )
        raise
