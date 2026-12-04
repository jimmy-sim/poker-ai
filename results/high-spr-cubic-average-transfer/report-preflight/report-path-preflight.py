"""Check original archive and qualified report path compatibility."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "scripts"))

from high_spr_cubic_average_transfer.gate import NATIVE, OWN, source_fingerprint  # noqa: E402
from river_generalization.gate import require_archive  # noqa: E402

fingerprint = source_fingerprint(root)
assert fingerprint == "950bd2cc928d45ed4537e0605c7936295a395cf4bb0f5695c98ec62bb28f710d"
own = require_archive(root, root / OWN, "own_published", fingerprint)
native = require_archive(root, root / NATIVE, "native_audited", fingerprint)
source = (root / "scripts/high_spr_cubic_average_transfer/report.py").read_text()
assert '(root / OWN / "started.json").read_bytes()' in source
assert (root / OWN / "raw/started.json").is_file()
assert not (root / OWN / "started.json").exists()
head = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=root, text=True
).strip()
print(
    json.dumps(
        {
            "status": "blocked_report_path",
            "head": head,
            "source_fingerprint": fingerprint,
            "own_members": len(own["files"]),
            "native_members": len(native["files"]),
            "raw_started_sha256": hashlib.sha256(
                (root / OWN / "raw/started.json").read_bytes()
            ).hexdigest(),
            "qualified_report_requires": "own/started.json",
            "archive_contains": "own/raw/started.json",
        },
        sort_keys=True,
        indent=2,
    )
)
