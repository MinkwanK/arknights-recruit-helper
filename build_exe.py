"""Build a standalone Windows .exe for ArknightsRecruitHelper (KR/EN/JP/CN) using PyInstaller."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import rapidocr

ROOT = Path(__file__).resolve().parent
RAPIDOCR_DIR = Path(rapidocr.__file__).parent

EXCLUDES = [
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebChannel",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQml",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DExtras",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtSql",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtGraphs",
    "PySide6.QtRemoteObjects",
    "PySide6.QtSensors",
    "PySide6.QtSerialPort",
    "PySide6.QtSpatialAudio",
    "PySide6.QtStateMachine",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtVirtualKeyboard",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtPositioning",
    "PySide6.QtLocation",
    "PySide6.QtNetwork",
    "PySide6.QtNetworkAuth",
    "PySide6.QtPrintSupport",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtDBus",
    "matplotlib",
    "tkinter",
    "unittest",
]


def main() -> int:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "ArknightsRecruitHelper",
        "--icon",
        str(ROOT / "assets" / "app_icon.ico"),
        "--paths",
        str(ROOT),
        # App icon assets
        "--add-data",
        f"{ROOT / 'assets' / 'app_icon.ico'};assets",
        "--add-data",
        f"{ROOT / 'assets' / 'app_icon.png'};assets",
        # 4-server official recruitment DBs
        "--add-data",
        f"{ROOT / 'data' / 'recruit_db_kr.json'};data",
        "--add-data",
        f"{ROOT / 'data' / 'recruit_db_en.json'};data",
        "--add-data",
        f"{ROOT / 'data' / 'recruit_db_jp.json'};data",
        "--add-data",
        f"{ROOT / 'data' / 'recruit_db_cn.json'};data",
        # Offline ONNX OCR models (KR + EN/JP/CN multilingual)
        "--add-data",
        f"{ROOT / 'models' / 'ch_PP-OCRv5_det_mobile.onnx'};models",
        "--add-data",
        f"{ROOT / 'models' / 'korean_PP-OCRv5_rec_mobile.onnx'};models",
        "--add-data",
        f"{ROOT / 'models' / 'PP-OCRv6_rec_small.onnx'};models",
        # RapidOCR required YAML metadata
        "--add-data",
        f"{RAPIDOCR_DIR / 'config.yaml'};rapidocr",
        "--add-data",
        f"{RAPIDOCR_DIR / 'default_models.yaml'};rapidocr",
        # Hidden imports for dynamic ONNX/RapidOCR loading
        "--hidden-import",
        "rapidocr.inference_engine.onnxruntime",
        "--hidden-import",
        "rapidocr.inference_engine.onnxruntime.main",
        "--hidden-import",
        "onnxruntime",
        "--hidden-import",
        "cv2",
        "--hidden-import",
        "mss",
    ]

    for mod in EXCLUDES:
        cmd.extend(["--exclude-module", mod])

    cmd.append(str(ROOT / "src" / "main.py"))

    print("Running PyInstaller...")
    proc = subprocess.run(cmd, cwd=str(ROOT))
    if proc.returncode == 0:
        exe_path = ROOT / "dist" / "ArknightsRecruitHelper.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"\n[SUCCESS] Built {exe_path} ({size_mb:.1f} MB)")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
