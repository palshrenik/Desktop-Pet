"""Animation Controller for Desktop Pet.
Manages animation states, frame progression, frame rates, and transitions.
Features butter-smooth 60 FPS synchronized tread animation with dynamic speed matching.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional
from PySide6.QtCore import QObject, QTimer, Signal


class AnimationState:
    IDLE = "idle"
    WALK = "walk"
    TURN = "turn"
    SLEEP = "sleep"
    DRAG = "drag"
    INTERACT = "interact"


# Frame durations in milliseconds for each state (tuned for ultra-smooth responsiveness)
STATE_FRAME_DURATIONS: Dict[str, int] = {
    AnimationState.IDLE: 180,
    AnimationState.WALK: 60,      # Butter-smooth 16.6 FPS tread rolling (no lagging!)
    AnimationState.TURN: 70,      # Snappy, natural turn
    AnimationState.SLEEP: 350,
    AnimationState.DRAG: 150,
    AnimationState.INTERACT: 90,
}


class AnimationController(QObject):
    """
    Controls animation timing, frame sequencing, and state transitions
    independent of movement logic.
    """

    frame_changed = Signal(str, int, bool)    # (state, frame_index, facing_right)
    state_changed = Signal(str, str)          # (old_state, new_state)

    def __init__(
        self,
        get_frame_count_cb: Optional[Callable[[str], int]] = None
    ) -> None:
        super().__init__()
        self._get_frame_count = get_frame_count_cb or (lambda s: 4)

        self._state: str = AnimationState.IDLE
        self._frame_index: int = 0
        self._facing_right: bool = True
        self._next_state_after_turn: Optional[str] = None
        self._interact_cycles: int = 0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)

        # Start initial animation timer
        self._update_timer_interval()
        self._timer.start()

    @property
    def current_state(self) -> str:
        return self._state

    @property
    def current_frame(self) -> int:
        return self._frame_index

    @property
    def is_facing_right(self) -> bool:
        return self._facing_right

    def set_walk_speed_multiplier(self, movement_speed: float) -> None:
        """
        Dynamically synchronize tread rolling speed with physical movement speed
        so the vehicle never feels like it is sliding or lagging.
        """
        clamped_speed = max(0.8, min(6.0, movement_speed))
        # At speed 2.5: 150 / 2.5 = 60ms. Higher speed = faster frame cycle.
        duration = max(35, min(95, int(150.0 / clamped_speed)))
        STATE_FRAME_DURATIONS[AnimationState.WALK] = duration
        if self._state == AnimationState.WALK:
            self._timer.setInterval(duration)

    def set_facing_right(self, facing_right: bool, trigger_turn: bool = True) -> None:
        """Update horizontal orientation. Can play turning transition if changing."""
        if self._facing_right == facing_right:
            return

        if trigger_turn and self._state not in (AnimationState.DRAG, AnimationState.SLEEP):
            old_state = self._state
            self._facing_right = facing_right
            self._next_state_after_turn = old_state
            self.set_state(AnimationState.TURN)
        else:
            self._facing_right = facing_right
            self.frame_changed.emit(self._state, self._frame_index, self._facing_right)

    def set_state(self, new_state: str) -> None:
        """Switch to a new animation state if valid."""
        if new_state not in STATE_FRAME_DURATIONS:
            return

        if self._state == new_state:
            return

        old_state = self._state
        self._state = new_state
        self._frame_index = 0
        if new_state == AnimationState.INTERACT:
            self._interact_cycles = 0

        self._update_timer_interval()
        self.state_changed.emit(old_state, new_state)
        self.frame_changed.emit(self._state, self._frame_index, self._facing_right)

    def _update_timer_interval(self) -> None:
        """Adjust tick timer interval for current state."""
        duration = STATE_FRAME_DURATIONS.get(self._state, 150)
        self._timer.setInterval(duration)

    def _on_tick(self) -> None:
        """Advance animation frame."""
        total_frames = max(1, self._get_frame_count(self._state))
        next_idx = self._frame_index + 1

        if next_idx >= total_frames:
            # End of animation sequence reached
            if self._state == AnimationState.TURN:
                # Turn animation complete: transition to next state
                target = self._next_state_after_turn or AnimationState.IDLE
                self._next_state_after_turn = None
                self.set_state(target)
                return

            elif self._state == AnimationState.INTERACT:
                self._interact_cycles += 1
                if self._interact_cycles >= 2:
                    # Completed 2 interaction cycles, return to idle
                    self.set_state(AnimationState.IDLE)
                    return
                else:
                    self._frame_index = 0
            else:
                self._frame_index = 0
        else:
            self._frame_index = next_idx

        self.frame_changed.emit(self._state, self._frame_index, self._facing_right)

    def play_interaction(self) -> None:
        """Trigger interactive animation reaction."""
        self.set_state(AnimationState.INTERACT)

    def pause(self) -> None:
        """Pause animation ticks."""
        self._timer.stop()

    def resume(self) -> None:
        """Resume animation ticks."""
        if not self._timer.isActive():
            self._timer.start()
