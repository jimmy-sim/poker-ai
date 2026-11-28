"""Fictional-only ranking, accounting and tie-rule proof."""

from exact_turn_residual_concentration.math import classify_signed


def fictional_proof() -> dict[str, object]:
    """Prove tie order and fixed classifier without opening real policies."""
    # The fixed production rank requires 8340 rows; this toy embeds five gains.
    from exact_turn_residual_concentration.math import rank_street, validate_streets

    turn = [0.0] * 8340
    for info, gain in ((8, 0.5), (2, 0.5), (3, 0.25), (9, 0.125), (10, 0.125)):
        turn[info] = gain
    river = [0.0] * 8340
    river[20] = 0.25
    validate_streets(turn, river, 1.75)
    ranked = rank_street(turn, 1.5, [2, 3, 8, 9, 10, 11])
    if ranked["top_infos"] != [2, 8, 3, 9, 10] or ranked["top_five_share"] != 1.0:
        raise ArithmeticError("fictional tie order or share changed")
    if classify_signed([0.5] * 4 + [0.0] * 4) != "concentrated":
        raise ArithmeticError("fictional concentration threshold changed")
    if classify_signed([0.5] + [0.0] * 7) != "diffuse":
        raise ArithmeticError("fictional diffuse threshold changed")
    if classify_signed([0.5] * 3 + [0.0] * 5) != "mixed":
        raise ArithmeticError("fictional mixed threshold changed")
    return dict(
        status="proof_passed",
        real_policy_opened=False,
        top_infos=ranked["top_infos"],
        total_chips=1.75,
    )
