"""Isolated prospective public all-in saved-policy switch (issue #166)."""

import sys
from pathlib import Path

# Historical, source-pinned scripts use top-level sibling imports. Make their
# directory available without editing or copying any historical module.
_scripts = str(Path(__file__).resolve().parents[1])
if _scripts not in sys.path:
    sys.path.insert(0, _scripts)
