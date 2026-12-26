"""Windows Win32 window discovery and fast mss screen/window capture."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass

import cv2
import mss
import numpy as np

ARKNIGHTS_KEYWORDS = (
    "명일방주",
    "arknights",
    "アークナイツ",
    "明日方舟",
    "gryphline",
    "hypergryph",
    "yostar",
)

DWMWA_EXTENDED_FRAME_BOUNDS = 9


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    left: int
    top: int
    width: int
    height: int

    @property
    def is_arknights_candidate(self) -> bool:
        lowered = self.title.lower()
        return any(k in lowered for k in ARKNIGHTS_KEYWORDS)


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class _POINT(ctypes.Structure):
    _fields_ = [
        ("x", wintypes.LONG),
        ("y", wintypes.LONG),
    ]


def get_cursor_pos_physical() -> tuple[int, int]:
    """Return current cursor position in exact Win32 physical screen pixels."""
    pt = _POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def enable_dpi_awareness() -> None:
    """Enable per-monitor DPI awareness so Win32 rects match physical screen pixels."""
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def get_window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    """Return (left, top, width, height) of a visible window in physical pixels."""
    user32 = ctypes.windll.user32
    if not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    if user32.IsIconic(hwnd):
        return None

    rect = _RECT()
    try:
        res = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(hwnd),
            wintypes.DWORD(DWMWA_EXTENDED_FRAME_BOUNDS),
            ctypes.byref(rect),
            ctypes.sizeof(rect),
        )
        if res != 0:
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None
    except Exception:
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None

    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w < 100 or h < 100:
        return None
    return (int(rect.left), int(rect.top), int(w), int(h))


def list_windows(exclude_hwnd: int | None = None) -> list[WindowInfo]:
    """Enumerate visible top-level windows, sorting Arknights candidates first."""
    user32 = ctypes.windll.user32
    windows: list[WindowInfo] = []

    enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _callback(hwnd: int, _lparam: int) -> bool:
        if exclude_hwnd and hwnd == exclude_hwnd:
            return True
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True

        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title:
            return True

        rect = get_window_rect(hwnd)
        if rect is None:
            return True
        left, top, width, height = rect
        windows.append(
            WindowInfo(
                hwnd=int(hwnd),
                title=title,
                left=left,
                top=top,
                width=width,
                height=height,
            )
        )
        return True

    user32.EnumWindows(enum_proc_type(_callback), 0)
    windows.sort(key=lambda w: (0 if w.is_arknights_candidate else 1, w.title.lower()))
    return windows


def grab_region_bgr(left: int, top: int, width: int, height: int) -> np.ndarray | None:
    """Capture a screen rectangle via mss and return as a BGR numpy array."""
    if width <= 10 or height <= 10:
        return None
    monitor = {"left": int(left), "top": int(top), "width": int(width), "height": int(height)}
    mss_cls = getattr(mss, "MSS", mss.mss)
    with mss_cls() as sct:
        shot = sct.grab(monitor)
        # mss returns BGRA
        arr = np.asarray(shot, dtype=np.uint8)
        return arr[:, :, :3].copy()


def frame_signature(bgr: np.ndarray) -> np.ndarray:
    """Compute a lightweight 64x36 grayscale signature for change detection."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return cv2.resize(gray, (64, 36), interpolation=cv2.INTER_AREA)


def frames_are_similar(sig_a: np.ndarray | None, sig_b: np.ndarray, threshold: float = 1.8) -> bool:
    if sig_a is None or sig_a.shape != sig_b.shape:
        return False
    diff = float(np.mean(np.abs(sig_a.astype(np.float32) - sig_b.astype(np.float32))))
    return diff < threshold
