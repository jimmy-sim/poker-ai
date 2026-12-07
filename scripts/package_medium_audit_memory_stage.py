"""Package one issue #172 stage for exact GitHub byte verification."""

from __future__ import annotations

import argparse
from pathlib import Path

from medium_audit_memory.archive import package
from medium_audit_memory.gate import OUTPUT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("status")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    folder = args.folder.resolve()
    if not folder.is_relative_to(root / OUTPUT):
        parser.error("outside issue #172 result tree")
    print(package(root, folder, args.status))


if __name__ == "__main__":
    main()
