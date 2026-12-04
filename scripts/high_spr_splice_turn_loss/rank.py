"""Prospectively ordered exact-turn loss differences for saved policies."""

import math
from typing import Literal, TypedDict


class Row(TypedDict):
    exact_info: int
    gamma_one_chips: float
    splice_chips: float
    splice_minus_gamma_one_chips: float


class Ranking(TypedDict):
    turn_rows: int
    positive: list[Row]
    negative: list[Row]
    zero: list[Row]
    selected_ids: list[int]
    gross_positive_chips: float
    gross_improvement_chips: float
    net_chips: float
    fixed_net_chips: float
    outside_fixed_net_chips: float
    top1_positive_share: float | None
    top3_positive_share: float | None
    top10_positive_share: float | None
    concentration: Literal[
        "top_three_concentrated", "not_top_three_concentrated", "none"
    ]


def rank_turn(
    gamma_one: list[float],
    splice: list[float],
    turn_mask: list[bool],
    fixed_ids: tuple[int, ...],
) -> Ranking:
    """Rank all exact turn losses in NashConv/2 chips, without choosing cards.

    Each policy's loss assumes its own fixed opponent and optimized best-reply
    continuation. Cross-policy row differences are descriptive accounting, not
    causal action-swap values.
    """
    if (
        not gamma_one
        or len(gamma_one) != len(splice)
        or len(gamma_one) != len(turn_mask)
    ):
        raise ArithmeticError("complete equal-length exact-row vectors required")
    if len(fixed_ids) != len(set(fixed_ids)) or any(
        index < 0 or index >= len(turn_mask) or not turn_mask[index]
        for index in fixed_ids
    ):
        raise ArithmeticError("fixed turn IDs missing, repeated or on river")
    positive: list[Row] = []
    negative: list[Row] = []
    zero: list[Row] = []
    for index, (old, new, is_turn) in enumerate(
        zip(gamma_one, splice, turn_mask, strict=True)
    ):
        if not math.isfinite(old) or not math.isfinite(new):
            raise ArithmeticError("nonfinite exact-row loss")
        if old < -1e-12 or new < -1e-12:
            raise ArithmeticError("negative exact-row loss below slack")
        if not is_turn:
            if old != 0:
                raise ArithmeticError("gamma-one turn vector has river loss")
            continue
        delta = new - old
        row: Row = dict(
            exact_info=index,
            gamma_one_chips=old,
            splice_chips=new,
            splice_minus_gamma_one_chips=delta,
        )
        if delta > 0:
            positive.append(row)
        elif delta < 0:
            negative.append(row)
        else:
            zero.append(row)
    if not positive and not negative and not zero:
        raise ArithmeticError("no exact turn rows")
    positive.sort(
        key=lambda row: (-row["splice_minus_gamma_one_chips"], row["exact_info"])
    )
    negative.sort(
        key=lambda row: (row["splice_minus_gamma_one_chips"], row["exact_info"])
    )
    zero.sort(key=lambda row: row["exact_info"])
    gross_positive = math.fsum(row["splice_minus_gamma_one_chips"] for row in positive)
    gross_improvement = -math.fsum(
        row["splice_minus_gamma_one_chips"] for row in negative
    )
    net = math.fsum(
        row["splice_minus_gamma_one_chips"] for row in (*positive, *negative)
    )
    fixed = set(fixed_ids)
    fixed_net = math.fsum(
        row["splice_minus_gamma_one_chips"]
        for row in (*positive, *negative)
        if row["exact_info"] in fixed
    )

    def share(count: int) -> float | None:
        if gross_positive == 0:
            return None
        return (
            math.fsum(row["splice_minus_gamma_one_chips"] for row in positive[:count])
            / gross_positive
        )

    top_three = share(3)
    concentration: Literal[
        "top_three_concentrated", "not_top_three_concentrated", "none"
    ] = (
        "none"
        if top_three is None
        else "top_three_concentrated"
        if top_three >= 0.5
        else "not_top_three_concentrated"
    )
    return dict(
        turn_rows=len(positive) + len(negative) + len(zero),
        positive=positive,
        negative=negative,
        zero=zero,
        selected_ids=list(
            dict.fromkeys(row["exact_info"] for row in (*positive[:3], *negative[:3]))
        ),
        gross_positive_chips=gross_positive,
        gross_improvement_chips=gross_improvement,
        net_chips=net,
        fixed_net_chips=fixed_net,
        outside_fixed_net_chips=net - fixed_net,
        top1_positive_share=share(1),
        top3_positive_share=top_three,
        top10_positive_share=share(10),
        concentration=concentration,
    )
