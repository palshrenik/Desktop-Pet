"""Snowfall Particle System & Interactive Snow Plowing for Desktop Pet.
Features realistic falling ice crystals, natural ground snow accumulation,
interactive bulldozer plowing with silky-smooth mounds, and authentic dynamic snow
accumulation on open application/tab window tops!
- Resizing a window smaller causes unsupported snow to tumble and fall naturally to the floor.
- Extending a window wider allows the newly extended section to start collecting freshly falling snow.
- Moving/dragging a window carries its snow smoothly along with it.
- Minimizing/closing a window sheds all its snow to fall down to the ground.
- Strictly collects only on the top frame ledge with zero snow inside the window.
- Completely click-through.
"""

from __future__ import annotations

import math
import random
from typing import Callable, Dict, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .settings_manager import SettingsManager

from PySide6.QtCore import QPointF, QRect, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QGuiApplication,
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
        self.radius = random.uniform(1.0, 2.2)
        self.speed_y = random.uniform(32.0, 85.0)
        self.drift_speed = random.uniform(0.9, 2.4)
        self.sway_offset = random.uniform(0, math.pi * 2)
        self.alpha = int(random.uniform(170, 245))

    def update(self, dt: float, screen_w: int, screen_h: int, time_sec: float) -> None:
        self.y += self.speed_y * dt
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
        forward_vx = random.uniform(35.0, 75.0)
        self.vx = forward_vx if facing_right else -forward_vx
        self.vy = random.uniform(-50.0, -20.0)
        self.radius = random.uniform(0.9, 2.0)
        self.max_life = random.uniform(0.25, 0.45)
        self.life = self.max_life
        self.alpha = 240

    def update(self, dt: float) -> bool:
        self.life -= dt
        if self.life <= 0:
            return False
        self.vy += 200.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        progress = max(0.0, self.life / self.max_life)
        self.alpha = int(240 * progress)
        return True


class CascadingSnow:
    """
    Snow particle, chunk, or snowball falling from a window ledge.
    Features full multi-tier collision detection so snow cascading from an
    upper tab hits, accumulates on, and cascades down onto lower tabs!
    """

    __slots__ = (
        "x", "y", "vx", "vy", "radius", "is_snowball",
        "alpha", "rotation", "spin", "source_hwnd"
    )

    def __init__(
        self,
        x: float,
        y: float,
        depth_or_radius: float,
        vx: Optional[float] = None,
        vy: Optional[float] = None,
        is_snowball: bool = False,
        source_hwnd: int = 0,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx if vx is not None else random.uniform(-12.0, 12.0)
        self.vy = vy if vy is not None else random.uniform(40.0, 90.0)
        self.is_snowball = is_snowball
        self.radius = max(1.2, min(6.5, depth_or_radius if is_snowball else depth_or_radius * 0.45))
        self.alpha = 245
        self.rotation = 0.0
        self.spin = random.uniform(-8.0, 8.0)
        self.source_hwnd = source_hwnd

    def update(
        self,
        dt: float,
        ledges: List["WindowLedge"],
        ground_y: float
    ) -> bool:
        """
        Updates falling physics with gravity.
        Checks collision with all active window ledges (multi-tier cascading),
        transferring snow to any lower tab it lands on!
        Returns False when it lands (on a window ledge or on the ground).
        """
        self.vy += 260.0 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.spin * dt

        # Multi-tab cascading collision: check all window ledges beneath the particle
        for ledge in ledges:
            # Never re-collide with the source window it was shed from, or windows above particle
            if ledge.hwnd == self.source_hwnd or ledge.y < self.y - 8.0:
                continue

            if ledge.x1 <= self.x <= ledge.x2:
                surf_y = ledge.get_surface_y(self.x)
                if self.y >= surf_y and self.y <= ledge.y + 12.0 and self.vy > 0:
                    # LANDED ON LOWER WINDOW LEDGE!
                    deposit = 0.55 if self.is_snowball else max(0.22, self.radius * 0.35)
                    ledge.add_snow(self.x, deposit)
                    return False

        # If below all windows, check ground floor collision
        return self.y < ground_y


# Backward-compatible alias
FallingSnowChunk = CascadingSnow


class LedgeSnowman:
    """
    Animated snowman that lives and plays on top of a snowy window ledge.
    - Waddles back and forth along the snow-covered ledge
    - Rolls a snowball using the accumulated snow on top of the tab
    - Pushes snowballs off the ledge so they tumble and cascade onto tabs below
    - Features Santa hat, scarf, coal eyes, orange carrot nose, and rosy cheeks
    """

    __slots__ = (
        "x", "vx", "facing_right", "has_hat", "scale",
        "waddle_phase", "action_timer", "rolling_snowball",
        "snowball_radius", "snowball_rel_x", "snowball_rot"
    )

    def __init__(
        self,
        x: float,
        facing_right: bool = True,
        has_hat: bool = True,
        scale: float = 1.0
    ) -> None:
        self.x = x
        self.vx = 22.0 * scale if facing_right else -22.0 * scale
        self.facing_right = facing_right
        self.has_hat = has_hat
        self.scale = scale
        self.waddle_phase = random.uniform(0, math.pi * 2)
        self.action_timer = random.uniform(3.0, 6.0)
        self.rolling_snowball = True
        self.snowball_radius = random.uniform(3.8, 5.2) * scale
        self.snowball_rel_x = 10.0 * scale if facing_right else -10.0 * scale
        self.snowball_rot = 0.0

    def update(
        self,
        dt: float,
        ledge_x1: float,
        ledge_x2: float,
        ledge_y: float,
        drop_callback: Optional[Callable] = None,
        source_hwnd: int = 0
    ) -> None:
        self.waddle_phase += dt * 7.5
        self.x += self.vx * dt
        self.snowball_rot += (self.vx / max(1.0, self.snowball_radius)) * dt

        margin = 22.0 * self.scale
        min_x = ledge_x1 + margin
        max_x = ledge_x2 - margin

        if max_x <= min_x:
            return

        # Check reaching ledge boundary
        if self.facing_right and self.x >= max_x:
            self.x = max_x
            self.facing_right = False
            self.vx = -abs(self.vx)
            # Push the rolled snowball off the edge to cascade to lower tabs!
            if self.rolling_snowball and drop_callback:
                ball_x = self.x + 8.0 * self.scale
                drop_callback(
                    ball_x, ledge_y, self.snowball_radius,
                    random.uniform(20.0, 45.0), random.uniform(-10.0, 5.0),
                    is_snowball=True, source_hwnd=source_hwnd
                )
                self.rolling_snowball = False
                self.action_timer = random.uniform(1.8, 4.0)
        elif not self.facing_right and self.x <= min_x:
            self.x = min_x
            self.facing_right = True
            self.vx = abs(self.vx)
            if self.rolling_snowball and drop_callback:
                ball_x = self.x - 8.0 * self.scale
                drop_callback(
                    ball_x, ledge_y, self.snowball_radius,
                    random.uniform(-45.0, -20.0), random.uniform(-10.0, 5.0),
                    is_snowball=True, source_hwnd=source_hwnd
                )
                self.rolling_snowball = False
                self.action_timer = random.uniform(1.8, 4.0)

        # After a brief pause, start rolling a new snowball from the snow on the tab!
        if not self.rolling_snowball:
            self.action_timer -= dt
            if self.action_timer <= 0:
                self.rolling_snowball = True
                self.snowball_radius = random.uniform(3.8, 5.2) * self.scale
                self.snowball_rel_x = 10.0 * self.scale if self.facing_right else -10.0 * self.scale
                self.action_timer = random.uniform(4.0, 8.0)

    def render(self, painter: QPainter, base_y: float) -> None:
        painter.save()
        scale = self.scale
        hop_y = abs(math.sin(self.waddle_phase)) * 1.0 * scale
        sway = math.sin(self.waddle_phase) * 0.07

        painter.translate(self.x, base_y - hop_y)
        painter.rotate(math.degrees(sway))

        r_base = 6.8 * scale
        r_mid = 5.0 * scale
        r_head = 4.0 * scale

        y_base = -r_base
        y_mid = y_base - r_base * 0.85 - r_mid
        y_head = y_mid - r_mid * 0.85 - r_head

        def sphere_brush(cx: float, cy: float, r: float) -> QBrush:
            g = QRadialGradient(cx - r * 0.35, cy - r * 0.35, r * 1.1)
            g.setColorAt(0.0, QColor(255, 255, 255))
            g.setColorAt(0.7, QColor(242, 248, 255))
            g.setColorAt(1.0, QColor(205, 228, 248))
            return QBrush(g)

        pen_edge = QPen(QColor(215, 232, 248, 180), 0.7 * scale)

        # 1. Base sphere
        painter.setPen(pen_edge)
        painter.setBrush(sphere_brush(0, y_base, r_base))
        painter.drawEllipse(QPointF(0, y_base), r_base, r_base)

        # 2. Middle sphere
        painter.setBrush(sphere_brush(0, y_mid, r_mid))
        painter.drawEllipse(QPointF(0, y_mid), r_mid, r_mid)

        # Charcoal buttons
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(35, 35, 40)))
        btn_x = 1.0 * scale if self.facing_right else -1.0 * scale
        for dy in (-1.8 * scale, 0.4 * scale, 2.6 * scale):
            painter.drawEllipse(QPointF(btn_x, y_mid + dy), 0.85 * scale, 0.85 * scale)

        # 3. Scarf
        scarf_color = QColor(215, 30, 40)
        painter.setBrush(QBrush(scarf_color))
        painter.setPen(QPen(QColor(180, 20, 30), 0.6 * scale))
        scarf_y = (y_mid + y_head) * 0.5 + 0.5 * scale
        painter.drawRoundedRect(
            QRectF(-r_mid * 0.95, scarf_y - 1.8 * scale, r_mid * 1.9, 3.6 * scale),
            1.8 * scale, 1.8 * scale
        )

        # Scarf tail dangling and swaying
        tail_x = (r_mid * 0.3) if self.facing_right else (-r_mid * 0.8)
        tail_path = QPainterPath()
        tail_path.moveTo(tail_x, scarf_y)
        tail_path.lineTo(tail_x + (3.0 * scale if self.facing_right else -3.0 * scale), scarf_y + 7.5 * scale)
        tail_path.lineTo(tail_x + (5.5 * scale if self.facing_right else -0.5 * scale), scarf_y + 7.0 * scale)
        tail_path.lineTo(tail_x + (2.5 * scale if self.facing_right else -2.5 * scale), scarf_y)
        tail_path.closeSubpath()
        painter.drawPath(tail_path)

        # 4. Head sphere
        painter.setPen(pen_edge)
        painter.setBrush(sphere_brush(0, y_head, r_head))
        painter.drawEllipse(QPointF(0, y_head), r_head, r_head)

        # Rosy cheeks
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 140, 160, 140)))
        painter.drawEllipse(QPointF(-2.2 * scale, y_head + 1.0 * scale), 1.4 * scale, 1.0 * scale)
        painter.drawEllipse(QPointF(2.2 * scale, y_head + 1.0 * scale), 1.4 * scale, 1.0 * scale)

        # Coal eyes
        painter.setBrush(QBrush(QColor(20, 20, 25)))
        eye_dx = 1.6 * scale
        painter.drawEllipse(QPointF(-eye_dx * 0.6 if self.facing_right else -eye_dx * 1.2, y_head - 0.8 * scale), 0.9 * scale, 0.9 * scale)
        painter.drawEllipse(QPointF(eye_dx * 1.2 if self.facing_right else eye_dx * 0.6, y_head - 0.8 * scale), 0.9 * scale, 0.9 * scale)

        # Carrot nose
        painter.setBrush(QBrush(QColor(255, 120, 0)))
        nose_path = QPainterPath()
        nx = 0.5 * scale if self.facing_right else -0.5 * scale
        ny = y_head + 0.3 * scale
        nose_path.moveTo(nx, ny - 1.0 * scale)
        nose_path.lineTo(nx + (5.0 * scale if self.facing_right else -5.0 * scale), ny + 0.4 * scale)
        nose_path.lineTo(nx, ny + 1.0 * scale)
        nose_path.closeSubpath()
        painter.drawPath(nose_path)

        # Cheerful smile
        painter.setPen(QPen(QColor(40, 40, 45), 0.8 * scale))
        painter.setBrush(Qt.NoBrush)
        smile_rect = QRectF(-2.0 * scale, y_head + 1.0 * scale, 4.0 * scale, 2.5 * scale)
        painter.drawArc(smile_rect, 200 * 16, 140 * 16)

        # 5. Santa Hat
        if self.has_hat:
            hat_base_y = y_head - r_head * 0.7
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(215, 30, 40)))
            hat_path = QPainterPath()
            hat_path.moveTo(-r_head * 0.95, hat_base_y)
            hat_path.lineTo(r_head * 0.95, hat_base_y)
            tip_x = (r_head * 1.4) if self.facing_right else (-r_head * 1.4)
            tip_y = hat_base_y - r_head * 1.9
            hat_path.quadTo(0, hat_base_y - r_head * 1.6, tip_x, tip_y)
            hat_path.closeSubpath()
            painter.drawPath(hat_path)

            # White fluffy trim
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            painter.setPen(QPen(QColor(230, 240, 250), 0.5 * scale))
            painter.drawRoundedRect(
                QRectF(-r_head * 1.05, hat_base_y - 1.6 * scale, r_head * 2.1, 3.2 * scale),
                1.6 * scale, 1.6 * scale
            )

            # White pom-pom
            painter.drawEllipse(QPointF(tip_x, tip_y), 2.2 * scale, 2.2 * scale)

        # 6. Rolling snowball
        if self.rolling_snowball:
            ball_r = self.snowball_radius
            bx = (10.0 * scale) if self.facing_right else (-10.0 * scale)
            by = -ball_r
            painter.setPen(pen_edge)
            painter.setBrush(sphere_brush(bx, by, ball_r))
            painter.drawEllipse(QPointF(bx, by), ball_r, ball_r)

            # Little wooden twig arm reaching to the rolling snowball
            painter.setPen(QPen(QColor(110, 75, 45), 1.1 * scale))
            painter.drawLine(QPointF(0, y_mid), QPointF(bx * 0.65, by))

        painter.restore()


class WindowLedge:
    """
    Represents the top horizontal ledge of an open desktop application/tab window.
    Supports dynamic resizing:
    - Shrinking the window causes unsupported snow to tumble and fall to the ground.
    - Extending the window keeps the new section clean/bare (0.0 depth) so it collects
      falling snow slowly and naturally as snowflakes land.
    - Moving the window translates the snow layer along with it.
    """

    COL_STEP = 3  # 3 pixels per ledge column for smooth rendering

    __slots__ = ("hwnd", "x1", "x2", "y", "depths", "num_cols", "last_seen_time", "snowmen")

    def __init__(self, hwnd: int, x1: float, x2: float, y: float) -> None:
        self.hwnd = hwnd
        self.x1 = x1
        self.x2 = x2
        self.y = y
        self.last_seen_time = 0.0
        self.snowmen: List[LedgeSnowman] = []

        width = max(10.0, x2 - x1)
        self.num_cols = max(4, int(width // self.COL_STEP) + 1)
        # Every window top ledge starts completely clean (0.0 depth everywhere)
        # Snow accumulates slowly and naturally as falling snowflakes land on it!
        self.depths = [0.0] * self.num_cols

    def update_snowmen(self, dt: float, drop_callback: Optional[Callable] = None) -> None:
        """Update snowman animations, rolling snowballs, and spawning on this ledge."""
        if not self.depths:
            self.snowmen.clear()
            return

        avg_depth = sum(self.depths) / len(self.depths)
        width = self.x2 - self.x1

        # Spawn main Santa snowman if enough snow has accumulated
        if width >= 160.0 and avg_depth >= 1.8:
            if len(self.snowmen) == 0:
                self.snowmen.append(
                    LedgeSnowman(x=(self.x1 + self.x2) * 0.5, facing_right=True, has_hat=True, scale=1.0)
                )

        # Spawn buddy companion snowman if plenty of snow and wide window
        if width >= 320.0 and avg_depth >= 3.2 and len(self.snowmen) == 1:
            self.snowmen.append(
                LedgeSnowman(x=self.snowmen[0].x - 45.0, facing_right=True, has_hat=False, scale=0.85)
            )

        # If snow melted or shed below 0.6px, snowmen dissolve
        if avg_depth < 0.6 and self.snowmen:
            self.snowmen.clear()
            return

        for sm in list(self.snowmen):
            sm.update(
                dt, self.x1, self.x2, self.y,
                drop_callback=drop_callback, source_hwnd=self.hwnd
            )

    def update_position(
        self,
        new_x1: float,
        new_x2: float,
        new_y: float,
        drop_callback: Optional[Callable] = None
    ) -> None:
        """
        Update window position when moved or resized.
        - Translates snow layer and snowmen seamlessly across the screen.
        - Moving window fast sheds snow chunks and snowballs with momentum that cascade onto lower tabs!
        - Shrinking window drops unsupported snow chunks and snowballs.
        - Extending window keeps new sections clean/bare (0.0 depth) so snow accumulates slowly.
        """
        old_x1 = self.x1
        old_x2 = self.x2
        old_y = self.y
        old_depths = list(self.depths)
        old_num_cols = self.num_cols

        dx1 = new_x1 - old_x1
        dx2 = new_x2 - old_x2
        dy = new_y - old_y
        is_pure_move = (abs(dx1) > 0.4 and abs(dx1 - dx2) < 0.6)
        dx = (dx1 + dx2) * 0.5

        self.x1 = new_x1
        self.x2 = new_x2
        self.y = new_y

        new_w = max(10.0, new_x2 - new_x1)
        new_num_cols = max(4, int(new_w // self.COL_STEP) + 1)

        # 1. Translate all snowmen with window movement
        for sm in self.snowmen:
            sm.x += dx

        # 2. Window movement inertia shedding:
        # Rapid dragging across desktop causes snow chunks and snowballs to tumble off the trailing edge!
        if drop_callback and (abs(dx) > 1.8 or abs(dy) > 2.0) and old_depths:
            if max(old_depths) > 0.4 and random.random() < 0.70:
                if dx < -1.2:
                    # Dragging left -> snow slides off right edge with rightward trajectory
                    drop_callback(
                        self.x2, self.y,
                        random.uniform(2.5, 5.0),
                        random.uniform(15.0, 45.0),
                        random.uniform(-15.0, 5.0),
                        is_snowball=(random.random() < 0.35),
                        source_hwnd=self.hwnd
                    )
                elif dx > 1.2:
                    # Dragging right -> snow slides off left edge with leftward trajectory
                    drop_callback(
                        self.x1, self.y,
                        random.uniform(2.5, 5.0),
                        random.uniform(-45.0, -15.0),
                        random.uniform(-15.0, 5.0),
                        is_snowball=(random.random() < 0.35),
                        source_hwnd=self.hwnd
                    )

        # 3. Pure translation: preserves exact snow distribution as window moves
        if is_pure_move:
            if len(old_depths) == new_num_cols:
                self.depths = old_depths
            else:
                self.depths = [
                    old_depths[min(i, len(old_depths) - 1)] if old_depths else 0.0
                    for i in range(new_num_cols)
                ]
            self.num_cols = new_num_cols
            return

        # 4. Resizing: Detect any columns that lost ledge support and drop snow immediately!
        # Works in real time even when making the window small slowly by 1 pixel!
        if drop_callback and old_depths:
            # Check right border shrank left: any column where px > new_x2 lost support!
            if new_x2 < old_x2 - 0.2:
                for c in range(old_num_cols):
                    if c < len(old_depths) and old_depths[c] > 0.2:
                        px = old_x1 + c * float(self.COL_STEP)
                        if px > new_x2:
                            drop_callback(
                                px, old_y, old_depths[c],
                                random.uniform(5.0, 25.0), random.uniform(20.0, 60.0),
                                is_snowball=(random.random() < 0.25),
                                source_hwnd=self.hwnd
                            )
                            old_depths[c] = 0.0  # mark dropped so it never drops twice

            # Check left border shrank right: any column where px < new_x1 lost support!
            if new_x1 > old_x1 + 0.2:
                for c in range(old_num_cols):
                    if c < len(old_depths) and old_depths[c] > 0.2:
                        px = old_x1 + c * float(self.COL_STEP)
                        if px < new_x1:
                            drop_callback(
                                px, old_y, old_depths[c],
                                random.uniform(-25.0, -5.0), random.uniform(20.0, 60.0),
                                is_snowball=(random.random() < 0.25),
                                source_hwnd=self.hwnd
                            )
                            old_depths[c] = 0.0

            # If a snowman lost ledge support due to resizing smaller:
            retained_snowmen = []
            for sm in self.snowmen:
                if new_x1 + 10.0 <= sm.x <= new_x2 - 10.0:
                    retained_snowmen.append(sm)
                else:
                    # Snowman tumbles down as a falling snowball!
                    drop_callback(
                        sm.x, old_y, 5.5,
                        random.uniform(-15.0, 15.0), 30.0,
                        is_snowball=True, source_hwnd=self.hwnd
                    )
            self.snowmen = retained_snowmen

        # 5. Map remaining old snow into new columns (newly extended sections stay strictly 0.0!)
        new_depths = [0.0] * new_num_cols
        for i in range(new_num_cols):
            px = new_x1 + i * float(self.COL_STEP)
            if old_x1 <= px <= old_x2:
                old_c = int((px - old_x1) // self.COL_STEP)
                if 0 <= old_c < len(old_depths):
                    new_depths[i] = old_depths[old_c]
            else:
                # Newly extended section starts clean/bare (0.0) so it collects falling snow!
                new_depths[i] = 0.0

        self.num_cols = new_num_cols
        self.depths = new_depths

    def shed_all_snow(self, drop_callback: Callable) -> None:
        """Called when a window is closed or minimized: all remaining snow falls down."""
        for c in range(self.num_cols):
            if c < len(self.depths) and self.depths[c] > 0.35:
                px = self.x1 + c * float(self.COL_STEP)
                drop_callback(
                    px, self.y, self.depths[c],
                    random.uniform(-15.0, 15.0), random.uniform(30.0, 80.0),
                    is_snowball=(random.random() < 0.2), source_hwnd=self.hwnd
                )
        for sm in self.snowmen:
            drop_callback(
                sm.x, self.y, 5.5,
                random.uniform(-10.0, 10.0), 35.0,
                is_snowball=True, source_hwnd=self.hwnd
            )
        self.depths.clear()
        self.snowmen.clear()

    def get_surface_y(self, x: float) -> float:
        """Get top snow surface Y coordinate at horizontal position X."""
        if x < self.x1 or x > self.x2 or not self.depths:
            return self.y
        rel_x = x - self.x1
        col = max(0, min(self.num_cols - 1, int(rel_x // self.COL_STEP)))
        return self.y - self.depths[col]

    def add_snow(self, x: float, amount: float = 0.35) -> None:
        """Deposit snow when a falling snowflake hits the window top ledge."""
        if x < self.x1 or x > self.x2 or not self.depths:
            return
        rel_x = x - self.x1
        col = max(0, min(self.num_cols - 1, int(rel_x // self.COL_STEP)))
        max_h = 11.0  # Increased to 11.0px for richer, soft snow capping on window top

        # Distribute snow smoothly across adjacent columns (organic footprint)
        for dc, w_ratio in ((-1, 0.25), (0, 0.50), (1, 0.25)):
            tc = col + dc
            if 0 <= tc < self.num_cols:
                tc_taper = min(1.0, min(tc, self.num_cols - 1 - tc) / 5.0)
                tc_max = max_h * tc_taper
                if self.depths[tc] < tc_max:
                    self.depths[tc] = min(tc_max, self.depths[tc] + amount * w_ratio)

        # Powder diffusion to smooth out any sharp steps
        if col > 0 and self.depths[col] - self.depths[col - 1] > 0.6:
            flow = (self.depths[col] - self.depths[col - 1]) * 0.15
            self.depths[col] -= flow
            self.depths[col - 1] += flow
        if col < self.num_cols - 1 and self.depths[col] - self.depths[col + 1] > 0.6:
            flow = (self.depths[col] - self.depths[col + 1]) * 0.15
            self.depths[col] -= flow
            self.depths[col + 1] += flow

    def plow_snow(
        self,
        pet_x: float,
        pet_w: float,
        facing_right: bool,
        drop_callback: Optional[Callable] = None
    ) -> None:
        """Plow snow on this window ledge when pet bulldozer walks across it."""
        if not self.depths:
            return

        col_step = float(self.COL_STEP)
        blade_x = pet_x + pet_w - 4.0 if facing_right else pet_x + 4.0

        if facing_right:
            col_blade = int((blade_x - self.x1) // col_step)
            col_tail = max(0, int((pet_x - self.x1) // col_step))

            # Clear behind bulldozer
            for c in range(max(0, col_tail), min(self.num_cols, col_blade + 1)):
                self.depths[c] = 0.0

            # Mound ahead of blade
            mound_span_cols = int(22.0 / col_step)
            for c in range(max(0, col_blade), min(self.num_cols, col_blade + mound_span_cols)):
                dist = (self.x1 + c * col_step) - blade_x
                if 0.0 <= dist <= 22.0:
                    t = dist / 22.0
                    m_val = 8.5 * (1.0 - (3.0 * t * t - 2.0 * t * t * t))
                    self.depths[c] = max(self.depths[c], m_val)

            # If blade reached right edge of ledge, cascade pushed snow off the window!
            if blade_x >= self.x2 - 8.0 and drop_callback:
                if random.random() < 0.4:
                    drop_callback(
                        self.x2, self.y, 4.5,
                        random.uniform(20.0, 45.0), random.uniform(-10.0, 5.0),
                        is_snowball=True, source_hwnd=self.hwnd
                    )

        else:
            col_blade = int((blade_x - self.x1) // col_step)
            col_tail = min(self.num_cols - 1, int(((pet_x + pet_w) - self.x1) // col_step))

            # Clear behind bulldozer
            for c in range(max(0, col_blade), min(self.num_cols, col_tail + 1)):
                self.depths[c] = 0.0

            # Mound ahead of blade
            mound_span_cols = int(22.0 / col_step)
            for c in range(max(0, col_blade - mound_span_cols), min(self.num_cols, col_blade + 1)):
                dist = blade_x - (self.x1 + c * col_step)
                if 0.0 <= dist <= 22.0:
                    t = dist / 22.0
                    m_val = 8.5 * (1.0 - (3.0 * t * t - 2.0 * t * t * t))
                    self.depths[c] = max(self.depths[c], m_val)

            # If blade reached left edge of ledge, cascade pushed snow off!
            if blade_x <= self.x1 + 8.0 and drop_callback:
                if random.random() < 0.4:
                    drop_callback(
                        self.x1, self.y, 4.5,
                        random.uniform(-45.0, -20.0), random.uniform(-10.0, 5.0),
                        is_snowball=True, source_hwnd=self.hwnd
                    )

    def render(self, painter: QPainter) -> None:
        """
        Render soft, elegant snow capping resting precisely on the window top.
        Only renders contiguous sections where snow has actually gathered (depth > 0.1).
        Bare/newly extended glass has no lines or sudden pops!
        """
        if not self.depths or self.num_cols < 2 or max(self.depths) < 0.2:
            return

        # Find contiguous segments where snow is present
        segments: List[Tuple[int, int]] = []
        in_seg = False
        start_idx = 0

        for i in range(self.num_cols):
            if self.depths[i] > 0.1:
                if not in_seg:
                    in_seg = True
                    start_idx = i
            else:
                if in_seg:
                    in_seg = False
                    segments.append((start_idx, i - 1))
        if in_seg:
            segments.append((start_idx, self.num_cols - 1))

        if not segments:
            return

        # Rich white-blue snow gradient
        grad = QLinearGradient(self.x1, self.y - 12.0, self.x1, self.y + 1.0)
        grad.setColorAt(0.0, QColor(255, 255, 255, 255))
        grad.setColorAt(0.45, QColor(246, 251, 255, 245))
        grad.setColorAt(1.0, QColor(220, 238, 252, 220))

        painter.setPen(QPen(QColor(255, 255, 255, 240), 1.0))
        painter.setBrush(QBrush(grad))

        for s, e in segments:
            pts: List[QPointF] = []
            # Start transition: blend smoothly to y level if starting away from window corner
            if s > 0:
                sx = max(self.x1, self.x1 + (s - 0.6) * float(self.COL_STEP))
                pts.append(QPointF(sx, self.y))
            else:
                pts.append(QPointF(self.x1, self.y - self.depths[0]))

            for i in range(s, e + 1):
                px = min(self.x2, max(self.x1, self.x1 + i * float(self.COL_STEP)))
                py = self.y - self.depths[i]
                pts.append(QPointF(px, py))

            # End transition: blend smoothly to y level if ending before window corner
            if e < self.num_cols - 1:
                ex = min(self.x2, self.x1 + (e + 0.6) * float(self.COL_STEP))
                pts.append(QPointF(ex, self.y))
            else:
                pts.append(QPointF(self.x2, self.y - self.depths[-1]))

            if len(pts) < 2:
                continue

            path = QPainterPath()
            first_pt = pts[0]
            last_pt = pts[-1]

            path.moveTo(first_pt.x(), self.y + 0.5)
            path.lineTo(first_pt)

            for idx in range(len(pts) - 1):
                p0 = pts[idx]
                p1 = pts[idx + 1]
                mid = QPointF((p0.x() + p1.x()) * 0.5, (p0.y() + p1.y()) * 0.5)
                path.quadTo(p0, mid)

            path.lineTo(last_pt)
            path.lineTo(last_pt.x(), self.y + 0.5)
            path.closeSubpath()

            painter.drawPath(path)

        # Render cute animated snowmen playing on top of this window ledge!
        for sm in self.snowmen:
            base_y = self.get_surface_y(sm.x)
            sm.render(painter, base_y)


class SnowOverlayWindow(QWidget):
    """
    Transparent full-screen overlay rendering falling ice particles and accumulating snow.
    Snow gathers naturally on the ground AND on the top ledge of open application windows.
    Configured with Qt.WindowTransparentForInput and Windows API WS_EX_TRANSPARENT.
    """

    COL_STEP = 2      # Pixel width per ground snowbank column
    MAX_DEPTH = 8.5   # Rich, natural ground snow depth in pixels (visible accumulation above taskbar)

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
        self._falling_chunks: List[FallingSnowChunk] = []
        self._snow_bank: List[float] = []
        self._num_cols: int = 0
        self._intensity: int = 150
        self._is_active: bool = False
        self._elapsed_time: float = 0.0

        # Active window top ledges
        self._window_ledges: Dict[int, WindowLedge] = {}
        self._scan_counter: int = 0

        # Plowing volume accumulator and pet tracking
        self._plowed_snow_volume: float = 0.0
        self._last_facing_right: bool = True
        self._pet_x: int = -1
        self._pet_y: int = -1
        self._pet_w: int = 64
        self._pet_h: int = 46
        self._pet_facing_right: bool = True
        self._pet_is_on_ground: bool = False
        self._pet_last_move_time: float = 0.0
        self._active_mound_c0: int = -1
        self._active_mound_c1: int = -1

        # Twinkle glint positions across the snow surface
        self._glints: List[Tuple[float, float, float]] = []
        self._init_glints()

        # Update timer at full 60 FPS (16 ms)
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
        """Initialize columns for ground snow depth with a natural, medium winter layer."""
        w = max(100, self.width())
        self._num_cols = (w + self.COL_STEP - 1) // self.COL_STEP
        # Natural, organic layer of snow (2.4 to 3.8 px base, building up to MAX_DEPTH)
        self._snow_bank = [
            2.8 + 0.7 * math.sin(c * 0.04) + 0.4 * math.sin(c * 0.12 + 0.7)
            for c in range(self._num_cols)
        ]

    def apply_window_flags(self) -> None:
        """Configure window flags so overlay is at desktop level, transparent and click-through."""
        flags = (
            Qt.FramelessWindowHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
            | Qt.NoDropShadowWindowHint
        )
        self.setWindowFlags(flags)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if WindowsIntegration.is_windows():
            hwnd = int(self.winId())
            WindowsIntegration.set_click_through(hwnd, transparent=True)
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
            self._falling_chunks.clear()
            self._window_ledges.clear()
            self.update()

    def _on_snow_dropped_from_ledge(
        self,
        px: float,
        py: float,
        depth: float,
        vx: float = 0.0,
        vy: float = 40.0,
        is_snowball: bool = False,
        source_hwnd: int = 0
    ) -> None:
        """Callback when snow loses ledge support or cascades from a moving tab."""
        if len(self._falling_chunks) < 140:
            self._falling_chunks.append(
                CascadingSnow(
                    x=px,
                    y=py,
                    depth_or_radius=depth,
                    vx=vx,
                    vy=vy,
                    is_snowball=is_snowball,
                    source_hwnd=source_hwnd
                )
            )

    def _update_window_ledges(self) -> None:
        """Scan active desktop application windows and update their top ledges."""
        try:
            screen = QGuiApplication.primaryScreen()
            dpr = screen.devicePixelRatio() if screen else 1.5
        except Exception:
            dpr = 1.5

        raw_ledges = WindowsIntegration.get_active_window_ledges(dpr)
        current_hwnds = set()

        for hwnd, x1, x2, y in raw_ledges:
            current_hwnds.add(hwnd)
            if hwnd in self._window_ledges:
                self._window_ledges[hwnd].update_position(
                    x1, x2, y, drop_callback=self._on_snow_dropped_from_ledge
                )
                self._window_ledges[hwnd].last_seen_time = self._elapsed_time
            else:
                ledge = WindowLedge(hwnd, x1, x2, y)
                ledge.last_seen_time = self._elapsed_time
                self._window_ledges[hwnd] = ledge

        # Closed or minimized windows: shed their snow after a brief grace period (0.8s)
        # to prevent momentary drops during live dragging or title bar resizing
        to_del = [
            h for h, ledge in self._window_ledges.items()
            if h not in current_hwnds and (self._elapsed_time - ledge.last_seen_time > 0.8)
        ]
        for h in to_del:
            self._window_ledges[h].shed_all_snow(self._on_snow_dropped_from_ledge)
            del self._window_ledges[h]

    def _poll_tracked_ledges(self) -> None:
        """Poll already tracked windows at full 60 FPS for instantaneous resize snowfall."""
        if not self._window_ledges:
            return
        try:
            screen = QGuiApplication.primaryScreen()
            dpr = max(0.5, screen.devicePixelRatio() if screen else 1.5)
        except Exception:
            dpr = 1.5

        WindowsIntegration.update_tracked_ledges(
            self._window_ledges,
            dpr,
            drop_callback=self._on_snow_dropped_from_ledge,
            current_time=self._elapsed_time,
        )

    @staticmethod
    def _get_mound_height(dist_from_blade: float, peak_h: float) -> float:
        """
        Continuous, natural curling snow wave profile matching the reference image.
        Packs tightly against the vertical push blade face, crests in a curling wave peak,
        and gracefully slopes down into the ground snow.
        """
        if dist_from_blade < 0:
            return 0.35
        elif dist_from_blade <= 6.0:
            # Rises from blade face (0.85 * peak_h) to peak crest (1.0 * peak_h)
            t = dist_from_blade / 6.0
            return peak_h * (0.85 + 0.15 * (3.0 * t * t - 2.0 * t * t * t))
        elif dist_from_blade <= 38.0:
            # Smooth cubic ease-out down from wave peak to base snow level
            t = (dist_from_blade - 6.0) / 32.0
            smooth_fall = 1.0 - (3.0 * t * t - 2.0 * t * t * t)
            return peak_h * smooth_fall
        return 0.0

    def plow_snow(
        self,
        pet_x: int,
        pet_y: int,
        pet_w: int,
        pet_h: int,
        facing_right: bool
    ) -> None:
        """Cleans ground along bulldozer path and smoothly shapes pushed snow mound."""
        if not self._is_active:
            return

        self._pet_x = pet_x
        self._pet_y = pet_y
        self._pet_w = pet_w
        self._pet_h = pet_h
        self._pet_facing_right = facing_right
        self._pet_last_move_time = self._elapsed_time

        ground_y = self._get_ground_y()
        is_on_ground = abs((pet_y + pet_h) - ground_y) <= 25
        self._pet_is_on_ground = is_on_ground

        # 1. Window Ledge Plowing (if pet is on top of an active window tab)
        if not is_on_ground:
            pet_mid_x = pet_x + pet_w * 0.5
            for ledge in self._window_ledges.values():
                if abs((pet_y + pet_h) - ledge.y) <= 22:
                    if (ledge.x1 - 15.0) <= pet_mid_x <= (ledge.x2 + 15.0):
                        ledge.plow_snow(
                            float(pet_x), float(pet_w), facing_right,
                            drop_callback=self._on_snow_dropped_from_ledge
                        )
                        return
            return

        # 2. Ground Plowing
        if not self._snow_bank:
            return

        if facing_right != self._last_facing_right:
            self._last_facing_right = facing_right
            # Turning around leaves gathered snow on the ground as a drift, resets current push volume
            self._plowed_snow_volume = 0.0

        num_cols = self._num_cols
        col_step = self.COL_STEP

        if facing_right:
            blade_x = float(pet_x + pet_w - 4)
            col_blade = int(blade_x // col_step)
            col_tail = max(0, int(pet_x // col_step))

            # Clear path behind bulldozer
            gathered_snow = 0.0
            for c in range(col_tail, min(num_cols, col_blade + 1)):
                if self._snow_bank[c] > 0.35:
                    cleared = self._snow_bank[c] - 0.35
                    gathered_snow += cleared
                    self._snow_bank[c] = 0.35

            self._plowed_snow_volume = min(180.0, self._plowed_snow_volume + gathered_snow * 0.5)
            # Dynamic peak height that builds up to 32px matching reference image!
            peak_h = min(32.0, 16.0 + self._plowed_snow_volume * 0.12)

            mound_span_cols = int(38.0 / col_step)
            self._active_mound_c0 = col_blade
            self._active_mound_c1 = min(num_cols - 1, col_blade + mound_span_cols)

            for c in range(col_blade, min(num_cols, col_blade + mound_span_cols)):
                dist = (c * col_step) - blade_x
                mound_val = self._get_mound_height(dist, peak_h)
                if mound_val > self._snow_bank[c]:
                    self._snow_bank[c] = mound_val

            # Fine powder spray flying off blade crest
            if len(self._spray_particles) < 24 and random.random() < 0.35:
                spray_y = float(ground_y - peak_h * 0.55)
                self._spray_particles.append(
                    SnowSprayParticle(blade_x + 4.0, spray_y, facing_right=True)
                )

        else:
            blade_x = float(pet_x + 6)
            col_blade = int(blade_x // col_step)
            col_tail = min(num_cols - 1, int((pet_x + pet_w) // col_step))

            # Clear path behind bulldozer
            gathered_snow = 0.0
            for c in range(max(0, col_blade), col_tail + 1):
                if self._snow_bank[c] > 0.35:
                    cleared = self._snow_bank[c] - 0.35
                    gathered_snow += cleared
                    self._snow_bank[c] = 0.35

            self._plowed_snow_volume = min(180.0, self._plowed_snow_volume + gathered_snow * 0.5)
            peak_h = min(32.0, 16.0 + self._plowed_snow_volume * 0.12)

            mound_span_cols = int(38.0 / col_step)
            self._active_mound_c0 = max(0, col_blade - mound_span_cols)
            self._active_mound_c1 = col_blade

            for c in range(max(0, col_blade - mound_span_cols), col_blade + 1):
                dist = blade_x - (c * col_step)
                mound_val = self._get_mound_height(dist, peak_h)
                if mound_val > self._snow_bank[c]:
                    self._snow_bank[c] = mound_val

            if len(self._spray_particles) < 24 and random.random() < 0.35:
                spray_y = float(ground_y - peak_h * 0.55)
                self._spray_particles.append(
                    SnowSprayParticle(blade_x - 4.0, spray_y, facing_right=False)
                )

    def _on_tick(self) -> None:
        """Update particle physics, window ledges, and snow accumulation at 60 FPS."""
        if not self._is_active:
            return

        dt = self._timer_interval_ms / 1000.0
        self._elapsed_time += dt
        w = self.width()
        h = self.height()
        ground_y = self._get_ground_y()

        # 1. Update live positions of already tracked window ledges every frame at 60 FPS!
        self._poll_tracked_ledges()

        # 2. Enumerate full desktop periodically (~every 0.5s / 30 frames) to discover new windows
        self._scan_counter += 1
        if self._scan_counter >= 30:
            self._scan_counter = 0
            self._update_window_ledges()
            if WindowsIntegration.is_windows():
                hwnd = int(self.winId())
                WindowsIntegration.send_to_desktop_level(hwnd)

        # Sort ledges by top y coordinate ascending (higher windows first)
        ledges_sorted = sorted(self._window_ledges.values(), key=lambda l: l.y)

        # Update snowmen on each window ledge
        for ledge in ledges_sorted:
            ledge.update_snowmen(dt, drop_callback=self._on_snow_dropped_from_ledge)

        # 1. Update falling snowflakes and handle collisions
        for flake in self._particles:
            flake.update(dt, w, h, self._elapsed_time)

            # Check collision with window top ledges first!
            landed_on_ledge = False
            for ledge in ledges_sorted:
                if ledge.x1 <= flake.x <= ledge.x2:
                    surf_y = ledge.get_surface_y(flake.x)
                    # Flake hits the top ledge: lands and resets to top!
                    if flake.y >= surf_y and flake.y <= ledge.y + 10.0:
                        ledge.add_snow(flake.x, 0.35)
                        flake.reset(w, h, spawn_at_top=True)
                        landed_on_ledge = True
                        break

            if landed_on_ledge:
                continue

            # If not landing on a window ledge, fall to ground level
            col = int(flake.x) // self.COL_STEP
            if 0 <= col < self._num_cols:
                current_depth = self._snow_bank[col]
                surface_y = ground_y - current_depth

                if flake.y >= surface_y:
                    if current_depth < self.MAX_DEPTH:
                        for dc, weight in ((-2, 0.025), (-1, 0.06), (0, 0.12), (1, 0.06), (2, 0.025)):
                            tc = col + dc
                            if 0 <= tc < self._num_cols:
                                self._snow_bank[tc] = min(
                                    self.MAX_DEPTH,
                                    self._snow_bank[tc] + weight
                                )
                    flake.reset(w, h, spawn_at_top=True)
            elif flake.y > h + 10:
                flake.reset(w, h, spawn_at_top=True)

        # 2. Update cascading snow (chunks and snowballs) across window tiers
        alive_chunks: List[CascadingSnow] = []
        for chunk in self._falling_chunks:
            if chunk.update(dt, ledges_sorted, ground_y):
                alive_chunks.append(chunk)
            else:
                # Landed on ground snowbank!
                if chunk.y >= ground_y - 2.0:
                    col = int(chunk.x) // self.COL_STEP
                    if 0 <= col < self._num_cols:
                        deposit = 0.40 if chunk.is_snowball else max(0.18, chunk.radius * 0.15)
                        self._snow_bank[col] = min(self.MAX_DEPTH, self._snow_bank[col] + deposit)
        self._falling_chunks = alive_chunks

        # 3. Continuous ground powder diffusion (gentle, natural settling)
        mound_c0 = getattr(self, "_active_mound_c0", -1)
        mound_c1 = getattr(self, "_active_mound_c1", -1)
        is_pet_active = (
            getattr(self, "_pet_is_on_ground", False) and
            (self._elapsed_time - getattr(self, "_pet_last_move_time", 0.0) < 5.0)
        )

        for col in range(1, self._num_cols - 1):
            if is_pet_active and (mound_c0 - 2 <= col <= mound_c1 + 2):
                # The pushed snow wave is held firmly in shape by the bulldozer blade!
                continue
            diff_left = self._snow_bank[col] - self._snow_bank[col - 1]
            if diff_left > 0.4:
                flow = diff_left * 0.04
                self._snow_bank[col] -= flow
                self._snow_bank[col - 1] += flow
            diff_right = self._snow_bank[col] - self._snow_bank[col + 1]
            if diff_right > 0.4:
                flow = diff_right * 0.04
                self._snow_bank[col] -= flow
                self._snow_bank[col + 1] += flow

        # 4. Update plowed spray particles
        alive_sprays: List[SnowSprayParticle] = []
        for spray in self._spray_particles:
            if spray.update(dt):
                alive_sprays.append(spray)
        self._spray_particles = alive_sprays

        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """
        Render realistic winter snowfall, window ledge snow, and ground snowdrifts:
        - Layer 1: Ground snowbanks along the taskbar / floor
        - Layer 2: Soft snow capping on the top frame of open tab/application windows
        - Layer 3: Falling snow chunks (shed from resized window ledges)
        - Layer 4: Falling ice crystal particles
        - Layer 5: Plow spray particles
        """
        if not self._is_active:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        ground_y = self._get_ground_y()
        w = self.width()
        num_c = self._num_cols

        # 1. Draw Snow Layer along the floor strictly ABOVE the taskbar
        if self._snow_bank and num_c > 2:
            smooth_d = [0.0] * num_c
            smooth_d[0] = self._snow_bank[0]
            smooth_d[-1] = self._snow_bank[-1]
            for c in range(1, num_c - 1):
                smooth_d[c] = 0.25 * self._snow_bank[c - 1] + 0.50 * self._snow_bank[c] + 0.25 * self._snow_bank[c + 1]

            # Clip strictly to (0, 0, w, ground_y) so NO ground snow pixel can EVER draw onto or hide the taskbar!
            painter.save()
            painter.setClipRect(0.0, 0.0, float(w), float(ground_y))

            # Crisp, organic ground snow layer resting on top edge of taskbar
            poly_main = QPolygonF()
            poly_main.append(QPointF(0, float(ground_y)))
            for c in range(num_c):
                poly_main.append(QPointF(float(c * self.COL_STEP), float(ground_y - smooth_d[c])))
            poly_main.append(QPointF(float(w), float(ground_y)))

            # Gradient accommodates the full 32px curling snow wave
            snow_grad = QLinearGradient(0, ground_y - 38, 0, ground_y)
            snow_grad.setColorAt(0.0, QColor(255, 255, 255, 255))
            snow_grad.setColorAt(0.35, QColor(245, 250, 255, 240))
            snow_grad.setColorAt(1.0, QColor(215, 235, 250, 200))

            painter.setPen(QPen(QColor(255, 255, 255, 240), 0.8))
            painter.setBrush(QBrush(snow_grad))
            painter.drawPolygon(poly_main)

            # Delicate Ice Crystal Glints (subtle micro-sparkles)
            for rel_x, y_off, phase in self._glints:
                gx = rel_x * w
                c_idx = min(num_c - 1, max(0, int(gx / self.COL_STEP)))
                if smooth_d[c_idx] > 0.6:
                    twinkle = math.sin(self._elapsed_time * 3.5 + phase)
                    if twinkle > 0.5:
                        alpha = int(210 * (twinkle - 0.5) / 0.5)
                        gy = ground_y - smooth_d[c_idx] + 0.5
                        painter.setPen(QPen(QColor(255, 255, 255, alpha), 0.9))
                        painter.drawLine(int(gx - 1), int(gy), int(gx + 1), int(gy))
                        painter.drawLine(int(gx), int(gy - 1), int(gx), int(gy + 1))
            painter.setPen(Qt.NoPen)
            painter.restore()

        # 2. Draw Snow on Top of Open Window Ledges (Strictly clamped to window frame)
        for ledge in self._window_ledges.values():
            ledge.render(painter)

        # 3. Draw Cascading Snow Chunks and Snowballs (tumble smoothly between tabs)
        for chunk in self._falling_chunks:
            if chunk.y >= ground_y:
                continue
            if chunk.is_snowball:
                grad = QRadialGradient(
                    chunk.x - chunk.radius * 0.35,
                    chunk.y - chunk.radius * 0.35,
                    chunk.radius * 1.1
                )
                grad.setColorAt(0.0, QColor(255, 255, 255, chunk.alpha))
                grad.setColorAt(0.7, QColor(242, 248, 255, chunk.alpha))
                grad.setColorAt(1.0, QColor(205, 228, 248, chunk.alpha))
                painter.setBrush(QBrush(grad))
                painter.setPen(QPen(QColor(215, 232, 248, int(chunk.alpha * 0.7)), 0.6))
                painter.drawEllipse(
                    QPointF(chunk.x, chunk.y),
                    chunk.radius,
                    chunk.radius
                )
            else:
                color = QColor(255, 255, 255, chunk.alpha)
                painter.setBrush(QBrush(color))
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(
                    QPointF(chunk.x, chunk.y),
                    chunk.radius,
                    chunk.radius
                )

        # 4. Draw Falling Ice Particles
        for flake in self._particles:
            if flake.y >= ground_y:
                continue
            color = QColor(245, 250, 255, flake.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(flake.x, flake.y),
                flake.radius,
                flake.radius
            )

        # 5. Draw Plowed Snow Spray Particles
        for spray in self._spray_particles:
            if spray.y >= ground_y:
                continue
            color = QColor(255, 255, 255, spray.alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(
                QPointF(spray.x, spray.y),
                spray.radius,
                spray.radius
            )

        painter.end()
