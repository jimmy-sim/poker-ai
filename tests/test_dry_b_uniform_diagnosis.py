"""Independent failure checks for the saved-only dry-B diagnostic."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.saved_policy_capability.evaluate import PairRecord  # noqa: E402
from scripts.saved_policy_capability.spot import (  # noqa: E402
    SavedSpotPolicy,
    load_pr137_pair,
)

SPEC = importlib.util.spec_from_file_location(
    "dry_b_diagnosis", ROOT / "scripts/diagnose_dry_b_uniform.py"
)
assert SPEC is not None and SPEC.loader is not None
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)


@pytest.fixture(scope="module")
def setup() -> tuple[ModuleType, SavedSpotPolicy, SavedSpotPolicy, PairRecord]:
    candidate, control = load_pr137_pair(ROOT, "dry-b")
    row = next(
        json.loads(line)
        for line in (ROOT / D.RAW).read_bytes().splitlines()
        if json.loads(line)["spot"] == "dry-b"
        and json.loads(line)["style"] == "uniform"
    )
    return D, candidate, control, row


def test_input_hash_is_fail_closed() -> None:
    good = b"saved evidence"
    sha = hashlib.sha256(good).hexdigest()
    assert D.verified_bytes(good, sha) == good
    with pytest.raises(ArithmeticError, match="SHA-256"):
        D.verified_bytes(good + b"changed", sha)


def test_signed_totals_and_zero_rows() -> None:
    rows = [
        {"candidate_chips": 3, "control_chips": 1, "difference_chips": 2},
        {"candidate_chips": -4, "control_chips": 1, "difference_chips": -5},
        {"candidate_chips": 0, "control_chips": 0, "difference_chips": 0},
    ]
    result = D.totals(rows)
    assert result["difference_chips"] == -3
    assert result["positive_chips"] + result["negative_chips"] == -3
    assert (result["better"], result["equal"], result["worse"]) == (1, 1, 1)
    assert result["mean_difference_pots"] == -3 / 108


def test_real_pair_and_illegal_extra_truncated_paths(
    setup: tuple[ModuleType, SavedSpotPolicy, SavedSpotPolicy, PairRecord],
) -> None:
    d, candidate, control, row = setup
    audited = d.audit_pair(row, candidate, control)
    assert audited["candidate_chips"] == row["candidate_chips"]
    initial = d.world(candidate.spot, row)
    actions = row["candidate_actions"]
    for bad in ([999], actions[:-1], actions + [1]):
        with pytest.raises((ArithmeticError, ValueError)):
            d.replay(initial, bad, row["candidate_chips"])
    with pytest.raises(ArithmeticError, match="return"):
        d.replay(initial, actions, row["candidate_chips"] + 1)
    changed = {**row, "difference_chips": row["difference_chips"] + 1}
    with pytest.raises(ArithmeticError, match="seeded pair"):
        d.audit_pair(changed, candidate, control)


def test_complete_published_report_reconciles_json_seed_keys() -> None:
    rows = [json.loads(line) for line in (ROOT / D.RAW).read_bytes().splitlines()]
    published = json.loads((ROOT / D.REPORT).read_bytes())
    recomputed = D.summarize(rows)
    for key, value in recomputed.items():
        assert published[key] == json.loads(json.dumps(value))
