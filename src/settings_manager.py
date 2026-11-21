"""Settings manager for Desktop Pet.
Handles persistent JSON configuration storage and notification signals.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict

from PySide6.QtCore import QObject, Signal


DEFAULT_SETTINGS: Dict[str, Any] = {
    "vehicle_type": "bulldozer",      # "bulldozer", "train", "bus", "fire_truck", "police_car", "sports_car"
    "roaming_enabled": True,
    "roam_mode": "floor",             # "floor" or "screen"
    "snow_enabled": True,
    "snow_intensity": 100,            # number of flakes: 30 (light) to 300 (heavy)
    "movement_speed": 2.5,            # pixels per tick (1.0 to 6.0)
    "always_on_top": False,           # False = lives on desktop behind open tabs
    "pet_scale": 0.46,                # Compact size (64x46 px)
    "start_with_windows": True,
    "sound_enabled": True,
    "idle_sleep_timeout_sec": 25,
    "screen_confined": True,
    "pet_x": -1,                      # -1 indicates default placement
    "pet_y": -1,
}


class SettingsManager(QObject):
    """Manages application settings stored in a JSON configuration file."""

    setting_changed = Signal(str, object)
    settings_reloaded = Signal(dict)

    def __init__(self, config_path: str | Path | None = None) -> None:
        super().__init__()
        if config_path is None:
            # If running frozen as an executable, locate config alongside the executable
            if getattr(sys, "frozen", False):
                base_dir = Path(sys.executable).resolve().parent
            else:
                base_dir = Path(__file__).resolve().parent.parent
            self.config_path = base_dir / "config" / "settings.json"
        else:
            self.config_path = Path(config_path)

        self._data: Dict[str, Any] = dict(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        """Load configuration from JSON file or create with defaults."""
        if not self.config_path.exists():
            self._data = dict(DEFAULT_SETTINGS)
            self.save()
            return

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    # Merge with defaults so missing new keys get filled
                    merged = dict(DEFAULT_SETTINGS)
                    merged.update(loaded)
                    self._data = merged
                else:
                    self._data = dict(DEFAULT_SETTINGS)
                    self.save()
        except Exception as e:
            print(f"[SettingsManager] Error loading settings: {e}. Using defaults.")
            self._data = dict(DEFAULT_SETTINGS)

        self.settings_reloaded.emit(self.get_all())

    def save(self) -> bool:
        """Save current configuration to JSON file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
            return True
        except Exception as e:
            print(f"[SettingsManager] Error saving settings: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a setting value."""
        return self._data.get(key, DEFAULT_SETTINGS.get(key, default))

    def set(self, key: str, value: Any, auto_save: bool = True) -> None:
        """Update a single setting and emit change signal."""
        old_val = self._data.get(key)
        if old_val != value:
            self._data[key] = value
            if auto_save:
                self.save()
            self.setting_changed.emit(key, value)

    def update(self, updates: Dict[str, Any], auto_save: bool = True) -> None:
        """Update multiple settings at once."""
        changed = {}
        for k, v in updates.items():
            if self._data.get(k) != v:
                self._data[k] = v
                changed[k] = v

        if auto_save and changed:
            self.save()

        for k, v in changed.items():
            self.setting_changed.emit(k, v)

    def get_all(self) -> Dict[str, Any]:
        """Return a copy of all current settings."""
        return dict(self._data)

    def reset_to_defaults(self) -> None:
        """Reset all settings back to default values."""
        self._data = dict(DEFAULT_SETTINGS)
        self.save()
        self.settings_reloaded.emit(self.get_all())
