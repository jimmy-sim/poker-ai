"""Archive authentication and conservative forecast regressions."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from high_spr_river_loss_redistribution.plan import (  # noqa: E402
    CAP_SECONDS,
    REPORT_SECONDS,
    verify_manifest,
)


def _archive(folder: Path) -> str:
    folder.mkdir()
    (folder / "record.json").write_text('{"value": 1}\n')
    data = (folder / "record.json").read_bytes()
    manifest = {
        "status": "completed",
        "files": [
            {
                "file": "record.json",
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        ],
    }
    raw = (json.dumps(manifest, sort_keys=True) + "\n").encode()
    (folder / "manifest.json").write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def test_authenticates_all_members_and_rejects_missing_or_altered(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "archive"
    digest = _archive(folder)
    assert verify_manifest(folder, digest, "completed")["status"] == "completed"
    (folder / "record.json").write_text('{"value": 2}\n')
    with pytest.raises(ArithmeticError, match="bytes changed"):
        verify_manifest(folder, digest, "completed")
    (folder / "record.json").unlink()
    with pytest.raises(ArithmeticError, match="missing"):
        verify_manifest(folder, digest, "completed")


def test_rejects_changed_manifest_status_and_escaping_member(tmp_path: Path) -> None:
    folder = tmp_path / "archive"
    digest = _archive(folder)
    with pytest.raises(ArithmeticError, match="status changed"):
        verify_manifest(folder, digest, "other")
    manifest = json.loads((folder / "manifest.json").read_bytes())
    manifest["files"][0]["file"] = "../record.json"
    raw = (json.dumps(manifest, sort_keys=True) + "\n").encode()
    (folder / "manifest.json").write_bytes(raw)
    with pytest.raises(ArithmeticError, match="escapes root"):
        verify_manifest(folder, hashlib.sha256(raw).hexdigest(), "completed")
    with pytest.raises(ArithmeticError, match="manifest changed"):
        verify_manifest(folder, digest, "completed")


def test_rejects_extra_member_even_when_listed_members_match(tmp_path: Path) -> None:
    folder = tmp_path / "archive"
    digest = _archive(folder)
    (folder / "unlisted.json").write_text("{}\n")
    with pytest.raises(ArithmeticError, match="extra or missing"):
        verify_manifest(folder, digest, "completed")


def test_frozen_forecast_bound_is_inside_cap() -> None:
    assert 2 * (REPORT_SECONDS + 120) == 496.01129941793624
    assert 2 * (REPORT_SECONDS + 120) < CAP_SECONDS
