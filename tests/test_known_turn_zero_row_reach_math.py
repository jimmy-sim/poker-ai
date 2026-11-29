"""Fictional-only checks for the prospective PR126 row diagnosis."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from known_turn_zero_row_reach.math import (  # noqa: E402
    changed_rows,
    descriptive_class,
    fixed_selection,
    legal_row_vectors,
)


def test_changed_rows_require_exact_zero_mask_and_legal_copy() -> None:
    control = np.array([[0.5, 0.5], [0.2, 0.8], [0.5, 0.5]])
    whole = np.array([[0.75, 0.25], [0.4, 0.6], [0.9, 0.1]])
    candidate = np.array([[0.75, 0.25], [0.2, 0.8], [0.9, 0.1]])
    mass = np.array([[0.0, 0.0], [1.0, 2.0], [0.0, 0.0]])
    legal = np.ones_like(control)
    changed, zero, tv = changed_rows(control, candidate, whole, mass, legal)
    assert changed.tolist() == [True, False, True]
    assert zero.tolist() == [True, False, True]
    assert tv.tolist() == pytest.approx([0.25, 0.0, 0.4])
    wrong = candidate.copy()
    wrong[1] = [0.3, 0.7]
    with pytest.raises(ArithmeticError, match="outside frozen zero-row"):
        changed_rows(control, wrong, whole, mass, legal)


def test_fixed_ranking_uses_saved_reach_then_index_and_separate_cf_max() -> None:
    changed = np.array([True] * 12)
    streets = ["TURN"] * 5 + ["RIVER"] * 7
    tv = np.ones(12)
    candidate_prefix = np.array(
        [0.1, 0.3, 0.3, 0.2, 0.0, 0.5, 0.4, 0.4, 0.3, 0.2, 0.1, 0.0]
    )
    control_prefix = np.zeros(12)
    candidate_cf = np.array(
        [0.0, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.8]
    )
    control_cf = np.zeros(12)
    selected, extra = fixed_selection(
        changed, streets, tv, candidate_prefix, control_prefix, candidate_cf, control_cf
    )
    assert selected == [1, 2, 3, 5, 6, 7, 8, 9]
    assert extra == [4, 11]


def test_descriptive_classes_keep_reach_and_gain_separate() -> None:
    changed = np.array([True, False])
    zero = np.zeros(2)
    gain = np.array([0.4, 0.2])
    assert (
        descriptive_class(changed, zero, zero, gain, gain) == "saved-path unreachable"
    )
    reach = np.array([0.2, 0.0])
    assert (
        descriptive_class(changed, reach, zero, gain, gain)
        == "trace-insensitive within tolerance"
    )
    assert (
        descriptive_class(changed, reach, zero, np.array([0.5, 0.1]), gain)
        == "offsetting trace changes"
    )
    assert (
        descriptive_class(changed, reach, zero, np.array([0.5, 0.2]), gain)
        == "not resolved"
    )


def test_complete_legal_row_vectors_preserve_every_row_and_reject_nonfinite() -> None:
    values = np.array([[0.25, 0.75, 0.0], [-2.0, 3.0, 5.0]])
    assert legal_row_vectors(values, [2, 3]) == [[0.25, 0.75], [-2.0, 3.0, 5.0]]
    with pytest.raises(ArithmeticError, match="shape changed"):
        legal_row_vectors(values, [2])
    values[1, 2] = np.nan
    with pytest.raises(ArithmeticError, match="nonfinite"):
        legal_row_vectors(values, [2, 3])
