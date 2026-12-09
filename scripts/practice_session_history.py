"""Opt-in local text history for completed Terminal practice hands only."""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TextIO
from uuid import uuid4

DEFAULT_HISTORY_DIR = Path.home() / "Library/Application Support/poker-ai/sessions"


@dataclass
class SessionHistory:
    """One private, unique file; each completed hand is flushed before continuing."""

    path: Path
    _stream: TextIO

    @classmethod
    def create(cls, directory: Path | None = None) -> SessionHistory:
        root = DEFAULT_HISTORY_DIR if directory is None else directory
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        path = root / f"poker-session-{stamp}-{uuid4().hex}.txt"
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            stream = os.fdopen(descriptor, "w", encoding="utf-8")
        except BaseException:
            os.close(descriptor)
            raise
        try:
            stream.write("Poker practice | local completed-hand history\n")
            stream.write("Only completed hands are recorded.\n")
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            raise
        return cls(path, stream)

    def append_completed(
        self,
        *,
        mode: str,
        identity: str,
        seed: int,
        hand_number: int,
        displayed: Sequence[str],
        review: Sequence[str] = (),
    ) -> None:
        if not any(line.startswith("HAND RESULT") for line in displayed) or not any(
            line.startswith("Net chips:") for line in displayed
        ):
            raise ValueError("only settled hands can enter session history")
        lines = [
            "\n" + "=" * 64,
            f"Completed hand {hand_number} | mode {mode} | {identity} | seed {seed}",
            *displayed,
            *review,
            f"END COMPLETED HAND {hand_number}",
        ]
        self._stream.write("\n".join(lines) + "\n")
        self._stream.flush()
        os.fsync(self._stream.fileno())

    def close(self) -> None:
        self._stream.close()
