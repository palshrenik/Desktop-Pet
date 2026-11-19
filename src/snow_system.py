"""Snowfall Particle System & Interactive Snow Plowing for Desktop Pet.
Features ultra-smooth 60 FPS physics, realistic falling ice crystals, natural
ground snow accumulation, soft powder drifts, twinkling diamond glints, and an
interactive miniature bulldozer that smoothly plows clean tracks and shapes
flowing snow mounds with zero stutter or lag!
Completely click-through so it never interferes with desktop interactions.
"""

from __future__ import annotations

import math
import random
from typing import List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .settings_manager import SettingsManager

from PySide6.QtCore import QPointF, QRect, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from .windows_integration import WindowsIntegration


class Snowflake:
    """Represents an individual small falling ice/snow crystal particle."""

    __slots__ = ("x", "y", "radius", "speed_y", "drift_speed", "sway_offset", "alpha")

    def __init__(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.reset(screen_w, screen_h, spawn_at_top)

    def reset(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.x = random.uniform(0, max(100, screen_w))
        self.y = random.uniform(-40, -5) if spawn_at_top else random.uniform(0, max(100, screen_h))
        # Small, delicate ice particles
        self.radius = random.uniform(1.0, 2.2)
        self.speed_y = random.uniform(32.0, 85.0)  # pixels per second
        self.drift_speed = random.uniform(0.9, 2.4)
        self.sway_offset = random.uniform(0, math.pi * 2)
        self.alpha = int(random.uniform(170, 245))

    def update(self, dt: float, screen_w: int, screen_h: int, time_sec: float) -> None:
        # Fall downward
        self.y += self.speed_y * dt
        # Gentle horizontal sinusoidal sway
        self.x += math.sin(time_sec * self.drift_speed + self.sway_offset) * (self.speed_y * 0.28 * dt)

        if self.x < -10:
            self.x = screen_w + 5
        elif self.x > screen_w + 10:
            self.x = -5


class SnowSprayParticle:
    """Fine snow spray particle tossed forward by the bulldozer blade."""

    __slots__ = ("x", "y", "vx", "vy", "radius", "alpha", "life", "max_life")

    def __init__(self, x: float, y: float, facing_right: bool) -> None:
        self.x = x
        self.y = y
        # Velocity tossing forward in direction of movement
        forward_vx = random.uniform(35.0, 75.0)
        self.vx = forward_vx if facing_right else -forward_vx
        self.vy = random.uniform(-50.0, -20.0)
        self.radius = random.uniform(0.9, 2.0)
        self.max_life = random.uniform(0.25, 0.45)
        self.life = self.max_life
        self.alpha = 240

    def update(self, dt: float) -> bool:
        """Update physics; returns False if particle has expired."""
        self.life -= dt
        if self.life <= 0:
            return False
        self.vy += 200.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        progress = max(0.0, self.life / self.max_life)
        self.alpha = int(240 * progress)
        return True


class SnowOverlayWindow(QWidget):
    """
    Transparent full-screen overlay rendering falling ice particles and accumulating snow.
    The snow gathers naturally on the ground like real fallen winter snow, settling into
    soft organic rolling drifts, and is smoothly plowed and piled by the bulldozer at 60 FPS.
    Configured with Qt.WindowTransparentForInput and Windows API WS_EX_TRANSPARENT.
    """

    COL_STEP = 2      # Pixel width per snowbank column
    MAX_DEPTH = 22.0  # Max natural accumulated snow depth in pixels (blade height ~32)

    def __init__(
        self,
        settings: Optional["SettingsManager"] = None,
        parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.settings = settings

        self.apply_window_flags()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        self._particles: List[Snowflake] = []
        self._spray_particles: List[SnowSprayParticle] = []
        self._snow_bank: List[float] = []
        self._num_cols: int = 0
        self._intensity: int = 150
        self._is_active: bool = False
        self._elapsed_time: float = 0.0

        # Plowing volume accumulator and direction memory for buttery smooth transitions
        self._plowed_snow_volume: float = 0.0
        self._last_facing_right: bool = True

        # Twinkle glint positions across the snow surface
        self._glints: List[Tuple[float, float, float]] = []
        self._init_glints()

        # Update timer at full 60 FPS (16 ms) for butter-smooth animation & zero lag
        self._timer_interval_ms = 16
        self._timer = QTimer(self)
        self._timer.setInterval(self._timer_interval_ms)
        self._timer.timeout.connect(self._on_tick)

        self._update_geometry()
        self._init_snow_bank()

    def _init_glints(self) -> None:
        """Initialize fixed random twinkle seed locations."""
        rng = random.Random(1337)
        self._glints = [
            (rng.uniform(0.02, 0.98), rng.uniform(0.5, 3.0), rng.uniform(0, math.pi * 2))
            for _ in range(35)
        ]

    def _get_ground_y(self) -> int:
        """Get the floor Y coordinate (top of taskbar)."""
        work_area = WindowsIntegration.get_desktop_work_area()
        _, wy, _, wh = work_area
        return wy + wh

    def _update_geometry(self) -> None:
        """Cover total virtual desktop geometry."""
        try:
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.primaryScreen()
            if screen is not None:
                geom = screen.geometry()
                if geom.isValid() and geom.width() > 0 and geom.height() > 0:
                    self.setGeometry(geom)
                    self._init_snow_bank()
                    return
        except Exception:
            pass

        work_area = WindowsIntegration.get_desktop_work_area()
        x, y, w, h = work_area
        self.setGeometry(QRect(x, y, w, h))
        self._init_snow_bank()

    def _init_snow_bank(self) -> None:
        """
        Initialize columns for ground snow depth.
        Starts with a natural gentle baseline snow cover (5-7px rolling blanket)
        so real snow is immediately visible and can be smoothly plowed right away.
        """
        w = max(100, self.width())
        self._num_cols = (w + self.COL_STEP - 1) // self.COL_STEP
        self._snow_bank = [
            5.0 + 2.2 * math.sin(c * 0.035) + 1.2 * math.sin(c * 0.09 + 0.8)
            for c in range(self._num_cols)
        ]

    def apply_window_flags(self) -> None:
        """Configure window flags based on always_on_top setting."""
        flags = (
            Qt.FramelessWindowHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.NoDropShadowWindowHint
        )
        if self.settings and self.settings.get("always_on_top", False):
            flags |= Qt.WindowStaysOnTopHint

        self.setWindowFlags(flags)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if WindowsIntegration.is_windows():
            hwnd = int(self.winId())
            WindowsIntegration.set_click_through(hwnd, transparent=True)
            if not (self.settings and self.settings.get("always_on_top", False)):
                self.lower()
                WindowsIntegration.send_to_desktop_level(hwnd)

    def set_intensity(self, count: int) -> None:
        """Update particle count."""
        count = max(10, min(500, count))
        self._intensity = count
        if self._is_active:
            self._init_particles()

    def _init_particles(self) -> None:
        """Create or resize snowflake particles."""
        w = max(100, self.width())
        h = max(100, self.height())
        current_len = len(self._particles)

        if current_len < self._intensity:
            for _ in range(self._intensity - current_len):
                self._particles.append(Snowflake(w, h, spawn_at_top=False))
        elif current_len > self._intensity:
            self._particles = self._particles[:self._intensity]

    def set_active(self, active: bool) -> None:
        """Enable or disable snowfall rendering."""
        if self._is_active == active:
            return

        self._is_active = active
        if active:
            self._update_geometry()
            self._init_particles()
            self.show()
            self._timer.start()
        else:
            self._timer.stop()
            self.hide()
            self._particles.clear()
            self._spray_particles.clear()
            self.update()

    @staticmethod
    def _get_mound_height(dist_from_blade: float, peak_h: float) -> float:
        """
        Continuous C^1 smooth cubic ease profile for the pushed snow mound.
        Produces zero cliffs, zero single-frame jumps, and smooth wave motion.
        """
        if dist_from_blade < 0:
            return 0.7  # Smooth packed track behind blade
        elif dist_from_blade < 8.0:
            t = dist_from_blade / 8.0
            return 1.4 + (peak_h - 1.4) * (3.0 * t * t - 2.0 * t * t * t)
        elif dist_from_blade <= 34.0:
            t = (dist_from_blade - 8.0) / 26.0
            return peak_h * (1.0 - (3.0 * t * t - 2.0 * t * t * t))
        return 0.0

    def plow_snow(
        self,
        pet_x: int,
        pet_y: int,
        pet_w: int,
        pet_h: int,
        facing_right: bool
    ) -> None:
        """
        Cleans the ground smoothly along the bulldozer path and physically pushes
        snow into a continuous, flowing snow mound in the direction of movement.
        """
        if not self._is_active or not self._snow_bank:
            return

        ground_y = self._get_ground_y()
        # Only plow when pet is rolling along the floor/taskbar
        if abs((pet_y + pet_h) - ground_y) > 20:
            return

        # Direction reversal: bank the old snow and start a fresh forward sweep
        if facing_right != self._last_facing_right:
            self._last_facing_right = facing_right
            self._plowed_snow_volume = 0.0

        num_cols = self._num_cols
        col_step = self.COL_STEP

        if facing_right:
            blade_x = float(pet_x + pet_w - 4)
            col_blade = int(blade_x // col_step)
            col_tail = max(0, int(pet_x // col_step))

            # 1. Smoothly clean and compress track under the bulldozer body
            gathered_snow = 0.0
            for c in range(col_tail, min(num_cols, col_blade + 1)):
                if self._snow_bank[c] > 0.7:
                    cleared = self._snow_bank[c] - 0.7
                    gathered_snow += cleared
                    self._snow_bank[c] = 0.7

            # 2. Smoothly build up pushed snow mound volume
            self._plowed_snow_volume = min(120.0, self._plowed_snow_volume + gathered_snow * 0.4)
            peak_h = min(26.0, 14.0 + self._plowed_snow_volume * 0.1)

            # Continuous mound distribution ahead of the blade with smooth temporal blending
            mound_span_cols = int(35.0 / col_step)
            for c in range(col_blade, min(num_cols, col_blade + mound_span_cols)):
                dist = (c * col_step) - blade_x
                mound_val = self._get_mound_height(dist, peak_h)
                if mound_val > self._snow_bank[c]:
                    self._snow_bank[c] = self._snow_bank[c] * 0.35 + mound_val * 0.65

            # 3. Fine snow spray tossed forward
            if len(self._spray_particles) < 25 and random.random() < 0.35:
                self._spray_particles.append(
                    SnowSprayParticle(blade_x, float(ground_y - 6), facing_right=True)
                )

        else:
            blade_x = float(pet_x + 4)
            col_blade = int(blade_x // col_step)
            col_tail = min(num_cols - 1, int((pet_x + pet_w) // col_step))

            # 1. Smoothly clean and compress track under the bulldozer body
            gathered_snow = 0.0
            for c in range(max(0, col_blade), col_tail + 1):
                if self._snow_bank[c] > 0.7:
                    cleared = self._snow_bank[c] - 0.7
                    gathered_snow += cleared
                    self._snow_bank[c] = 0.7

            # 2. Smoothly build up pushed snow mound volume
            self._plowed_snow_volume = min(120.0, self._plowed_snow_volume + gathered_snow * 0.4)
            peak_h = min(26.0, 14.0 + self._plowed_snow_volume * 0.1)

            # Continuous mound distribution ahead of the blade
            mound_span_cols = int(35.0 / col_step)
            for c in range(max(0, col_blade - mound_span_cols), col_blade + 1):
                dist = blade_x - (c * col_step)
                mound_val = self._get_mound_height(dist, peak_h)
                if mound_val > self._snow_bank[c]:
                    self._snow_bank[c] = self._snow_bank[c] * 0.35 + mound_val * 0.65

            # 3. Fine snow spray tossed forward
            if len(self._spray_particles) < 25 and random.random() < 0.35:
                self._spray_particles.append(
                    SnowSprayParticle(blade_x, float(ground_y - 6), facing_right=False)
                )

    def _on_tick(self) -> None:
        """Update particle physics and natural ground snow accumulation at 60 FPS."""
        if not self._is_active:
            return

        dt = self._timer_interval_ms / 1000.0
        self._elapsed_time += dt
        w = self.width()
        h = self.height()
        ground_y = self._get_ground_y()

        # 1. Update falling ice particles & smooth realistic snow accumulation
        for flake in self._particles:
            flake.update(dt, w, h, self._elapsed_time)

            col = int(flake.x) // self.COL_STEP
            if 0 <= col < self._num_cols:
                current_depth = self._snow_bank[col]
                surface_y = ground_y - current_depth

                # Snowflake lands on snow surface
                if flake.y >= surface_y:
                    if current_depth < self.MAX_DEPTH:
                        for dc, weight in ((-2, 0.05), (-1, 0.15), (0, 0.28), (1, 0.15), (2, 0.05)):
                            tc = col + dc
                            if 0 <= tc < self._num_cols:
                                self._snow_bank[tc] = min(
                                    self.MAX_DEPTH,
                                    self._snow_bank[tc] + weight
                                )
                    flake.reset(w, h, spawn_at_top=True)
            elif flake.y > h + 10:
                flake.reset(w, h, spawn_at_top=True)

        # 2. Continuous powder diffusion (gentle settling and natural smoothing)
        for col in range(1, self._num_cols - 1):
            diff_left = self._snow_bank[col] - self._snow_bank[col - 1]
            if diff_left > 0.8:
                flow = diff_left * 0.12
                self._snow_bank[col] -= flow
                self._snow_bank[col - 1] += flow
            diff_right = self._snow_bank[col] - self._snow_bank[col + 1]
            if diff_right > 0.8:
                flow = diff_right * 0.12
                self._snow_bank[col] -= flow
                self._snow_bank[col + 1] += flow

        # 3. Update plowed spray particles
        alive_sprays: List[SnowSprayParticle] = []
        for spray in self._spray_particles:
            if spray.update(dt):
                alive_sprays.append(spray)
        self._spray_particles = alive_sprays

        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """
        Render realistic winter snow on the ground with butter-smooth full-resolution
        anti-aliased geometry, ambient depth shadows, and crystalline glints.
        """
        if not self._is_active:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        ground_y = self._get_ground_y()
        w = self.width()
        num_c = self._num_cols

        # 1. Draw Accumulated Snow Bank along the taskbar / floor
        if self._snow_bank and num_c > 2:
            # 3-tap Gaussian smoothing filter across columns for a velvety soft surface
            smooth_d = [0.0] * num_c
            smooth_d[0] = self._snow_bank[0]
            smooth_d[-1] = self._snow_bank[-1]
            for c in range(1, num_c - 1):
                smooth_d[c] = 0.22 * self._snow_bank[c - 1] + 0.56 * self._snow_bank[c] + 0.22 * self._snow_bank[c + 1]

            # --- Layer 1: Back Ambient Cool-Blue Shadow Drift ---
            poly_back = QPolygonF()
            poly_back.append(QPointF(0, ground_y + 15))
            for c in range(0, num_c, 2):
                px = float(c * self.COL_STEP)
                d = smooth_d[c] * 0.85 + 2.0 * math.sin(px * 0.02 + 0.5)
                poly_back.append(QPointF(px, float(ground_y - d)))
            poly_back.append(QPointF(float(w), ground_y + 15))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(170, 205, 235, 120)))
            painter.drawPolygon(poly_back)

            # --- Layer 2: Main Fluffy Snowdrift Body with Full-Resolution Geometry ---
            poly_main = QPolygonF()
            poly_main.append(QPointF(0, ground_y + 15))
            for c in range(num_c):
                poly_main.append(QPointF(float(c * self.COL_STEP), float(ground_y - smooth_d[c])))
            poly_main.append(QPointF(float(w), ground_y + 15))

            # Rich winter snow linear gradient
            snow_grad = QLinearGradient(0, ground_y - self.MAX_DEPTH - 10, 0, ground_y + 10)
            snow_grad.setColorAt(0.0, QColor(255, 255, 255, 255))  # Crisp pure white crest
            snow_grad.setColorAt(0.4, QColor(246, 251, 255, 250))  # Fluffy powder
            snow_grad.setColorAt(0.8, QColor(220, 238, 252, 235))  # Soft winter blue reflection
            snow_grad.setColorAt(1.0, QColor(190, 218, 242, 210))  # Base shadow

            painter.setPen(QPen(QColor(255, 255, 255, 255), 1.5))
            painter.setBrush(QBrush(snow_grad))
            painter.drawPolygon(poly_main)

            # --- Layer 3: Soft Fluffy Snow Puffs along the Ridge ---
            painter.setPen(Qt.NoPen)
            stride_puff = max(1, num_c // 40)
            for c in range(0, num_c, stride_puff):
                if smooth_d[c] > 2.0:
                    px = float(c * self.COL_STEP)
                    py = float(ground_y - smooth_d[c])
                    rad = 4.0 + 2.0 * math.sin(px * 0.1)
                    puff_grad = QRadialGradient(px, py + 1.0, rad)
                    puff_grad.setColorAt(0.0, QColor(255, 255, 255, 110))
                    puff_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
                    painter.setBrush(QBrush(puff_grad))
                    painter.drawEllipse(QPointF(px, py), rad, rad * 0.6)

            # --- Layer 4: Twinkling Ice Crystal Glints ---
            for rel_x, y_off, phase in self._glints:
                gx = rel_x * w
                c_idx = min(num_c - 1, max(0, int(gx / self.COL_STEP)))
                if smooth_d[c_idx] > 2.0:
                    twinkle = math.sin(self._elapsed_time * 3.5 + phase)
                    if twinkle > 0.4:
                        alpha = int(180 * (twinkle - 0.4) / 0.6)
                        gy = ground_y - smooth_d[c_idx] + y_off
                        painter.setPen(QPen(QColor(255, 255, 255, alpha), 1.0))
                        painter.drawLine(int(gx - 2), int(gy), int(gx + 2), int(gy))
                        painter.drawLine(int(gx), int(gy - 2), int(gx), int(gy + 2))
            painter.setPen(Qt.NoPen)

        # 2. Draw Falling Ice Particles (small, delicate crystals)
        painter.setPen(Qt.NoPen)
        for flake in self._particles:
            color = QColor(245, 250, 255, flake.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(flake.x, flake.y),
                flake.radius,
                flake.radius
            )

        # 3. Draw Plowed Snow Spray Particles
        for spray in self._spray_particles:
            color = QColor(255, 255, 255, spray.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(spray.x, spray.y),
                spray.radius,
                spray.radius
            )

        painter.end()
