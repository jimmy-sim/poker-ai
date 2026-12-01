"""Independent arithmetic and input-schema checks for the read-only analyzer."""

import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import dcfr_mass_accounting_diagnostic.analyze as diagnostic  # noqa: E402
from dcfr_mass_accounting_diagnostic.analyze import (  # noqa: E402
    classify,
    compare_mass,
    decimal_project,
)


def test_decimal_projection_preserves_fixed_exact_example() -> None:
    assert decimal_project(0.25, 0.5, 3) == 0.5625


def test_mass_comparison_rejects_missing_or_nonpositive_rows() -> None:
    with pytest.raises(ArithmeticError, match="row count"):
        compare_mass([[1.0]], [], [[0.0]], 2)
    with pytest.raises(ArithmeticError, match="nonpositive"):
        compare_mass([[0.0]], [[0.0]], [[0.0]], 2)


def test_fixed_classification_rejects_nonmatching_count() -> None:
    archived = dict(
        entries=752,
        control_over_1e_minus_12=4,
        control_max_absolute_residual=2.2737367544323206e-12,
        projected_over_1e_minus_12=0,
        max_normalized_probability_difference=0.0,
    )
    fixture = dict(
        iterations=7000,
        rng_draws=0,
        checkpoints=[
            dict(
                iteration=i,
                projected_over_1e_minus_12=0,
                max_normalized_probability_difference=0.0,
                projected_decimal_max_absolute_error=0.0,
            )
            for i in (2, 100, 1000, 6669, 7000)
        ],
    )
    assert classify(archived, fixture) == "negative"
    archived["control_over_1e_minus_12"] = 5
    assert classify(archived, fixture) == "positive_numerical_feasibility_only"


def test_archive_reader_rejects_missing_fixed_member(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive = tmp_path / "missing.tar.gz"
    with tarfile.open(archive, "w:gz"):
        pass
    monkeypatch.setattr(
        diagnostic,
        "contract",
        lambda root: {
            "archive": {
                "path": archive.name,
                "member_prefix": "study/path01/",
                "expected_legal_entries": 752,
            }
        },
    )
    with pytest.raises(ArithmeticError, match="fixed archived mass missing"):
        diagnostic.archived(tmp_path)
