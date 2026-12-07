"""Lossless saved-byte compression and independent stored-row arithmetic.

Values are seat-1 net chips from the original four-chip pot. The row audit
uses saved DCFR reach and signed-continuation action values; it never rebuilds
the poker tree or recalculates either full-policy root.
"""

from __future__ import annotations

import gzip
import hashlib
import math
import re
from pathlib import Path
from typing import Any

CHIP_TOLERANCE = 1e-9
MASS_TOLERANCE = 1e-10
PROBABILITY_TOLERANCE = 1e-12
CARD = re.compile(r"^[2-9TJQKA][cdhs]$")


def close(actual: float, expected: float, label: str) -> None:
    if (
        not math.isfinite(actual)
        or not math.isfinite(expected)
        or abs(actual - expected) >= CHIP_TOLERANCE
    ):
        raise ArithmeticError(f"{label} fails strict chip reconciliation")


def compress_exact(
    raw: Path, destination: Path, size: int, digest: str
) -> dict[str, Any]:
    """Write one reproducible gzip copy, then re-read it byte for byte."""
    if raw.stat().st_size != size:
        raise ArithmeticError("original saved byte length changed")
    source_hash = hashlib.sha256()
    copied = 0
    with raw.open("rb") as source, destination.open("xb") as target:
        with gzip.GzipFile(fileobj=target, mode="wb", mtime=0, filename="") as zipped:
            for chunk in iter(lambda: source.read(1 << 20), b""):
                copied += len(chunk)
                source_hash.update(chunk)
                zipped.write(chunk)
    if copied != size or source_hash.hexdigest() != digest:
        raise ArithmeticError("original saved bytes changed while copying")
    recovered_hash = hashlib.sha256()
    recovered = 0
    with gzip.open(destination, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            recovered += len(chunk)
            recovered_hash.update(chunk)
    if recovered != size or recovered_hash.hexdigest() != digest:
        raise ArithmeticError("compressed copy is not lossless")
    return {
        "raw_bytes": copied,
        "raw_sha256": digest,
        "gzip_bytes": destination.stat().st_size,
        "gzip_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "recovered_bytes": recovered,
        "recovered_sha256": recovered_hash.hexdigest(),
    }


def rank_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Reproduce the prospective PR #177 all-row ranking independently."""
    nonzero = [row for row in rows if row["component_chips"] != 0]
    positive = sorted(
        (row for row in nonzero if row["component_chips"] > 0),
        key=lambda row: (-row["component_chips"], row["info"]),
    )
    negative = sorted(
        (row for row in nonzero if row["component_chips"] < 0),
        key=lambda row: (row["component_chips"], row["info"]),
    )
    total = -math.fsum(row["component_chips"] for row in negative)
    if total:
        running = 0.0
        count_80: int | None = None
        for count, row in enumerate(negative, 1):
            running -= row["component_chips"]
            if running / total >= 0.8:
                count_80 = count
                break
        assert count_80 is not None
        share_value = -math.fsum(row["component_chips"] for row in negative[:5]) / total
        share: float | None = share_value
        concentration = "concentrated" if share_value >= 0.8 else "diffuse"
    else:
        count_80 = None
        share = None
        concentration = "not_applicable"
    return {
        "absolute_top_ten": [
            row["info"]
            for row in sorted(
                nonzero, key=lambda row: (-abs(row["component_chips"]), row["info"])
            )[:10]
        ],
        "favorable_top_five": [row["info"] for row in positive[:5]],
        "unfavorable_top_five": [row["info"] for row in negative[:5]],
        "unfavorable_top_five_share": share,
        "unfavorable_rows_for_80_percent": count_80,
        "unfavorable_concentration": concentration,
    }


def _probabilities(values: Any, length: int) -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) != length:
        raise ArithmeticError("legal probability vector length changed")
    numbers = [float(value) for value in values]
    if any(not math.isfinite(value) or value < 0 for value in numbers):
        raise ArithmeticError("invalid legal probability")
    if abs(math.fsum(numbers) - 1) > PROBABILITY_TOLERANCE:
        raise ArithmeticError("legal probability mass changed")
    return numbers


def audit_cell(
    cell: dict[str, Any], *, expected_signed: float, expected_candidate: float
) -> dict[str, Any]:
    """Audit every stored row, street and prior own scalar without tree calls."""
    rows: list[dict[str, Any]] = cell["rows"]
    if not isinstance(rows, list) or not rows:
        raise ArithmeticError("missing complete decision rows")
    seen: set[int] = set()
    components: list[float] = []
    for row in rows:
        info = row["info"]
        if not isinstance(info, int) or info < 0 or info in seen:
            raise ArithmeticError("duplicate or invalid information index")
        seen.add(info)
        street = row["street"]
        if street not in ("turn", "river"):
            raise ArithmeticError("unsupported saved street")
        cards = row["hand"] + row["board"]
        if (
            len(row["hand"]) != 2
            or len(row["board"]) != (4 if street == "turn" else 5)
            or len(cards) != len(set(cards))
            or any(
                not isinstance(card, str) or CARD.fullmatch(card) is None
                for card in cards
            )
        ):
            raise ArithmeticError("blocked or invalid saved observation cards")
        actions = row["actions"]
        if not isinstance(actions, list) or not actions:
            raise ArithmeticError("missing legal action menu")
        codes = [item["code"] for item in actions]
        if (
            any(not isinstance(code, int) or code < 0 for code in codes)
            or len(codes) != len(set(codes))
            or any(
                item["kind"] not in ("fold", "check", "call", "raise_to")
                or (
                    item["amount"] is not None
                    and (not isinstance(item["amount"], int) or item["amount"] < 0)
                )
                for item in actions
            )
        ):
            raise ArithmeticError("invalid or duplicate legal action")
        candidate = _probabilities(row["candidate_probabilities"], len(actions))
        signed = _probabilities(row["signed_probabilities"], len(actions))
        reach = float(row["reach"])
        saved_component = float(row["component_chips"])
        if not math.isfinite(reach) or reach < 0 or not math.isfinite(saved_component):
            raise ArithmeticError("invalid reach or component")
        values = row["conditional_action_values_chips"]
        if not isinstance(values, list) or len(values) != len(actions):
            raise ArithmeticError("saved conditional value vector changed")
        if reach == 0:
            if any(value is not None for value in values) or saved_component != 0:
                raise ArithmeticError("unreachable row has value or component")
            component = 0.0
        else:
            if any(value is None for value in values):
                raise ArithmeticError("reached row lacks conditional value")
            numbers = [float(value) for value in values]
            if any(not math.isfinite(value) for value in numbers):
                raise ArithmeticError("nonfinite conditional value")
            component = reach * math.fsum(
                (d - s) * value
                for d, s, value in zip(candidate, signed, numbers, strict=True)
            )
        close(component, saved_component, "saved decision component")
        components.append(component)
    candidate_root = float(cell["candidate_chips"])
    signed_root = float(cell["signed_chips"])
    close(candidate_root, expected_candidate, "candidate prior root")
    close(signed_root, expected_signed, "signed prior root")
    expected_difference = expected_candidate - expected_signed
    total = math.fsum(components)
    turns = math.fsum(
        component
        for row, component in zip(rows, components, strict=True)
        if row["street"] == "turn"
    )
    rivers = math.fsum(
        component
        for row, component in zip(rows, components, strict=True)
        if row["street"] == "river"
    )
    for value, label in (
        (total, "all-row sum"),
        (turns + rivers, "street sum"),
        (float(cell["difference_chips"]), "saved difference"),
        (float(cell["component_sum_chips"]), "saved component sum"),
        (4 * float(cell["difference_initial_pots"]), "initial-pot units"),
    ):
        close(value, expected_difference, label)
    for street, value in (("turn", turns), ("river", rivers)):
        close(value, float(cell["street_components_chips"][street]), street)
    positive = math.fsum(value for value in components if value > 0)
    negative = math.fsum(value for value in components if value < 0)
    close(positive, float(cell["favorable_chips"]), "favorable sum")
    close(negative, float(cell["unfavorable_chips"]), "unfavorable sum")
    if (
        sum(row["reach"] > 0 for row in rows) != cell["reached_rows"]
        or sum(row["component_chips"] != 0 for row in rows) != cell["nonzero_rows"]
    ):
        raise ArithmeticError("saved row counts changed")
    for label in ("terminal_mass_candidate", "terminal_mass_signed"):
        mass = float(cell[label])
        if not math.isfinite(mass) or abs(mass - 1) > MASS_TOLERANCE:
            raise ArithmeticError("saved terminal mass outside tolerance")
    ranking = rank_rows(rows)
    if ranking != cell["ranking"]:
        raise ArithmeticError("prospective all-row ranking changed")
    selected = dict.fromkeys(
        ranking["absolute_top_ten"]
        + ranking["favorable_top_five"]
        + ranking["unfavorable_top_five"]
    )
    examples = [row for row in rows if row["info"] in selected]
    return {
        "signed_chips": signed_root,
        "candidate_chips": candidate_root,
        "difference_chips": expected_difference,
        "difference_initial_pots": expected_difference / 4,
        "turn_chips": turns,
        "river_chips": rivers,
        "favorable_chips": positive,
        "unfavorable_chips": negative,
        "row_count": len(rows),
        "reached_rows": cell["reached_rows"],
        "nonzero_rows": cell["nonzero_rows"],
        "ranking": ranking,
        "representative_rows": examples,
        "terminal_mass_values_checked_not_recomputed": True,
    }
