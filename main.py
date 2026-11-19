"""Desktop Pet — Main Entry Point.
Launches the miniature bulldozer desktop companion application.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Configure DPI awareness and Windows scaling
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from src.app import DesktopPetApp


def main() -> int:
    """Initialize and run the Desktop Pet application."""
    # Ensure Windows thread is attached to the interactive user desktop ("Default")
    if sys.platform == "win32":
        try:
            import ctypes
            h_desk = ctypes.windll.user32.OpenDesktopW("Default", 0, False, 0x01FF)
            if h_desk:
                ctypes.windll.user32.SetThreadDesktop(h_desk)
        except Exception as e:
            print(f"[DesktopPet] Desktop switch notice: {e}")

    # Enable crisp font and pixmap rendering on high-DPI displays
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("DesktopPet")
    app.setApplicationDisplayName("Desktop Pet")
    app.setOrganizationName("DesktopPet")

    # Set application window/dock icon
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        icon_path = Path(sys._MEIPASS) / "assets" / "icons" / "app_icon.png"
    else:
        icon_path = Path(__file__).resolve().parent / "assets" / "icons" / "app_icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Start the desktop pet application coordinator
    pet_app = DesktopPetApp(app)

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
