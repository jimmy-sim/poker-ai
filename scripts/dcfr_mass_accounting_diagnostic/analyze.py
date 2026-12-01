"""Compare retained float64 DCFR mass with independent decimal accounting."""

import gzip
import json
import math
import tarfile
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from dcfr_mass_accounting_diagnostic.plan import contract

ARCHIVED = (
    "warm-mass.json.gz",
    "40000000-average-mass.json.gz",
    "40000000-post-warm-mass.json.gz",
)
CHECKPOINTS = (2, 100, 1000, 6669, 7000)


def decimal_project(warm: float, post: float, iteration: int) -> float:
    """Round the independently evaluated mathematical mass once to float64."""
    with localcontext() as context:
        context.prec = 50
        factor = (Decimal(2) / Decimal(iteration + 1)) ** 2
        return float(Decimal.from_float(warm) * factor + Decimal.from_float(post))


def _normalized_distance(before: list[list[float]], after: list[list[float]]) -> float:
    """Maximum absolute row-normalized probability change on legal actions."""
    maximum = 0.0
    for original, projected in zip(before, after, strict=True):
        if len(original) != len(projected) or not original:
            raise ArithmeticError("mass row or legal menu changed")
        if any(not math.isfinite(value) or value < 0 for value in original + projected):
            raise ArithmeticError("nonfinite or negative cumulative mass")
        old_total, new_total = math.fsum(original), math.fsum(projected)
        if old_total <= 0 or new_total <= 0:
            raise ArithmeticError("nonpositive cumulative mass row")
        maximum = max(
            maximum,
            *(
                abs(a / old_total - b / new_total)
                for a, b in zip(original, projected, strict=True)
            ),
        )
    return maximum


def compare_mass(
    warm: list[list[float]],
    cumulative: list[list[float]],
    post: list[list[float]],
    iteration: int,
) -> dict[str, Any]:
    """Apply the unchanged historical absolute guard to both representations."""
    if len(warm) != len(cumulative) or len(warm) != len(post):
        raise ArithmeticError("mass row count changed")
    factor = (2 / (iteration + 1)) ** 2
    control_residuals: list[float] = []
    projected_residuals: list[float] = []
    projected: list[list[float]] = []
    for first, original, latter in zip(warm, cumulative, post, strict=True):
        if len(first) != len(original) or len(first) != len(latter):
            raise ArithmeticError("mass action count changed")
        row = []
        for w, total, q in zip(first, original, latter, strict=True):
            corrected = decimal_project(w, q, iteration)
            expected_float = w * factor + q
            control_residuals.append(abs(total - expected_float))
            projected_residuals.append(abs(corrected - expected_float))
            row.append(corrected)
        projected.append(row)
    if not control_residuals:
        raise ArithmeticError("empty mass evidence")
    return dict(
        entries=len(control_residuals),
        control_over_1e_minus_12=sum(value > 1e-12 for value in control_residuals),
        control_max_absolute_residual=max(control_residuals),
        projected_over_1e_minus_12=sum(value > 1e-12 for value in projected_residuals),
        projected_max_absolute_residual=max(projected_residuals),
        max_normalized_probability_difference=_normalized_distance(
            cumulative, projected
        ),
    )


def archived(root: Path) -> dict[str, Any]:
    """Read only the three preregistered members of the pinned failed archive."""
    data = contract(root)
    path = root / data["archive"]["path"]
    prefix = data["archive"]["member_prefix"]
    with tarfile.open(path, mode="r:gz") as archive:
        rows = []
        for name in ARCHIVED:
            try:
                member = archive.extractfile(prefix + name)
            except KeyError as error:
                raise ArithmeticError("fixed archived mass missing") from error
            if member is None:
                raise ArithmeticError("fixed archived mass missing")
            payload = json.loads(gzip.decompress(member.read()))
            if payload["format"] != "poker-ai-own-cumulative-strategy-mass-v1":
                raise ArithmeticError("archived mass format changed")
            rows.append(payload["mass"])
    result = compare_mass(rows[0], rows[1], rows[2], 6669)
    if result["entries"] != data["archive"]["expected_legal_entries"]:
        raise ArithmeticError("archived legal mass inventory changed")
    return result


def synthetic() -> dict[str, Any]:
    """Use fixed arithmetic only; no poker policy or RNG is created."""
    warm = [[0.25, 0.25], [0.5, 0.5]]
    cumulative = [row.copy() for row in warm]
    post = [[0.0, 0.0], [0.0, 0.0]]
    with localcontext() as context:
        context.prec = 50
        decimal_cumulative = [
            [Decimal.from_float(value) for value in row] for row in warm
        ]
        checkpoints = []
        for iteration in range(2, 7001):
            factor = (iteration / (iteration + 1)) ** 2
            exact_factor = (Decimal(iteration) / Decimal(iteration + 1)) ** 2
            increments = [(iteration % 5 + 1) / 8, (iteration % 7 + 1) / 16]
            exact_increments = [
                Decimal(iteration % 5 + 1) / Decimal(8),
                Decimal(iteration % 7 + 1) / Decimal(16),
            ]
            for i in range(2):
                for j in range(2):
                    index = j if i == 0 else 1 - j
                    cumulative[i][j] = cumulative[i][j] * factor + increments[index]
                    post[i][j] = post[i][j] * factor + increments[index]
                    decimal_cumulative[i][j] = (
                        decimal_cumulative[i][j] * exact_factor
                        + exact_increments[index]
                    )
            if iteration in CHECKPOINTS:
                comparison = compare_mass(warm, cumulative, post, iteration)
                with localcontext() as exact_context:
                    exact_context.prec = 50
                    decimal_error = max(
                        abs(
                            Decimal.from_float(
                                decimal_project(warm[i][j], post[i][j], iteration)
                            )
                            - decimal_cumulative[i][j]
                        )
                        for i in range(2)
                        for j in range(2)
                    )
                checkpoints.append(
                    dict(
                        iteration=iteration,
                        **comparison,
                        projected_decimal_max_absolute_error=float(decimal_error),
                    )
                )
    return dict(iterations=7000, checkpoints=checkpoints, rng_draws=0)


def classify(archived_result: dict[str, Any], fixture: dict[str, Any]) -> str:
    """Apply only the prospectively frozen numerical feasibility gates."""
    complete = (
        archived_result["entries"] == 752
        and archived_result["control_over_1e_minus_12"] == 5
        and archived_result["control_max_absolute_residual"] == 2.2737367544323206e-12
        and archived_result["projected_over_1e_minus_12"] == 0
        and archived_result["max_normalized_probability_difference"] < 1e-12
        and fixture["iterations"] == 7000
        and fixture["rng_draws"] == 0
        and [row["iteration"] for row in fixture["checkpoints"]] == list(CHECKPOINTS)
        and all(
            row["projected_over_1e_minus_12"] == 0
            and row["max_normalized_probability_difference"] < 1e-12
            and row["projected_decimal_max_absolute_error"] <= 1e-9
            for row in fixture["checkpoints"]
        )
    )
    return "positive_numerical_feasibility_only" if complete else "negative"
