"""Prospective source, archive and publication guards without scoring policies."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from high_spr_fixed_returns import gate, plan  # noqa: E402


def test_published_protocol_and_eight_saved_receipts_are_byte_pinned() -> None:
    data = plan.contract(ROOT)
    assert len(data["spot_order"]) == 4
    assert len(data["policies"]) == 8
    assert [row["path_index"] for row in data["policies"]] == list(range(8))
    assert all(row["work_label"] == 40_000_000 for row in data["policies"])
    assert gate.source_fingerprint(ROOT)


def test_altered_or_missing_archive_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = plan.digest

    def altered(path: Path) -> str:
        if path.name == "40000000-average.json.gz":
            return "0" * 64
        return original(path)

    monkeypatch.setattr(plan, "digest", altered)
    with pytest.raises(ArithmeticError, match="saved-policy archive changed"):
        plan.contract(ROOT)
    monkeypatch.setattr(
        plan, "digest", lambda _: (_ for _ in ()).throw(FileNotFoundError())
    )
    with pytest.raises(FileNotFoundError):
        plan.contract(ROOT)


def test_real_policy_loading_is_blocked_before_source_receipt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def blocked(_: Path) -> None:
        raise FileNotFoundError("qualified source receipt absent")

    monkeypatch.setattr(gate, "require_source", blocked)
    with pytest.raises(FileNotFoundError, match="qualified source receipt absent"):
        plan.load_policy(ROOT, {}, 0)
