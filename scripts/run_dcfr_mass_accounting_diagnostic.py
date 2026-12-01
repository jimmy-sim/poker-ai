"""Run the single archived and synthetic arithmetic diagnostic after publication."""

import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path
from typing import Any

from dcfr_mass_accounting_diagnostic.analyze import archived, classify, synthetic
from dcfr_mass_accounting_diagnostic.plan import (
    ADMISSION,
    MAX_RSS,
    SOURCE,
    clean_head,
    contract,
    source_fingerprint,
)
from river_generalization.gate import require_archive


def rss_bytes() -> int:
    """Peak RSS bytes on macOS and Linux."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def save(path: Path, value: dict[str, Any]) -> None:
    """Retain one complete or failed attempt without overwriting evidence."""
    if path.exists():
        raise FileExistsError("retain earlier diagnostic evidence")
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("x") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def run(root: Path, output: Path) -> None:
    """Require exact published source/admission before reading saved masses."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    require_archive(root, root / ADMISSION, "admitted", fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    save(
        output / "started.json",
        dict(head=head, source_fingerprint=fingerprint, status="running"),
    )
    try:
        archived_result = archived(root)
        fixture = synthetic()
        whole = time.perf_counter() - started
        rss = rss_bytes()
        if whole >= 90 or rss >= MAX_RSS:
            raise ArithmeticError("fixed 120-second/1.5 GB diagnostic budget failed")
        save(
            output / "result.json",
            dict(
                status=classify(archived_result, fixture),
                head=head,
                source_fingerprint=fingerprint,
                archived=archived_result,
                synthetic=fixture,
                whole_seconds=whole,
                peak_rss_bytes=rss,
                poker_training=False,
                reference_call=False,
            ),
        )
    except BaseException as error:
        save(
            output / "failure.json",
            dict(
                status="failed_retained",
                head=head,
                source_fingerprint=fingerprint,
                failure=dict(type=type(error).__name__, reason=str(error)),
                whole_seconds=time.perf_counter() - started,
                peak_rss_bytes=rss_bytes(),
            ),
        )
        raise


def admit(root: Path, output: Path) -> None:
    """Publish a data-only conservative bound before opening the saved mass."""
    contract(root)
    head = clean_head(root)
    fingerprint = source_fingerprint(root)
    require_archive(root, root / SOURCE, "source_qualified", fingerprint)
    output.mkdir(parents=True, exist_ok=False)
    bound = 2 * (5 + 30)
    save(
        output / "decision.json",
        dict(
            status="admitted" if bound < 120 else "rejected",
            forecast_seconds=bound,
            whole_cap_seconds=120,
            source_fingerprint=fingerprint,
            head=head,
            saved_mass_opened=False,
        ),
    )
    if bound >= 120:
        raise ArithmeticError("fixed read-only forecast rejected")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("admit", "run"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    os.environ.pop("PYTHONPATH", None)
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError("retain earlier diagnostic attempt")
    if args.stage == "admit":
        admit(root, args.output.resolve())
    else:
        run(root, args.output.resolve())


if __name__ == "__main__":
    main()
