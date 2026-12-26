"""PySide6 Always-On-Top Themeable Overlay UI for Arknights KR Recruitment Helper."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from PySide6.QtCore import QPoint, QRect, Qt, QThread, Signal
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

from src.ocr_engine import LocalKoreanOCR
from src.paths import get_asset_path
from src.solver import ComboResult, RecruitSolver
from src.tag_matcher import TagMatcher
from src.themes import THEMES, ThemeSpec, build_stylesheet
from src.window_capture import (
    WindowInfo,
    frame_signature,
    frames_are_similar,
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


class RegionSelectorOverlay(QWidget):
    """Fullscreen translucent overlay allowing the user to drag-select a tag region."""

    region_selected = Signal(tuple)

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.CrossCursor)

        virtual_geom = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(virtual_geom)

        self._origin: QPoint | None = None
        self._current: QPoint | None = None

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 140))

        banner_w = 560
        banner_h = 44
        banner_rect = QRect((self.width() - banner_w) // 2, 32, banner_w, banner_h)
        painter.setBrush(QColor(20, 20, 24, 235))
        painter.setPen(QPen(QColor(234, 179, 8), 1.5))
        painter.drawRoundedRect(banner_rect, 8, 8)

        painter.setPen(QColor(255, 255, 255))
        font = QFont("Malgun Gothic", 11, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(
            banner_rect,
            Qt.AlignmentFlag.AlignCenter,
            "명일방주 공개모집 '태그 5개 영역'을 드래그해서 선택하세요 (ESC: 취소)",
        )

        if self._origin and self._current:
            sel = QRect(self._origin, self._current).normalized()
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            painter.fillRect(sel, Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(QColor(234, 179, 8), 2)
            painter.setPen(pen)
            painter.drawRect(sel)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self._origin is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._origin and self._current:
            sel = QRect(self._origin, self._current).normalized()
            self.close()
            if sel.width() >= 40 and sel.height() >= 25:
                top_left = self.mapToGlobal(sel.topLeft())
                screen = QApplication.screenAt(top_left) or QApplication.primaryScreen()
                dpr = screen.devicePixelRatio() if screen else 1.0
                phys = (
                    int(round(top_left.x() * dpr)),
                    int(round(top_left.y() * dpr)),
                    int(round(sel.width() * dpr)),
                    int(round(sel.height() * dpr)),
                )
                self.region_selected.emit(phys)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()


class CaptureWorker(QThread):
    """Background worker capturing every 3 seconds and running local RapidOCR."""

    ocr_ready = Signal()
    tags_detected = Signal(list, list, float)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, matcher: TagMatcher) -> None:
        super().__init__()
        self._matcher = matcher
        self._lock = threading.Lock()
        self._config = CaptureConfig()
        self._running = False
        self._stop_event = threading.Event()
        self._force_next = True
        self._ocr: LocalKoreanOCR | None = None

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
            self.status_changed.emit("로컬 AI OCR 모델 로딩 중...")
            self._ocr = LocalKoreanOCR()
            self.ocr_ready.emit()
            self.status_changed.emit("로컬 AI 준비 완료 · 3초 자동 감지 대기")
        except Exception as exc:
            self.error_occurred.emit(f"OCR 엔진 초기화 실패: {exc}")
            return

        last_sig = None

        while not self._stop_event.is_set():
            with self._lock:
                active = self._running
                cfg = CaptureConfig(
                    mode=self._config.mode,
                    hwnd=self._config.hwnd,
                    roi=self._config.roi,
                    interval_sec=self._config.interval_sec,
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
                    self.status_changed.emit("선택한 창을 찾을 수 없음 (최소화되었거나 닫힘)")
                    self._stop_event.wait(cfg.interval_sec)
                    continue
            else:
                self.status_changed.emit("명일방주 창을 선택하거나 영역을 지정하세요")
                self._stop_event.wait(cfg.interval_sec)
                continue

            try:
                bgr = grab_region_bgr(*rect)
                if bgr is None:
                    self.status_changed.emit("화면 캡처 실패")
                else:
                    sig = frame_signature(bgr)
                    if force or not frames_are_similar(last_sig, sig):
                        last_sig = sig
                        boxes, elapsed_ms = self._ocr.recognize(bgr)
                        ocr_items = [(b.text, b.score, b.bbox) for b in boxes]
                        tags = self._matcher.extract_tags(ocr_items)
                        raw_texts = [b.text for b in boxes]
                        self.tags_detected.emit(tags, raw_texts, elapsed_ms)
            except Exception as exc:
                self.status_changed.emit(f"캡처/인식 오류: {exc}")

            elapsed_loop = time.perf_counter() - t_loop
            wait_sec = max(0.1, cfg.interval_sec - elapsed_loop)
            self._stop_event.wait(wait_sec)


class RecruitHelperWindow(QWidget):
    """Themeable Always-On-Top HUD window."""

    def __init__(self, theme_key: str = "paper_light") -> None:
        super().__init__()
        self.solver = RecruitSolver()
        self.matcher = TagMatcher(self.solver.all_tags)
        self.theme: ThemeSpec = THEMES.get(theme_key, THEMES["paper_light"])

        self._windows: list[WindowInfo] = []
        self._current_tags: list[str] = []
        self._last_raw_texts: list[str] = []
        self._is_capturing = False
        self._ocr_loaded = False
        self._manual_buttons: dict[str, QPushButton] = {}
        self._region_overlay: RegionSelectorOverlay | None = None

        self._setup_window()
        self._build_ui()
        self.apply_theme(self.theme.key)
        self._start_worker()
        self._refresh_windows(auto_select=True)

    def _setup_window(self) -> None:
        self.setWindowTitle("명일방주 공개모집 로컬 AI 도우미")
        self.setMinimumSize(440, 560)
        self.resize(470, 680)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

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
        title_line = QHBoxLayout()
        title_line.setSpacing(6)
        self.title_lbl = QLabel("명일방주 공개모집 도우미")
        title_line.addWidget(self.title_lbl)

        self.badge_lbl = QLabel("LOCAL AI")
        title_line.addWidget(self.badge_lbl)
        title_line.addStretch()
        title_col.addLayout(title_line)

        self.sub_lbl = QLabel("오프라인 PP-OCRv5 한국어 · 한섭 149명 공채 DB")
        title_col.addWidget(self.sub_lbl)
        header_row.addLayout(title_col, stretch=1)

        self.pin_btn = QPushButton("항상 위")
        self.pin_btn.setObjectName("togglePill")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(True)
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

        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedWidth(34)
        refresh_btn.setToolTip("열린 창 목록 새로고침")
        refresh_btn.clicked.connect(lambda: self._refresh_windows(auto_select=False))
        win_row.addWidget(refresh_btn)

        self.roi_btn = QPushButton("영역 지정")
        self.roi_btn.setToolTip("공개모집 태그 5개 구역만 드래그해 지정 (더 빠르고 정확)")
        self.roi_btn.clicked.connect(self._open_region_selector)
        win_row.addWidget(self.roi_btn)
        ctrl_v.addLayout(win_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.toggle_btn = QPushButton("▶  실시간 감지 시작 (3초)")
        self.toggle_btn.setObjectName("primaryBtn")
        self.toggle_btn.setMinimumHeight(38)
        self.toggle_btn.clicked.connect(self._toggle_capture)
        action_row.addWidget(self.toggle_btn, stretch=1)

        self.manual_toggle_btn = QPushButton("수동 태그")
        self.manual_toggle_btn.setMinimumHeight(38)
        self.manual_toggle_btn.setCheckable(True)
        self.manual_toggle_btn.toggled.connect(self._toggle_manual_drawer)
        action_row.addWidget(self.manual_toggle_btn)
        ctrl_v.addLayout(action_row)

        opt_row = QHBoxLayout()
        opt_row.setSpacing(8)

        self.robot_btn = QPushButton("로봇(1★)")
        self.robot_btn.setObjectName("togglePill")
        self.robot_btn.setCheckable(True)
        self.robot_btn.setChecked(True)
        self.robot_btn.toggled.connect(self._recompute_results)
        opt_row.addWidget(self.robot_btn)

        self.op_lbl = QLabel("투명도")
        opt_row.addWidget(self.op_lbl)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(55, 100)
        self.opacity_slider.setValue(96)
        self.opacity_slider.setFixedWidth(74)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        opt_row.addWidget(self.opacity_slider)

        self.opacity_val_lbl = QLabel("96%")
        self.opacity_val_lbl.setFixedWidth(30)
        opt_row.addWidget(self.opacity_val_lbl)

        opt_row.addStretch()

        self.theme_combo = QComboBox()
        self.theme_combo.setFixedWidth(124)
        self.theme_combo.setToolTip("UI 테마 변경")
        for key, spec in THEMES.items():
            self.theme_combo.addItem(spec.name, key)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        opt_row.addWidget(self.theme_combo)

        self.reset_roi_btn = QPushButton("전체창")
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
        self.tags_title_lbl = QLabel("인식된 태그")
        tags_hdr.addWidget(self.tags_title_lbl)

        self.tag_count_lbl = QLabel("0 / 5")
        tags_hdr.addWidget(self.tag_count_lbl)
        tags_hdr.addStretch()

        clear_btn = QPushButton("초기화")
        clear_btn.setObjectName("ghostBtn")
        clear_btn.clicked.connect(self._clear_tags)
        tags_hdr.addWidget(clear_btn)
        tags_v.addLayout(tags_hdr)

        self.detected_tags_layout = QHBoxLayout()
        self.detected_tags_layout.setSpacing(6)
        tags_v.addLayout(self.detected_tags_layout)
        root.addWidget(tags_frame)

        # ── 4. Collapsible Manual Tag Picker ─────────────────────────────
        self.manual_frame = QFrame()
        self.manual_frame.setObjectName("panelCard")
        self.manual_frame.setVisible(False)
        grid = QGridLayout(self.manual_frame)
        grid.setContentsMargins(8, 8, 8, 8)
        grid.setSpacing(4)
        cols = 4
        for idx, tag in enumerate(self.solver.all_tags):
            btn = QPushButton(tag)
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, t=tag: self._on_manual_tag_clicked(t, checked))
            self._manual_buttons[tag] = btn
            grid.addWidget(btn, idx // cols, idx % cols)
        root.addWidget(self.manual_frame)

        # ── 5. Recommended Combinations Section ──────────────────────────
        res_hdr = QHBoxLayout()
        self.res_title_lbl = QLabel("확정 추천 조합")
        res_hdr.addWidget(self.res_title_lbl)

        self.combo_count_lbl = QLabel("")
        res_hdr.addWidget(self.combo_count_lbl)
        res_hdr.addStretch()

        self.mode_lbl = QLabel("창 전체")
        res_hdr.addWidget(self.mode_lbl)
        root.addLayout(res_hdr)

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

        self.status_lbl = QLabel("로컬 AI 초기화 중...")
        self.status_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        status_row.addWidget(self.status_lbl, stretch=1)

        self.latency_lbl = QLabel("")
        status_row.addWidget(self.latency_lbl)
        root.addLayout(status_row)

    def apply_theme(self, theme_key: str) -> None:
        t = THEMES.get(theme_key, THEMES["paper_light"])
        self.theme = t
        self.setStyleSheet(build_stylesheet(t))

        # Sync theme dropdown silently
        idx = self.theme_combo.findData(t.key)
        if idx >= 0 and self.theme_combo.currentIndex() != idx:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(idx)
            self.theme_combo.blockSignals(False)

        self.title_lbl.setStyleSheet(
            f"font-size: 15px; font-weight: 800; color: {t.text_main}; background: transparent; border: none;"
        )
        self.badge_lbl.setStyleSheet(
            f"background-color: {t.btn_bg}; color: {t.text_main}; font-size: 9px; "
            f"font-weight: 800; padding: 2px 6px; border-radius: 4px; border: 1px solid {t.btn_border};"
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
        self.latency_lbl.setStyleSheet(f"color: {t.text_muted}; font-size: 10.5px; font-weight: 600;")

        for tag, btn in self._manual_buttons.items():
            btn.setStyleSheet(
                f"QPushButton {{ font-size: 11px; padding: 4px 4px; border-radius: 5px; "
                f"background: {t.btn_bg}; border: 1px solid {t.btn_border}; color: {t.btn_fg}; }}"
                f"QPushButton:hover {{ border-color: {t.btn_hover_border}; }}"
                f"QPushButton:checked {{ background: {t.primary_bg}; border-color: {t.primary_bg}; "
                f"color: {t.primary_fg}; font-weight: 800; }}"
            )

        self._render_detected_tags()
        self._recompute_results()

    def _on_theme_changed(self, _idx: int) -> None:
        key = self.theme_combo.currentData()
        if key:
            self.apply_theme(str(key))

    def _start_worker(self) -> None:
        self.worker = CaptureWorker(self.matcher)
        self.worker.ocr_ready.connect(self._on_ocr_ready)
        self.worker.tags_detected.connect(self._on_tags_detected)
        self.worker.status_changed.connect(self.status_lbl.setText)
        self.worker.error_occurred.connect(self._on_worker_error)
        self.worker.start()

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
            self.win_combo.addItem("열린 창 없음 — '영역 지정' 또는 새로고침(↻)", 0)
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
        self._region_overlay = RegionSelectorOverlay()
        self._region_overlay.region_selected.connect(self._on_region_selected)
        self._region_overlay.show()

    def _on_region_selected(self, rect: tuple) -> None:
        left, top, width, height = rect
        self.worker.update_config(mode="roi", roi=(left, top, width, height))
        self.mode_lbl.setText(f"영역 {width}×{height}")
        self.reset_roi_btn.setVisible(True)
        if not self._is_capturing:
            self._toggle_capture()

    def _reset_to_window_mode(self) -> None:
        self.worker.update_config(mode="window")
        self.mode_lbl.setText("창 전체")
        self.reset_roi_btn.setVisible(False)

    def _toggle_capture(self) -> None:
        self._is_capturing = not self._is_capturing
        self.worker.set_active(self._is_capturing)
        if self._is_capturing:
            self.toggle_btn.setText("■  실시간 감지 중지")
            self.toggle_btn.setObjectName("stopBtn")
            self.status_dot.setStyleSheet("color: #22C55E; font-size: 10px;")
            self.status_lbl.setText("실시간 감지 중 · 3초 간격")
        else:
            self.toggle_btn.setText("▶  실시간 감지 시작 (3초)")
            self.toggle_btn.setObjectName("primaryBtn")
            self.status_dot.setStyleSheet(f"color: {self.theme.text_muted}; font-size: 10px;")
            self.status_lbl.setText("실시간 감지 일시정지")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)

    def _toggle_always_on_top(self, checked: bool) -> None:
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, checked)
        self.show()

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
        tooltip = "인식 원문: " + " | ".join(raw_texts[:15]) if raw_texts else "인식된 텍스트 없음"
        self.status_lbl.setToolTip(tooltip)

        if tags:
            self._current_tags = list(tags)
            for t, btn in self._manual_buttons.items():
                btn.blockSignals(True)
                btn.setChecked(t in self._current_tags)
                btn.blockSignals(False)
            self._render_detected_tags()
            self._recompute_results()
            self.status_dot.setStyleSheet("color: #22C55E; font-size: 10px;")
            self.status_lbl.setText(f"감지 중 · 공개모집 태그 {len(tags)}개 인식")
        else:
            self.status_lbl.setText("감지 중 · 공개모집 화면 대기 중")

    def _recompute_results(self) -> None:
        combos = self.solver.solve(
            self._current_tags,
            include_robots=self.robot_btn.isChecked(),
            min_guaranteed_rarity=4,
        )
        self._render_results(combos)

    def _render_detected_tags(self) -> None:
        while self.detected_tags_layout.count():
            item = self.detected_tags_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = self.theme
        self.tag_count_lbl.setText(f"{len(self._current_tags)} / 5")

        if not self._current_tags:
            empty = QLabel("태그가 인식되면 여기에 표시됩니다 (또는 '수동 태그'로 테스트)")
            empty.setStyleSheet(
                f"color: {t.text_muted}; font-size: 11px; padding: 4px 2px; background: transparent; border: none;"
            )
            self.detected_tags_layout.addWidget(empty)
            return

        for tag in self._current_tags:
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
            self.detected_tags_layout.addWidget(btn)
        self.detected_tags_layout.addStretch()

    def _render_results(self, combos: list[ComboResult]) -> None:
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        t = self.theme

        if not self._current_tags:
            self.combo_count_lbl.setText("")
            guide = QFrame()
            guide.setObjectName("panelCard")
            gv = QVBoxLayout(guide)
            gv.setContentsMargins(14, 14, 14, 14)
            gv.setSpacing(10)

            steps = [
                ("01", "명일방주 공개모집 화면을 띄웁니다."),
                ("02", "상단 창을 선택하거나 '영역 지정'으로 태그 5개 구역을 드래그하세요."),
                ("03", "3초마다 자동 감지해 4★·5★·6★ 확정과 로봇 조합을 바로 알려줍니다."),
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
            self.combo_count_lbl.setText("확정 조합 0개")
            card = QFrame()
            card.setObjectName("panelCard")
            v = QVBoxLayout(card)
            v.setContentsMargins(14, 14, 14, 14)
            v.setSpacing(5)
            msg = QLabel("4성 이상 확정 조합이 없습니다")
            msg.setStyleSheet(f"color: {t.text_main}; font-size: 13px; font-weight: 700; background: transparent; border: none;")
            sub = QLabel("태그 갱신(새로고침)을 사용하거나, 9시간 일반 모집을 진행하세요.")
            sub.setStyleSheet(f"color: {t.text_sub}; font-size: 11.5px; background: transparent; border: none;")
            sub.setWordWrap(True)
            v.addWidget(msg)
            v.addWidget(sub)
            self.results_layout.addWidget(card)
            self.results_layout.addStretch()
            return

        self.combo_count_lbl.setText(f"총 {len(combos)}개")

        rarity_map = {
            "6star": (t.rarity_6, "6★ 확정 · 고급 특별 채용"),
            "5star": (t.rarity_5, "5★ 확정"),
            "4star": (t.rarity_4, "4★ 이상 확정"),
            "robot": (t.rarity_1, "1★ 로봇 확정"),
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
            b_lbl = QLabel(badge_txt)
            b_lbl.setStyleSheet(
                f"background-color: {badge_bg}; color: {badge_fg}; font-weight: 800; "
                "font-size: 10.5px; padding: 2px 8px; border-radius: 4px; border: none;"
            )
            top.addWidget(b_lbl)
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
                op_parts.append(
                    f"<span style='color:{sc}; font-weight:800;'>{op.rarity}★</span> "
                    f"<span style='color:{t.op_name_fg};'>{op.name}</span>"
                )
            ops_html = " &nbsp;·&nbsp; ".join(op_parts)
            if hidden_count > 0:
                ops_html += f" &nbsp;<span style='color:{t.text_muted};'>외 {hidden_count}명</span>"

            ops_lbl = QLabel(ops_html)
            ops_lbl.setTextFormat(Qt.TextFormat.RichText)
            ops_lbl.setWordWrap(True)
            ops_lbl.setStyleSheet("font-size: 11.5px; background: transparent; border: none;")
            if hidden_count > 0:
                full_list = ", ".join(f"{o.rarity}★ {o.name}" for o in combo.operators)
                ops_lbl.setToolTip(f"전체 후보 ({len(combo.operators)}명): {full_list}")
            cv.addWidget(ops_lbl)

            self.results_layout.addWidget(card)

        self.results_layout.addStretch()

    def closeEvent(self, event) -> None:
        self.worker.shutdown()
        self.worker.wait(1500)
        super().closeEvent(event)
