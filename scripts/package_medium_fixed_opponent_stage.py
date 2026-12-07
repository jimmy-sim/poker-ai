"""Package one issue #170 stage after its complete checks, before publishing."""

from __future__ import annotations

import argparse
from pathlib import Path

from medium_fixed_opponent_transfer.archive import manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("status")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    folder = args.folder.resolve()
    if not folder.is_relative_to(root / "results/medium-fixed-opponent-transfer"):
        parser.error("outside issue #170 result tree")
    print(manifest(root, folder, args.status))


if __name__ == "__main__":
    main()
