<div align="center">

<img src="assets/app_icon.png" width="96" alt="Arknights Recruit Helper Icon" />

# Arknights Recruitment Local AI Helper

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh.md)

[![Latest Release](https://img.shields.io/github/v/release/MinkwanK/arknights-recruit-helper?label=Download%20Latest&color=18181B&style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)
[![100% Offline](https://img.shields.io/badge/Local%20AI-100%25%20Offline-059669?style=for-the-badge)](#security--privacy)
[![Built by GitHub Actions](https://img.shields.io/badge/Build-GitHub%20Actions-2563EB?style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-71717A?style=for-the-badge)](LICENSE)

**A lightweight, 100% offline Windows overlay** that watches your Arknights screen every 3 seconds, reads Public Recruitment tags with bundled local ONNX OCR AI (`RapidOCR`), and immediately highlights guaranteed **4★ / 5★ / 6★**, **Recruit-Only operators**, and **1★ Robot (3:50)** combinations.

<br />

<img src="docs/preview_en.png" width="440" alt="Arknights Recruitment Local AI Helper UI (EN)" />

</div>

---

## Key Features

- **4 Official Servers & Languages (`KR / EN / JP / CN`):**
  - Uses each server's own official recruitment pool (`KR 149` · `EN 149` · `JP 149` · `CN 163` operators).
  - Auto-detects your Windows OS language on first launch and supports live switching anytime.
- **5★ / 6★ Sound Chime & Visual Alert Banner:**
  - Plays a gentle alert chime and displays a top banner when a **5★ or 6★ guaranteed** combo appears — preventing accidental tag refreshes.
- **Recruitment-Exclusive Operator Badges:**
  - Highlights recruitment-only operators (`Indra`, `Vulcan`, `Estelle`, `Purestream`) with an emerald **`★ Recruit Only`** badge.
- **Global Hotkeys (`F8` / `F9`):**
  - `F8`: Start / Pause live scan · `F9`: Show / Hide overlay window while playing.
- **Smart 3-Second Scan & Saved Settings:**
  - Skips OCR whenever the screen hasn't changed for minimal CPU load.
  - Remembers your language, UI theme (`Paper Light`, `Amber Gold`, `Olive Dark`, `Espresso`), opacity, sound toggle, window position, and saved capture area (`ROI`).

## Quick Start (No Installation)

1. Download **`ArknightsRecruitHelper.exe`** from **[GitHub Releases](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)**.
2. Double-click `ArknightsRecruitHelper.exe` to run (no Python or setup required).
3. Select the Arknights window — or click **Select Area** and drag a box over the 5 recruitment tags — then click **Start Live Scan (3s)**.

## Security & Privacy

- **100% Offline Execution:** All ONNX OCR models (`PP-OCRv5` Korean + `PP-OCRv6` EN/JP/CN) are bundled inside the app. Zero network calls, zero API keys, zero telemetry.
- **Pure Screen Capture:** Never accesses or modifies game memory or client files.
- **Transparent Builds:** Official release `.exe` binaries are built automatically by **GitHub Actions** directly from this public source code.

## Build from Source

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m src.main
```

Build standalone `.exe`:
```powershell
.\.venv\Scripts\python build_exe.py
```

Refresh all 4 server recruitment databases (`KR / EN / JP / CN`):
```powershell
python scripts/fetch_recruit_data.py
```
