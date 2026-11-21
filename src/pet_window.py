"""Main Frameless Transparent Pet Window.
Integrates rendering, animation, movement, and interaction for the desktop pet.
"""

from __future__ import annotations

from typing import Optional
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QPaintEvent, QPainter
from PySide6.QtWidgets import QWidget

from .animation_controller import AnimationController
from .interaction_handler import InteractionHandler
from .movement_controller import MovementController
from .pet_renderer import PetRenderer
from .settings_manager import SettingsManager
from .windows_integration import WindowsIntegration


class PetWindow(QWidget):
    """
    Transparent, frameless, floating window representing the desktop pet.
    """

    def __init__(
        self,
        settings: SettingsManager,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.settings = settings

        # Configure window flags and attributes
        self._apply_window_flags()
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

        # Core subsystems
        vtype = str(self.settings.get("vehicle_type", "bulldozer"))
        self.renderer = PetRenderer(vehicle_type=vtype)
        self.animation = AnimationController(self.renderer.get_frame_count)
        work_area = WindowsIntegration.get_desktop_work_area()
        self.movement = MovementController(
            pet_width=self.renderer.get_bounding_size(self.current_scale).width(),
            pet_height=self.renderer.get_bounding_size(self.current_scale).height(),
            work_area=work_area
        )
        self.interaction = InteractionHandler(self)

        # Apply settings
        self._apply_settings_to_components()

        # Wire subsystem signals
        self._wire_signals()

        # Initial positioning
        self._set_initial_position(work_area)

    @property
    def current_scale(self) -> float:
        return float(self.settings.get("pet_scale", 1.0))

    def _apply_window_flags(self) -> None:
        """Apply Qt window flags based on settings."""
        flags = Qt.FramelessWindowHint | Qt.Tool | Qt.NoDropShadowWindowHint
        if self.settings.get("always_on_top", False):
            flags |= Qt.WindowStaysOnTopHint

        self.setWindowFlags(flags)

    def _wire_signals(self) -> None:
        """Connect all signals between controllers."""
        # Animation updates trigger repaints
        self.animation.frame_changed.connect(lambda *_: self.update())

        # Movement updates trigger window movement
        self.movement.position_changed.connect(self._on_movement_position_changed)
        self.movement.facing_changed.connect(self.animation.set_facing_right)
        self.movement.state_requested.connect(self.animation.set_state)

        # Settings changes
        self.settings.setting_changed.connect(self._on_setting_changed)

    def _apply_settings_to_components(self) -> None:
        """Propagate current settings values to movement & renderer."""
        scale = self.current_scale
        size = self.renderer.get_bounding_size(scale)
        self.resize(size)
        self.movement.update_dimensions(size.width(), size.height())

        speed = float(self.settings.get("movement_speed", 2.5))
        self.movement.set_speed(speed)
        self.animation.set_walk_speed_multiplier(speed)

        roam_mode = str(self.settings.get("roam_mode", "floor"))
        self.movement.set_roam_mode(roam_mode)

        roam_enabled = bool(self.settings.get("roaming_enabled", True))
        self.movement.set_roaming_enabled(roam_enabled)

    def _set_initial_position(self, work_area: tuple) -> None:
        """Position the pet initially along the bottom of the work area."""
        size = self.renderer.get_bounding_size(self.current_scale)
        saved_x = self.settings.get("pet_x", -1)
        saved_y = self.settings.get("pet_y", -1)

        wx, wy, ww, wh = work_area
        max_x = wx + ww - size.width()
        max_y = wy + wh - size.height()

        if saved_x >= wx and saved_y >= wy and saved_x <= max_x and saved_y <= max_y:
            init_x = saved_x
            init_y = saved_y
        else:
            # Default: center horizontally directly resting above the taskbar
            init_x = wx + (ww - size.width()) // 2
            init_y = max_y

        self.move(init_x, init_y)
        self.movement.set_position(init_x, init_y)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Windows-specific tool window configuration
        if WindowsIntegration.is_windows():
            hwnd = int(self.winId())
            WindowsIntegration.configure_pet_window(hwnd)
            if not self.settings.get("always_on_top", False):
                self.lower()
                WindowsIntegration.send_to_desktop_level(hwnd)

    def _on_movement_position_changed(self, x: int, y: int) -> None:
        """Slot called when movement physics updates position."""
        self.move(x, y)
        self.update()

    def _on_setting_changed(self, key: str, value: object) -> None:
        """Handle live setting updates."""
        if key == "always_on_top":
            was_visible = self.isVisible()
            self._apply_window_flags()
            if was_visible:
                self.show()

        elif key == "pet_scale":
            size = self.renderer.get_bounding_size(float(value))
            self.resize(size)
            self.movement.update_dimensions(size.width(), size.height())
            self.update()

        elif key == "movement_speed":
            speed = float(value)
            self.movement.set_speed(speed)
            self.animation.set_walk_speed_multiplier(speed)

        elif key == "roaming_enabled":
            self.movement.set_roaming_enabled(bool(value))

        elif key == "roam_mode":
            self.movement.set_roam_mode(str(value))

        elif key == "vehicle_type":
            self.renderer.set_vehicle(str(value))
            self.update()

    def reset_position(self) -> None:
        """Reset pet back to center floor."""
        work_area = WindowsIntegration.get_desktop_work_area()
        self.movement.update_work_area(work_area)
        size = self.renderer.get_bounding_size(self.current_scale)
        wx, wy, ww, wh = work_area
        center_x = wx + (ww - size.width()) // 2
        floor_y = wy + wh - size.height()
        self.movement.set_position(center_x, floor_y)
        self.movement.wake_up()

    # --- Mouse Event Forwarding ---

    def mousePressEvent(self, event) -> None:
        if not self.interaction.handle_mouse_press(event):
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if not self.interaction.handle_mouse_move(event):
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if not self.interaction.handle_mouse_release(event):
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event) -> None:
        self.interaction.show_context_menu(event.globalPos())

    def paintEvent(self, event: QPaintEvent) -> None:
        """Render the pet sprite."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        pixmap = self.renderer.get_pixmap(
            state=self.animation.current_state,
            frame_idx=self.animation.current_frame,
            facing_right=self.animation.is_facing_right,
            scale=self.current_scale
        )

        if not pixmap.isNull():
            # Center pixmap in window rectangle
            px = (self.width() - pixmap.width()) // 2
            py = (self.height() - pixmap.height()) // 2
            painter.drawPixmap(px, py, pixmap)

        painter.end()
