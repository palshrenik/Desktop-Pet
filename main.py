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


# Global mutex handle to keep single-instance lock alive for process lifetime
_SINGLE_INSTANCE_MUTEX_HANDLE = None


def acquire_single_instance_mutex(mutex_name: str = "DesktopPet_SingleInstance_Mutex_App") -> bool:
    """
    Ensure only one instance of Desktop Pet runs at a time.
    Returns True if this is the primary instance, False if already running.
    """
    global _SINGLE_INSTANCE_MUTEX_HANDLE
    if sys.platform != "win32":
        return True

    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE

        h_mutex = kernel32.CreateMutexW(None, True, mutex_name)
        ERROR_ALREADY_EXISTS = 183

        if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
            if h_mutex:
                kernel32.CloseHandle(h_mutex)
            return False

        _SINGLE_INSTANCE_MUTEX_HANDLE = h_mutex
        return True
    except Exception as e:
        print(f"[DesktopPet] Single-instance mutex check notice: {e}")
        return True


def main() -> int:
    """Initialize and run the Desktop Pet application."""
    # Prevent duplicate processes from spawning when auto-starting or re-launching
    if not acquire_single_instance_mutex():
        print("[DesktopPet] Another instance is already running on this system. Exiting gracefully.")
        return 0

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
