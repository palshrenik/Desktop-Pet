"""Pet Renderer for Desktop Pet.
Loads sprite frames, handles scaling, directional flipping, caching,
and provides procedural fallback rendering if assets are unavailable.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QTransform,
)


BASE_WIDTH = 140
BASE_HEIGHT = 100


class PetRenderer:
    """Handles rendering and sprite asset caching for the desktop pet."""

    VALID_STATES = ("idle", "walk", "turn", "sleep", "drag", "interact")

    def __init__(self, assets_dir: Optional[Path] = None) -> None:
        if assets_dir is None:
            if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                base_dir = Path(sys._MEIPASS)
            else:
                base_dir = Path(__file__).resolve().parent.parent
            self.assets_dir = base_dir / "assets" / "pet"
        else:
            self.assets_dir = Path(assets_dir)

        # Cache of loaded frames: state -> List of QPixmap (facing right)
        self._frames_right: Dict[str, List[QPixmap]] = {}
        # Cache of flipped frames: state -> List of QPixmap (facing left)
        self._frames_left: Dict[str, List[QPixmap]] = {}
        # Scaled cache: (state, frame_idx, facing_right, scale) -> QPixmap
        self._scaled_cache: Dict[Tuple[str, int, bool, float], QPixmap] = {}

        self.load_assets()

    def load_assets(self) -> None:
        """Load all sprite frame images from the assets directory."""
        self._frames_right.clear()
        self._frames_left.clear()
        self._scaled_cache.clear()

        for state in self.VALID_STATES:
            state_dir = self.assets_dir / state
            right_list: List[QPixmap] = []
            left_list: List[QPixmap] = []

            if state_dir.exists() and state_dir.is_dir():
                # Read sorted frame files (frame_0.png, frame_1.png, ...)
                files = sorted(
                    [f for f in state_dir.iterdir() if f.suffix.lower() == ".png"],
                    key=lambda p: (len(p.stem), p.stem)
                )
                for fpath in files:
                    pm = QPixmap(str(fpath))
                    if not pm.isNull():
                        right_list.append(pm)
                        # Create flipped counterpart
                        flipped = pm.transformed(QTransform().scale(-1, 1), Qt.SmoothTransformation)
                        left_list.append(flipped)

            self._frames_right[state] = right_list
            self._frames_left[state] = left_list

        loaded_summary = {s: len(self._frames_right.get(s, [])) for s in self.VALID_STATES}
        print(f"[PetRenderer] Loaded sprite frames: {loaded_summary}")

    def get_frame_count(self, state: str) -> int:
        """Return the number of frames available for a state."""
        frames = self._frames_right.get(state, [])
        return len(frames) if frames else 4  # Default to 4 if using fallback

    def get_pixmap(
        self,
        state: str,
        frame_idx: int,
        facing_right: bool = True,
        scale: float = 1.0
    ) -> QPixmap:
        """
        Get scaled QPixmap for given state, frame index, orientation, and scale.
        If frame assets are missing, renders a procedural fallback pixmap.
        """
        # Clamp scale to reasonable bounds (30% to 200%)
        scale = max(0.3, min(2.0, round(scale, 2)))
        frames = self._frames_right.get(state, []) if facing_right else self._frames_left.get(state, [])

        if frames:
            idx = frame_idx % len(frames)
            cache_key = (state, idx, facing_right, scale)
            if cache_key in self._scaled_cache:
                return self._scaled_cache[cache_key]

            base_pm = frames[idx]
            target_w = int(BASE_WIDTH * scale)
            target_h = int(BASE_HEIGHT * scale)

            scaled_pm = base_pm.scaled(
                target_w,
                target_h,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self._scaled_cache[cache_key] = scaled_pm
            return scaled_pm

        # Fallback procedural rendering
        return self._render_procedural_fallback(state, frame_idx, facing_right, scale)

    def get_bounding_size(self, scale: float = 1.0) -> QSize:
        """Get the window bounding size for the pet at given scale."""
        scale = max(0.3, min(2.0, scale))
        return QSize(int(BASE_WIDTH * scale), int(BASE_HEIGHT * scale))

    def _render_procedural_fallback(
        self,
        state: str,
        frame_idx: int,
        facing_right: bool,
        scale: float
    ) -> QPixmap:
        """
        Draw a polished fallback bulldozer vector directly using QPainter
        when asset files are not available.
        """
        target_w = int(BASE_WIDTH * scale)
        target_h = int(BASE_HEIGHT * scale)
        pm = QPixmap(target_w, target_h)
        pm.fill(Qt.transparent)

        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.scale(scale, scale)

        if not facing_right:
            painter.translate(BASE_WIDTH, 0)
            painter.scale(-1, 1)

        # Procedural bulldozer
        bounce = 2 if (state == "walk" and frame_idx % 2 == 1) else 0

        # Chassis
        painter.setBrush(QBrush(QColor(252, 196, 25)))
        painter.setPen(QPen(QColor(180, 130, 10), 2))
        painter.drawRoundedRect(QRectF(22, 42 + bounce, 78, 36), 8, 8)

        # Cabin
        painter.setBrush(QBrush(QColor(255, 212, 59)))
        painter.drawRoundedRect(QRectF(50, 22 + bounce, 44, 30), 6, 6)

        # Window
        painter.setBrush(QBrush(QColor(40, 60, 85)))
        painter.setPen(QPen(QColor(30, 45, 65), 1))
        painter.drawRoundedRect(QRectF(56, 28 + bounce, 33, 20), 4, 4)

        # Eye
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(75, 38 + bounce), 4, 5)
        painter.setBrush(QBrush(QColor(35, 70, 120)))
        painter.drawEllipse(QPointF(76, 38 + bounce), 2, 3)

        # Blade
        painter.setBrush(QBrush(QColor(185, 192, 202)))
        painter.setPen(QPen(QColor(100, 108, 120), 2))
        blade_poly = QPolygonF([
            QPointF(102, 54 + bounce),
            QPointF(118, 56 + bounce),
            QPointF(120, 84 + bounce),
            QPointF(102, 86 + bounce)
        ])
        painter.drawPolygon(blade_poly)

        # Treads
        painter.setBrush(QBrush(QColor(42, 45, 50)))
        painter.setPen(QPen(QColor(25, 28, 32), 2))
        painter.drawRoundedRect(QRectF(14, 68, 84, 26), 12, 12)

        # Wheels
        painter.setBrush(QBrush(QColor(245, 190, 25)))
        painter.setPen(QPen(QColor(180, 130, 10), 1))
        painter.drawEllipse(QPointF(28, 81), 8, 8)
        painter.drawEllipse(QPointF(56, 81), 8, 8)
        painter.drawEllipse(QPointF(84, 81), 8, 8)

        # State emote overlay
        if state == "sleep":
            painter.setPen(QPen(QColor(100, 200, 255), 2))
            painter.setFont(QFont("Arial", 12, QFont.Bold))
            painter.drawText(80, 20, "Zzz")
        elif state == "interact":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(255, 80, 120)))
            painter.drawEllipse(QPointF(70, 14), 5, 5)

        painter.end()
        return pm
