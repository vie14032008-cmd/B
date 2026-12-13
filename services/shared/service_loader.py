"""Helper to import modules from hyphen-named microservice directories cleanly."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

SERVICES_DIR = Path(__file__).resolve().parents[1]


def load_service_module(service_folder: str, module_name: str) -> ModuleType:
    """Load `<services>/<service_folder>/<module_name>.py` under a unique, valid module alias."""
    service_path = SERVICES_DIR / service_folder
    if str(service_path) not in sys.path:
        sys.path.insert(0, str(service_path))
    alias = f"_svc_{service_folder.replace('-', '_')}_{module_name}"
    if alias in sys.modules:
        return sys.modules[alias]
    file_path = service_path / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(alias, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {file_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod
