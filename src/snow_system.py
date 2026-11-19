"""Snowfall Particle System & Interactive Snow Accumulation for Desktop Pet.
Renders falling snow that accumulates along the taskbar/floor into snow drifts,
which the miniature bulldozer physically plows and clears as it roams!
Completely click-through so it never interferes with desktop interactions.
"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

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
)
from PySide6.QtWidgets import QWidget

from .windows_integration import WindowsIntegration


class Snowflake:
    """Represents an individual falling snowflake particle."""

    __slots__ = ("x", "y", "radius", "speed_y", "drift_speed", "sway_offset", "alpha")

    def __init__(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.reset(screen_w, screen_h, spawn_at_top)

    def reset(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.x = random.uniform(0, max(100, screen_w))
        self.y = random.uniform(-40, -5) if spawn_at_top else random.uniform(0, max(100, screen_h))
        self.radius = random.uniform(2.0, 4.5)
        self.speed_y = random.uniform(35.0, 105.0)  # pixels per second
        self.drift_speed = random.uniform(0.8, 2.2)
        self.sway_offset = random.uniform(0, math.pi * 2)
        self.alpha = int(random.uniform(180, 255))

    def update(self, dt: float, screen_w: int, screen_h: int, time_sec: float) -> None:
        # Fall downward
        self.y += self.speed_y * dt
        # Gentle horizontal sinusoidal sway
        self.x += math.sin(time_sec * self.drift_speed + self.sway_offset) * (self.speed_y * 0.3 * dt)

        if self.x < -10:
            self.x = screen_w + 5
        elif self.x > screen_w + 10:
            self.x = -5


class SnowSprayParticle:
    """Plowed snow spray particle tossed by the bulldozer blade."""

    __slots__ = ("x", "y", "vx", "vy", "radius", "alpha", "life", "max_life")

    def __init__(self, x: float, y: float, facing_right: bool) -> None:
        self.x = x
        self.y = y
        # Velocity tossing forward and slightly up
        forward_vx = random.uniform(25.0, 75.0)
        self.vx = forward_vx if facing_right else -forward_vx
        self.vy = random.uniform(-65.0, -25.0)
        self.radius = random.uniform(1.5, 3.2)
        self.max_life = random.uniform(0.25, 0.45)
        self.life = self.max_life
        self.alpha = 240

    def update(self, dt: float) -> bool:
        """Update physics; returns False if particle has expired."""
        self.life -= dt
        if self.life <= 0:
            return False
        # Gravity
        self.vy += 220.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        progress = self.life / self.max_life
        self.alpha = int(240 * progress)
        return True


class SnowOverlayWindow(QWidget):
    """
    Transparent, full-screen overlay for rendering falling snow and accumulated snow banks.
    The snow gathers on the taskbar/floor and is physically cleared by the bulldozer!
    Configured with Qt.WindowTransparentForInput and Windows API WS_EX_TRANSPARENT.
    """

    COL_STEP = 2  # Pixel width per snowbank column
    MAX_DEPTH = 18.0  # Max accumulated snow height in pixels

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        flags = (
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.NoDropShadowWindowHint
        )
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        self._particles: List[Snowflake] = []
        self._spray_particles: List[SnowSprayParticle] = []
        self._snow_bank: List[float] = []
        self._num_cols: int = 0
        self._intensity: int = 140
        self._is_active: bool = False
        self._elapsed_time: float = 0.0

        # Update timer at 35 FPS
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
        """Initialize columns for ground snow depth accumulation."""
        w = max(100, self.width())
        self._num_cols = (w + self.COL_STEP - 1) // self.COL_STEP
        # Preserve existing accumulation if resizing, otherwise start with a gentle thin layer
        if len(self._snow_bank) != self._num_cols:
            self._snow_bank = [random.uniform(2.0, 5.0) for _ in range(self._num_cols)]

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if WindowsIntegration.is_windows():
            hwnd = int(self.winId())
            WindowsIntegration.set_click_through(hwnd, transparent=True)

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
        Called when the bulldozer moves! Clears the snow bank along the pet's path
        and pushes snow ahead of the blade into small piles with spray puffs.
        """
        if not self._is_active or not self._snow_bank:
            return

        ground_y = self._get_ground_y()
        # Only plow when pet is rolling along the floor/taskbar
        if abs((pet_y + pet_h) - ground_y) > 18:
            return

        col_start = max(0, pet_x // self.COL_STEP)
        col_end = min(self._num_cols - 1, (pet_x + pet_w) // self.COL_STEP)

        cleared_any = False
        blade_x = float(pet_x + pet_w if facing_right else pet_x)

        for col in range(col_start, col_end + 1):
            if self._snow_bank[col] > 0.4:
                cleared_val = self._snow_bank[col]
                self._snow_bank[col] = 0.0  # Clear ground track for treads!
                cleared_any = True

                # Push snow forward in front of the scoop blade into a snow mound!
                if facing_right and col_end + 2 < self._num_cols:
                    self._snow_bank[col_end + 1] = min(
                        self.MAX_DEPTH + 4,
                        self._snow_bank[col_end + 1] + cleared_val * 0.25
                    )
                    self._snow_bank[col_end + 2] = min(
                        self.MAX_DEPTH + 2,
                        self._snow_bank[col_end + 2] + cleared_val * 0.12
                    )
                elif not facing_right and col_start - 2 >= 0:
                    self._snow_bank[col_start - 1] = min(
                        self.MAX_DEPTH + 4,
                        self._snow_bank[col_start - 1] + cleared_val * 0.25
                    )
                    self._snow_bank[col_start - 2] = min(
                        self.MAX_DEPTH + 2,
                        self._snow_bank[col_start - 2] + cleared_val * 0.12
                    )

        # Spawn joyful snow spray particles flying off the bulldozer blade
        if cleared_any and len(self._spray_particles) < 25 and random.random() < 0.45:
            self._spray_particles.append(
                SnowSprayParticle(blade_x, float(ground_y - 4), facing_right)
            )

    def _on_tick(self) -> None:
        """Update particle physics and snowfall accumulation."""
        if not self._is_active:
            return

        dt = self._timer_interval_ms / 1000.0
        self._elapsed_time += dt
        w = self.width()
        h = self.height()
        ground_y = self._get_ground_y()

        # 1. Update falling snowflakes & check accumulation landing
        for flake in self._particles:
            flake.update(dt, w, h, self._elapsed_time)

            col = int(flake.x) // self.COL_STEP
            if 0 <= col < self._num_cols:
                current_depth = self._snow_bank[col]
                surface_y = ground_y - current_depth

                # Snowflake lands on snowbank!
                if flake.y >= surface_y:
                    # Accumulate snow height
                    if current_depth < self.MAX_DEPTH:
                        self._snow_bank[col] = min(self.MAX_DEPTH, current_depth + 0.35)
                        # Natural soft powder diffusion to adjacent columns
                        if col > 0 and self._snow_bank[col] - self._snow_bank[col - 1] > 1.8:
                            diff = (self._snow_bank[col] - self._snow_bank[col - 1]) * 0.2
                            self._snow_bank[col] -= diff
                            self._snow_bank[col - 1] += diff
                        if col < self._num_cols - 1 and self._snow_bank[col] - self._snow_bank[col + 1] > 1.8:
                            diff = (self._snow_bank[col] - self._snow_bank[col + 1]) * 0.2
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
        """Render falling snowflakes, snow spray, and accumulated plowed snow bank."""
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

            # Snow drift soft gradient fill
            gradient = QLinearGradient(0, ground_y - self.MAX_DEPTH - 4, 0, ground_y + 2)
            gradient.setColorAt(0.0, QColor(255, 255, 255, 250))  # Bright pure snow top
            gradient.setColorAt(0.6, QColor(240, 246, 252, 235))  # Soft winter white
            gradient.setColorAt(1.0, QColor(215, 230, 245, 220))  # Soft blue shadow

            painter.setPen(QPen(QColor(255, 255, 255, 255), 1.2))
            painter.setBrush(QBrush(gradient))
            painter.drawPolygon(poly)

        # 2. Draw Falling Snowflakes
        painter.setPen(Qt.NoPen)
        for flake in self._particles:
            color = QColor(255, 255, 255, flake.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(flake.x, flake.y),
                flake.radius,
                flake.radius
            )

        # 3. Draw Plowed Snow Spray Particles from the bulldozer
        for spray in self._spray_particles:
            color = QColor(255, 255, 255, spray.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(spray.x, spray.y),
                spray.radius,
                spray.radius
            )

        painter.end()
