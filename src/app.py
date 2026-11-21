"""Desktop Pet Application Coordinator.
Integrates all subsystems into a cohesive, production-ready desktop experience.
"""

from __future__ import annotations

import sys
import time
from typing import Optional
from PySide6.QtCore import QObject, QTimer, Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from .pet_renderer import VEHICLES
from .pet_window import PetWindow
from .settings_dialog import SettingsDialog
from .settings_manager import SettingsManager
from .snow_system import SnowOverlayWindow
from .system_tray import SystemTray
from .windows_integration import WindowsIntegration


class DesktopPetApp(QObject):
    """Main application controller managing lifecycles and component coordination."""

    def __init__(self, q_app: QApplication) -> None:
        super().__init__()
        self.q_app = q_app
        # Ensure application doesn't quit when pet window is hidden
        self.q_app.setQuitOnLastWindowClosed(False)

        # 1. Settings
        self.settings = SettingsManager()

        # 2. Snow overlay
        self.snow_overlay = SnowOverlayWindow(self.settings)
        if self.settings.get("snow_enabled", False):
            self.snow_overlay.set_intensity(int(self.settings.get("snow_intensity", 100)))
            self.snow_overlay.set_active(True)

        # 3. Main Pet Window
        self.pet_window = PetWindow(self.settings)

        # 4. System Tray Icon
        self.system_tray = SystemTray(self.settings)
        self.system_tray.show()

        # 5. Settings Dialog (lazy)
        self._settings_dialog: Optional[SettingsDialog] = None

        # 6. Wire signals across components
        self._connect_signals()

        # 7. Listen for screen / display resolution changes
        self._setup_screen_listeners()

        # 8. Continuous laptop lid open & power resume watchdog
        self._last_heartbeat = time.monotonic()
        self._power_watchdog = QTimer(self)
        self._power_watchdog.setInterval(2000)  # Check every 2 seconds
        self._power_watchdog.timeout.connect(self._check_power_and_lid_state)
        self._power_watchdog.start()

        # 9. Ensure autostart is registered if enabled in settings
        if self.settings.get("start_with_windows", True):
            WindowsIntegration.set_start_with_windows(True)

        # Show pet initially
        self.pet_window.show()

    def _check_power_and_lid_state(self) -> None:
        """
        Detects laptop lid open, system wake from sleep, or display wakeups.
        When a laptop lid is closed and reopened, or machine resumes from suspend,
        a real time gap > 3.5s occurs, immediately triggering our wake/desktop re-attach!
        """
        now = time.monotonic()
        gap = now - self._last_heartbeat
        self._last_heartbeat = now

        if gap > 3.5:
            # Laptop lid was reopened or system woke from sleep!
            self._on_system_wake_or_lid_opened()
        else:
            # Re-verify window visibility and desktop-level placement
            if self.pet_window.isVisible() and WindowsIntegration.is_windows():
                if not self.settings.get("always_on_top", False):
                    pet_hwnd = int(self.pet_window.winId())
                    WindowsIntegration.send_to_desktop_level(pet_hwnd)

    def _on_system_wake_or_lid_opened(self) -> None:
        """Handle laptop lid opening or system resume from sleep."""
        print("[DesktopPet] Laptop opened or system resumed from sleep. Restoring desktop pet...")
        work_area = WindowsIntegration.get_desktop_work_area()
        self.pet_window.movement.update_work_area(work_area)

        # Ensure pet is visible, at desktop level, and awake
        self.pet_window.show()
        self.pet_window.movement.wake_up()

        if WindowsIntegration.is_windows():
            pet_hwnd = int(self.pet_window.winId())
            WindowsIntegration.send_to_desktop_level(pet_hwnd)
            if self.snow_overlay.isVisible():
                snow_hwnd = int(self.snow_overlay.winId())
                WindowsIntegration.send_to_desktop_level(snow_hwnd)

        if self.snow_overlay.isVisible():
            self.snow_overlay._update_geometry()
            self.snow_overlay._update_window_ledges()

    def _connect_signals(self) -> None:
        # Settings change reactions for snow
        self.settings.setting_changed.connect(self._on_setting_changed)

        # Context menu & Tray actions
        self.pet_window.interaction.open_settings_requested.connect(self.open_settings)
        self.pet_window.interaction.toggle_roaming_requested.connect(self.toggle_roaming)
        self.pet_window.interaction.toggle_snow_requested.connect(self.toggle_snow)
        self.pet_window.interaction.reset_position_requested.connect(self.reset_position)
        self.pet_window.interaction.hide_pet_requested.connect(self.hide_pet)
        self.pet_window.interaction.change_vehicle_requested.connect(self.change_vehicle)
        self.pet_window.interaction.exit_requested.connect(self.exit_app)

        self.system_tray.show_pet_requested.connect(self.show_pet)
        self.system_tray.hide_pet_requested.connect(self.hide_pet)
        self.system_tray.toggle_roaming_requested.connect(self.toggle_roaming)
        self.system_tray.toggle_snow_requested.connect(self.toggle_snow)
        self.system_tray.open_settings_requested.connect(self.open_settings)
        self.system_tray.reset_position_requested.connect(self.reset_position)
        self.system_tray.change_vehicle_requested.connect(self.change_vehicle)
        self.system_tray.exit_requested.connect(self.exit_app)

        # Wire pet movement to snowfall snow-plow interaction
        self.pet_window.movement.position_changed.connect(self._on_pet_moved)

    def _on_pet_moved(self, x: int, y: int) -> None:
        """Forward pet position to snow overlay to physically plow accumulated snow."""
        if self.snow_overlay.isVisible():
            # Only the bulldozer collects/plows snow! Other vehicles drive over snow without collecting it.
            if self.settings.get("vehicle_type", "bulldozer") == "bulldozer":
                pet_w = self.pet_window.width()
                pet_h = self.pet_window.height()
                facing_right = self.pet_window.animation.is_facing_right
                self.snow_overlay.plow_snow(x, y, pet_w, pet_h, facing_right)

    def _setup_screen_listeners(self) -> None:
        """Handle multi-monitor geometry changes or taskbar relocation."""
        primary_screen = QGuiApplication.primaryScreen()
        if primary_screen:
            primary_screen.geometryChanged.connect(self._on_screen_changed)
            primary_screen.availableGeometryChanged.connect(self._on_screen_changed)

    def _on_screen_changed(self) -> None:
        """Update work areas when desktop screen geometry changes."""
        work_area = WindowsIntegration.get_desktop_work_area()
        self.pet_window.movement.update_work_area(work_area)
        if self.snow_overlay.isVisible():
            self.snow_overlay._update_geometry()

    def _on_setting_changed(self, key: str, value: object) -> None:
        """Synchronize application-level settings."""
        if key == "snow_enabled":
            self.snow_overlay.set_active(bool(value))
        elif key == "snow_intensity":
            self.snow_overlay.set_intensity(int(value))
        elif key == "always_on_top":
            if self.snow_overlay.isVisible():
                self.snow_overlay.apply_window_flags()
                self.snow_overlay.show()
        elif key == "vehicle_type":
            if str(value) != "bulldozer":
                self.snow_overlay.reset_plowed_mound()

    def toggle_roaming(self) -> None:
        """Invert roaming state and persist."""
        current = bool(self.settings.get("roaming_enabled", True))
        self.settings.set("roaming_enabled", not current)

    def toggle_snow(self) -> None:
        """Invert snow state and persist."""
        current = bool(self.settings.get("snow_enabled", False))
        self.settings.set("snow_enabled", not current)

    def reset_position(self) -> None:
        """Reset pet back to screen center bottom."""
        self.pet_window.reset_position()
        if not self.pet_window.isVisible():
            self.pet_window.show()

    def show_pet(self) -> None:
        """Reveal and wake up pet window."""
        self.pet_window.show()
        self.pet_window.movement.wake_up()

    def hide_pet(self) -> None:
        """Hide pet window into system tray."""
        self.pet_window.hide()
        self.system_tray.show_message(
            "Desktop Pet Hidden",
            "Pet is resting in the system tray. Click the tray icon to bring it back!"
        )

    def change_vehicle(self, vehicle_type: str) -> None:
        """Switch active vehicle model and persist setting."""
        self.settings.set("vehicle_type", vehicle_type)
        if vehicle_type != "bulldozer":
            self.snow_overlay.reset_plowed_mound()
        vinfo = VEHICLES.get(vehicle_type, VEHICLES["bulldozer"])
        self.system_tray.show_message(
            "Vehicle Changed",
            f"Active vehicle switched to {vinfo['name']} {vinfo['icon']}!"
        )

    def open_settings(self) -> None:
        """Open or raise settings dialog."""
        if self._settings_dialog is None:
            self._settings_dialog = SettingsDialog(self.settings)
            self._settings_dialog.reset_position_clicked.connect(self.reset_position)
            self._settings_dialog.shutdown_requested.connect(self.exit_app)

        self._settings_dialog._load_values()
        self._settings_dialog.show()
        self._settings_dialog.raise_()
        self._settings_dialog.activateWindow()

    def exit_app(self) -> None:
        """Save coordinates and terminate cleanly."""
        try:
            self.settings.set("pet_x", self.pet_window.x(), auto_save=False)
            self.settings.set("pet_y", self.pet_window.y(), auto_save=True)
        except Exception:
            pass

        self.snow_overlay.set_active(False)
        self.system_tray.hide()
        self.pet_window.close()
        self.q_app.quit()
