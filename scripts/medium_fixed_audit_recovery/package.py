"""Seal durable issue #184 stage files into an immutable repository manifest."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if sys.path[0] == str(Path(__file__).resolve().parent):
    sys.path.pop(0)  # Avoid shadowing stdlib `profile` during direct execution.
sys.path.insert(0, str(ROOT / "scripts"))

from medium_fixed_audit_recovery.gate import clean_head, source_fingerprint  # noqa: E402
from medium_fixed_audit_recovery.plan import (  # noqa: E402
    ADMISSION,
    AUDIT,
    PROFILE,
    PROOF,
    SOURCE,
    digest,
)

STAGES = {
    "source": (SOURCE, "source_qualified", "qualification-operator.json"),
    "proof": (PROOF, "proof_passed", "result.json"),
    "profile": (PROFILE, "profile_published", "result.json"),
    "admission": (ADMISSION, "admitted", "decision.json"),
    "audit": (AUDIT, "independently_corroborated", "result.json"),
}


def verify_source_qualification(durable: Path, head: str) -> None:
    """Authenticate five exact-head local roles before sealing the receipt."""
    operator: dict[str, Any] = json.loads(
        (durable / "qualification-operator.json").read_bytes()
    )
    if operator.get("status") != "passed" or operator.get("head") != head:
        raise ArithmeticError("complete exact-source qualification missing")
    for role in ("base311", "base312", "optional311", "optional312", "hooks"):
        record = json.loads((durable / f"{role}.json").read_bytes())
        if record.get("status") != "passed" or record.get("head") != head:
            raise ArithmeticError(f"source qualification role incomplete: {role}")
        if digest((durable / f"{role}.log").read_bytes()) != record.get("log_sha256"):
            raise ArithmeticError(f"source qualification log changed: {role}")


def seal(root: Path, stage: str, durable: Path) -> Path:
    """Copy only finalized source-linked files and hash every published byte."""
    head = clean_head(root)
    if stage not in STAGES:
        raise ValueError("unknown fixed audit stage")
    folder, status, decisive = STAGES[stage]
    if not durable.is_absolute() or durable.is_symlink() or not durable.is_dir():
        raise ValueError("durable stage folder missing or linked")
    if str(durable).startswith("/private/tmp"):
        raise ValueError("stage evidence cannot live only in temporary storage")
    source_decisive = durable / decisive
    if not source_decisive.is_file() or source_decisive.is_symlink():
        raise FileNotFoundError("complete stage decision missing")
    decision: dict[str, Any] = json.loads(source_decisive.read_bytes())
    if stage == "source":
        verify_source_qualification(durable, head)
    elif decision.get("status") != ("completed" if stage == "profile" else status):
        raise ArithmeticError("stage decision does not show required completion")
    source = source_fingerprint(root)
    target = root / folder
    target.mkdir(parents=True, exist_ok=False)
    files: list[dict[str, Any]] = []
    try:
        for item in sorted(durable.rglob("*")):
            if item.is_dir():
                continue
            if item.is_symlink() or item.name == "manifest.json":
                raise ArithmeticError("linked or presealed stage member")
            if item.suffix in (".pyc", ".tmp") or "__pycache__" in item.parts:
                continue
            relative = item.relative_to(durable)
            destination = target / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item, destination)
            raw = destination.read_bytes()
            if raw != item.read_bytes():
                raise ArithmeticError("copied evidence byte mismatch")
            files.append(
                {
                    "file": relative.as_posix(),
                    "bytes": len(raw),
                    "sha256": digest(raw),
                }
            )
        manifest = {
            "status": status,
            "source_head": head,
            "source_fingerprint": source,
            "file_count": len(files),
            "files": files,
        }
        (target / "manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, indent=2) + "\n"
        )
    except BaseException:
        # Keep the partial copy to diagnose missing/corrupt evidence.
        raise
    return target


def main() -> None:
    """Seal one completed durable stage after verifying its required decision."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=tuple(STAGES))
    parser.add_argument("durable", type=Path)
    arguments = parser.parse_args()
    seal(ROOT, arguments.stage, arguments.durable)


if __name__ == "__main__":
    main()
