"""Automated test verifying RegionSelectorOverlay drag-selection across primary & secondary monitors."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.overlay_ui import RegionSelectorOverlay
from src.window_capture import enable_dpi_awareness, grab_region_bgr


def main() -> int:
    enable_dpi_awareness()
    app = QApplication([])
    results: list[tuple[int, int, int, int]] = []

    ov = RegionSelectorOverlay("ROI Test Banner")
    ov.region_selected.connect(results.append)
    ov.show()

    def run_drag_tests() -> None:
        # Test 1: Primary monitor drag (220, 180) -> (720, 380)
        p1 = QPointF(ov.mapFromGlobal(QPoint(220, 180)))
        p2 = QPointF(ov.mapFromGlobal(QPoint(720, 380)))
        ov.mousePressEvent(
            QMouseEvent(
                QMouseEvent.Type.MouseButtonPress,
                p1,
                p1,
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        ov.mouseMoveEvent(
            QMouseEvent(
                QMouseEvent.Type.MouseMove,
                p2,
                p2,
                Qt.MouseButton.NoButton,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        ov.mouseReleaseEvent(
            QMouseEvent(
                QMouseEvent.Type.MouseButtonRelease,
                p2,
                p2,
                Qt.MouseButton.LeftButton,
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
            )
        )
        assert len(results) == 1, f"Expected 1 emitted ROI, got {results}"
        r = results[0]
        assert r == (220, 180, 500, 200), f"Unexpected ROI rect: {r}"
        shot = grab_region_bgr(*r)
        assert shot is not None and shot.shape == (200, 500, 3), f"Bad capture: {None if shot is None else shot.shape}"
        print(f"[PASS] Primary monitor ROI drag & capture verified: rect={r}, shape={shot.shape}", flush=True)

        # Test 2: Secondary monitor (if present, e.g., negative X)
        screens = app.screens()
        if len(screens) > 1:
            sec = screens[1].geometry()
            ov2 = RegionSelectorOverlay("ROI Test Banner 2")
            ov2.region_selected.connect(results.append)
            ov2.show()
            sx1, sy1 = sec.left() + 120, sec.top() + 120
            sx2, sy2 = sx1 + 420, sy1 + 180
            q1 = QPointF(ov2.mapFromGlobal(QPoint(sx1, sy1)))
            q2 = QPointF(ov2.mapFromGlobal(QPoint(sx2, sy2)))
            ov2.mousePressEvent(
                QMouseEvent(
                    QMouseEvent.Type.MouseButtonPress,
                    q1,
                    q1,
                    Qt.MouseButton.LeftButton,
                    Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier,
                )
            )
            ov2.mouseMoveEvent(
                QMouseEvent(
                    QMouseEvent.Type.MouseMove,
                    q2,
                    q2,
                    Qt.MouseButton.NoButton,
                    Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier,
                )
            )
            ov2.mouseReleaseEvent(
                QMouseEvent(
                    QMouseEvent.Type.MouseButtonRelease,
                    q2,
                    q2,
                    Qt.MouseButton.LeftButton,
                    Qt.MouseButton.NoButton,
                    Qt.KeyboardModifier.NoModifier,
                )
            )
            assert len(results) == 2, f"Expected 2 emitted ROIs, got {results}"
            r2 = results[1]
            assert r2 == (sx1, sy1, 420, 180), f"Unexpected secondary ROI rect: {r2}"
            shot2 = grab_region_bgr(*r2)
            assert shot2 is not None and shot2.shape == (180, 420, 3)
            print(f"[PASS] Secondary monitor ROI drag & capture verified: rect={r2}, shape={shot2.shape}", flush=True)

        app.quit()

    QTimer.singleShot(250, run_drag_tests)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
