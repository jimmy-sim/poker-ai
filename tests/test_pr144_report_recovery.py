"""Regression guards for isolated, immutable PR #144 report recovery."""

import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pr144_report_recovery.gate import PINNED, check_record  # noqa: E402


def test_only_two_archive_reads_changed() -> None:
    original = (ROOT / "scripts/dcfr_high_spr_80m_new_physical/report.py").read_text()
    recovery = (ROOT / "scripts/pr144_report_recovery/report.py").read_text()
    before = ('root / OWN / "study"', 'root / OWN / "started.json"')
    after = (
        'root / OWN / "raw" / "study"',
        'root / OWN / "raw" / "started.json"',
    )
    assert all(original.count(value) == 1 for value in before)
    expected = original.replace(before[0], after[0]).replace(before[1], after[1])
    expected_tree = ast.parse(expected)
    recovery_tree = ast.parse(recovery)
    imports = (ast.Import, ast.ImportFrom)
    assert sorted(
        ast.dump(node) for node in expected_tree.body if isinstance(node, imports)
    ) == sorted(
        ast.dump(node) for node in recovery_tree.body if isinstance(node, imports)
    )
    assert ast.dump(
        ast.Module(
            body=[node for node in expected_tree.body if not isinstance(node, imports)],
            type_ignores=[],
        )
    ) == ast.dump(
        ast.Module(
            body=[node for node in recovery_tree.body if not isinstance(node, imports)],
            type_ignores=[],
        )
    )


def test_published_raw_layout_and_pin() -> None:
    folder = ROOT / "results/dcfr-high-spr-80m-new-physical/own"
    expected = PINNED["results/dcfr-high-spr-80m-new-physical/own/raw/started.json"]
    check_record(folder, "raw/started.json", expected)
    assert not (folder / "started.json").exists()
    assert (folder / "raw/study/path00").is_dir()


@pytest.mark.parametrize("change", ["missing", "altered", "unlisted"])
def test_missing_or_changed_records_rejected(tmp_path: Path, change: str) -> None:
    folder = tmp_path / "archive"
    (folder / "raw").mkdir(parents=True)
    payload = b"saved start"
    expected = hashlib.sha256(payload).hexdigest()
    (folder / "raw/started.json").write_bytes(payload)
    manifest = {
        "files": [
            {"file": "raw/started.json", "bytes": len(payload), "sha256": expected}
        ]
    }
    if change == "missing":
        (folder / "raw/started.json").unlink()
    elif change == "altered":
        (folder / "raw/started.json").write_bytes(b"changed")
    else:
        manifest["files"] = []
    (folder / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ArithmeticError):
        check_record(folder, "raw/started.json", expected)
