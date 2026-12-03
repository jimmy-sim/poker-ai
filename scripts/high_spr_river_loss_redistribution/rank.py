"""Deterministic exact-row redistribution accounting for saved river losses."""

import math
from typing import Literal, TypedDict


class Row(TypedDict):
    exact_info: int
    control_chips: float
    candidate_chips: float
    candidate_minus_control_chips: float


class Ranking(TypedDict):
    positive: list[Row]
    negative: list[Row]
    zero: list[Row]
    selected_ids: list[int]
    river_rows: int
    gross_positive_chips: float
    gross_improvement_chips: float
    net_chips: float
    top1_positive_share: float | None
    top3_positive_share: float | None
    top10_positive_share: float | None
    top3_improvement_chips: float
    fixed_net_chips: float
    outside_fixed_net_chips: float
    fixed_gross_positive_chips: float
    outside_fixed_gross_positive_chips: float
    concentration: Literal["concentrated", "diffuse", "none"]


def rank_river(
    control: list[float],
    candidate: list[float],
    river_mask: list[bool],
    fixed_ids: tuple[int, ...],
) -> Ranking:
    """Rank every exact river row; preserve all signs and zero contributions.

    Losses are additive NashConv/2 chips under each saved snapshot's own
    opponent and optimized reply continuation. Their difference is descriptive
    accounting, not the causal gain from swapping one action.
    """
    if not control or len(control) != len(candidate) or len(control) != len(river_mask):
        raise ArithmeticError("complete equal-length exact-row vectors required")
    if len(fixed_ids) != len(set(fixed_ids)) or any(
        index < 0 or index >= len(control) for index in fixed_ids
    ):
        raise ArithmeticError("fixed row IDs missing, repeated or out of range")
    fixed = set(fixed_ids)
    positive: list[Row] = []
    negative: list[Row] = []
    zero: list[Row] = []
    for index, (old, new, is_river) in enumerate(
        zip(control, candidate, river_mask, strict=True)
    ):
        if not math.isfinite(old) or not math.isfinite(new):
            raise ArithmeticError("nonfinite exact-row contribution")
        if old < -1e-12 or new < -1e-12:
            raise ArithmeticError("negative exact-row loss beyond frozen slack")
        if not is_river:
            if old != 0 or new != 0:
                raise ArithmeticError("river vector contains a turn-row value")
            continue
        delta = new - old
        row: Row = dict(
            exact_info=index,
            control_chips=old,
            candidate_chips=new,
            candidate_minus_control_chips=delta,
        )
        if delta > 0:
            positive.append(row)
        elif delta < 0:
            negative.append(row)
        else:
            zero.append(row)
    if not positive and not negative and not zero:
        raise ArithmeticError("no exact river rows")
    positive.sort(
        key=lambda row: (-row["candidate_minus_control_chips"], row["exact_info"])
    )
    negative.sort(
        key=lambda row: (row["candidate_minus_control_chips"], row["exact_info"])
    )
    zero.sort(key=lambda row: row["exact_info"])
    gross_positive = math.fsum(row["candidate_minus_control_chips"] for row in positive)
    gross_improvement = -math.fsum(
        row["candidate_minus_control_chips"] for row in negative
    )
    net = math.fsum(
        row["candidate_minus_control_chips"] for row in (*positive, *negative)
    )
    fixed_net = math.fsum(
        row["candidate_minus_control_chips"]
        for row in (*positive, *negative)
        if row["exact_info"] in fixed
    )
    fixed_gross = math.fsum(
        row["candidate_minus_control_chips"]
        for row in positive
        if row["exact_info"] in fixed
    )

    def share(count: int) -> float | None:
        if gross_positive == 0:
            return None
        return (
            math.fsum(row["candidate_minus_control_chips"] for row in positive[:count])
            / gross_positive
        )

    top10 = share(10)
    concentration: Literal["concentrated", "diffuse", "none"] = (
        "none" if top10 is None else "concentrated" if top10 >= 0.5 else "diffuse"
    )
    return dict(
        positive=positive,
        negative=negative,
        zero=zero,
        selected_ids=[row["exact_info"] for row in (*positive[:3], *negative[:3])],
        river_rows=len(positive) + len(negative) + len(zero),
        gross_positive_chips=gross_positive,
        gross_improvement_chips=gross_improvement,
        net_chips=net,
        top1_positive_share=share(1),
        top3_positive_share=share(3),
        top10_positive_share=top10,
        top3_improvement_chips=-math.fsum(
            row["candidate_minus_control_chips"] for row in negative[:3]
        ),
        fixed_net_chips=fixed_net,
        outside_fixed_net_chips=net - fixed_net,
        fixed_gross_positive_chips=fixed_gross,
        outside_fixed_gross_positive_chips=gross_positive - fixed_gross,
        concentration=concentration,
    )
