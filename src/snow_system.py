"""Snowfall Particle System for Desktop Pet.
Renders smooth, lightweight, transparent falling snow across the screen.
Completely click-through so it never interferes with desktop interactions.
"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

from PySide6.QtCore import QPointF, QRect, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from .windows_integration import WindowsIntegration


class Snowflake:
    """Represents an individual snowflake particle."""

    __slots__ = ("x", "y", "radius", "speed_y", "drift_speed", "sway_offset", "alpha")

    def __init__(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.reset(screen_w, screen_h, spawn_at_top)

    def reset(self, screen_w: int, screen_h: int, spawn_at_top: bool = False) -> None:
        self.x = random.uniform(0, max(100, screen_w))
        self.y = random.uniform(-40, -5) if spawn_at_top else random.uniform(0, max(100, screen_h))
        self.radius = random.uniform(2.0, 4.8)
        self.speed_y = random.uniform(35.0, 110.0)  # pixels per second
        self.drift_speed = random.uniform(0.8, 2.2)
        self.sway_offset = random.uniform(0, math.pi * 2)
        self.alpha = int(random.uniform(180, 255))

    def update(self, dt: float, screen_w: int, screen_h: int, time_sec: float) -> None:
        # Fall downward
        self.y += self.speed_y * dt
        # Gentle horizontal sinusoidal sway
        self.x += math.sin(time_sec * self.drift_speed + self.sway_offset) * (self.speed_y * 0.3 * dt)

        # Wrap around screen
        if self.y > screen_h + 10:
            self.reset(screen_w, screen_h, spawn_at_top=True)
        if self.x < -10:
            self.x = screen_w + 5
        elif self.x > screen_w + 10:
            self.x = -5


class SnowOverlayWindow(QWidget):
    """
    Transparent, full-screen overlay for rendering falling snowflakes.
    Configured with Qt.WindowTransparentForInput and Windows API WS_EX_TRANSPARENT
    so mouse events pass completely through to underlying desktop windows.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        # Frameless, transparent, stays on top, tool window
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
        self._intensity: int = 100
        self._is_active: bool = False
        self._elapsed_time: float = 0.0

        # Efficient update timer at 35 FPS
        self._timer_interval_ms = 28
        self._timer = QTimer(self)
        self._timer.setInterval(self._timer_interval_ms)
        self._timer.timeout.connect(self._on_tick)

        self._update_geometry()

    def _update_geometry(self) -> None:
        """Cover total virtual desktop geometry."""
        try:
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.primaryScreen()
            if screen is not None:
                geom = screen.geometry()
                if geom.isValid() and geom.width() > 0 and geom.height() > 0:
                    self.setGeometry(geom)
                    return
        except Exception:
            pass

        work_area = WindowsIntegration.get_desktop_work_area()
        x, y, w, h = work_area
        self.setGeometry(QRect(x, y, w, h))

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Apply Windows API click-through style explicitly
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
            self.update()

    def _on_tick(self) -> None:
        """Update particle physics and schedule repaint."""
        if not self._is_active:
            return

        dt = self._timer_interval_ms / 1000.0
        self._elapsed_time += dt
        w = self.width()
        h = self.height()

        for flake in self._particles:
            flake.update(dt, w, h, self._elapsed_time)

        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Render all active snowflakes with QPainter."""
        if not self._is_active or not self._particles:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)

        # Batch draw snowflakes
        for flake in self._particles:
            color = QColor(255, 255, 255, flake.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(flake.x, flake.y),
                flake.radius,
                flake.radius
            )

        painter.end()
