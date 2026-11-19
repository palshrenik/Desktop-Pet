"""Movement Controller for Desktop Pet.
Manages position, velocities, roaming behavior, screen boundaries,
gravity/falling physics, and idle/sleep timeouts.
"""

from __future__ import annotations

import random
from typing import Optional, Tuple
from PySide6.QtCore import QObject, QTimer, Signal


class RoamMode:
    FLOOR = "floor"    # Confined to bottom of screen / taskbar
    SCREEN = "screen"  # Roams freely across screen area


class MovementController(QObject):
    """
    Simulates smooth physical movement, autonomous roaming AI,
    gravity drops, edge avoidance, and state transitions.
    """

    position_changed = Signal(int, int)       # (new_x, new_y)
    facing_changed = Signal(bool)             # (facing_right)
    state_requested = Signal(str)             # (animation_state)

    def __init__(
        self,
        pet_width: int = 140,
        pet_height: int = 100,
        work_area: Tuple[int, int, int, int] = (0, 0, 1920, 1080)
    ) -> None:
        super().__init__()
        self.pet_width = pet_width
        self.pet_height = pet_height
        self._work_area = work_area

        # Coordinates & physics: center horizontally above the taskbar
        self._x: float = float(work_area[0] + max(0, (work_area[2] - pet_width) // 2))
        self._y: float = float(self.floor_y)
        self._vx: float = 0.0
        self._vy: float = 0.0
        self._target_x: float = self._x
        self._target_y: float = self._y

        # Settings
        self._base_speed: float = 2.5
        self._roaming_enabled: bool = True
        self._roam_mode: str = RoamMode.FLOOR
        self._idle_sleep_timeout_sec: float = 25.0

        # State tracking
        self._is_dragging: bool = False
        self._is_falling: bool = False
        self._is_paused: bool = False
        self._is_sleeping: bool = False
        self._facing_right: bool = True

        # Roaming AI timers
        self._action_timer: float = 0.0
        self._idle_time_accumulated: float = 0.0

        # Physics tick timer (60 FPS = ~16ms)
        self._tick_interval_ms = 16
        self._timer = QTimer(self)
        self._timer.setInterval(self._tick_interval_ms)
        self._timer.timeout.connect(self._physics_step)
        self._timer.start()

    @property
    def floor_y(self) -> int:
        """Y coordinate for resting along the bottom boundary (above taskbar)."""
        wx, wy, ww, wh = self._work_area
        return wy + wh - self.pet_height

    @property
    def x(self) -> int:
        return int(round(self._x))

    @property
    def y(self) -> int:
        return int(round(self._y))

    @property
    def is_roaming_enabled(self) -> bool:
        return self._roaming_enabled

    def update_work_area(self, work_area: Tuple[int, int, int, int]) -> None:
        """Update desktop bounds (e.g. on resolution or monitor change)."""
        self._work_area = work_area
        if self._roam_mode == RoamMode.FLOOR and not self._is_dragging:
            self._target_y = float(self.floor_y)
            self._y = float(self.floor_y)
            self.position_changed.emit(self.x, self.y)

    def update_dimensions(self, width: int, height: int) -> None:
        """Update pet dimensions when scaled."""
        self.pet_width = width
        self.pet_height = height
        if self._roam_mode == RoamMode.FLOOR and not self._is_dragging and not self._is_falling:
            self._y = float(self.floor_y)
            self._target_y = self._y
            self.position_changed.emit(self.x, self.y)

    def set_speed(self, speed: float) -> None:
        """Update base movement speed."""
        self._base_speed = max(0.5, min(10.0, speed))

    def set_roam_mode(self, mode: str) -> None:
        """Set roam mode ('floor' or 'screen')."""
        self._roam_mode = mode
        if mode == RoamMode.FLOOR and not self._is_dragging:
            self.start_falling()

    def set_roaming_enabled(self, enabled: bool) -> None:
        """Enable or disable autonomous roaming."""
        self._roaming_enabled = enabled
        if not enabled:
            self._vx = 0.0
            self._vy = 0.0
            self.state_requested.emit("idle")
        else:
            self.wake_up()

    def set_position(self, x: int, y: int) -> None:
        """Instantly set position without physics."""
        self._x = float(x)
        self._y = float(y)
        self._target_x = self._x
        self._target_y = self._y
        self._vx = 0.0
        self._vy = 0.0
        self.position_changed.emit(self.x, self.y)

    def start_dragging(self) -> None:
        """Called when user starts mouse-dragging the pet."""
        self._is_dragging = True
        self._is_falling = False
        self._is_sleeping = False
        self._idle_time_accumulated = 0.0
        self._vx = 0.0
        self._vy = 0.0
        self.state_requested.emit("drag")

    def update_drag_position(self, new_x: int, new_y: int) -> None:
        """Update coordinates during user drag."""
        if not self._is_dragging:
            return
        # Smoothly track cursor
        self._x = float(new_x)
        self._y = float(new_y)
        self._target_x = self._x
        self._target_y = self._y
        self.position_changed.emit(self.x, self.y)

    def end_dragging(self) -> None:
        """Called when user releases mouse drag."""
        self._is_dragging = False
        # If pet is in the air above floor, start falling with gravity
        if self._y < self.floor_y - 2:
            self.start_falling()
        else:
            self._y = float(self.floor_y)
            self._is_falling = False
            self.state_requested.emit("idle")
            self._schedule_next_action(0.8)

    def start_falling(self) -> None:
        """Initiate gravity drop toward the floor."""
        self._is_falling = True
        self._vy = 0.0
        self._vx = 0.0
        self.state_requested.emit("drag")

    def wake_up(self) -> None:
        """Wake up from sleeping state or idle."""
        self._is_sleeping = False
        self._idle_time_accumulated = 0.0
        self.state_requested.emit("idle")
        self._schedule_next_action(0.5)

    def _schedule_next_action(self, delay_sec: float) -> None:
        """Set wait time before next AI action."""
        self._action_timer = delay_sec

    def _pick_new_action(self) -> None:
        """Autonomous roaming behavior: plows continuously from one end of the screen to the other."""
        if not self._roaming_enabled or self._is_dragging or self._is_falling:
            return

        wx, wy, ww, wh = self._work_area
        min_x = float(wx + 2)
        max_x = float(wx + ww - self.pet_width - 2)

        if self._roam_mode == RoamMode.FLOOR:
            # Full end-to-end snow plowing sweep
            if self._x >= max_x - 15:
                self._facing_right = False
                self._target_x = min_x
            elif self._x <= min_x + 15:
                self._facing_right = True
                self._target_x = max_x
            else:
                # Continue toward current target end
                self._target_x = max_x if self._facing_right else min_x

            self.facing_changed.emit(self._facing_right)
            self._target_y = float(self.floor_y)
            self._y = float(self.floor_y)

            # Smooth plowing speed
            speed = self._base_speed * random.uniform(0.95, 1.15)
            self._vx = speed if self._facing_right else -speed
            self._vy = 0.0

            self.state_requested.emit("walk")
            dist = abs(self._target_x - self._x)
            self._action_timer = (dist / max(0.1, abs(self._vx))) * (self._tick_interval_ms / 1000.0) + 1.0

        else:
            # Screen roaming mode
            action_choice = random.random()
            if action_choice < 0.7:
                target_x = random.uniform(min_x, max_x)
                self._target_x = target_x
                new_facing_right = (self._target_x > self._x)
                if new_facing_right != self._facing_right:
                    self._facing_right = new_facing_right
                    self.facing_changed.emit(self._facing_right)
                min_y = wy + 40
                max_y = self.floor_y
                self._target_y = random.uniform(min_y, max_y)
                speed_variation = self._base_speed * random.uniform(0.8, 1.25)
                dx = self._target_x - self._x
                dist = abs(dx)
                self._vx = speed_variation if self._facing_right else -speed_variation
                dy = self._target_y - self._y
                self._vy = (dy / max(1.0, dist)) * abs(self._vx) if dist > 0 else 0.0
                self.state_requested.emit("walk")
                self._action_timer = (dist / max(0.1, abs(self._vx))) * (self._tick_interval_ms / 1000.0) + 1.0
            else:
                self._vx = 0.0
                self._vy = 0.0
                self.state_requested.emit("idle")
                self._action_timer = random.uniform(1.5, 3.5)
            self._action_timer = pause_time

    def _physics_step(self) -> None:
        """Main update loop executed at ~60 FPS."""
        dt = self._tick_interval_ms / 1000.0

        if self._is_dragging:
            return

        wx, wy, ww, wh = self._work_area
        min_x = float(wx)
        max_x = float(wx + ww - self.pet_width)
        floor = float(self.floor_y)

        # 1. Falling Physics
        if self._is_falling:
            gravity = 1400.0  # px/sec^2
            self._vy += gravity * dt
            self._y += self._vy * dt

            if self._y >= floor:
                self._y = floor
                # Bounce
                if self._vy > 250.0:
                    self._vy = -self._vy * 0.35  # soft rubber bounce
                else:
                    self._vy = 0.0
                    self._is_falling = False
                    self.state_requested.emit("idle")
                    self._schedule_next_action(1.0)

            self.position_changed.emit(self.x, self.y)
            return

        # 2. Sleeping check
        if self._is_sleeping:
            # Remains in sleep state
            return

        # 3. Roaming AI timer
        if self._roaming_enabled:
            self._action_timer -= dt
            if self._action_timer <= 0:
                self._pick_new_action()

        # 4. Movement execution
        if self._vx != 0.0 or self._vy != 0.0:
            self._idle_time_accumulated = 0.0
            self._x += self._vx

            if self._roam_mode == RoamMode.SCREEN:
                self._y += self._vy
            else:
                self._y = floor

            # Edge boundaries check
            if self._x <= min_x:
                self._x = min_x
                self._vx = 0.0
                self._facing_right = True
                self.facing_changed.emit(True)
                self.state_requested.emit("idle")
                self._schedule_next_action(random.uniform(0.8, 1.4))

            elif self._x >= max_x:
                self._x = max_x
                self._vx = 0.0
                self._facing_right = False
                self.facing_changed.emit(False)
                self.state_requested.emit("idle")
                self._schedule_next_action(random.uniform(0.8, 1.4))

            # Target arrival check
            elif abs(self._x - self._target_x) < abs(self._vx) * 1.5:
                self._x = self._target_x
                self._vx = 0.0
                self._vy = 0.0
                if self._roam_mode == RoamMode.FLOOR:
                    self._facing_right = not self._facing_right
                    self.facing_changed.emit(self._facing_right)
                self.state_requested.emit("idle")
                self._schedule_next_action(random.uniform(0.8, 1.4))

            self.position_changed.emit(self.x, self.y)

        else:
            # Idle accumulation for sleep
            self._idle_time_accumulated += dt
            if (
                self._roaming_enabled
                and not self._is_sleeping
                and self._idle_time_accumulated >= self._idle_sleep_timeout_sec
            ):
                self._is_sleeping = True
                self.state_requested.emit("sleep")
