"""PySide6 Always-On-Top Multi-Language (KR/EN/JP/CN) Themeable Overlay UI."""

from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore[assignment]

WM_HOTKEY = 0x0312
MOD_NOREPEAT = 0x4000
VK_F8 = 0x77
VK_F9 = 0x78
HOTKEY_ID_TOGGLE_SCAN = 1001
HOTKEY_ID_TOGGLE_VISIBILITY = 1002


def play_rarity_chime(tier: int) -> None:
    """Play a brief non-blocking chime for 6★ (tier=6) or 5★ (tier=5) detection."""
    if winsound is None:
        return

    def _beep() -> None:
        try:
            if tier >= 6:
                for freq, dur in ((880, 95), (1175, 95), (1568, 160)):
                    winsound.Beep(freq, dur)
            elif tier == 5:
                for freq, dur in ((784, 95), (1047, 140)):
                    winsound.Beep(freq, dur)
        except Exception:
            pass

    threading.Thread(target=_beep, daemon=True).start()

from PySide6.QtCore import QPoint, QRect, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.i18n import LANG_LABELS, SUPPORTED_LANGS, tr
from src.ocr_engine import LocalMultiLangOCR
from src.paths import get_asset_path
from src.settings import AppSettings, load_settings, save_settings
from src.solver import ComboResult, RecruitSolver
from src.tag_matcher import TagMatcher
from src.themes import THEMES, ThemeSpec, build_stylesheet
from src.window_capture import (
    WindowInfo,
    frame_signature,
    frames_are_similar,
    get_cursor_pos_physical,
    get_window_rect,
    grab_region_bgr,
    list_windows,
)


@dataclass
class CaptureConfig:
    mode: str = "window"  # "window" or "roi"
    hwnd: int = 0
    roi: tuple[int, int, int, int] | None = None
    interval_sec: float = 3.0
    lang: str = "kr"


class RegionSelectorOverlay(QWidget):
    """Multi-monitor, HiDPI-safe fullscreen overlay for drag-selecting the 5-tag region."""

    region_selected = Signal(tuple)

    def __init__(self, banner_text: str) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self._banner_text = banner_text
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)

        virtual_geom = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(virtual_geom)

        self._origin: QPoint | None = None
        self._current: QPoint | None = None
        self._phys_origin: tuple[int, int] | None = None
        self._phys_current: tuple[int, int] | None = None

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.FocusReason.ActiveWindowFocusReason)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        dim_color = QColor(0, 0, 0, 125)
        full = self.rect()

        if self._origin and self._current:
            sel = QRect(self._origin, self._current).normalized().intersected(full)
            # Paint dimmed backdrop around the 4 outer sides (avoids CompositionMode_Clear click-through)
            if sel.top() > full.top():
                painter.fillRect(QRect(full.left(), full.top(), full.width(), sel.top() - full.top()), dim_color)
            if sel.bottom() < full.bottom():
                painter.fillRect(
                    QRect(full.left(), sel.bottom() + 1, full.width(), full.bottom() - sel.bottom()),
                    dim_color,
                )
            if sel.left() > full.left():
                painter.fillRect(QRect(full.left(), sel.top(), sel.left() - full.left(), sel.height()), dim_color)
            if sel.right() < full.right():
                painter.fillRect(
                    QRect(sel.right() + 1, sel.top(), full.right() - sel.right(), sel.height()),
                    dim_color,
                )
            # Alpha=1 keeps mouse hit-testing solid on Windows while staying visually 100% clear
            painter.fillRect(sel, QColor(0, 0, 0, 1))
            painter.setPen(QPen(QColor(234, 179, 8), 2))
            painter.drawRect(sel)

            # Live pixel-size pill badge
            if self._phys_origin and self._phys_current:
                pw = abs(self._phys_current[0] - self._phys_origin[0])
                ph = abs(self._phys_current[1] - self._phys_origin[1])
            else:
                pw, ph = sel.width(), sel.height()
            size_txt = f"{pw} × {ph} px"
            badge_w, badge_h = 112, 24
            bx = sel.left()
            by = sel.bottom() + 8 if sel.bottom() + 36 < full.bottom() else max(8, sel.top() - 32)
            badge_rect = QRect(bx, by, badge_w, badge_h)
            painter.setBrush(QColor(20, 20, 24, 230))
            painter.setPen(QPen(QColor(234, 179, 8), 1))
            painter.drawRoundedRect(badge_rect, 5, 5)
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Malgun Gothic", 9, QFont.Weight.Bold))
            painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, size_txt)
        else:
            painter.fillRect(full, dim_color)

        # Draw centered instruction banner independently on EACH monitor (never split across bezels)
        font = QFont("Malgun Gothic", 11, QFont.Weight.Bold)
        painter.setFont(font)
        for scr in QApplication.screens():
            s_geom = scr.geometry()
            local_tl = self.mapFromGlobal(s_geom.topLeft())
            banner_w = min(600, max(320, s_geom.width() - 80))
            banner_h = 42
            bx = local_tl.x() + (s_geom.width() - banner_w) // 2
            by = local_tl.y() + 28
            banner_rect = QRect(bx, by, banner_w, banner_h)
            painter.setBrush(QColor(20, 20, 24, 235))
            painter.setPen(QPen(QColor(234, 179, 8), 1.5))
            painter.drawRoundedRect(banner_rect, 8, 8)
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(banner_rect, Qt.AlignmentFlag.AlignCenter, self._banner_text)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.RightButton:
            self.close()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self._phys_origin = get_cursor_pos_physical()
            self._phys_current = self._phys_origin
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._origin is not None:
            self._current = event.position().toPoint()
            self._phys_current = get_cursor_pos_physical()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._origin and self._current:
            sel = QRect(self._origin, self._current).normalized()
            phys_end = get_cursor_pos_physical()
            phys_start = self._phys_origin or phys_end

            self.hide()
            self.close()

            pw = abs(phys_end[0] - phys_start[0])
            ph = abs(phys_end[1] - phys_start[1])
            if pw >= 40 and ph >= 25:
                phys = (min(phys_start[0], phys_end[0]), min(phys_start[1], phys_end[1]), pw, ph)
                self.region_selected.emit(phys)
            elif sel.width() >= 40 and sel.height() >= 25:
                # Fallback for synthetic mouse events (e.g., automated tests without hardware cursor move)
                tl = self.mapToGlobal(sel.topLeft())
                br = self.mapToGlobal(sel.bottomRight())
                screen = QApplication.screenAt(tl) or QApplication.primaryScreen()
                dpr = screen.devicePixelRatio() if screen else 1.0
                phys = (
                    int(round(tl.x() * dpr)),
                    int(round(tl.y() * dpr)),
                    int(round((br.x() - tl.x()) * dpr)),
                    int(round((br.y() - tl.y()) * dpr)),
                )
                self.region_selected.emit(phys)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()


class CaptureWorker(QThread):
    """Background worker capturing every 3 seconds and running offline multi-language RapidOCR."""

    ocr_ready = Signal()
    tags_detected = Signal(list, list, float)
    status_key_changed = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, initial_lang: str, matcher: TagMatcher) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._matcher = matcher
        self._config = CaptureConfig(lang=initial_lang)
        self._running = False
        self._stop_event = threading.Event()
        self._force_next = True
        self._ocr: LocalMultiLangOCR | None = None

    def set_language(self, lang: str, matcher: TagMatcher) -> None:
        with self._lock:
            self._config.lang = lang
            self._matcher = matcher
            self._force_next = True

    def update_config(
        self,
        *,
        mode: str | None = None,
        hwnd: int | None = None,
        roi: tuple[int, int, int, int] | None = None,
        interval_sec: float | None = None,
    ) -> None:
        with self._lock:
            if mode is not None:
                self._config.mode = mode
            if hwnd is not None:
                self._config.hwnd = hwnd
            if roi is not None:
                self._config.roi = roi
            if interval_sec is not None:
                self._config.interval_sec = interval_sec
            self._force_next = True

    def set_active(self, active: bool) -> None:
        with self._lock:
            self._running = active
            if active:
                self._force_next = True

    def shutdown(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            self.status_key_changed.emit("status_loading")
            self._ocr = LocalMultiLangOCR()
            with self._lock:
                init_lang = self._config.lang
            self._ocr.warmup(init_lang)
            self.ocr_ready.emit()
            self.status_key_changed.emit("status_ready")
        except Exception as exc:
            self.error_occurred.emit(f"OCR Init Error: {exc}")
            return

        last_sig = None

        while not self._stop_event.is_set():
            with self._lock:
                active = self._running
                matcher = self._matcher
                cfg = CaptureConfig(
                    mode=self._config.mode,
                    hwnd=self._config.hwnd,
                    roi=self._config.roi,
                    interval_sec=self._config.interval_sec,
                    lang=self._config.lang,
                )
                force = self._force_next
                self._force_next = False

            if not active:
                last_sig = None
                self._stop_event.wait(0.2)
                continue

            t_loop = time.perf_counter()

            rect: tuple[int, int, int, int] | None = None
            if cfg.mode == "roi" and cfg.roi is not None:
                rect = cfg.roi
            elif cfg.hwnd:
                rect = get_window_rect(cfg.hwnd)
                if rect is None:
                    self.status_key_changed.emit("status_no_win")
                    self._stop_event.wait(cfg.interval_sec)
                    continue
            else:
                self.status_key_changed.emit("status_pick_win")
                self._stop_event.wait(cfg.interval_sec)
                continue

            try:
                bgr = grab_region_bgr(*rect)
                if bgr is None:
                    self.status_key_changed.emit("status_cap_fail")
                else:
                    sig = frame_signature(bgr)
                    if force or not frames_are_similar(last_sig, sig):
                        last_sig = sig
                        boxes, elapsed_ms = self._ocr.recognize(bgr, lang=cfg.lang)
                        ocr_items = [(b.text, b.score, b.bbox) for b in boxes]
                        tags = matcher.extract_tags(ocr_items)
                        raw_texts = [b.text for b in boxes]
                        self.tags_detected.emit(tags, raw_texts, elapsed_ms)
            except Exception as exc:
                self.error_occurred.emit(f"OCR Error: {exc}")

            elapsed_loop = time.perf_counter() - t_loop
            wait_sec = max(0.1, cfg.interval_sec - elapsed_loop)
            self._stop_event.wait(wait_sec)


class RecruitHelperWindow(QWidget):
    """Multi-language, themeable, settings-persistent Always-On-Top HUD window."""

    def __init__(
        self,
        theme_key: str | None = None,
        lang: str | None = None,
        persist_settings: bool = True,
    ) -> None:
        super().__init__()
        self._persist_settings = persist_settings
        self._settings: AppSettings = load_settings() if persist_settings else AppSettings().normalized()
        if lang in SUPPORTED_LANGS:
            self._settings.language = lang
        if theme_key in THEMES:
            self._settings.theme = theme_key

        self.lang: str = self._settings.language
        self.theme: ThemeSpec = THEMES.get(self._settings.theme, THEMES["paper_light"])

        self._solvers: dict[str, RecruitSolver] = {}
        self._matchers: dict[str, TagMatcher] = {}
        self.solver = self._get_solver(self.lang)
        self.matcher = self._get_matcher(self.lang)

        self._windows: list[WindowInfo] = []
        self._current_tags: list[str] = []
        self._last_raw_texts: list[str] = []
        self._is_capturing = False
        self._ocr_loaded = False
        self._manual_buttons: dict[str, QPushButton] = {}
        self._region_overlay: RegionSelectorOverlay | None = None
        self._last_status_key = "status_init"
        self._last_alert_sig: tuple[str, ...] | None = None
        self._hotkeys_registered = False
        self._roi_rect: tuple[int, int, int, int] | None = (
            tuple(self._settings.roi) if self._settings.roi else None  # type: ignore[arg-type]
        )
        self._capture_mode: str = self._settings.capture_mode

        self._setup_window()
        self._build_ui()
        self._start_worker()
        self._apply_saved_state()
        self._register_global_hotkeys()
        self._refresh_windows(auto_select=True)

    def _get_solver(self, lang: str) -> RecruitSolver:
        if lang not in self._solvers:
            self._solvers[lang] = RecruitSolver(lang=lang)
        return self._solvers[lang]

    def _get_matcher(self, lang: str) -> TagMatcher:
        if lang not in self._matchers:
            solver = self._get_solver(lang)
            self._matchers[lang] = TagMatcher(solver.all_tags, lang=lang)
        return self._matchers[lang]

    def _setup_window(self) -> None:
        self.setMinimumSize(455, 580)
        self.resize(480, 690)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self._settings.always_on_top)
        if self._settings.window_pos:
            x, y = self._settings.window_pos
            screen = QApplication.primaryScreen()
            if screen:
                vg = screen.virtualGeometry()
                if vg.contains(x + 40, y + 40):
                    self.move(x, y)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 10)
        root.setSpacing(10)

        # ── 1. Header Card ───────────────────────────────────────────────
        header_card = QFrame()
        header_card.setObjectName("headerCard")
        header_row = QHBoxLayout(header_card)
        header_row.setContentsMargins(12, 10, 12, 10)
        header_row.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(34, 34)
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        icon_path = get_asset_path("app_icon.png")
        if icon_path.exists():
            pm = QPixmap(str(icon_path)).scaled(
                34,
                34,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            icon_lbl.setPixmap(pm)
        header_row.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_lbl = QLabel()
        title_col.addWidget(self.title_lbl)

        self.sub_lbl = QLabel()
        title_col.addWidget(self.sub_lbl)
        header_row.addLayout(title_col, stretch=1)

        self.lang_combo = QComboBox()
        self.lang_combo.setFixedWidth(108)
        for code in SUPPORTED_LANGS:
            self.lang_combo.addItem(LANG_LABELS[code], code)
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        header_row.addWidget(self.lang_combo)

        self.pin_btn = QPushButton()
        self.pin_btn.setObjectName("togglePill")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(self._settings.always_on_top)
        self.pin_btn.toggled.connect(self._toggle_always_on_top)
        header_row.addWidget(self.pin_btn)
        root.addWidget(header_card)

        # ── 2. Capture Controls Card ─────────────────────────────────────
        ctrl_card = QFrame()
        ctrl_card.setObjectName("panelCard")
        ctrl_v = QVBoxLayout(ctrl_card)
        ctrl_v.setContentsMargins(11, 10, 11, 10)
        ctrl_v.setSpacing(8)

        win_row = QHBoxLayout()
        win_row.setSpacing(6)
        self.win_combo = QComboBox()
        self.win_combo.currentIndexChanged.connect(self._on_window_selected)
        win_row.addWidget(self.win_combo, stretch=1)

        self.refresh_btn = QPushButton("↻")
        self.refresh_btn.setFixedWidth(34)
        self.refresh_btn.clicked.connect(lambda: self._refresh_windows(auto_select=False))
        win_row.addWidget(self.refresh_btn)

        self.roi_btn = QPushButton()
        self.roi_btn.clicked.connect(self._open_region_selector)
        win_row.addWidget(self.roi_btn)
        ctrl_v.addLayout(win_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.toggle_btn = QPushButton()
        self.toggle_btn.setObjectName("primaryBtn")
        self.toggle_btn.setMinimumHeight(38)
        self.toggle_btn.clicked.connect(self._toggle_capture)
        action_row.addWidget(self.toggle_btn, stretch=1)

        self.manual_toggle_btn = QPushButton()
        self.manual_toggle_btn.setMinimumHeight(38)
        self.manual_toggle_btn.setCheckable(True)
        self.manual_toggle_btn.toggled.connect(self._toggle_manual_drawer)
        action_row.addWidget(self.manual_toggle_btn)
        ctrl_v.addLayout(action_row)

        opt_row = QHBoxLayout()
        opt_row.setSpacing(6)

        self.robot_btn = QPushButton()
        self.robot_btn.setObjectName("togglePill")
        self.robot_btn.setCheckable(True)
        self.robot_btn.setChecked(self._settings.include_robots)
        self.robot_btn.toggled.connect(self._on_robot_toggled)
        opt_row.addWidget(self.robot_btn)

        self.sound_btn = QPushButton()
        self.sound_btn.setObjectName("togglePill")
        self.sound_btn.setCheckable(True)
        self.sound_btn.setChecked(self._settings.sound_alert)
        self.sound_btn.toggled.connect(self._on_sound_toggled)
        opt_row.addWidget(self.sound_btn)

        self.op_lbl = QLabel()
        opt_row.addWidget(self.op_lbl)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(55, 100)
        self.opacity_slider.setValue(self._settings.opacity)
        self.opacity_slider.setFixedWidth(48)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        opt_row.addWidget(self.opacity_slider)

        self.opacity_val_lbl = QLabel(f"{self._settings.opacity}%")
        self.opacity_val_lbl.setFixedWidth(28)
        opt_row.addWidget(self.opacity_val_lbl)

        opt_row.addStretch()

        self.theme_combo = QComboBox()
        self.theme_combo.setFixedWidth(122)
        for key in THEMES:
            self.theme_combo.addItem("", key)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        opt_row.addWidget(self.theme_combo)

        self.reset_roi_btn = QPushButton()
        self.reset_roi_btn.setObjectName("ghostBtn")
        self.reset_roi_btn.setVisible(False)
        self.reset_roi_btn.clicked.connect(self._reset_to_window_mode)
        opt_row.addWidget(self.reset_roi_btn)
        ctrl_v.addLayout(opt_row)
        root.addWidget(ctrl_card)

        # ── 3. Detected Tags Card ────────────────────────────────────────
        tags_frame = QFrame()
        tags_frame.setObjectName("panelCard")
        tags_v = QVBoxLayout(tags_frame)
        tags_v.setContentsMargins(11, 8, 11, 9)
        tags_v.setSpacing(7)

        tags_hdr = QHBoxLayout()
        self.tags_title_lbl = QLabel()
        tags_hdr.addWidget(self.tags_title_lbl)

        self.tag_count_lbl = QLabel("0 / 5")
        tags_hdr.addWidget(self.tag_count_lbl)
        tags_hdr.addStretch()

        self.clear_btn = QPushButton()
        self.clear_btn.setObjectName("ghostBtn")
        self.clear_btn.clicked.connect(self._clear_tags)
        tags_hdr.addWidget(self.clear_btn)
        tags_v.addLayout(tags_hdr)

        self.detected_tags_layout = QGridLayout()
        self.detected_tags_layout.setContentsMargins(0, 0, 0, 0)
        self.detected_tags_layout.setSpacing(6)
        tags_v.addLayout(self.detected_tags_layout)
        root.addWidget(tags_frame)

        # ── 4. Collapsible Manual Tag Picker ─────────────────────────────
        self.manual_frame = QFrame()
        self.manual_frame.setObjectName("panelCard")
        self.manual_frame.setVisible(False)
        self.manual_grid = QGridLayout(self.manual_frame)
        self.manual_grid.setContentsMargins(8, 8, 8, 8)
        self.manual_grid.setSpacing(4)
        root.addWidget(self.manual_frame)

        # ── 5. Recommended Combinations Section ──────────────────────────
        res_hdr = QHBoxLayout()
        self.res_title_lbl = QLabel()
        res_hdr.addWidget(self.res_title_lbl)

        self.combo_count_lbl = QLabel("")
        res_hdr.addWidget(self.combo_count_lbl)
        res_hdr.addStretch()

        self.mode_lbl = QLabel()
        res_hdr.addWidget(self.mode_lbl)
        root.addLayout(res_hdr)

        # High-rarity alert banner (visible only when 5★/6★ guaranteed combo is present)
        self.alert_banner = QLabel()
        self.alert_banner.setVisible(False)
        self.alert_banner.setWordWrap(True)
        root.addWidget(self.alert_banner)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.results_container = QWidget()
        self.results_container.setStyleSheet("background-color: transparent;")
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 4, 0)
        self.results_layout.setSpacing(8)
        self.results_layout.addStretch()
        self.scroll.setWidget(self.results_container)
        root.addWidget(self.scroll, stretch=1)

        # ── 6. Bottom Status Strip ───────────────────────────────────────
        self.divider = QFrame()
        self.divider.setFrameShape(QFrame.Shape.HLine)
        root.addWidget(self.divider)

        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        self.status_dot = QLabel("●")
        status_row.addWidget(self.status_dot)

        self.status_lbl = QLabel()
        self.status_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        status_row.addWidget(self.status_lbl, stretch=1)

        self.hotkey_lbl = QLabel()
        status_row.addWidget(self.hotkey_lbl)

        self.latency_lbl = QLabel("")
        status_row.addWidget(self.latency_lbl)
        root.addLayout(status_row)

    def _rebuild_manual_tag_grid(self) -> None:
        while self.manual_grid.count():
            item = self.manual_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._manual_buttons.clear()

        t = self.theme
        cols = 4 if self.lang != "en" else 3
        for idx, tag in enumerate(self.solver.all_tags):
            btn = QPushButton(tag)
            btn.setCheckable(True)
            btn.setChecked(tag in self._current_tags)
            btn.setStyleSheet(
                f"QPushButton {{ font-size: 11px; padding: 4px 4px; border-radius: 5px; "
                f"background: {t.btn_bg}; border: 1px solid {t.btn_border}; color: {t.btn_fg}; }}"
                f"QPushButton:hover {{ border-color: {t.btn_hover_border}; }}"
                f"QPushButton:checked {{ background: {t.primary_bg}; border-color: {t.primary_bg}; "
                f"color: {t.primary_fg}; font-weight: 800; }}"
            )
            btn.clicked.connect(lambda checked, tg=tag: self._on_manual_tag_clicked(tg, checked))
            self._manual_buttons[tag] = btn
            self.manual_grid.addWidget(btn, idx // cols, idx % cols)

    def _apply_saved_state(self) -> None:
        self.setWindowOpacity(self._settings.opacity / 100.0)
        self.apply_language(self.lang, save=False)
        self.apply_theme(self.theme.key, save=False)

        if self._capture_mode == "roi" and self._roi_rect is not None:
            left, top, width, height = self._roi_rect
            self.worker.update_config(mode="roi", roi=(left, top, width, height))
            self.mode_lbl.setText(tr(self.lang, "mode_roi", w=width, h=height))
            self.reset_roi_btn.setVisible(True)
        else:
            self.mode_lbl.setText(tr(self.lang, "mode_window"))
            self.reset_roi_btn.setVisible(False)

    def _save_current_settings(self) -> None:
        if not self._persist_settings:
            return
        pos = self.pos()
        self._settings = AppSettings(
            language=self.lang,
            theme=self.theme.key,
            opacity=self.opacity_slider.value(),
            include_robots=self.robot_btn.isChecked(),
            sound_alert=self.sound_btn.isChecked(),
            always_on_top=self.pin_btn.isChecked(),
            capture_mode=self._capture_mode,
            roi=list(self._roi_rect) if self._roi_rect else None,
            window_pos=[int(pos.x()), int(pos.y())],
        )
        save_settings(self._settings)

    def apply_language(self, lang: str, save: bool = True) -> None:
        if lang not in SUPPORTED_LANGS:
            lang = "en"
        changed = lang != self.lang
        self.lang = lang
        self.solver = self._get_solver(lang)
        self.matcher = self._get_matcher(lang)

        if changed:
            self._current_tags.clear()
        if hasattr(self, "worker"):
            self.worker.set_language(lang, self.matcher)

        # Sync language dropdown
        l_idx = self.lang_combo.findData(lang)
        if l_idx >= 0 and self.lang_combo.currentIndex() != l_idx:
            self.lang_combo.blockSignals(True)
            self.lang_combo.setCurrentIndex(l_idx)
            self.lang_combo.blockSignals(False)

        # Update localized UI texts
        self.setWindowTitle(tr(lang, "window_title"))
        self.title_lbl.setText(tr(lang, "header_title"))
        self.sub_lbl.setText(tr(lang, "header_sub", count=len(self.solver.operators)))
        self.lang_combo.setToolTip(tr(lang, "lang_tip"))
        self.pin_btn.setText(tr(lang, "always_on_top"))
        self.refresh_btn.setToolTip(tr(lang, "refresh_tip"))
        self.roi_btn.setText(tr(lang, "select_region"))
        self.roi_btn.setToolTip(tr(lang, "select_region_tip"))
        self.toggle_btn.setText(tr(lang, "stop_btn" if self._is_capturing else "start_btn"))
        self.manual_toggle_btn.setText(tr(lang, "manual_tags"))
        self.robot_btn.setText(tr(lang, "robots_pill"))
        self.sound_btn.setText(tr(lang, "sound_pill"))
        self.op_lbl.setText(tr(lang, "opacity"))
        self.hotkey_lbl.setText(tr(lang, "hotkey_hint"))
        self.theme_combo.setToolTip(tr(lang, "theme_tip"))
        self.reset_roi_btn.setText(tr(lang, "reset_roi"))
        self.tags_title_lbl.setText(tr(lang, "detected_tags"))
        self.clear_btn.setText(tr(lang, "clear"))
        self.res_title_lbl.setText(tr(lang, "results_title"))

        # Update localized theme dropdown labels
        self.theme_combo.blockSignals(True)
        for i in range(self.theme_combo.count()):
            t_key = str(self.theme_combo.itemData(i))
            self.theme_combo.setItemText(i, tr(lang, f"theme_{t_key}"))
        self.theme_combo.blockSignals(False)

        if self._capture_mode == "roi" and self._roi_rect is not None:
            self.mode_lbl.setText(tr(lang, "mode_roi", w=self._roi_rect[2], h=self._roi_rect[3]))
        else:
            self.mode_lbl.setText(tr(lang, "mode_window"))

        self.status_lbl.setText(tr(lang, self._last_status_key))
        if not self._windows and self.win_combo.count() == 1:
            self.win_combo.setItemText(0, tr(lang, "no_windows"))
        self._rebuild_manual_tag_grid()
        self._render_detected_tags()
        self._recompute_results()

        if save:
            self._save_current_settings()

    def apply_theme(self, theme_key: str, save: bool = True) -> None:
        t = THEMES.get(theme_key, THEMES["paper_light"])
        self.theme = t
        self.setStyleSheet(build_stylesheet(t))

        idx = self.theme_combo.findData(t.key)
        if idx >= 0 and self.theme_combo.currentIndex() != idx:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(idx)
            self.theme_combo.blockSignals(False)

        self.title_lbl.setStyleSheet(
            f"font-size: 14.5px; font-weight: 800; color: {t.text_main}; background: transparent; border: none;"
        )
        self.sub_lbl.setStyleSheet(
            f"font-size: 10.5px; color: {t.text_sub}; background: transparent; border: none;"
        )
        self.op_lbl.setStyleSheet(f"color: {t.text_sub}; font-size: 11px; background: transparent;")
        self.opacity_val_lbl.setStyleSheet(f"color: {t.text_sub}; font-size: 10.5px; background: transparent;")
        self.tags_title_lbl.setStyleSheet(
            f"color: {t.text_main}; font-size: 11.5px; font-weight: 700; background: transparent; border: none;"
        )
        self.tag_count_lbl.setStyleSheet(
            f"color: {t.text_muted}; font-size: 10.5px; font-weight: 700; background: transparent; border: none;"
        )
        self.res_title_lbl.setStyleSheet(f"font-size: 13px; font-weight: 800; color: {t.text_main};")
        self.combo_count_lbl.setStyleSheet(f"font-size: 11px; color: {t.text_sub}; font-weight: 600;")
        self.mode_lbl.setStyleSheet(
            f"color: {t.text_sub}; font-size: 10.5px; font-weight: 700; "
            f"background-color: {t.btn_bg}; border: 1px solid {t.btn_border}; padding: 2px 7px; border-radius: 4px;"
        )
        self.divider.setStyleSheet(f"background-color: {t.divider}; max-height: 1px; border: none;")
        dot_color = "#22C55E" if self._is_capturing else t.text_muted
        self.status_dot.setStyleSheet(f"color: {dot_color}; font-size: 10px;")
        self.status_lbl.setStyleSheet(f"color: {t.text_sub}; font-size: 11px;")
        self.hotkey_lbl.setStyleSheet(f"color: {t.text_muted}; font-size: 10px;")
        self.latency_lbl.setStyleSheet(f"color: {t.text_muted}; font-size: 10.5px; font-weight: 600;")

        self._rebuild_manual_tag_grid()
        self._render_detected_tags()
        self._recompute_results()

        if save:
            self._save_current_settings()

    def _on_language_changed(self, _idx: int) -> None:
        code = self.lang_combo.currentData()
        if code:
            self.apply_language(str(code), save=True)

    def _on_theme_changed(self, _idx: int) -> None:
        key = self.theme_combo.currentData()
        if key:
            self.apply_theme(str(key), save=True)

    def _on_robot_toggled(self, _checked: bool) -> None:
        self._recompute_results()
        self._save_current_settings()

    def _on_sound_toggled(self, _checked: bool) -> None:
        self._save_current_settings()

    def _register_global_hotkeys(self) -> None:
        try:
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            user32.RegisterHotKey(hwnd, HOTKEY_ID_TOGGLE_SCAN, MOD_NOREPEAT, VK_F8)
            user32.RegisterHotKey(hwnd, HOTKEY_ID_TOGGLE_VISIBILITY, MOD_NOREPEAT, VK_F9)
            self._hotkeys_registered = True
        except Exception:
            self._hotkeys_registered = False

    def _unregister_global_hotkeys(self) -> None:
        if not self._hotkeys_registered:
            return
        try:
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            user32.UnregisterHotKey(hwnd, HOTKEY_ID_TOGGLE_SCAN)
            user32.UnregisterHotKey(hwnd, HOTKEY_ID_TOGGLE_VISIBILITY)
        except Exception:
            pass
        self._hotkeys_registered = False

    def nativeEvent(self, event_type, message):
        try:
            if bytes(event_type) == b"windows_generic_MSG":
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY:
                    hk_id = int(msg.wParam)
                    if hk_id == HOTKEY_ID_TOGGLE_SCAN:
                        self._toggle_capture()
                        return True, 0
                    if hk_id == HOTKEY_ID_TOGGLE_VISIBILITY:
                        if self.isVisible() and not self.isMinimized():
                            self.hide()
                        else:
                            self.showNormal()
                            self.raise_()
                        return True, 0
        except Exception:
            pass
        return super().nativeEvent(event_type, message)

    def _start_worker(self) -> None:
        self.worker = CaptureWorker(self.lang, self.matcher)
        self.worker.ocr_ready.connect(self._on_ocr_ready)
        self.worker.tags_detected.connect(self._on_tags_detected)
        self.worker.status_key_changed.connect(self._on_status_key_changed)
        self.worker.error_occurred.connect(self._on_worker_error)
        self.worker.start()

    def _on_status_key_changed(self, key: str) -> None:
        self._last_status_key = key
        self.status_lbl.setText(tr(self.lang, key))

    def _on_ocr_ready(self) -> None:
        self._ocr_loaded = True
        self.status_dot.setStyleSheet(f"color: {self.theme.primary_bg}; font-size: 10px;")
        idx = self.win_combo.currentIndex()
        if 0 <= idx < len(self._windows) and self._windows[idx].is_arknights_candidate:
            if not self._is_capturing:
                self._toggle_capture()

    def _on_worker_error(self, msg: str) -> None:
        self.status_dot.setStyleSheet("color: #EF4444; font-size: 10px;")
        self.status_lbl.setText(msg)
        self.status_lbl.setStyleSheet("color: #EF4444; font-size: 11px;")

    def _on_opacity_changed(self, value: int) -> None:
        self.setWindowOpacity(value / 100.0)
        self.opacity_val_lbl.setText(f"{value}%")
        self._save_current_settings()

    def _refresh_windows(self, auto_select: bool = False) -> None:
        my_hwnd = int(self.winId())
        prev_hwnd = self._selected_hwnd()
        self._windows = list_windows(exclude_hwnd=my_hwnd)

        self.win_combo.blockSignals(True)
        self.win_combo.clear()
        selected_idx = -1

        for i, w in enumerate(self._windows):
            prefix = "★ " if w.is_arknights_candidate else ""
            label = f"{prefix}{w.title} ({w.width}×{w.height})"
            self.win_combo.addItem(label, w.hwnd)
            if auto_select and w.is_arknights_candidate and selected_idx == -1:
                selected_idx = i
            elif not auto_select and w.hwnd == prev_hwnd:
                selected_idx = i

        if not self._windows:
            self.win_combo.addItem(tr(self.lang, "no_windows"), 0)
            selected_idx = 0
        elif selected_idx == -1:
            selected_idx = 0

        if selected_idx >= 0:
            self.win_combo.setCurrentIndex(selected_idx)
        self.win_combo.blockSignals(False)

        self._on_window_selected(self.win_combo.currentIndex())

    def _selected_hwnd(self) -> int:
        data = self.win_combo.currentData()
        return int(data) if data else 0

    def _on_window_selected(self, _index: int) -> None:
        hwnd = self._selected_hwnd()
        if hwnd:
            self.worker.update_config(hwnd=hwnd)

    def _open_region_selector(self) -> None:
        self._region_overlay = RegionSelectorOverlay(tr(self.lang, "roi_banner"))
        self._region_overlay.region_selected.connect(self._on_region_selected)
        self._region_overlay.show()

    def _on_region_selected(self, rect: tuple) -> None:
        left, top, width, height = rect
        self._capture_mode = "roi"
        self._roi_rect = (left, top, width, height)
        self.mode_lbl.setText(tr(self.lang, "mode_roi", w=width, h=height))
        self.reset_roi_btn.setVisible(True)
        self._save_current_settings()

        # Delay first ROI scan by 160ms so Windows DWM fully clears the selection overlay
        def _apply_and_start() -> None:
            self.worker.update_config(mode="roi", roi=self._roi_rect)
            if not self._is_capturing:
                self._toggle_capture()

        QTimer.singleShot(160, _apply_and_start)

    def _reset_to_window_mode(self) -> None:
        self._capture_mode = "window"
        self.worker.update_config(mode="window")
        self.mode_lbl.setText(tr(self.lang, "mode_window"))
        self.reset_roi_btn.setVisible(False)
        self._save_current_settings()

    def _toggle_capture(self) -> None:
        self._is_capturing = not self._is_capturing
        self.worker.set_active(self._is_capturing)
        if self._is_capturing:
            self.toggle_btn.setText(tr(self.lang, "stop_btn"))
            self.toggle_btn.setObjectName("stopBtn")
            self.status_dot.setStyleSheet("color: #22C55E; font-size: 10px;")
            self._last_status_key = "status_running"
            self.status_lbl.setText(tr(self.lang, "status_running"))
        else:
            self.toggle_btn.setText(tr(self.lang, "start_btn"))
            self.toggle_btn.setObjectName("primaryBtn")
            self.status_dot.setStyleSheet(f"color: {self.theme.text_muted}; font-size: 10px;")
            self._last_status_key = "status_paused"
            self.status_lbl.setText(tr(self.lang, "status_paused"))
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)

    def _toggle_always_on_top(self, checked: bool) -> None:
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, checked)
        self.show()
        self._save_current_settings()

    def _toggle_manual_drawer(self, checked: bool) -> None:
        self.manual_frame.setVisible(checked)

    def _on_manual_tag_clicked(self, tag: str, checked: bool) -> None:
        if checked:
            if tag not in self._current_tags:
                if len(self._current_tags) >= 5:
                    removed = self._current_tags.pop(0)
                    if removed in self._manual_buttons:
                        self._manual_buttons[removed].setChecked(False)
                self._current_tags.append(tag)
        else:
            if tag in self._current_tags:
                self._current_tags.remove(tag)
        self._render_detected_tags()
        self._recompute_results()

    def _clear_tags(self) -> None:
        self._current_tags.clear()
        self._last_alert_sig = None
        for btn in self._manual_buttons.values():
            btn.setChecked(False)
        self._render_detected_tags()
        self._render_results([])

    def _remove_tag(self, tag: str) -> None:
        if tag in self._current_tags:
            self._current_tags.remove(tag)
        if tag in self._manual_buttons:
            self._manual_buttons[tag].setChecked(False)
        self._render_detected_tags()
        self._recompute_results()

    def _on_tags_detected(self, tags: list[str], raw_texts: list[str], elapsed_ms: float) -> None:
        self._last_raw_texts = raw_texts
        self.latency_lbl.setText(f"OCR {elapsed_ms:.0f}ms")
        tooltip = (
            tr(self.lang, "raw_ocr_tip", raw=" | ".join(raw_texts[:15]))
            if raw_texts
            else tr(self.lang, "raw_ocr_empty")
        )
        self.status_lbl.setToolTip(tooltip)

        if tags:
            new_sig = tuple(sorted(tags))
            self._current_tags = list(tags)
            for t, btn in self._manual_buttons.items():
                btn.blockSignals(True)
                btn.setChecked(t in self._current_tags)
                btn.blockSignals(False)
            self._render_detected_tags()
            combos = self._recompute_results()
            if new_sig != self._last_alert_sig:
                self._last_alert_sig = new_sig
                if self.sound_btn.isChecked() and combos:
                    top_cat = combos[0].category
                    if top_cat == "6star":
                        play_rarity_chime(6)
                    elif top_cat == "5star":
                        play_rarity_chime(5)
            self.status_dot.setStyleSheet("color: #22C55E; font-size: 10px;")
            self.status_lbl.setText(tr(self.lang, "status_detected", n=len(tags)))
        else:
            self._last_status_key = "status_waiting"
            self.status_lbl.setText(tr(self.lang, "status_waiting"))

    def _recompute_results(self) -> list[ComboResult]:
        combos = self.solver.solve(
            self._current_tags,
            include_robots=self.robot_btn.isChecked(),
            min_guaranteed_rarity=4,
        )
        self._render_results(combos)
        return combos

    def _render_detected_tags(self) -> None:
        while self.detected_tags_layout.count():
            item = self.detected_tags_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = self.theme
        self.tag_count_lbl.setText(f"{len(self._current_tags)} / 5")

        if not self._current_tags:
            empty = QLabel(tr(self.lang, "empty_tags_hint"))
            empty.setStyleSheet(
                f"color: {t.text_muted}; font-size: 11px; padding: 4px 2px; background: transparent; border: none;"
            )
            self.detected_tags_layout.addWidget(empty, 0, 0, 1, 3)
            return

        cols = 3
        for idx, tag in enumerate(self._current_tags):
            btn = QPushButton(f"{tag}  ×")
            if tag == self.solver.top_op_tag:
                style = f"background: {t.rarity_6[4]}; border: 1px solid {t.rarity_6[0]}; color: {t.rarity_6[5]};"
            elif tag == self.solver.senior_op_tag:
                style = f"background: {t.rarity_5[4]}; border: 1px solid {t.rarity_5[0]}; color: {t.rarity_5[5]};"
            elif tag == self.solver.robot_tag:
                style = f"background: {t.rarity_1[4]}; border: 1px solid {t.rarity_1[0]}; color: {t.rarity_1[5]};"
            else:
                style = f"background: {t.btn_bg}; border: 1px solid {t.btn_border}; color: {t.text_main};"
            btn.setStyleSheet(
                f"QPushButton {{ {style} border-radius: 6px; padding: 4px 8px; font-size: 11px; font-weight: 700; }}"
            )
            btn.clicked.connect(lambda _c=False, tg=tag: self._remove_tag(tg))
            self.detected_tags_layout.addWidget(btn, idx // cols, idx % cols)

    def _render_results(self, combos: list[ComboResult]) -> None:
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = self.theme

        if not self._current_tags:
            self.alert_banner.setVisible(False)
            self.combo_count_lbl.setText("")
            guide = QFrame()
            guide.setObjectName("panelCard")
            gv = QVBoxLayout(guide)
            gv.setContentsMargins(14, 14, 14, 14)
            gv.setSpacing(10)

            steps = [
                ("01", tr(self.lang, "step_1")),
                ("02", tr(self.lang, "step_2")),
                ("03", tr(self.lang, "step_3")),
            ]
            for num, text in steps:
                row = QHBoxLayout()
                row.setSpacing(10)
                num_lbl = QLabel(num)
                num_lbl.setFixedSize(24, 24)
                num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                num_lbl.setStyleSheet(
                    f"background-color: {t.primary_bg}; color: {t.primary_fg}; font-size: 10.5px; "
                    "font-weight: 800; border-radius: 6px; border: none;"
                )
                txt_lbl = QLabel(text)
                txt_lbl.setWordWrap(True)
                txt_lbl.setStyleSheet(f"color: {t.text_sub}; font-size: 11.5px; background: transparent; border: none;")
                row.addWidget(num_lbl)
                row.addWidget(txt_lbl, stretch=1)
                gv.addLayout(row)

            self.results_layout.addWidget(guide)
            self.results_layout.addStretch()
            return

        if not combos:
            self.alert_banner.setVisible(False)
            self.combo_count_lbl.setText(tr(self.lang, "combo_zero"))
            card = QFrame()
            card.setObjectName("panelCard")
            v = QVBoxLayout(card)
            v.setContentsMargins(14, 14, 14, 14)
            v.setSpacing(5)
            msg = QLabel(tr(self.lang, "no_combo_title"))
            msg.setStyleSheet(f"color: {t.text_main}; font-size: 13px; font-weight: 700; background: transparent; border: none;")
            sub = QLabel(tr(self.lang, "no_combo_sub"))
            sub.setStyleSheet(f"color: {t.text_sub}; font-size: 11.5px; background: transparent; border: none;")
            sub.setWordWrap(True)
            v.addWidget(msg)
            v.addWidget(sub)
            self.results_layout.addWidget(card)
            self.results_layout.addStretch()
            return

        self.combo_count_lbl.setText(tr(self.lang, "combo_count", n=len(combos)))

        # Update high-rarity visual alert banner
        top_cat = combos[0].category
        if top_cat == "6star":
            self.alert_banner.setText(tr(self.lang, "alert_6star"))
            self.alert_banner.setStyleSheet(
                f"background-color: {t.rarity_6[4]}; color: {t.rarity_6[5]}; "
                f"border: 1.5px solid {t.rarity_6[0]}; border-radius: 7px; "
                "padding: 6px 10px; font-size: 11.5px; font-weight: 800;"
            )
            self.alert_banner.setVisible(True)
        elif top_cat == "5star":
            self.alert_banner.setText(tr(self.lang, "alert_5star"))
            self.alert_banner.setStyleSheet(
                f"background-color: {t.rarity_5[4]}; color: {t.rarity_5[5]}; "
                f"border: 1.5px solid {t.rarity_5[0]}; border-radius: 7px; "
                "padding: 6px 10px; font-size: 11.5px; font-weight: 800;"
            )
            self.alert_banner.setVisible(True)
        else:
            self.alert_banner.setVisible(False)

        rarity_map = {
            "6star": (t.rarity_6, tr(self.lang, "badge_6")),
            "5star": (t.rarity_5, tr(self.lang, "badge_5")),
            "4star": (t.rarity_4, tr(self.lang, "badge_4")),
            "robot": (t.rarity_1, tr(self.lang, "badge_1")),
        }

        for combo in combos:
            spec, badge_txt = rarity_map[combo.category]
            bar_c, card_bg, badge_bg, badge_fg, time_bg, time_fg, chip_bg, chip_fg, chip_border = spec

            card = QFrame()
            card.setStyleSheet(
                f"QFrame {{ background-color: {card_bg}; border: 1px solid {t.card_border}; border-radius: 9px; }}"
            )
            outer_h = QHBoxLayout(card)
            outer_h.setContentsMargins(0, 0, 0, 0)
            outer_h.setSpacing(0)

            accent_bar = QFrame()
            accent_bar.setFixedWidth(4)
            accent_bar.setStyleSheet(
                f"background-color: {bar_c}; border: none; "
                "border-top-left-radius: 8px; border-bottom-left-radius: 8px;"
            )
            outer_h.addWidget(accent_bar)

            cv = QVBoxLayout()
            cv.setContentsMargins(11, 9, 11, 10)
            cv.setSpacing(7)
            outer_h.addLayout(cv, stretch=1)

            top = QHBoxLayout()
            top.setSpacing(6)
            b_lbl = QLabel(badge_txt)
            b_lbl.setStyleSheet(
                f"background-color: {badge_bg}; color: {badge_fg}; font-weight: 800; "
                "font-size: 10.5px; padding: 2px 8px; border-radius: 4px; border: none;"
            )
            top.addWidget(b_lbl)

            if combo.has_exclusive_4plus:
                excl_lbl = QLabel(f"★ {tr(self.lang, 'exclusive_badge')}")
                excl_lbl.setStyleSheet(
                    "background-color: #059669; color: #FFFFFF; font-weight: 800; "
                    "font-size: 10px; padding: 2px 7px; border-radius: 4px; border: none;"
                )
                top.addWidget(excl_lbl)

            top.addStretch()

            time_lbl = QLabel(combo.recommended_time)
            time_lbl.setStyleSheet(
                f"background-color: {time_bg}; color: {time_fg}; font-weight: 700; "
                "font-size: 10.5px; padding: 2px 8px; border-radius: 4px; border: none;"
            )
            top.addWidget(time_lbl)
            cv.addLayout(top)

            chips_row = QHBoxLayout()
            chips_row.setSpacing(5)
            for idx, tag in enumerate(combo.tags):
                if idx > 0:
                    plus = QLabel("+")
                    plus.setStyleSheet(
                        f"color: {bar_c}; font-weight: 800; font-size: 13px; background: transparent; border: none;"
                    )
                    chips_row.addWidget(plus)
                chip = QLabel(tag)
                chip.setStyleSheet(
                    f"background-color: {chip_bg}; color: {chip_fg}; font-size: 12.5px; font-weight: 700; "
                    f"padding: 3px 10px; border-radius: 6px; border: 1px solid {chip_border};"
                )
                chips_row.addWidget(chip)
            chips_row.addStretch()
            cv.addLayout(chips_row)

            max_shown = 8
            shown_ops = combo.operators[:max_shown]
            hidden_count = len(combo.operators) - len(shown_ops)
            op_parts: list[str] = []
            for op in shown_ops:
                sc = t.star_colors.get(op.rarity, t.text_sub)
                excl_mark = (
                    " <span style='color:#059669; font-weight:800;'>[★]</span>"
                    if (op.exclusive and op.rarity >= 4)
                    else ""
                )
                op_parts.append(
                    f"<span style='color:{sc}; font-weight:800;'>{op.rarity}★</span> "
                    f"<span style='color:{t.op_name_fg};'>{op.name}</span>{excl_mark}"
                )
            ops_html = " &nbsp;·&nbsp; ".join(op_parts)
            if hidden_count > 0:
                more_txt = tr(self.lang, "more_ops", n=hidden_count)
                ops_html += f" &nbsp;<span style='color:{t.text_muted};'>{more_txt}</span>"

            ops_lbl = QLabel(ops_html)
            ops_lbl.setTextFormat(Qt.TextFormat.RichText)
            ops_lbl.setWordWrap(True)
            ops_lbl.setStyleSheet("font-size: 11.5px; background: transparent; border: none;")
            if hidden_count > 0:
                full_list = ", ".join(f"{o.rarity}★ {o.name}" for o in combo.operators)
                ops_lbl.setToolTip(
                    tr(self.lang, "full_pool_tip", n=len(combo.operators), list=full_list)
                )
            cv.addWidget(ops_lbl)

            self.results_layout.addWidget(card)

        self.results_layout.addStretch()

    def closeEvent(self, event) -> None:
        self._save_current_settings()
        self._unregister_global_hotkeys()
        self.worker.shutdown()
        self.worker.wait(1500)
        super().closeEvent(event)
