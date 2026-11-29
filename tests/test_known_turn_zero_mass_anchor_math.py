"""Fictional masks, exact row copies and rejection of invalid inputs."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from known_turn_zero_mass_anchor.policy import anchor  # noqa: E402
from known_turn_zero_mass_anchor.proof import fictional_proof  # noqa: E402


def test_exact_fallback_without_epsilon() -> None:
    legal = np.array(
        [[1.0, 1.0, 0.0], [1.0, 1.0, 1.0], [1.0, 0.0, 1.0], [1.0, 1.0, 0.0]]
    )
    unanchored = np.array(
        [[0.5, 0.5, 0.0], [0.2, 0.3, 0.5], [1.0, 0.0, 0.0], [0.6, 0.4, 0.0]]
    )
    whole = np.array(
        [[0.8, 0.2, 0.0], [0.7, 0.2, 0.1], [0.1, 0.0, 0.9], [0.9, 0.1, 0.0]]
    )
    mass = np.array(
        [[0.0, 0.0, 0.0], [0.1, 0.2, 0.3], [1e-300, 0.0, 0.0], [0.0, 0.0, 0.0]]
    )
    result, zero = anchor(unanchored, whole, mass, legal)
    assert zero.tolist() == [True, False, False, True]
    assert np.array_equal(result[zero], whole[zero])
    assert np.array_equal(result[~zero], unanchored[~zero])
    assert np.array_equal(mass[2], [1e-300, 0.0, 0.0])


def test_invalid_legal_mass_and_policy_are_rejected() -> None:
    legal = np.array([[1.0, 1.0], [1.0, 1.0]])
    policy = np.array([[0.5, 0.5], [0.3, 0.7]])
    mass = np.array([[0.0, 0.0], [0.1, 0.2]])
    for wrong in (
        np.array([[0.0, -1.0], [0.1, 0.2]]),
        np.array([[0.0, 0.0], [np.nan, 0.2]]),
    ):
        with pytest.raises(ArithmeticError):
            anchor(policy, policy, wrong, legal)
    with pytest.raises(ArithmeticError):
        anchor(policy, np.array([[0.5, 0.6], [0.3, 0.7]]), mass, legal)


def test_fictional_proof_has_four_serial_children() -> None:
    result = fictional_proof()
    assert result["status"] == "proof_passed"
    assert [row["index"] for row in result["toy_children"]] == list(range(4))
    assert result["reference_called"] is False
    assert result["zero_rows_bitwise_whole"] is True
