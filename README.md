# Arknights Recruitment Local AI Helper (KR / EN / JP / CN)

**100% offline Windows overlay tool** that watches your Arknights screen every 3 seconds, reads Public Recruitment tags with bundled local ONNX OCR AI (`RapidOCR`), and immediately highlights guaranteed **4★ / 5★ / 6★** and **1★ Robot (3:50)** combinations — using each server's own official operator pool!

> 한국어 설명은 아래에 있습니다.

---

## Features

- **4 Official Servers & Languages (`KR / EN / JP / CN`):**
  - 🇰🇷 **KR (`ko_KR`)** · 🇺🇸 **EN / Global (`en_US`)** · 🇯🇵 **JP (`ja_JP`)** · 🇨🇳 **CN (`zh_CN`, includes newer CN recruitment pool)**
  - Auto-detects Windows OS language on first launch; switch servers/languages live anytime.
- **100% Offline Local AI OCR:**
  - Powered by bundled ONNX models (`ch_PP-OCRv5_det_mobile.onnx`, `korean_PP-OCRv5_rec_mobile.onnx`, `PP-OCRv6_rec_small.onnx`).
  - Zero network requests, zero API keys, zero telemetry. Does **not** touch game files or memory — pure screen capture only.
- **Smart 3-Second Live Scan:**
  - Captures the Arknights PC window or a custom drag-selected tag region (`Select Area`), skipping OCR whenever the screen hasn't changed.
- **Persistent Settings & Custom Themes:**
  - Automatically remembers your language/server, UI theme (`Paper Light`, `Amber Gold`, `Olive Dark`, `Espresso`), opacity, robot filter, window position, and saved capture area (`%APPDATA%/ArknightsRecruitHelper/settings.json`).
- **Single Portable `.exe`:**
  - Built transparently via GitHub Actions directly from this open-source repository. Double-click to run — no Python or installation required.

---

## Download & Quick Start

1. Download `ArknightsRecruitHelper.exe` from the latest **[GitHub Release](../../releases/latest)**.
2. Double-click `ArknightsRecruitHelper.exe` to launch.
3. Pick your Arknights window (or click **Select Area** and drag over the 5 recruitment tags), then click **Start Live Scan (3s)**.

---

## 한국어 안내 (명일방주 공개모집 로컬 AI 도우미)

윈도우에서 실행 중인 **명일방주(Arknights)** 화면을 **3초마다 실시간 캡처**해, **100% 오프라인 로컬 AI(`RapidOCR` ONNX 모델)**로 공개모집 태그를 인식하고 **4성·5성·6성 확정 및 1성 로봇(3시간 50분) 조합**을 즉시 알려주는 항상 위(Always-On-Top) 오버레이 앱입니다.

### v2.0.0 주요 기능
- **4개 서버·언어 완벽 지원 (`KR / EN / JP / CN`):** 각 서버의 공식 공개모집 최신 DB를 별도 탑재 (중국 서버 최신 공채 풀 포함)
- **OS 언어 자동 감지 + 설정 자동 저장:** 언어, 테마, 투명도, 로봇 필터, 지정한 캡처 영역(ROI), 창 위치가 자동 저장됩니다.
- **100% 오프라인 · 안전한 순수 화면 캡처:** 인터넷 연결 없이 내 PC에서만 동작하며, 게임 파일이나 메모리를 건드리지 않습니다.
- **4가지 UI 테마 실시간 전환:** `페이퍼 라이트(기본)` / `앰버 골드` / `올리브 다크` / `에스프레소`
- **GitHub Actions 공개 자동 빌드:** 공개된 소스코드에서 GitHub 서버가 직접 단일 `.exe`를 빌드해 Releases에 배포합니다.

---

## Development & Building from Source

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
