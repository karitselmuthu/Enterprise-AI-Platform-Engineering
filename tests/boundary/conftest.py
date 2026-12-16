"""Isolated phase module loader helpers for cross-phase boundary tests."""

import importlib
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
_LOCAL_PACKAGES = ("application", "config", "handlers", "middleware")


def load_phase_objects(phase_dir: str, imports: dict[str, list[str]]) -> dict[str, Any]:
    """Import symbols from a specific phase src/ without cross-phase module collisions."""
    src_path = str(ROOT_DIR / "phases" / phase_dir / "src")
    saved_modules = {
        name: mod
        for name, mod in list(sys.modules.items())
        if name == "application"
        or name.startswith("application.")
        or name == "config"
        or name.startswith("config.")
        or name == "handlers"
        or name.startswith("handlers.")
        or name == "middleware"
        or name.startswith("middleware.")
    }
    for name in saved_modules:
        del sys.modules[name]

    sys.path.insert(0, src_path)
    resolved: dict[str, Any] = {}
    try:
        for mod_name, attrs in imports.items():
            module = importlib.import_module(mod_name)
            for attr in attrs:
                resolved[attr] = getattr(module, attr)
        return resolved
    finally:
        if sys.path and sys.path[0] == src_path:
            sys.path.pop(0)
        for name in list(sys.modules.keys()):
            if any(name == pkg or name.startswith(f"{pkg}.") for pkg in _LOCAL_PACKAGES):
                del sys.modules[name]
        sys.modules.update(saved_modules)


import pytest  # noqa: E402


@pytest.fixture
def phase_loader():
    """Return isolated phase-loader helper for cross-phase boundary tests."""
    return load_phase_objects
