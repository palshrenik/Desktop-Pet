"""Settings Dialog for Desktop Pet.
Provides a clean, intuitive modern dialog to configure all pet behaviors.
"""

from __future__ import annotations

from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .pet_renderer import VEHICLES
from .settings_manager import SettingsManager
from .windows_integration import WindowsIntegration


class SettingsDialog(QDialog):
    """Configuration dialog for the Desktop Pet."""

    reset_position_clicked = Signal()
    shutdown_requested = Signal()

    def __init__(
        self,
        settings: SettingsManager,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Desktop Pet — Settings")
        self.setFixedSize(450, 620)
        self.setWindowFlags(
            Qt.Dialog
            | Qt.WindowTitleHint
            | Qt.WindowCloseButtonHint
            | Qt.WindowStaysOnTopHint
        )

        self._init_ui()
        self._load_values()
        self._apply_dark_theme()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(14)

        # Title Header
        header = QLabel("🚜 Desktop Pet Settings")
        header_font = QFont("Segoe UI", 14, QFont.Bold)
        header.setFont(header_font)
        header.setStyleSheet("color: #fcba03;")
        main_layout.addWidget(header)

        # --- Group 1: Pet Movement & Behavior ---
        group_pet = QGroupBox("Pet Behavior & Model")
        layout_pet = QVBoxLayout(group_pet)
        layout_pet.setSpacing(10)

        # Vehicle Selector
        h_vehicle = QHBoxLayout()
        lbl_vehicle = QLabel("Vehicle Model:")
        self.cmb_vehicle = QComboBox()
        for v_id, v_info in VEHICLES.items():
            self.cmb_vehicle.addItem(f"{v_info['icon']} {v_info['name']}", v_id)
        h_vehicle.addWidget(lbl_vehicle)
        h_vehicle.addWidget(self.cmb_vehicle)
        layout_pet.addLayout(h_vehicle)

        self.chk_roaming = QCheckBox("Enable Autonomous Roaming")
        layout_pet.addWidget(self.chk_roaming)

        # Roam Mode Combo
        h_roam_mode = QHBoxLayout()
        lbl_roam_mode = QLabel("Roam Boundary:")
        self.cmb_roam_mode = QComboBox()
        self.cmb_roam_mode.addItem("Floor / Taskbar Only", "floor")
        self.cmb_roam_mode.addItem("Full Desktop Area", "screen")
        h_roam_mode.addWidget(lbl_roam_mode)
        h_roam_mode.addWidget(self.cmb_roam_mode)
        layout_pet.addLayout(h_roam_mode)

        # Movement Speed Slider
        h_speed = QHBoxLayout()
        self.lbl_speed = QLabel("Speed: 2.5")
        self.slider_speed = QSlider(Qt.Horizontal)
        self.slider_speed.setRange(10, 60)  # 1.0 to 6.0
        self.slider_speed.setValue(25)
        self.slider_speed.valueChanged.connect(
            lambda v: self.lbl_speed.setText(f"Speed: {v / 10.0:.1f}")
        )
        h_speed.addWidget(self.lbl_speed)
        h_speed.addWidget(self.slider_speed)
        layout_pet.addLayout(h_speed)

        # Pet Scale / Size Slider
        h_scale = QHBoxLayout()
        self.lbl_scale = QLabel("Size: 46% (Small)")
        self.slider_scale = QSlider(Qt.Horizontal)
        self.slider_scale.setRange(20, 120)  # 20% (micro: 28x20px) to 120% (large)
        self.slider_scale.setValue(46)
        self.slider_scale.valueChanged.connect(self._update_scale_label)
        h_scale.addWidget(self.lbl_scale)
        h_scale.addWidget(self.slider_scale)
        layout_pet.addLayout(h_scale)

        main_layout.addWidget(group_pet)

        # --- Group 2: Snow Particle Effect ---
        group_snow = QGroupBox("Snowfall Effect")
        layout_snow = QVBoxLayout(group_snow)
        layout_snow.setSpacing(10)

        self.chk_snow = QCheckBox("Enable Falling Snow Overlay")
        layout_snow.addWidget(self.chk_snow)

        h_snow_int = QHBoxLayout()
        self.lbl_snow_int = QLabel("Intensity: 100")
        self.slider_snow_int = QSlider(Qt.Horizontal)
        self.slider_snow_int.setRange(30, 300)
        self.slider_snow_int.setValue(100)
        self.slider_snow_int.valueChanged.connect(
            lambda v: self.lbl_snow_int.setText(f"Intensity: {v}")
        )
        h_snow_int.addWidget(self.lbl_snow_int)
        h_snow_int.addWidget(self.slider_snow_int)
        layout_snow.addLayout(h_snow_int)

        main_layout.addWidget(group_snow)

        # --- Group 3: Window & System ---
        group_sys = QGroupBox("System & Window")
        layout_sys = QVBoxLayout(group_sys)
        layout_sys.setSpacing(10)

        self.chk_always_on_top = QCheckBox("Always on Top (Keep above other windows)")
        layout_sys.addWidget(self.chk_always_on_top)

        self.chk_sound = QCheckBox("Enable Sound Effects (Cute Beeps & Honks)")
        layout_sys.addWidget(self.chk_sound)

        self.chk_startup = QCheckBox("Start with Windows")
        layout_sys.addWidget(self.chk_startup)

        main_layout.addWidget(group_sys)

        # Reset Position & Shutdown Actions
        h_quick = QHBoxLayout()
        self.btn_reset_pos = QPushButton("🔄 Reset Position")
        self.btn_reset_pos.clicked.connect(self._on_reset_position)
        h_quick.addWidget(self.btn_reset_pos)

        self.btn_shutdown = QPushButton("🛑 Shutdown Desktop Pet")
        self.btn_shutdown.setStyleSheet("""
            QPushButton {
                background-color: #7f1d1d;
                border: 1px solid #991b1b;
                color: #fecaca;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #991b1b;
                color: #ffffff;
            }
            QPushButton:pressed {
                background-color: #450a0a;
            }
        """)
        self.btn_shutdown.clicked.connect(self._on_shutdown)
        h_quick.addWidget(self.btn_shutdown)
        main_layout.addLayout(h_quick)

        # Dialog Buttons: Save / Cancel
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_save = QPushButton("Save & Apply")
        self.btn_save.setDefault(True)
        self.btn_save.clicked.connect(self._on_save)
        btn_layout.addWidget(self.btn_save)

        main_layout.addLayout(btn_layout)

    def _load_values(self) -> None:
        """Populate UI from current settings."""
        vtype = self.settings.get("vehicle_type", "bulldozer")
        idx_v = self.cmb_vehicle.findData(vtype)
        if idx_v >= 0:
            self.cmb_vehicle.setCurrentIndex(idx_v)

        self.chk_roaming.setChecked(bool(self.settings.get("roaming_enabled", True)))

        mode = self.settings.get("roam_mode", "floor")
        idx = self.cmb_roam_mode.findData(mode)
        if idx >= 0:
            self.cmb_roam_mode.setCurrentIndex(idx)

        speed = float(self.settings.get("movement_speed", 2.5))
        self.slider_speed.setValue(int(speed * 10))
        self.lbl_speed.setText(f"Speed: {speed:.1f}")

        scale = float(self.settings.get("pet_scale", 0.46))
        scale_pct = int(scale * 100)
        self.slider_scale.setValue(scale_pct)
        self._update_scale_label(scale_pct)

        self.chk_snow.setChecked(bool(self.settings.get("snow_enabled", False)))
        snow_int = int(self.settings.get("snow_intensity", 100))
        self.slider_snow_int.setValue(snow_int)
        self.lbl_snow_int.setText(f"Intensity: {snow_int}")

        self.chk_always_on_top.setChecked(bool(self.settings.get("always_on_top", True)))
        self.chk_sound.setChecked(bool(self.settings.get("sound_enabled", True)))

    def _update_scale_label(self, v: int) -> None:
        tag = "Micro" if v < 30 else "Tiny" if v < 45 else "Small" if v < 65 else "Medium" if v < 85 else "Large"
        self.lbl_scale.setText(f"Size: {v}% ({tag})")

        # Windows Startup check
        if WindowsIntegration.is_windows():
            is_auto = WindowsIntegration.is_start_with_windows_enabled()
            self.chk_startup.setChecked(is_auto)
        else:
            self.chk_startup.setEnabled(False)

    def _on_reset_position(self) -> None:
        self.reset_position_clicked.emit()

    def _on_shutdown(self) -> None:
        """User clicked Shutdown Desktop Pet from settings."""
        self.shutdown_requested.emit()
        self.reject()

    def _on_save(self) -> None:
        """Apply and persist changes."""
        updates = {
            "vehicle_type": self.cmb_vehicle.currentData(),
            "roaming_enabled": self.chk_roaming.isChecked(),
            "roam_mode": self.cmb_roam_mode.currentData(),
            "movement_speed": round(self.slider_speed.value() / 10.0, 1),
            "pet_scale": round(self.slider_scale.value() / 100.0, 2),
            "snow_enabled": self.chk_snow.isChecked(),
            "snow_intensity": self.slider_snow_int.value(),
            "always_on_top": self.chk_always_on_top.isChecked(),
            "sound_enabled": self.chk_sound.isChecked(),
            "start_with_windows": self.chk_startup.isChecked(),
        }

        # Apply Windows startup registry if changed
        if WindowsIntegration.is_windows():
            WindowsIntegration.set_start_with_windows(updates["start_with_windows"])

        self.settings.update(updates, auto_save=True)
        self.accept()

    def _apply_dark_theme(self) -> None:
        """Apply sleek dark styling matching modern Windows aesthetics."""
        self.setStyleSheet("""
            QDialog {
                background-color: #202225;
                color: #e0e0e0;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                border: 1px solid #3c4048;
                border-radius: 8px;
                margin-top: 14px;
                padding-top: 12px;
                color: #d1d5db;
                font-weight: bold;
                font-size: 13px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 8px;
                color: #ffd166;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 12px;
            }
            QCheckBox {
                color: #f1f5f9;
                font-size: 12px;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid #4b5563;
                background-color: #2d3139;
            }
            QCheckBox::indicator:checked {
                background-color: #f59e0b;
                border: 1px solid #d97706;
            }
            QComboBox {
                background-color: #2b2f38;
                border: 1px solid #4b5563;
                border-radius: 6px;
                color: #ffffff;
                padding: 4px 10px;
                min-width: 160px;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #374151;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #f59e0b;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 2px solid #f59e0b;
                width: 16px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #3b4252;
                border: 1px solid #4c566a;
                color: #eceff4;
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #434c5e;
            }
            QPushButton:pressed {
                background-color: #2e3440;
            }
            QPushButton[default="true"] {
                background-color: #f59e0b;
                border: 1px solid #d97706;
                color: #111827;
                font-weight: bold;
            }
            QPushButton[default="true"]:hover {
                background-color: #fbbf24;
            }
        """)
