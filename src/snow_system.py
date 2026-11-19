"""Snowfall Particle System & Interactive Snow Plowing for Desktop Pet.
Features delicate ice crystal particles, slow realistic ground accumulation,
and a miniature bulldozer that physically cleans the ground and pushes the snow
ahead of its blade across the screen from edge to edge!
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
    QPaintEvent,
    QPen,
    QPolygonF,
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
        self.speed_y = random.uniform(32.0, 88.0)  # pixels per second
        self.drift_speed = random.uniform(0.9, 2.4)
        self.sway_offset = random.uniform(0, math.pi * 2)
        self.alpha = int(random.uniform(160, 240))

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
        forward_vx = random.uniform(30.0, 70.0)
        self.vx = forward_vx if facing_right else -forward_vx
        self.vy = random.uniform(-45.0, -18.0)
        self.radius = random.uniform(0.8, 1.8)
        self.max_life = random.uniform(0.2, 0.4)
        self.life = self.max_life
        self.alpha = 220

    def update(self, dt: float) -> bool:
        """Update physics; returns False if particle has expired."""
        self.life -= dt
        if self.life <= 0:
            return False
        self.vy += 180.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        progress = self.life / self.max_life
        self.alpha = int(220 * progress)
        return True


class SnowOverlayWindow(QWidget):
    """
    Transparent full-screen overlay rendering falling ice particles and accumulating snow.
    The snow gathers slowly on the ground and is physically pushed forward by the bulldozer.
    Configured with Qt.WindowTransparentForInput and Windows API WS_EX_TRANSPARENT.
    """

    COL_STEP = 2      # Pixel width per snowbank column
    MAX_DEPTH = 16.0  # Max accumulated snow height in pixels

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

        # Update timer at ~35 FPS
        self._timer_interval_ms = 28
        self._timer = QTimer(self)
        self._timer.setInterval(self._timer_interval_ms)
        self._timer.timeout.connect(self._on_tick)

        self._update_geometry()
        self._init_snow_bank()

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
        """Initialize columns for ground snow depth (starts clean/empty)."""
        w = max(100, self.width())
        self._num_cols = (w + self.COL_STEP - 1) // self.COL_STEP
        # Starts with zero snow so snow gathers slowly as flakes fall!
        self._snow_bank = [0.0] * self._num_cols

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

    def plow_snow(
        self,
        pet_x: int,
        pet_y: int,
        pet_w: int,
        pet_h: int,
        facing_right: bool
    ) -> None:
        """
        Cleans the ground along the bulldozer path and physically shoves
        the snow forward in the direction the bulldozer is moving!
        """
        if not self._is_active or not self._snow_bank:
            return

        ground_y = self._get_ground_y()
        # Only plow when pet is rolling along the floor/taskbar
        if abs((pet_y + pet_h) - ground_y) > 20:
            return

        num_cols = self._num_cols
        col_step = self.COL_STEP

        if facing_right:
            blade_x = pet_x + pet_w
            col_blade = min(num_cols - 1, max(0, blade_x // col_step))
            col_tail = max(0, pet_x // col_step)

            # 1. Clean the ground under the bulldozer (leaves a completely clean track)
            gathered_snow = 0.0
            for col in range(col_tail, col_blade + 1):
                if self._snow_bank[col] > 0.0:
                    gathered_snow += self._snow_bank[col]
                    self._snow_bank[col] = 0.0  # Cleaned!

            # 2. Push gathered snow ahead of the blade toward the right side
            if gathered_snow > 0.0:
                push_span = 6
                for offset in range(1, push_span + 1):
                    target_c = col_blade + offset
                    if target_c < num_cols:
                        weight = (push_span - offset + 1) / float(push_span * (push_span + 1) // 2)
                        self._snow_bank[target_c] = min(
                            self.MAX_DEPTH + 8.0,
                            self._snow_bank[target_c] + gathered_snow * weight
                        )

                # Tiny snow spray tossed forward
                if len(self._spray_particles) < 25 and random.random() < 0.4:
                    self._spray_particles.append(
                        SnowSprayParticle(float(blade_x), float(ground_y - 3), facing_right=True)
                    )

        else:
            # Moving left: blade is on the left
            blade_x = pet_x
            col_blade = max(0, min(num_cols - 1, blade_x // col_step))
            col_tail = min(num_cols - 1, (pet_x + pet_w) // col_step)

            # 1. Clean the ground under the bulldozer
            gathered_snow = 0.0
            for col in range(col_blade, col_tail + 1):
                if self._snow_bank[col] > 0.0:
                    gathered_snow += self._snow_bank[col]
                    self._snow_bank[col] = 0.0  # Cleaned!

            # 2. Push gathered snow ahead of the blade toward the left side
            if gathered_snow > 0.0:
                push_span = 6
                for offset in range(1, push_span + 1):
                    target_c = col_blade - offset
                    if target_c >= 0:
                        weight = (push_span - offset + 1) / float(push_span * (push_span + 1) // 2)
                        self._snow_bank[target_c] = min(
                            self.MAX_DEPTH + 8.0,
                            self._snow_bank[target_c] + gathered_snow * weight
                        )

                # Tiny snow spray tossed forward
                if len(self._spray_particles) < 25 and random.random() < 0.4:
                    self._spray_particles.append(
                        SnowSprayParticle(float(blade_x), float(ground_y - 3), facing_right=False)
                    )

    def _on_tick(self) -> None:
        """Update particle physics and slow ground accumulation."""
        if not self._is_active:
            return

        dt = self._timer_interval_ms / 1000.0
        self._elapsed_time += dt
        w = self.width()
        h = self.height()
        ground_y = self._get_ground_y()

        # 1. Update falling ice particles & slow accumulation
        for flake in self._particles:
            flake.update(dt, w, h, self._elapsed_time)

            col = int(flake.x) // self.COL_STEP
            if 0 <= col < self._num_cols:
                current_depth = self._snow_bank[col]
                surface_y = ground_y - current_depth

                # Snowflake lands on snow surface
                if flake.y >= surface_y:
                    # Slow, gentle accumulation: +0.06 per landing flake
                    if current_depth < self.MAX_DEPTH:
                        self._snow_bank[col] = min(self.MAX_DEPTH, current_depth + 0.06)
                        # Natural soft powder diffusion to adjacent columns
                        if col > 0 and self._snow_bank[col] - self._snow_bank[col - 1] > 1.2:
                            diff = (self._snow_bank[col] - self._snow_bank[col - 1]) * 0.15
                            self._snow_bank[col] -= diff
                            self._snow_bank[col - 1] += diff
                        if col < self._num_cols - 1 and self._snow_bank[col] - self._snow_bank[col + 1] > 1.2:
                            diff = (self._snow_bank[col] - self._snow_bank[col + 1]) * 0.15
                            self._snow_bank[col] -= diff
                            self._snow_bank[col + 1] += diff

                    # Respawn snowflake at top
                    flake.reset(w, h, spawn_at_top=True)
            elif flake.y > h + 10:
                flake.reset(w, h, spawn_at_top=True)

        # 2. Update plowed spray particles
        alive_sprays: List[SnowSprayParticle] = []
        for spray in self._spray_particles:
            if spray.update(dt):
                alive_sprays.append(spray)
        self._spray_particles = alive_sprays

        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Render small ice particles, snow spray, and accumulated plowed snow bank."""
        if not self._is_active:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        ground_y = self._get_ground_y()

        # 1. Draw Accumulated Snow Bank along the taskbar / floor
        if self._snow_bank and self._num_cols > 1:
            poly = QPolygonF()
            poly.append(QPointF(0, ground_y + 2))

            for col in range(self._num_cols):
                px = float(col * self.COL_STEP)
                depth = self._snow_bank[col]
                py = float(ground_y - depth)
                poly.append(QPointF(px, py))

            poly.append(QPointF(float(self.width()), ground_y + 2))

            # Snow drift gradient fill
            gradient = QLinearGradient(0, ground_y - self.MAX_DEPTH - 4, 0, ground_y + 2)
            gradient.setColorAt(0.0, QColor(255, 255, 255, 245))  # Bright pure snow top
            gradient.setColorAt(0.6, QColor(242, 247, 253, 230))  # Soft winter white
            gradient.setColorAt(1.0, QColor(215, 230, 245, 210))  # Soft blue shadow

            painter.setPen(QPen(QColor(255, 255, 255, 240), 1.0))
            painter.setBrush(QBrush(gradient))
            painter.drawPolygon(poly)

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
