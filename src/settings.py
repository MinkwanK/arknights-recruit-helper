"""Persistent user settings stored locally in %APPDATA%/ArknightsRecruitHelper/settings.json."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from src.i18n import SUPPORTED_LANGS, detect_system_language


def get_settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        base = Path(appdata) / "ArknightsRecruitHelper"
    else:
        base = Path.home() / ".arknights_recruit_helper"
    return base / "settings.json"


@dataclass
class AppSettings:
    language: str = ""
    theme: str = "paper_light"
    opacity: int = 96
    include_robots: bool = True
    sound_alert: bool = True
    always_on_top: bool = True
    capture_mode: str = "window"  # "window" or "roi"
    roi: list[int] | None = None  # [left, top, width, height]
    window_pos: list[int] | None = None  # [x, y]

    def normalized(self) -> "AppSettings":
        lang = self.language if self.language in SUPPORTED_LANGS else detect_system_language()
        opacity = max(55, min(100, int(self.opacity)))
        mode = self.capture_mode if self.capture_mode in ("window", "roi") else "window"
        roi = self.roi if (isinstance(self.roi, list) and len(self.roi) == 4) else None
        if mode == "roi" and roi is None:
            mode = "window"
        win_pos = (
            self.window_pos
            if (isinstance(self.window_pos, list) and len(self.window_pos) == 2)
            else None
        )
        return AppSettings(
            language=lang,
            theme=self.theme or "paper_light",
            opacity=opacity,
            include_robots=bool(self.include_robots),
            sound_alert=bool(self.sound_alert),
            always_on_top=bool(self.always_on_top),
            capture_mode=mode,
            roi=[int(v) for v in roi] if roi else None,
            window_pos=[int(v) for v in win_pos] if win_pos else None,
        )


def load_settings(path: Path | None = None) -> AppSettings:
    cfg_path = path or get_settings_path()
    if not cfg_path.exists():
        return AppSettings().normalized()
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        return AppSettings(
            language=raw.get("language", ""),
            theme=raw.get("theme", "paper_light"),
            opacity=raw.get("opacity", 96),
            include_robots=raw.get("include_robots", True),
            sound_alert=raw.get("sound_alert", True),
            always_on_top=raw.get("always_on_top", True),
            capture_mode=raw.get("capture_mode", "window"),
            roi=raw.get("roi"),
            window_pos=raw.get("window_pos"),
        ).normalized()
    except Exception:
        return AppSettings().normalized()


def save_settings(settings: AppSettings, path: Path | None = None) -> None:
    cfg_path = path or get_settings_path()
    try:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(
            json.dumps(asdict(settings.normalized()), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass
