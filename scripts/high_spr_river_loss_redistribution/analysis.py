"""Reconcile published exact losses before selecting diagnostic river rows."""

import math
from typing import Any

from high_spr_river_loss_redistribution.rank import Ranking, rank_river

TOLERANCE = 1e-9
KNOWN_WHOLE_DELTAS = {
    "high_dry_oop_a": 0.002760149243591581,
    "high_wet_ip_b": 0.0014155293585852435,
}


def _vector(row: dict[str, Any], name: str) -> list[float]:
    values = row[name]
    if (
        not isinstance(values, list)
        or not values
        or any(
            not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in values
        )
    ):
        raise ArithmeticError("complete finite published exact-row vector required")
    return [float(value) for value in values]


def reconcile_pair(
    game: str,
    control: dict[str, Any],
    candidate: dict[str, Any],
    river_mask: list[bool],
    fixed_ids: tuple[int, ...],
    *,
    require_known_80m_delta: bool,
) -> dict[str, Any]:
    """Tie all saved turn/river rows to each score and paired difference."""
    if (
        game not in KNOWN_WHOLE_DELTAS
        or control["game"] != game
        or candidate["game"] != game
    ):
        raise ArithmeticError("fixed game identity changed")
    if (
        control["arm"] != "gamma2_control"
        or candidate["arm"] != "dcfr_1p5_0_1_linear_average"
        or control["work_label"] != candidate["work_label"]
        or control["readout"] != "average"
        or candidate["readout"] != "average"
        or control["work_label"] not in (40_000_000, 80_000_000)
    ):
        raise ArithmeticError("fixed paired average identity changed")
    vectors: dict[str, dict[str, list[float]]] = {}
    error = 0.0
    for name, row in (("control", control), ("candidate", candidate)):
        turn = _vector(row, "turn_row_contributions_chips")
        river = _vector(row, "river_row_contributions_chips")
        if len(turn) != len(river) or len(turn) != len(river_mask):
            raise ArithmeticError("complete equal-length street vectors required")
        if any(value < -1e-12 for value in (*turn, *river)):
            raise ArithmeticError("negative published loss beyond frozen slack")
        if any(
            (turn[i] != 0 if river_mask[i] else river[i] != 0) for i in range(len(turn))
        ):
            raise ArithmeticError("published street mask changed")
        turn_sum = math.fsum(turn)
        river_sum = math.fsum(river)
        score = float(row["exploitability_chips"])
        error = max(
            error,
            abs(turn_sum - float(row["turn_contribution_chips"])),
            abs(river_sum - float(row["river_contribution_chips"])),
            abs(turn_sum + river_sum - score),
        )
        vectors[name] = dict(turn=turn, river=river)
    old, new = vectors["control"], vectors["candidate"]
    ranking: Ranking = rank_river(old["river"], new["river"], river_mask, fixed_ids)
    turn_delta = math.fsum(b - a for a, b in zip(old["turn"], new["turn"], strict=True))
    whole_delta = float(candidate["exploitability_chips"]) - float(
        control["exploitability_chips"]
    )
    error = max(error, abs(turn_delta + ranking["net_chips"] - whole_delta))
    if require_known_80m_delta:
        if control["work_label"] != 80_000_000:
            raise ArithmeticError("known whole delta belongs to 80m only")
        error = max(error, abs(whole_delta - KNOWN_WHOLE_DELTAS[game]))
    if error >= TOLERANCE:
        raise ArithmeticError("published full-vector or scalar reconciliation failed")
    return dict(
        game=game,
        work_label=control["work_label"],
        control_policy_sha256=control["policy_sha256"],
        candidate_policy_sha256=candidate["policy_sha256"],
        control_exploitability_chips=control["exploitability_chips"],
        candidate_exploitability_chips=candidate["exploitability_chips"],
        turn_delta_chips=turn_delta,
        river_delta_chips=ranking["net_chips"],
        whole_delta_chips=whole_delta,
        maximum_reconciliation_error_chips=error,
        ranking=ranking,
    )
