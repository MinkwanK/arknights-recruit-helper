"""Entry point for Arknights KR Public Recruitment Local AI Helper."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from src.overlay_ui import RecruitHelperWindow
from src.paths import get_asset_path
from src.window_capture import enable_dpi_awareness


def _set_windows_app_id() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "ArknightsRecruitHelper.LocalAI.1"
        )
    except Exception:
        pass


def main() -> int:
    enable_dpi_awareness()
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName("ArknightsRecruitHelper")

    icon_path = get_asset_path("app_icon.ico")
    if not icon_path.exists():
        icon_path = get_asset_path("app_icon.png")
    if icon_path.exists():
        icon = QIcon(str(icon_path))
        app.setWindowIcon(icon)
    else:
        icon = None

    window = RecruitHelperWindow()
    if icon is not None:
        window.setWindowIcon(icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
