"""Full fictional proof stage result, including immutable capture/replay."""

import json
import sys
from pathlib import Path

from _pytest.monkeypatch import MonkeyPatch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import study_high_spr_dcfr_linear_average as study  # noqa: E402


def _forbidden(*args: object, **kwargs: object) -> None:
    raise AssertionError("fictional proof opened a real input or control archive")


def test_complete_fictional_stage_has_no_real_policy(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setattr(study, "clean_head", lambda _root: "fictional-head")
    monkeypatch.setattr(study, "source_fingerprint", lambda _root: "0" * 64)
    monkeypatch.setattr(study, "require_source", lambda _root, _fingerprint: None)
    monkeypatch.setattr(study, "require_control_archive", _forbidden)
    monkeypatch.setattr(study, "context", _forbidden)
    output = tmp_path / "proof"
    study.run("proof", ROOT, output)
    result = json.loads((output / "result.json").read_bytes())
    assert result["status"] == "completed"
    assert result["captures"] == 6
    assert result["real_policy_opened"] is False
    assert result["mass_error"] == 0
    assert result["regret_error"] == 0
    assert not (output / "failure.json").exists()
