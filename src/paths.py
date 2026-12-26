"""Path resolution helpers supporting both development and PyInstaller bundles."""

from __future__ import annotations

import sys
from pathlib import Path


def get_base_dir() -> Path:
    """Return the root directory containing bundled data/ and models/."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_data_path(filename: str) -> Path:
    return get_base_dir() / "data" / filename


def get_model_path(filename: str) -> Path:
    return get_base_dir() / "models" / filename


def get_asset_path(filename: str) -> Path:
    return get_base_dir() / "assets" / filename
