"""Read-only exact interpreter/package/source provenance for issue #170 receipt."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from importlib.metadata import distribution, version
from pathlib import Path

import numpy

import poker_ai

root = Path(__file__).resolve().parents[3]
role = sys.argv[1]
expected = {
    "base311": ("3.11.17", "2.4.6", False),
    "base312315": ("3.12.15", "2.5.4", False),
    "optional311": ("3.11.17", "2.4.6", True),
    "optional312315": ("3.12.15", "2.5.4", True),
}
python, np_version, optional = expected[role]
if sys.version.split()[0] != python or numpy.__version__ != np_version:
    raise ArithmeticError("source-check interpreter/NumPy mismatch")
if not Path(poker_ai.__file__).resolve().is_relative_to(root / "src"):
    raise ArithmeticError("poker_ai imported outside isolated worktree")
record = dict(
    role=role,
    source_commit=subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True
    ).strip(),
    executable=sys.executable,
    prefix=sys.prefix,
    python=python,
    numpy=np_version,
    pytest=version("pytest"),
    mypy=version("mypy"),
    poker_ai_path=str(Path(poker_ai.__file__).resolve()),
    lock_sha256=hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
)
if optional:
    provider = distribution("open-spiel")
    licenses = [
        item for item in provider.files or () if str(item).endswith("licenses/LICENSE")
    ]
    if len(licenses) != 1:
        raise ArithmeticError("one installed OpenSpiel license required")
    raw = Path(str(provider.locate_file(licenses[0]))).read_bytes()
    record.update(
        open_spiel=version("open-spiel"),
        numba=version("numba"),
        pokerkit=version("pokerkit"),
        license_sha256=hashlib.sha256(raw).hexdigest(),
    )
    if (
        record["open_spiel"] != "2.0.2"
        or record["numba"] != "0.68.1"
        or record["pokerkit"] != "0.7.7"
        or record["license_sha256"]
        != "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
    ):
        raise ArithmeticError("locked optional runtime or license mismatch")
if record["source_commit"] != "67548a639f9200d14b2e46539c35f2140a17580d":
    raise ArithmeticError("qualified source commit changed")
target = Path(__file__).with_name(f"runtime-{role}.json")
with target.open("x") as stream:
    json.dump(record, stream, sort_keys=True, indent=2)
    stream.write("\n")
print(role, python, np_version, record["source_commit"])
