"""Interaction Handler for Desktop Pet.
Handles mouse clicks, drag & drop, cursor changes, and context menu.
"""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING
from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QCursor, QMouseEvent
from PySide6.QtWidgets import QMenu, QWidget

from .pet_renderer import VEHICLES
from .windows_integration import WindowsIntegration

if TYPE_CHECKING:
    from .pet_window import PetWindow


class InteractionHandler(QObject):
    """
    Translates user mouse inputs into pet actions:
    clicking, dragging, dropping, and context menu actions.
    """

    # Signals for coordinating with App and UI
    open_settings_requested = Signal()
    toggle_roaming_requested = Signal()
    toggle_snow_requested = Signal()
    reset_position_requested = Signal()
    hide_pet_requested = Signal()
    change_vehicle_requested = Signal(str)
    exit_requested = Signal()

    def __init__(self, pet_window: "PetWindow") -> None:
        super().__init__()
        self.window = pet_window

        self._drag_active: bool = False
        self._press_pos: Optional[QPoint] = None
        self._window_press_pos: Optional[QPoint] = None
        self._drag_threshold: int = 5

    def handle_mouse_press(self, event: QMouseEvent) -> bool:
        """Handle mouse button down."""
        if event.button() == Qt.LeftButton:
            self._press_pos = event.globalPosition().toPoint()
            self._window_press_pos = self.window.pos()
            self._drag_active = False
            return True
        return False

    def handle_mouse_move(self, event: QMouseEvent) -> bool:
        """Handle mouse drag tracking."""
        if event.buttons() & Qt.LeftButton and self._press_pos is not None:
            current_pos = event.globalPosition().toPoint()
            delta = current_pos - self._press_pos

            if not self._drag_active:
                if delta.manhattanLength() > self._drag_threshold:
                    self._drag_active = True
                    self.window.setCursor(Qt.ClosedHandCursor)
                    self.window.movement.start_dragging()

            if self._drag_active and self._window_press_pos is not None:
                new_x = self._window_press_pos.x() + delta.x()
                new_y = self._window_press_pos.y() + delta.y()
                self.window.movement.update_drag_position(new_x, new_y)
                return True
        return False

    def handle_mouse_release(self, event: QMouseEvent) -> bool:
        """Handle mouse release."""
        if event.button() == Qt.LeftButton:
            self.window.setCursor(Qt.ArrowCursor)

            if self._drag_active:
                self._drag_active = False
                self.window.movement.end_dragging()
            else:
                # Left click interaction!
                self._on_pet_clicked()

            self._press_pos = None
            self._window_press_pos = None
            return True
        return False

    def _on_pet_clicked(self) -> None:
        """User clicked the pet without dragging."""
        self.window.animation.play_interaction()
        self.window.movement.wake_up()

        if self.window.settings.get("sound_enabled", True):
            vtype = self.window.settings.get("vehicle_type", "bulldozer")
            WindowsIntegration.play_vehicle_sound(vtype)

    def show_context_menu(self, global_pos: QPoint) -> None:
        """Build and display the right-click context menu."""
        menu = QMenu(self.window)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2b2d30;
                color: #e6e6e6;
                border: 1px solid #4a4d52;
                border-radius: 8px;
                padding: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 24px 6px 12px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #3e434c;
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #3e434c;
                margin: 4px 6px;
            }
        """)

        # 1. Pet Title Header
        current_v = self.window.settings.get("vehicle_type", "bulldozer")
        v_info = VEHICLES.get(current_v, VEHICLES["bulldozer"])
        pet_title = menu.addAction(f"{v_info['icon']} {v_info['name']} Pet")
        pet_title.setEnabled(False)
        menu.addSeparator()

        interact_action = menu.addAction("✨ Pet / Cheer")
        interact_action.triggered.connect(self._on_pet_clicked)

        # 2. Vehicle Selector Submenu
        veh_menu = menu.addMenu("🚗 Change Vehicle")
        for v_id, info in VEHICLES.items():
            act = veh_menu.addAction(f"{info['icon']} {info['name']}")
            act.setCheckable(True)
            act.setChecked(current_v == v_id)
            act.triggered.connect(lambda chk=False, vid=v_id: self.change_vehicle_requested.emit(vid))

        menu.addSeparator()

        # 3. Roaming Toggle
        is_roaming = self.window.movement.is_roaming_enabled
        roam_text = "⏸ Pause Roaming" if is_roaming else "▶ Resume Roaming"
        roam_action = menu.addAction(roam_text)
        roam_action.triggered.connect(self.toggle_roaming_requested.emit)

        # 4. Snowfall Toggle
        snow_on = self.window.settings.get("snow_enabled", False)
        snow_text = "❄ Turn Off Snow" if snow_on else "❄ Turn On Snow"
        snow_action = menu.addAction(snow_text)
        snow_action.triggered.connect(self.toggle_snow_requested.emit)

        menu.addSeparator()

        # 5. Reset Position
        reset_action = menu.addAction("🔄 Reset Position")
        reset_action.triggered.connect(self.reset_position_requested.emit)

        # 6. Settings
        settings_action = menu.addAction("⚙ Settings...")
        settings_action.triggered.connect(self.open_settings_requested.emit)

        # 7. Hide Pet
        hide_action = menu.addAction("👁 Hide Pet")
        hide_action.triggered.connect(self.hide_pet_requested.emit)

        menu.addSeparator()

        # 8. Shutdown Option
        exit_action = menu.addAction("🛑 Shutdown Desktop Pet")
        exit_action.triggered.connect(self.exit_requested.emit)

        menu.exec(global_pos)
