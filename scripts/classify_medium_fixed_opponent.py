"""Classify the completed own exact-return grid before native comparison."""

from __future__ import annotations

from pathlib import Path

from medium_fixed_opponent_transfer.classify import write_classification

if __name__ == "__main__":
    write_classification(Path(__file__).resolve().parents[1])
