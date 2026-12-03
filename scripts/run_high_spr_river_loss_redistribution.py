"""Execute PR150's single admitted saved-policy diagnostic trace."""

import argparse
from pathlib import Path

from high_spr_river_loss_redistribution.trace import run


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    run(Path(__file__).resolve().parents[1], arguments.output)


if __name__ == "__main__":
    main()
