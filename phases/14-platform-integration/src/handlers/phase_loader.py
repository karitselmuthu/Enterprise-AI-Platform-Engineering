"""Isolated module loader enabling zero-duplication composition of Phases 01-13."""

import importlib
import sys
import threading
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
_LOAD_LOCK = threading.Lock()
_SHARED_SRC = str(REPO_ROOT / "shared" / "src")
_REF_APP_SRC = str(REPO_ROOT / "reference-app" / "src")
_PHASE_PREFIXES = ("application", "config", "handlers", "middleware", "providers", "tools")


def load_phase_symbols(phase_dir: str, imports: dict[str, list[str]]) -> dict[str, Any]:
    """Import symbols from phases/<phase_dir>/src in isolation without cross-phase collisions."""
    phase_src = str(REPO_ROOT / "phases" / phase_dir / "src")
    resolved: dict[str, Any] = {}

    with _LOAD_LOCK:
        saved_modules = {
            name: mod
            for name, mod in list(sys.modules.items())
            if name == "application"
            or name.startswith(tuple(f"{prefix}." for prefix in _PHASE_PREFIXES))
            or name in _PHASE_PREFIXES
        }
        for name in saved_modules:
            sys.modules.pop(name, None)

        orig_path = list(sys.path)
        for entry in (_SHARED_SRC, _REF_APP_SRC):
            if entry not in sys.path:
                sys.path.insert(0, entry)
        sys.path.insert(0, phase_src)

        try:
            for mod_name, symbol_names in imports.items():
                mod = importlib.import_module(mod_name)
                for sym in symbol_names:
                    resolved[sym] = getattr(mod, sym)
        finally:
            for name in list(sys.modules.keys()):
                if (
                    name == "application"
                    or name.startswith(tuple(f"{prefix}." for prefix in _PHASE_PREFIXES))
                    or name in _PHASE_PREFIXES
                ):
                    sys.modules.pop(name, None)
            sys.modules.update(saved_modules)
            sys.path[:] = orig_path

    return resolved
