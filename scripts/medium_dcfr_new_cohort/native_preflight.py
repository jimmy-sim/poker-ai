"""Check the actual audit child executable, imports and optional license."""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path
from typing import Any

from river_generalization.native import installed_reference

import poker_ai


def check_runtime(root: Path) -> dict[str, Any]:
    """Reject a child launched from a different Python or source checkout."""
    launcher = Path(sys.executable)
    executable = launcher.resolve()
    prefix = Path(sys.prefix).resolve()
    pyspiel = import_module("pyspiel")
    if poker_ai.__file__ is None or pyspiel.__file__ is None:
        raise ArithmeticError("audit child package import has no file")
    source = Path(poker_ai.__file__).resolve()
    expected = (root / "src/poker_ai/__init__.py").resolve()
    package = Path(pyspiel.__file__).resolve()
    if (
        source != expected
        or not launcher.is_file()
        or not executable.is_file()
        or not package.is_relative_to(prefix)
    ):
        raise ArithmeticError("audit child source or executable changed")
    runtime = installed_reference()
    if package.is_relative_to(root):
        raise ArithmeticError("OpenSpiel imported from source checkout")
    return {
        "launcher": str(launcher),
        "executable_target": str(executable),
        "environment_prefix": str(prefix),
        "python": sys.version,
        "source_import": str(source),
        "pyspiel_import": str(package),
        "installed_reference": runtime,
    }
