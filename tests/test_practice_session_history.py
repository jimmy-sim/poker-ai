"""Opt-in completed-hand text history, privacy and seeded play."""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import play_heads_up as play  # noqa: E402
import practice_session_history as history_module  # noqa: E402
from numpy.random import Generator, default_rng  # noqa: E402
from play_heads_up import cards, run, run_saved_spot  # noqa: E402
from practice_session_history import SessionHistory  # noqa: E402
from saved_policy_capability.spot import (  # noqa: E402
    deal_supported_spot,
    load_pr137_spot,
    observation_actions,
)

from poker_ai.engine import Action, ActionKind, Observation  # noqa: E402


def test_unique_private_files_and_completed_guard(tmp_path: Path) -> None:
    first = SessionHistory.create(tmp_path)
    second = SessionHistory.create(tmp_path)
    assert first.path != second.path
    assert first.path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(ValueError, match="settled"):
        first.append_completed(
            mode="baseline",
            identity="test",
            seed=7,
            hand_number=1,
            displayed=["NEW HAND"],
        )
    first.close()
    second.close()
    assert "NEW HAND" not in first.path.read_text()


def test_baseline_multiple_folds_and_abort_preserve_only_completed(
    tmp_path: Path,
) -> None:
    history = SessionHistory.create(tmp_path)
    output: list[str] = []
    answers = iter(("fold", "y", "fold", "y", "quit"))
    run(
        seed=11,
        kind="always_call",
        history=history,
        read=lambda _: next(answers),
        write=output.append,
    )
    text = history.path.read_text()
    history.close()
    assert text.count("END COMPLETED HAND") == 2
    assert "Completed hand 1 | mode baseline | always_call, stack 200 | seed 11" in text
    assert "Hand 2 | Button / small blind: bot" in text
    assert "Hand 3 |" not in text
    assert "Bot cards stay hidden" in text
    assert "Showdown:" not in text
    assert "Payouts:" in text and "Net chips:" in text
    assert "Unfinished hand was not saved." in output


def test_save_does_not_change_seeded_baseline_actions_or_settlement(
    tmp_path: Path,
) -> None:
    def session(save: bool) -> tuple[list[str], str | None]:
        history = SessionHistory.create(tmp_path) if save else None
        answers = iter(("call", "check", "check", "check", "n"))
        output: list[str] = []
        run(
            seed=13,
            kind="always_call",
            history=history,
            read=lambda _: next(answers),
            write=output.append,
        )
        text = history.path.read_text() if history is not None else None
        if history is not None:
            history.close()
        return [line for line in output if not line.startswith("Saved completed")], text

    plain, _ = session(False)
    saved, text = session(True)
    assert plain == saved
    assert text is not None and "Showdown:" in text
    assert text.count("END COMPLETED HAND") == 1


def test_saved_spot_records_review_even_when_declined_without_changing_play(
    tmp_path: Path,
) -> None:
    root = Path(__file__).resolve().parents[1]
    policy = load_pr137_spot(root, "dry-a")
    initial = deal_supported_spot(policy.spot, default_rng(7))
    assert initial.dealer is not None
    bot_cards = cards(initial.dealer.hole_cards[1])

    def session(save: bool) -> tuple[list[str], str | None]:
        history = SessionHistory.create(tmp_path) if save else None
        output: list[str] = []

        def answer(prompt: str) -> str:
            if prompt.startswith("Review") or prompt.startswith("Another"):
                return "n"
            menu = next(
                line
                for line in reversed(output)
                if line.startswith("Supported actions:")
            )
            return "check" if "check" in menu else "call"

        run_saved_spot(
            seed=7,
            spot_name="dry-a",
            history=history,
            read=answer,
            write=output.append,
        )
        text = history.path.read_text() if history is not None else None
        if history is not None:
            history.close()
        return [line for line in output if not line.startswith("Saved completed")], text

    plain, _ = session(False)
    saved, text = session(True)
    assert plain == saved
    assert text is not None
    assert "SAVED POLICY DECISION REVIEW" in text
    assert "highest probability" in text and "sampled" in text
    assert text.count("END COMPLETED HAND") == 1
    assert f"Bot: {bot_cards} |" not in text


def test_write_failure_is_reported_without_claiming_save(tmp_path: Path) -> None:
    class FailingHistory(SessionHistory):
        def append_completed(self, **kwargs: object) -> None:
            raise OSError("disk full")

    real = SessionHistory.create(tmp_path)
    history = FailingHistory(real.path, real._stream)
    output: list[str] = []
    run(read=lambda _: "fold", write=output.append, history=history)
    history.close()
    assert any("History save failed: disk full" in line for line in output)
    assert not any(line.startswith("Saved completed") for line in output)
    assert "END COMPLETED HAND" not in real.path.read_text()


def test_saved_spot_fold_and_interruption_keep_private_cards_out(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import saved_policy_capability.spot as spot_module

    policy = load_pr137_spot(Path(__file__).resolve().parents[1], "dry-a")

    class RaiseFirstPolicy:
        spot = policy.spot
        rows = policy.rows

        def action(
            self, observation: Observation, _rng: Generator
        ) -> tuple[int, Action]:
            return next(
                (code, action)
                for code, action in observation_actions(
                    observation, self.spot.rules.action_abstraction
                )
                if action.kind == ActionKind.RAISE_TO
            )

    monkeypatch.setattr(
        spot_module, "load_pr137_spot", lambda _root, _name: RaiseFirstPolicy()
    )
    history = SessionHistory.create(tmp_path)
    messages: list[str] = []
    human_turns = 0

    def fold(prompt: str) -> str:
        nonlocal human_turns
        if prompt == "Your action > ":
            human_turns += 1
            return "check" if human_turns == 1 else "fold"
        return "n"

    run_saved_spot(
        seed=7,
        spot_name="dry-a",
        history=history,
        read=fold,
        write=messages.append,
    )
    text = history.path.read_text()
    history.close()
    assert "folded. Bot cards stay hidden." in text
    assert "Showdown:" not in text
    assert "SAVED POLICY DECISION REVIEW" in text
    assert "END COMPLETED HAND 1" in text

    interrupted = SessionHistory.create(tmp_path)
    run_saved_spot(
        seed=7,
        spot_name="dry-a",
        history=interrupted,
        read=lambda _: "quit",
        write=messages.append,
    )
    text = interrupted.path.read_text()
    interrupted.close()
    assert "END COMPLETED HAND" not in text
    assert "Unfinished hand was not saved." in messages


def test_cli_save_menu_and_create_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    history = SessionHistory.create(tmp_path)
    monkeypatch.setattr(history_module.SessionHistory, "create", lambda: history)
    routed: list[object] = []
    monkeypatch.setattr(play, "run_entry_menu", lambda **kwargs: routed.append(kwargs))
    play.main(["--mode", "menu", "--save", "--seed", "19"])
    assert routed == [{"seed": 19, "history": history}]
    assert str(history.path) in capsys.readouterr().out

    def denied() -> SessionHistory:
        raise OSError("permission denied")

    monkeypatch.setattr(history_module.SessionHistory, "create", denied)
    with pytest.raises(SystemExit) as error:
        play.main(["--mode", "menu", "--save"])
    assert error.value.code == 2
    assert "cannot create local history" in capsys.readouterr().err
