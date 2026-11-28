"""Deterministic additive-gain ranking and concentration arithmetic."""

import hashlib
import json
import math
from collections.abc import Sequence
from typing import Any

TOLERANCE = 1e-9
TOP_K = 5


def rank_street(
    values: Sequence[float], expected_total: float, eligible_infos: Sequence[int]
) -> dict[str, Any]:
    """Rank all eligible street infos by additive NashConv/2 chips, ties by index."""
    if (
        len(values) != 8340
        or not math.isfinite(expected_total)
        or expected_total <= 0
        or len(eligible_infos) < TOP_K
        or len(set(eligible_infos)) != len(eligible_infos)
        or any(type(i) is not int or i < 0 or i >= len(values) for i in eligible_infos)
    ):
        raise ArithmeticError("complete positive street contribution required")
    if any(not math.isfinite(value) or value < 0 for value in values):
        raise ArithmeticError("nonfinite or negative additive contribution")
    actual = math.fsum(values)
    if abs(actual - expected_total) > TOLERANCE:
        raise ArithmeticError("full row contributions do not equal street gain")
    eligible = set(eligible_infos)
    if any(value != 0 for i, value in enumerate(values) if i not in eligible):
        raise ArithmeticError("street contribution outside eligible decision rows")
    indices = sorted(eligible_infos, key=lambda i: (-values[i], i))
    top = indices[:TOP_K]
    encoded = json.dumps(indices, separators=(",", ":")).encode()
    return dict(
        top_infos=top,
        top_gains_chips=[values[i] for i in top],
        top_five_share=math.fsum(values[i] for i in top) / expected_total,
        largest_row_share=values[top[0]] / expected_total,
        ranking_sha256=hashlib.sha256(encoded).hexdigest(),
        row_count=len(values),
        eligible_row_count=len(eligible_infos),
        street_total_chips=expected_total,
    )


def classify_signed(shares: Sequence[float]) -> str:
    """Use only the eight frozen signed game/street top-five shares."""
    if len(shares) != 8 or any(not math.isfinite(x) or not 0 <= x <= 1 for x in shares):
        raise ArithmeticError("eight valid signed concentration shares required")
    count = sum(x >= 0.5 for x in shares)
    return "concentrated" if count >= 4 else "diffuse" if count <= 1 else "mixed"


def validate_streets(
    turn: Sequence[float], river: Sequence[float], total: float
) -> None:
    """Ensure exact rows belong to one street and sum to NashConv/2 chips."""
    if len(turn) != 8340 or len(river) != 8340 or not math.isfinite(total):
        raise ArithmeticError("complete 8340-row street vectors required")
    if any(a > 0 and b > 0 for a, b in zip(turn, river, strict=True)):
        raise ArithmeticError("turn and river gains overlap on one exact row")
    if abs(math.fsum(turn) + math.fsum(river) - total) > TOLERANCE:
        raise ArithmeticError("turn and river gains do not match exact scalar")
