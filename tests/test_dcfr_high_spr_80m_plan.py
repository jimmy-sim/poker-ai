"""Synthetic guards for the published high-SPR 80m development study."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from dcfr_high_spr_80m.forecast import audit_forecast, own_forecast
from dcfr_high_spr_80m.gate import require_source, source_fingerprint
from dcfr_high_spr_80m.plan import CANDIDATE, CONTROL, GAMES, LABELS, contract, paths
from dcfr_high_spr_80m.report import decision
from study_dcfr_high_spr_80m import verify_published_40m

ROOT = Path(__file__).resolve().parents[1]


def _cases(
    incremental: tuple[float, float, float, float],
    control_gap: float = -0.001,
    coverage: float = 1.0,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    prior: list[dict[str, Any]] = []
    for game, change in zip(GAMES, incremental, strict=True):
        old = 0.002
        candidate = old + change
        prior.append(
            dict(
                game=game,
                arm=CANDIDATE,
                work_label=LABELS[0],
                readout="average",
                exploitability_fraction_initial_pot=old,
            )
        )
        for arm, value in (
            (CONTROL, candidate - control_gap),
            (CANDIDATE, candidate),
        ):
            rows.append(
                dict(
                    game=game,
                    arm=arm,
                    seed=0,
                    work_label=LABELS[-1],
                    readout="average" if arm == CANDIDATE else "linear_average",
                    exploitability_fraction_initial_pot=value,
                    whole_coverage=coverage,
                    recall_violations=0,
                )
            )
    return rows, prior


def test_published_contract_and_fixed_known_paths() -> None:
    data = contract(ROOT)
    assert data["scope"].startswith("Four dependent")
    assert len(paths()) == 8
    assert [(p.game, p.arm) for p in paths()[:2]] == [
        (GAMES[0], CONTROL),
        (GAMES[0], CANDIDATE),
    ]
    assert audit_forecast(ROOT)["strict_bound_seconds"] == 630.726


def test_predeclared_candidate_rows_match_only_published_pr141_vectors() -> None:
    data = contract(ROOT)
    prior = json.loads(
        (
            ROOT / "results/dcfr-high-spr-physical-transfer/report/report.json"
        ).read_text()
    )
    for game, street, key in (
        ("high_dry_oop_b", "TURN", "high_dry_oop_b_turn"),
        ("high_wet_ip_a", "RIVER", "high_wet_ip_a_river"),
    ):
        case = next(
            row
            for row in prior["cases"]
            if row["game"] == game
            and row["arm"] == CANDIDATE
            and row["work_label"] == LABELS[0]
            and row["readout"] == "average"
        )
        vector = case[
            "turn_row_contributions_chips"
            if street == "TURN"
            else "river_row_contributions_chips"
        ]
        expected = sorted(range(len(vector)), key=lambda i: (-float(vector[i]), i))[:3]
        assert expected == data["metrics"]["candidate_fixed_rows"][key]


def test_budget_rule_positive_inconclusive_and_negative() -> None:
    rows, prior = _cases((0.0, -0.0005, -0.0005, 0.000199))
    assert decision(rows, prior)["classification"] == "positive"
    rows, prior = _cases((0.0, -0.0004, -0.0005, 0.0))
    assert decision(rows, prior)["classification"] == "inconclusive"
    rows, prior = _cases((0.0, -0.0005, -0.0005, 0.0002001))
    assert decision(rows, prior)["classification"] == "negative"
    rows, prior = _cases((0.0, -0.0005, -0.0005, 0.0), control_gap=0.0001)
    assert decision(rows, prior)["classification"] == "inconclusive"
    rows, prior = _cases((0.0, -0.0005, -0.0005, 0.0), coverage=0.94)
    assert decision(rows, prior)["classification"] == "negative"


def test_budget_rule_requires_all_eight_and_four_anchors() -> None:
    rows, prior = _cases((0.0, -0.0005, -0.0005, 0.0))
    with pytest.raises(ArithmeticError, match="eight final"):
        decision(rows[:-1], prior)
    with pytest.raises(ArithmeticError, match="four published"):
        decision(rows, prior[:-1])


def test_profile_rejects_missing_scientific_path() -> None:
    with pytest.raises(ArithmeticError, match="complete capped"):
        own_forecast({"status": "failed_retained", "seconds": 1.0})


def test_profile_admits_and_rejects_original_strict_bound() -> None:
    specs = paths()

    def record(path_seconds: float) -> dict[str, Any]:
        workers = []
        for slot in (0, 1):
            summaries = []
            for index in range(slot, len(specs) * 3, 2):
                spec = specs[index % len(specs)]
                summaries.append(
                    dict(
                        index=index,
                        repeat=index // len(specs),
                        path=dict(
                            index=spec.index,
                            game=spec.game,
                            arm=spec.arm,
                            seed=0,
                        ),
                        captures=2,
                        final_work=5_000_000,
                        whole_path_seconds=path_seconds,
                        worker_peak_rss_bytes=500_000_000,
                    )
                )
            workers.append(
                dict(
                    exitcode=0,
                    messages=[dict(kind="done", summary=dict(summaries=summaries))],
                )
            )
        return dict(
            status="completed",
            worker_count=2,
            assignments=[list(range(0, 24, 2)), list(range(1, 24, 2))],
            seconds=800.0,
            workers=workers,
        )

    assert own_forecast(record(1.0))["strict_bound_seconds"] == 1328.0
    assert own_forecast(record(1.0))["status"] == "admitted"
    assert own_forecast(record(50.0))["status"] == "rejected"


def test_proof_requires_published_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import dcfr_high_spr_80m.gate as gate

    def absent(*_args: object) -> None:
        raise FileNotFoundError("source receipt absent")

    monkeypatch.setattr(gate, "require_archive", absent)
    with pytest.raises(FileNotFoundError, match="source receipt absent"):
        require_source(ROOT, source_fingerprint(ROOT))


def test_40m_replay_checks_both_current_and_average(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / "results/dcfr-high-spr-physical-transfer/own/study/path00"
    new = tmp_path / "new"
    old.mkdir(parents=True)
    new.mkdir()
    spec = paths()[0]

    def capture(name: str, score: float) -> dict[str, Any]:
        return dict(
            file=name + ".json.gz",
            receipt={},
            metadata=dict(work_label=LABELS[0], readout=name, total_work=40_004_124),
            score=dict(metrics=dict(exact_exploitability_chips=score)),
        )

    saved = dict(captures=[capture("current", 0.1), capture("linear_average", 0.2)])
    (old / "summary.json").write_text(
        json.dumps(dict(path=dict(game=spec.game, arm=spec.arm), **saved))
    )
    import study_dcfr_high_spr_80m as study

    monkeypatch.setattr(
        study,
        "read_snapshot",
        lambda _path, _tree, _receipt, _metadata: np.array([[0.4, 0.6]]),
    )
    checked = verify_published_40m(
        tmp_path, SimpleNamespace(partition=object()), spec, new, saved
    )
    assert set(checked) == {
        "current_maximum_probability_error",
        "current_scalar_error_chips",
        "linear_average_maximum_probability_error",
        "linear_average_scalar_error_chips",
    }
    saved["captures"][0]["score"]["metrics"]["exact_exploitability_chips"] = 0.11
    with pytest.raises(ArithmeticError, match="published PR141 replay"):
        verify_published_40m(
            tmp_path, SimpleNamespace(partition=object()), spec, new, saved
        )
    saved["captures"][0]["score"]["metrics"]["exact_exploitability_chips"] = 0.1
    monkeypatch.setattr(
        study,
        "read_snapshot",
        lambda path, _tree, _receipt, _metadata: np.array(
            [[0.4, 0.6]] if path.is_relative_to(old) else [[0.5, 0.5]]
        ),
    )
    with pytest.raises(ArithmeticError, match="published PR141 replay"):
        verify_published_40m(
            tmp_path, SimpleNamespace(partition=object()), spec, new, saved
        )
