<div align="center">

<img src="assets/app_icon.png" width="96" alt="명일방주 공개모집 도우미 아이콘" />

# 명일방주 공개모집 로컬 AI 도우미

[English](README.md) | **한국어** | [日本語](README.ja.md) | [简体中文](README.zh.md)

[![최신 버전 다운로드](https://img.shields.io/github/v/release/MinkwanK/arknights-recruit-helper?label=%EC%B5%9C%EC%8B%A0%20EXE%20%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C&color=18181B&style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)
[![100% 오프라인](https://img.shields.io/badge/Local%20AI-100%25%20%EC%98%A4%ED%94%84%EB%9D%BC%EC%9D%B8-059669?style=for-the-badge)](#보안-및-안전성)
[![GitHub Actions 빌드](https://img.shields.io/badge/Build-GitHub%20Actions-2563EB?style=for-the-badge)](https://github.com/MinkwanK/arknights-recruit-helper/actions)
[![MIT License](https://img.shields.io/badge/License-MIT-71717A?style=for-the-badge)](LICENSE)

윈도우에서 실행 중인 **명일방주(Arknights)** 화면을 3초마다 자동 캡처해, **100% 오프라인 로컬 AI OCR(`RapidOCR`)**로 태그를 읽고 **4성·5성·6성 확정**, **공채 전용 오퍼레이터**, **1성 로봇(3시간 50분)** 조합을 즉시 알려주는 항상 위(Always-On-Top) 오버레이 앱입니다.

<br />

<img src="docs/preview_kr.png" width="440" alt="명일방주 공개모집 로컬 AI 도우미 실행 화면 (KR)" />

</div>

---

## 주요 기능

- **4개 서버 · 4개 언어 완벽 지원 (`KR / EN / JP / CN`):**
  - 각 서버의 최신 공식 공채 DB를 별도 탑재 (`한섭 149명` · `글섭 149명` · `일섭 149명` · `중섭 163명`).
  - 첫 실행 시 윈도우 OS 언어를 자동 감지하며, 상단 드롭다운에서 실시간 전환 가능합니다.
- **5성 · 6성 확정 알림음 & 상단 경고 배너:**
  - **5성 확정 또는 6성(`고급 특별 채용`)**이 감지되면 짧은 알림음과 강조 배너를 띄워 실수로 태그 갱신을 누르는 사고를 방지합니다.
- **공채 전용 오퍼레이터 강조 배지:**
  - 공개모집에서만 얻을 수 있는 오퍼레이터(`벌컨`, `인드라`, `에스텔`, `퓨어스트림`)가 포함되면 **`★ 공채 전용`** 배지로 바로 표시합니다.
- **글로벌 단축키 (`F8` / `F9`):**
  - `F8`: 실시간 감지 시작/일시정지 · `F9`: 게임 중 오버레이 창 숨김/표시 토글.
- **3초 절전 감지 & 설정 자동 저장:**
  - 화면 변화가 없을 때는 OCR을 건너뛰어 CPU 부하를 최소화합니다.
  - 언어, 테마(`페이퍼 라이트`, `앰버 골드`, `올리브 다크`, `에스프레소`), 투명도, 알림음, 창 위치, 지정한 캡처 영역(`ROI`)이 자동 저장됩니다.

## 다운로드 및 사용법 (무설치)

1. **[GitHub Releases](https://github.com/MinkwanK/arknights-recruit-helper/releases/latest)**에서 최신 **`ArknightsRecruitHelper.exe`**를 다운로드합니다.
2. 별도 설치나 파이썬 없이 더블클릭하면 바로 실행됩니다.
3. 상단에서 명일방주 창을 선택하거나 **`영역 지정`**으로 태그 5개 구역만 드래그한 뒤 **`▶ 실시간 감지 시작 (3초)`**를 누르세요.

## 보안 및 안전성

- **100% 오프라인 로컬 AI:** 한국어(`PP-OCRv5`) 및 영·일·중(`PP-OCRv6`) ONNX 모델이 앱 안에 내장되어 인터넷 연결 없이 내 PC에서만 동작합니다.
- **순수 화면 캡처 방식:** 게임 메모리나 클라이언트 파일에 전혀 접근하지 않습니다.
- **투명한 자동 빌드:** 배포되는 `.exe`는 공개된 소스코드에서 **GitHub Actions** 서버가 직접 빌드해 업로드합니다.
