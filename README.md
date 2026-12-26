# 명일방주 공개모집 로컬 AI 도우미 (Arknights Recruit Helper)

윈도우에서 실행 중인 **명일방주(Arknights)** 화면을 **3초마다 실시간 캡처**해, **100% 오프라인 로컬 AI(`RapidOCR` PP-OCRv5 한국어 ONNX 모델)**로 공개모집 태그를 인식하고 **4성·5성·6성 확정 및 1성 로봇(3시간 50분) 조합**을 즉시 알려주는 항상 위(Always-On-Top) 오버레이 앱입니다.

## 주요 기능
- **100% 오프라인 로컬 AI:** 인터넷 연결 없이 내장된 PP-OCRv5 한국어 ONNX 모델(약 17.5MB)로 동작하며, 외부 서버로 화면이나 데이터가 전송되지 않습니다.
- **안전한 순수 화면 캡처 방식:** 게임 메모리나 클라이언트 파일에 접근하지 않고 화면 OCR만 수행합니다.
- **3초 간격 자동 감지 + 절전 최적화:** 화면 변화가 없을 때는 OCR을 건너뛰어 CPU 부하를 최소화합니다.
- **창 자동 탐지 + 영역 직접 지정:** 명일방주 PC 런처 창을 자동 감지하며, `영역 지정`으로 태그 5개 구역만 드래그하면 더 빠르고 정확하게 인식합니다.
- **한섭 공식 공개모집 DB 내장:** 149명 오퍼레이터, 29개 공식 태그 반영 (`원소` 등 최신 태그 포함).
- **4가지 UI 테마 실시간 전환:** `페이퍼 라이트(기본)` / `앰버 골드` / `올리브 다크` / `에스프레소` 지원, 항상 위 & 투명도 조절, 수동 태그 선택 모드 지원.

## 다운로드 및 실행 (무설치)
1. 우측 **[Releases](../../releases)** 페이지에서 최신 `ArknightsRecruitHelper.exe`를 다운로드합니다.
2. 별도 설치나 파이썬 없이 `ArknightsRecruitHelper.exe`를 더블클릭해 바로 실행합니다.

## 개발 환경에서 직접 실행
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m src.main
```

## 단일 실행 파일(`.exe`) 직접 빌드
```powershell
.\.venv\Scripts\python build_exe.py
```

## 공개모집 DB 최신화
```powershell
python scripts/fetch_recruit_data.py
```
