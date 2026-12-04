"""One-time score-free physical draw, retaining every attempt and stop."""

import time
from pathlib import Path
from typing import Any

from dcfr_high_spr_80m_new_physical.selection import (
    draw_candidate,
    event,
    first_acceptable_board,
    forbidden_signatures,
    rss_bytes,
    save,
    structural_check,
)
from numpy.random import PCG64, Generator
from river_generalization.gate import require_archive

from high_spr_cubic_average_transfer.gate import (
    SOURCE,
    clean_head,
    source_fingerprint,
)
from high_spr_cubic_average_transfer.plan import (
    FREEZE,
    GAMES,
    MAX_RSS,
    SPOTS,
    contract,
    digest,
)
from poker_ai.postflop.river_study import Deadline
from poker_ai.reproducibility import runtime_environment


def select(root: Path, output: Path) -> None:
    """Select first eligible per fixed stratum, never replacing a failed spot."""
    data = contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    if any(
        path.exists() or path.is_symlink() for path in (root / FREEZE, root / SPOTS)
    ):
        raise FileExistsError("retain earlier cubic-average physical cohort")
    rules = data["selection"]
    deadline = Deadline(780)  # Leave 120 seconds of the 900-second whole cap.
    started = time.perf_counter()
    output.mkdir(parents=True, exist_ok=False)
    save(
        output / "started.json",
        dict(
            status="started",
            head=head,
            source_fingerprint=fingerprint,
            runtime=runtime_environment(),
            no_policy_score_or_reference_read=True,
        ),
    )
    events = output / "events.jsonl"
    selected: list[dict[str, Any]] = []
    rng = Generator(PCG64(rules["seed"]))
    try:
        forbidden = forbidden_signatures(root, data)
        for name in GAMES:
            texture = "dry" if "_dry_" in name else "wet"
            board, signature, draws = first_acceptable_board(
                rng,
                forbidden,
                texture,
                name,
                rules["board_draws_per_stratum_max"],
                events,
                deadline,
            )
            candidate = draw_candidate(root, name, board, rng, data)
            path = output / "attempts" / f"{name}.json"
            save(path, candidate)
            event(
                events,
                dict(
                    kind="candidate_saved",
                    stratum=name,
                    file=path.relative_to(output).as_posix(),
                    sha256=digest(path),
                ),
            )
            structure = structural_check(root, path, data)
            row = dict(
                name=name,
                texture=texture,
                board_draws=draws,
                board_signature=signature,
                file=path.relative_to(output).as_posix(),
                sha256=digest(path),
                **structure,
            )
            selected.append(row)
            event(events, dict(kind="candidate_selected", **row))
            if rss_bytes() >= MAX_RSS:
                raise MemoryError("strict cubic-average selection RSS cap reached")
            deadline.check()
        save(
            output / "result.json",
            dict(
                status="selected",
                head=head,
                source_fingerprint=fingerprint,
                selection_seed=rules["seed"],
                selected=selected,
                no_policy_score_or_reference_read=True,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                selection_seed=rules["seed"],
                selected=selected,
                seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
                failure=dict(type=type(error).__name__, reason=str(error)),
            ),
        )
        raise
