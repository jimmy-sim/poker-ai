"""Stage guards, conservative forecast and toy six-cell audit."""

# ruff: noqa: E402

import gzip
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

from high_spr_wet_row_recovery import stages
from high_spr_wet_row_recovery.plan import BASE, CHILD_INDICES, SPOTS, STYLES
from test_high_spr_wet_row_recovery_core import toy_cell


def test_fictional_proof_and_strict_forecast() -> None:
    assert stages.fictional_proof()["component_chips"] == -4
    profile: dict[str, Any] = {
        "status": "completed",
        "children": [
            {"full_file_read_seconds": 2.0, "peak_parent_rss_bytes": 1000}
            for _ in range(2)
        ],
    }
    assert stages.forecast(profile)["conservative_bound_seconds"] == 488
    assert stages.forecast(profile)["status"] == "admitted"
    profile["children"][0]["full_file_read_seconds"] = 35
    assert stages.forecast(profile)["status"] == "rejected"
    profile["children"].pop()
    with pytest.raises(ArithmeticError, match="two-file"):
        stages.forecast(profile)


def test_source_receipt_required_before_any_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def blocked(_: Path) -> None:
        raise FileNotFoundError("exact-source receipt absent")

    monkeypatch.setattr(stages, "require_source", blocked)
    with pytest.raises(FileNotFoundError, match="exact-source receipt absent"):
        stages.prerequisites(ROOT, "profile", "placeholder")


def _toy_child(spot: str, signed: int, candidate: int) -> dict[str, Any]:
    return {
        "status": "completed",
        "spot": spot,
        "signed_path_index": signed,
        "candidate_path_index": candidate,
        "cells": {style: toy_cell() for style in STYLES},
    }


def test_published_gzip_grid_audit_and_corruption_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = tmp_path / BASE
    output = base / "compressed"
    output.mkdir(parents=True)
    pins: dict[str, Any] = {}
    own: dict[str, Any] = {"cells": {}}
    prior: dict[str, Any] = {"children": [{} for _ in range(8)]}
    copies = []
    import hashlib

    for index, spot in enumerate(SPOTS):
        signed, candidate = CHILD_INDICES[index]
        child = _toy_child(spot, signed, candidate)
        raw = json.dumps(child).encode()
        pin = f"prior_path{index:02}"
        pins[pin] = {
            "path": f"unused/{pin}.json",
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
        (output / f"path{index:02}.json.gz").write_bytes(gzip.compress(raw, mtime=0))
        copies.append(
            {
                "path_index": index,
                "original_path": pins[pin]["path"],
                "raw_sha256": pins[pin]["sha256"],
                "recovered_sha256": pins[pin]["sha256"],
                "raw_bytes": len(raw),
            }
        )
        own["cells"][spot] = {
            style: {"difference_chips": -4, "turn_chips": -4, "river_chips": 0}
            for style in STYLES
        }
        prior["children"][signed] = {
            "cells": {style: {"hero_return_chips": 1} for style in STYLES}
        }
        prior["children"][candidate] = {
            "cells": {style: {"hero_return_chips": -3} for style in STYLES}
        }
    (output / "result.json").write_text(json.dumps({"copies": copies}))
    prior_path = tmp_path / "prior.json"
    own_path = tmp_path / "own.json"
    prior_path.write_text(json.dumps(prior))
    own_path.write_text(json.dumps(own))
    pins["pr175_own_result"] = {"path": "prior.json"}
    pins["prior_own_result"] = {"path": "own.json"}
    monkeypatch.setattr(
        stages,
        "contract",
        lambda _: {"source_pins": pins, "file_order": ["prior_path00", "prior_path01"]},
    )
    result = stages.audit_saved(tmp_path)
    assert result["status"] == "completed"
    assert len(result["games"]) == 2
    assert all(len(cells) == 3 for cells in result["games"].values())
    (output / "path01.json.gz").write_bytes(b"corrupted")
    with pytest.raises((gzip.BadGzipFile, EOFError, OSError)):
        stages.audit_saved(tmp_path)
    (output / "path01.json.gz").unlink()
    with pytest.raises(FileNotFoundError):
        stages.audit_saved(tmp_path)
