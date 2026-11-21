"""System Tray integration for Desktop Pet.
Provides quick taskbar tray menu, status toggles, and background persistence.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from .pet_renderer import VEHICLES
from .settings_manager import SettingsManager
from .windows_integration import WindowsIntegration


class SystemTray(QObject):
    """Manages the Windows notification area (system tray) icon and menu."""

    show_pet_requested = Signal()
    hide_pet_requested = Signal()
    toggle_roaming_requested = Signal()
    toggle_snow_requested = Signal()
    open_settings_requested = Signal()
    reset_position_requested = Signal()
    change_vehicle_requested = Signal(str)
    exit_requested = Signal()

    def __init__(
        self,
        settings: SettingsManager,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.tray_icon = QSystemTrayIcon(parent)
        self.vehicle_actions: dict[str, QAction] = {}

        self._init_icon()
        self._build_menu()

        # Connect setting changes to update menu check states
        self.settings.setting_changed.connect(self._on_setting_changed)

        self._update_tooltip()
        self.tray_icon.activated.connect(self._on_tray_activated)

    def _update_tooltip(self) -> None:
        vtype = self.settings.get("vehicle_type", "bulldozer")
        vinfo = VEHICLES.get(vtype, VEHICLES["bulldozer"])
        self.tray_icon.setToolTip(f"{vinfo['icon']} Desktop Pet — {vinfo['name']}")

    def _init_icon(self) -> None:
        """Load tray icon from assets or create fallback icon."""
        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            assets_dir = Path(sys._MEIPASS) / "assets" / "icons"
        else:
            assets_dir = Path(__file__).resolve().parent.parent / "assets" / "icons"

        ico_file = assets_dir / "app_icon.ico"
        png_file = assets_dir / "app_icon.png"

        if ico_file.exists():
            icon = QIcon(str(ico_file))
        elif png_file.exists():
            icon = QIcon(str(png_file))
        else:
            # Fallback 16x16 yellow icon
            pm = QPixmap(16, 16)
            pm.fill(QColor(252, 196, 25))
            icon = QIcon(pm)

        self.tray_icon.setIcon(icon)

    def _build_menu(self) -> None:
        """Construct the context menu for the system tray icon."""
        self.menu = QMenu()
        self.menu.setStyleSheet("""
            QMenu {
                background-color: #24272c;
                color: #e2e8f0;
                border: 1px solid #4a5568;
                border-radius: 6px;
                padding: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 24px 6px 12px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #3b4252;
                color: #ffd166;
            }
            QMenu::separator {
                height: 1px;
                background-color: #4a5568;
                margin: 4px 6px;
            }
        """)

        # Title
        title_action = self.menu.addAction("🚜 Desktop Pet")
        title_action.setEnabled(False)
        self.menu.addSeparator()

        # Visibility actions
        self.action_show = self.menu.addAction("👁 Show Pet")
        self.action_show.triggered.connect(self.show_pet_requested.emit)

        self.action_hide = self.menu.addAction("🙈 Hide Pet")
        self.action_hide.triggered.connect(self.hide_pet_requested.emit)

        self.menu.addSeparator()

        # Vehicle Selector Submenu
        self.vehicle_menu = self.menu.addMenu("🚗 Vehicle")
        current_v = self.settings.get("vehicle_type", "bulldozer")
        self.vehicle_actions.clear()
        for v_id, v_info in VEHICLES.items():
            act = self.vehicle_menu.addAction(f"{v_info['icon']} {v_info['name']}")
            act.setCheckable(True)
            act.setChecked(current_v == v_id)
            act.triggered.connect(lambda chk=False, vid=v_id: self.change_vehicle_requested.emit(vid))
            self.vehicle_actions[v_id] = act

        self.menu.addSeparator()

        # Roaming toggle action
        self.action_roam = self.menu.addAction("Enable Roaming")
        self.action_roam.setCheckable(True)
        self.action_roam.setChecked(bool(self.settings.get("roaming_enabled", True)))
        self.action_roam.toggled.connect(lambda chk: self.toggle_roaming_requested.emit())

        # Snowfall toggle action
        self.action_snow = self.menu.addAction("Falling Snow")
        self.action_snow.setCheckable(True)
        self.action_snow.setChecked(bool(self.settings.get("snow_enabled", False)))
        self.action_snow.toggled.connect(lambda chk: self.toggle_snow_requested.emit())

        # Start with Windows (Autostart on boot / lid open)
        self.action_autostart = self.menu.addAction("🚀 Start with Windows")
        self.action_autostart.setCheckable(True)
        self.action_autostart.setChecked(bool(self.settings.get("start_with_windows", True)))
        self.action_autostart.toggled.connect(self._on_toggle_autostart)

        self.menu.addSeparator()

        # Reset Position
        self.action_reset = self.menu.addAction("🔄 Reset Position")
        self.action_reset.triggered.connect(self.reset_position_requested.emit)

        # Settings
        self.action_settings = self.menu.addAction("⚙ Settings...")
        self.action_settings.triggered.connect(self.open_settings_requested.emit)

        self.menu.addSeparator()

        # Shutdown Option
        self.action_exit = self.menu.addAction("🛑 Shutdown Desktop Pet")
        self.action_exit.triggered.connect(self.exit_requested.emit)

        self.tray_icon.setContextMenu(self.menu)

    def _on_toggle_autostart(self, checked: bool) -> None:
        """Toggle Windows startup registry key and persist setting."""
        self.settings.set("start_with_windows", checked)
        WindowsIntegration.set_start_with_windows(checked)
        if checked:
            self.show_message("Auto-Start Enabled", "Desktop Pet will now start automatically whenever your laptop is opened or boots!")
        else:
            self.show_message("Auto-Start Disabled", "Desktop Pet will no longer start automatically on boot.")

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Left clicking tray icon toggles pet visibility."""
        if reason == QSystemTrayIcon.Trigger:
            self.show_pet_requested.emit()

    def _on_setting_changed(self, key: str, value: object) -> None:
        """Sync menu checks with live settings."""
        if key == "vehicle_type":
            target_v = str(value)
            for vid, act in self.vehicle_actions.items():
                act.blockSignals(True)
                act.setChecked(vid == target_v)
                act.blockSignals(False)
            self._update_tooltip()
        elif key == "roaming_enabled":
            self.action_roam.blockSignals(True)
            self.action_roam.setChecked(bool(value))
            self.action_roam.blockSignals(False)
        elif key == "snow_enabled":
            self.action_snow.blockSignals(True)
            self.action_snow.setChecked(bool(value))
            self.action_snow.blockSignals(False)
        elif key == "start_with_windows":
            self.action_autostart.blockSignals(True)
            self.action_autostart.setChecked(bool(value))
            self.action_autostart.blockSignals(False)

    def show(self) -> None:
        """Display the system tray icon."""
        self.tray_icon.show()

    def hide(self) -> None:
        """Remove the system tray icon."""
        self.tray_icon.hide()

    def show_message(self, title: str, message: str) -> None:
        """Display a Windows toast/balloon notification."""
        self.tray_icon.showMessage(
            title,
            message,
            QSystemTrayIcon.Information,
            3000
        )
