"""Pet Renderer for Desktop Pet.
Loads sprite frames, handles scaling, directional flipping, caching,
and supports multiple vehicles (Bulldozer, Train, Bus, Fire Truck, Police Car, Sports Car, Bicycle).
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

VEHICLES: Dict[str, Dict[str, str]] = {
    "bulldozer": {
        "name": "Mini Bulldozer",
        "icon": "🚜",
        "sound": "honk",
        "desc": "Classic construction snowplow with caterpillar tracks",
    },
    "train": {
        "name": "Steam Train",
        "icon": "🚂",
        "sound": "train_whistle",
        "desc": "Puffing locomotive with cowcatcher & rolling rods",
    },
    "bus": {
        "name": "City Bus",
        "icon": "🚌",
        "sound": "bus_horn",
        "desc": "Transit bus with passengers & dual wheel axles",
    },
    "fire_truck": {
        "name": "Fire Truck",
        "icon": "🚒",
        "sound": "siren",
        "desc": "Emergency fire engine with roof rescue ladder",
    },
    "police_car": {
        "name": "Police Car",
        "icon": "🚓",
        "sound": "police_siren",
        "desc": "Patrol cruiser with bullbar & red/blue strobe bar",
    },
    "sports_car": {
        "name": "Sports Car",
        "icon": "🏎️",
        "sound": "rev",
        "desc": "Red speedster with racing stripe & aero spoiler",
    },
    "cycle": {
        "name": "Bicycle",
        "icon": "🚲",
        "sound": "bell",
        "desc": "Nimble sky-blue bicycle with spinning spokes & ringing bell",
    },
}


class PetRenderer:
    """Handles rendering and sprite asset caching for the desktop pet."""

    VALID_STATES = ("idle", "walk", "turn", "sleep", "drag", "interact")

    def __init__(
        self,
        assets_dir: Optional[Path] = None,
        vehicle_type: str = "bulldozer"
    ) -> None:
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            self.base_assets_dir = Path(sys._MEIPASS) / "assets"
        else:
            self.base_assets_dir = Path(__file__).resolve().parent.parent / "assets"

        self.vehicle_type = vehicle_type if vehicle_type in VEHICLES else "bulldozer"
        self._custom_assets_dir = Path(assets_dir) if assets_dir else None

        # Cache of loaded frames: state -> List of QPixmap (facing right)
        self._frames_right: Dict[str, List[QPixmap]] = {}
        # Cache of flipped frames: state -> List of QPixmap (facing left)
        self._frames_left: Dict[str, List[QPixmap]] = {}
        # Scaled cache: (state, frame_idx, facing_right, scale) -> QPixmap
        self._scaled_cache: Dict[Tuple[str, int, bool, float], QPixmap] = {}

        self.load_assets()

    def set_vehicle(self, vehicle_type: str) -> None:
        """Switch active vehicle model and reload sprites."""
        target_v = vehicle_type if vehicle_type in VEHICLES else "bulldozer"
        if target_v != self.vehicle_type:
            self.vehicle_type = target_v
            self.load_assets()

    def _get_vehicle_dir(self) -> Path:
        """Resolve directory holding sprites for the current vehicle."""
        if self._custom_assets_dir:
            return self._custom_assets_dir
        # Try assets/vehicles/<vehicle_type> first
        v_dir = self.base_assets_dir / "vehicles" / self.vehicle_type
        if v_dir.exists() and v_dir.is_dir():
            return v_dir
        # Fallback to default bulldozer sprites
        return self.base_assets_dir / "vehicles" / "bulldozer"

    def load_assets(self) -> None:
        """Load all sprite frame images from the assets directory."""
        self._frames_right.clear()
        self._frames_left.clear()
        self._scaled_cache.clear()

        veh_dir = self._get_vehicle_dir()

        for state in self.VALID_STATES:
            state_dir = veh_dir / state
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
        print(f"[PetRenderer] Loaded {self.vehicle_type} sprite frames: {loaded_summary}")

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
        scale = max(0.2, min(2.0, round(scale, 2)))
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
        scale = max(0.2, min(2.0, scale))
        return QSize(int(BASE_WIDTH * scale), int(BASE_HEIGHT * scale))

    def _render_procedural_fallback(
        self,
        state: str,
        frame_idx: int,
        facing_right: bool,
        scale: float
    ) -> QPixmap:
        """Draw a polished fallback vehicle vector directly using QPainter."""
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

        bounce = 2 if (state == "walk" and frame_idx % 2 == 1) else 0

        # Colors matching reference
        yellow_main = QColor(250, 195, 30)
        yellow_light = QColor(255, 235, 120)
        border_pen = QPen(QColor(175, 110, 10), 2)

        # 1. Exhaust pipe
        painter.setBrush(QBrush(QColor(70, 75, 85)))
        painter.setPen(QPen(QColor(35, 40, 48), 1))
        painter.drawRect(QRectF(20, 30 + bounce, 5, 20))

        # 2. Cabin
        painter.setBrush(QBrush(yellow_main))
        painter.setPen(border_pen)
        painter.drawRoundedRect(QRectF(24, 16 + bounce, 54, 36), 7, 7)

        # Cabin roof highlight
        painter.setPen(QPen(yellow_light, 2))
        painter.drawLine(QPointF(28, 18 + bounce), QPointF(74, 18 + bounce))

        # 3. Main Chassis Lower Body
        painter.setBrush(QBrush(yellow_main))
        painter.setPen(border_pen)
        painter.drawRoundedRect(QRectF(14, 44 + bounce, 96, 24), 6, 6)

        # Chassis highlight
        painter.setPen(QPen(yellow_light, 2))
        painter.drawLine(QPointF(18, 46 + bounce), QPointF(106, 46 + bounce))

        # 4. Roof Amber Beacon
        beacon_color = QColor(255, 140, 0) if (state == "walk" or frame_idx % 2 == 1) else QColor(225, 95, 0)
        painter.setBrush(QBrush(beacon_color))
        painter.setPen(QPen(QColor(135, 45, 0), 1))
        painter.drawRoundedRect(QRectF(47, 10 + bounce, 8, 6), 2, 2)

        # 5. Large Blue Panoramic Window
        painter.setBrush(QBrush(QColor(2, 132, 199)))
        painter.setPen(QPen(QColor(14, 116, 144), 1))
        painter.drawRoundedRect(QRectF(30, 21 + bounce, 42, 27), 5, 5)

        painter.setBrush(QBrush(QColor(56, 189, 248)))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(31, 22 + bounce, 40, 25), 4, 4)

        painter.setBrush(QBrush(QColor(125, 211, 252)))
        painter.drawRoundedRect(QRectF(31, 22 + bounce, 40, 12), 4, 4)

        painter.setPen(QPen(QColor(255, 255, 255, 240), 2))
        painter.drawLine(QPointF(34, 25 + bounce), QPointF(49, 25 + bounce))
        painter.drawLine(QPointF(34, 25 + bounce), QPointF(34, 33 + bounce))

        # 6. Front Snowplow Blade & Hydraulic Arm
        painter.setPen(QPen(QColor(100, 116, 139), 4))
        painter.drawLine(QPointF(106, 62 + bounce), QPointF(114, 68 + bounce))

        painter.setBrush(QBrush(QColor(203, 213, 225)))
        painter.setPen(QPen(QColor(100, 116, 139), 1))
        blade_poly = QPolygonF([
            QPointF(114, 50 + bounce),
            QPointF(123, 46 + bounce),
            QPointF(126, 88 + bounce),
            QPointF(124, 94 + bounce),
            QPointF(114, 94 + bounce),
            QPointF(112, 56 + bounce)
        ])
        painter.drawPolygon(blade_poly)
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.drawLine(QPointF(114, 94 + bounce), QPointF(126, 94 + bounce))

        # 7. Caterpillar Treads (Belt)
        painter.setBrush(QBrush(QColor(30, 41, 59)))
        painter.setPen(QPen(QColor(15, 23, 42), 2))
        painter.drawRoundedRect(QRectF(12, 66, 94, 28), 14, 14)

        painter.setBrush(QBrush(QColor(51, 65, 85)))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(15, 69, 88, 22), 11, 11)

        # 8. 4 Silver Wheels
        wheel_centers = [25.0, 47.0, 69.0, 91.0]
        wy = 80.0
        r = 9.5
        tread_phase = (frame_idx / 6.0) * math.pi * 2 if state == "walk" else 0.0

        for wx in wheel_centers:
            painter.setBrush(QBrush(QColor(226, 232, 240)))
            painter.setPen(QPen(QColor(100, 116, 139), 1))
            painter.drawEllipse(QPointF(wx, wy), r, r)

            painter.setBrush(QBrush(QColor(30, 41, 59)))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(wx, wy), 3.5, 3.5)

            painter.setPen(QPen(QColor(71, 85, 105), 1.5))
            for i in range(4):
                ang = tread_phase + i * (math.pi / 2)
                p1 = QPointF(wx + math.cos(ang) * 3.5, wy + math.sin(ang) * 3.5)
                p2 = QPointF(wx + math.cos(ang) * (r - 2.0), wy + math.sin(ang) * (r - 2.0))
                painter.drawLine(p1, p2)

        if state == "sleep":
            painter.setPen(QPen(QColor(100, 200, 255), 2))
            painter.setFont(QFont("Arial", 12, QFont.Bold))
            painter.drawText(80, 25, "Zzz")
        elif state == "interact":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(255, 80, 120)))
            painter.drawEllipse(QPointF(65, 12), 5, 5)

        painter.end()
        return pm
