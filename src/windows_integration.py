"""Windows API integration for Desktop Pet.
Handles Windows-specific functionality using ctypes, winreg, and winsound.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import sys
import winreg
from typing import Callable, Dict, List, Optional, Tuple


# Windows API Constants
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020  # Hit-testing passes through
SPI_GETWORKAREA = 0x0030

REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "DesktopPet"


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class POINT(ctypes.Structure):
    _fields_ = [
        ("x", wintypes.LONG),
        ("y", wintypes.LONG),
    ]


class WindowsIntegration:
    """Provides platform-specific Windows features for Desktop Pet."""

    @staticmethod
    def is_windows() -> bool:
        return sys.platform == "win32"

    @classmethod
    def get_desktop_work_area(cls) -> Tuple[int, int, int, int]:
        """
        Get the primary desktop work area rectangle (excluding the Windows taskbar).
        Returns: (left, top, width, height) in Qt logical coordinates.
        """
        try:
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.primaryScreen()
            if screen is not None:
                geom = screen.availableGeometry()
                if geom.isValid() and geom.width() > 0 and geom.height() > 0:
                    return (geom.x(), geom.y(), geom.width(), geom.height())
        except Exception:
            pass

        if not cls.is_windows():
            return (0, 0, 1920, 1080)

        rect = RECT()
        try:
            user32 = ctypes.windll.user32
            res = user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
            if res:
                return (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
        except Exception as e:
            print(f"[WindowsIntegration] Error fetching work area: {e}")

        # Fallback to full screen metrics
        try:
            user32 = ctypes.windll.user32
            w = user32.GetSystemMetrics(0)
            h = user32.GetSystemMetrics(1)
            return (0, 0, w, h)
        except Exception:
            return (0, 0, 1920, 1080)

    @classmethod
    def get_active_window_ledges(cls, dpr: float = 1.0) -> List[Tuple[int, float, float, float]]:
        """
        Scan for visible application window top ledges located in the desktop area.
        Returns a list of tuples: (hwnd, logical_x1, logical_x2, logical_y)
        Scaled accurately by dpr into Qt logical coordinates.
        """
        if not cls.is_windows():
            return []

        try:
            user32 = ctypes.windll.user32
            dwmapi = ctypes.windll.dwmapi
            h = user32.OpenDesktopW("Default", 0, False, 0x1FF)
            if h:
                user32.SetThreadDesktop(h)

            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            current_pid = os.getpid()
            ledges: List[Tuple[int, float, float, float]] = []

            def enum_cb(hwnd: int, lparam: int) -> bool:
                if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    return True

                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == current_pid:
                    return True

                style = user32.GetWindowLongW(hwnd, -16)  # GWL_STYLE
                WS_VISIBLE = 0x10000000
                WS_CHILD = 0x40000000
                if not (style & WS_VISIBLE) or (style & WS_CHILD):
                    return True

                length = user32.GetWindowTextLengthW(hwnd)
                if length == 0:
                    return True

                cls_buf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, cls_buf, 256)
                cls_name = cls_buf.value

                ignored_classes = (
                    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                    "Windows.UI.Core.CoreWindow", "TopLevelWindowForOverflowList",
                    "ApplicationFrameWindow"
                )
                if cls_name in ignored_classes:
                    return True

                rect = RECT()
                hr = dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(RECT))
                if hr != 0:
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))

                safe_dpr = max(0.5, dpr)
                lx1 = rect.left / safe_dpr
                ly = rect.top / safe_dpr
                lx2 = rect.right / safe_dpr
                ly2 = rect.bottom / safe_dpr

                lw = lx2 - lx1
                lh = ly2 - ly

                scr_w = float(user32.GetSystemMetrics(0)) / safe_dpr
                scr_h = float(user32.GetSystemMetrics(1)) / safe_dpr

                # Must be an application window in the desktop area (not full-screen, not tiny)
                if lw < 180 or lh < 120:
                    return True
                # Maximized or full-screen window: covers desktop, ignore top ledge
                if lx1 <= 4 and ly <= 4 and lw >= scr_w - 20:
                    return True
                # Window completely outside viewable screen area
                if ly < 5 or ly > scr_h - 60 or lx2 < 0 or lx1 > scr_w:
                    return True

                ledges.append((hwnd, lx1, lx2, ly))
                return True

            user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
            return ledges
        except Exception:
            return []

    @classmethod
    def get_cursor_pos(cls, dpr: float = 1.0) -> Tuple[float, float]:
        """Get mouse cursor screen position in scaled logical coordinates."""
        if not cls.is_windows():
            return (0.0, 0.0)
        try:
            pt = POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
            safe_dpr = max(0.5, dpr)
            return (pt.x / safe_dpr, pt.y / safe_dpr)
        except Exception:
            return (0.0, 0.0)

    @classmethod
    def is_left_button_down(cls) -> bool:
        """Check if mouse left button is currently pressed/held down."""
        if not cls.is_windows():
            return False
        try:
            return bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
        except Exception:
            return False

    @classmethod
    def update_tracked_ledges(
        cls,
        ledges_dict: dict,
        dpr: float,
        drop_callback: Optional[Callable[[float, float, float], None]] = None,
        current_time: float = 0.0,
    ) -> None:
        """
        Poll already tracked windows at 60 FPS and update ledges instantly when resized.
        Also tracks active mouse dragging so snow falls continuously while the user drags.
        """
        if not cls.is_windows() or not ledges_dict:
            return

        try:
            user32 = ctypes.windll.user32
            dwmapi = ctypes.windll.dwmapi
            rect = RECT()
            safe_dpr = max(0.5, dpr)

            l_down = cls.is_left_button_down()
            cur_x, cur_y = cls.get_cursor_pos(dpr)

            for hwnd, ledge in list(ledges_dict.items()):
                if not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                    continue

                hr = dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(RECT))
                if hr != 0:
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))

                lx1 = rect.left / safe_dpr
                ly = rect.top / safe_dpr
                lx2 = rect.right / safe_dpr
                ly2 = rect.bottom / safe_dpr
                lw = lx2 - lx1
                lh = ly2 - ly

                if lw < 180 or lh < 120:
                    continue

                eff_x1 = lx1
                eff_x2 = lx2
                # If user is holding left click and dragging border inward:
                if l_down and abs(cur_y - ly) < max(50.0, lh * 0.85):
                    # Dragging right border inward
                    if abs(cur_x - ledge.x2) < 30.0 or (cur_x < ledge.x2 and cur_x > ledge.x1 + 60.0):
                        eff_x2 = min(lx2, cur_x)
                    # Dragging left border inward
                    elif abs(cur_x - ledge.x1) < 30.0 or (cur_x > ledge.x1 and cur_x < ledge.x2 - 60.0):
                        eff_x1 = max(lx1, cur_x)

                # Check if position or size changed: update live!
                if abs(eff_x1 - ledge.x1) > 0.4 or abs(eff_x2 - ledge.x2) > 0.4 or abs(ly - ledge.y) > 0.4:
                    ledge.update_position(eff_x1, eff_x2, ly, drop_callback=drop_callback)
                    ledge.last_seen_time = current_time
        except Exception:
            pass

    @classmethod
    def send_to_desktop_level(cls, hwnd: int) -> None:
        """
        Send window to the bottom of the Z-order (desktop level) so all open
        applications, tabs, and folders stay in front of it.
        """
        if not cls.is_windows() or not hwnd:
            return

        try:
            HWND_BOTTOM = 1
            HWND_NOTOPMOST = -2
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOACTIVATE = 0x0010
            user32 = ctypes.windll.user32
            user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
            user32.SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        except Exception as e:
            print(f"[WindowsIntegration] Error setting desktop level: {e}")

    @classmethod
    def configure_pet_window(cls, hwnd: int) -> None:
        """
        Configure window extended style so the pet acts as a tool window
        (does not clutter Alt+Tab task switcher) while remaining interactive.
        """
        if not cls.is_windows() or not hwnd:
            return

        try:
            user32 = ctypes.windll.user32
            set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
            get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
            set_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
            set_long.restype = ctypes.c_ssize_t
            get_long.argtypes = [wintypes.HWND, ctypes.c_int]
            get_long.restype = ctypes.c_ssize_t

            ex_style = get_long(hwnd, GWL_EXSTYLE)
            if ex_style != 0:
                new_style = (ex_style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
                set_long(hwnd, GWL_EXSTYLE, new_style)
        except Exception as e:
            print(f"[WindowsIntegration] Error setting pet window style: {e}")

    @classmethod
    def set_click_through(cls, hwnd: int, transparent: bool) -> None:
        """
        Make a window completely click-through (for snow overlay) or interactive.
        """
        if not cls.is_windows() or not hwnd:
            return

        try:
            user32 = ctypes.windll.user32
            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            if transparent:
                new_style = ex_style | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_TOOLWINDOW
            else:
                new_style = (ex_style & ~WS_EX_TRANSPARENT) | WS_EX_TOOLWINDOW
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        except Exception as e:
            print(f"[WindowsIntegration] Error setting click through: {e}")

    @classmethod
    def set_start_with_windows(cls, enable: bool, executable_path: Optional[str] = None) -> bool:
        """
        Enable or disable running application on Windows startup via HKCU Run registry key.
        """
        if not cls.is_windows():
            return False

        if executable_path is None:
            # 1. If running as bundled frozen PyInstaller exe:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                # 2. Check if a compiled standalone exe exists in dist/DesktopPet:
                repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                dist_exe = os.path.join(repo_root, "dist", "DesktopPet", "DesktopPet.exe")
                if os.path.exists(dist_exe):
                    cmd = f'"{dist_exe}"'
                else:
                    # 3. Otherwise register pythonw.exe + main.py:
                    main_py = os.path.join(repo_root, "main.py")
                    python_dir = os.path.dirname(sys.executable)
                    pythonw = os.path.join(python_dir, "pythonw.exe")
                    if not os.path.exists(pythonw):
                        pythonw = sys.executable
                    cmd = f'"{pythonw}" "{main_py}"'
        else:
            cmd = f'"{executable_path}"'

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                REG_RUN_KEY,
                0,
                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
            )
            if enable:
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass  # Already not registered
            winreg.CloseKey(key)
            return True
        except Exception as e:
            print(f"[WindowsIntegration] Registry error: {e}")
            return False

    @classmethod
    def is_start_with_windows_enabled(cls) -> bool:
        """Check whether auto-start is registered in registry."""
        if not cls.is_windows():
            return False

        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN_KEY, 0, winreg.KEY_QUERY_VALUE)
            val, _ = winreg.QueryValueEx(key, APP_REG_NAME)
            winreg.CloseKey(key)
            return bool(val)
        except FileNotFoundError:
            return False
        except Exception:
            return False

    @classmethod
    def play_sound_effect(cls, effect_type: str = "beep") -> None:
        """
        Play a short subtle sound effect using winsound.
        Does not block the UI thread.
        """
        if not cls.is_windows():
            return

        try:
            import winsound
            if effect_type == "click":
                # High-pitched mini beep
                winsound.Beep(988, 50)
            elif effect_type == "honk":
                # Cute double honk (Bulldozer)
                winsound.Beep(523, 70)
                winsound.Beep(659, 90)
            elif effect_type == "train_whistle":
                # Two-tone locomotive steam whistle (Train)
                winsound.Beep(587, 90)
                winsound.Beep(784, 130)
            elif effect_type == "bus_horn":
                # Deep dual transit bus horn (Bus)
                winsound.Beep(370, 80)
                winsound.Beep(370, 80)
            elif effect_type == "siren":
                # Fire engine siren chirp (Fire Truck)
                winsound.Beep(700, 60)
                winsound.Beep(920, 70)
                winsound.Beep(700, 60)
            elif effect_type == "police_siren":
                # High-low two-tone patrol chirp (Police Car)
                winsound.Beep(880, 70)
                winsound.Beep(659, 70)
            elif effect_type == "rev":
                # Fast engine rev chirp (Sports Car)
                winsound.Beep(320, 40)
                winsound.Beep(480, 50)
                winsound.Beep(640, 70)
            elif effect_type == "bell":
                # Crisp double bicycle bell ring (Bicycle)
                winsound.Beep(1318, 60)
                winsound.Beep(1568, 90)
            elif effect_type == "sleep":
                # Gentle low pitch
                winsound.Beep(330, 100)
            elif effect_type == "wake":
                # Ascending cheer
                winsound.Beep(440, 60)
                winsound.Beep(880, 80)
            else:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            # Sound can fail silently if audio device is busy or unavailable
            pass

    @classmethod
    def play_vehicle_sound(cls, vehicle_type: str = "bulldozer") -> None:
        """Play vehicle-specific audio cheer / horn when pet is clicked."""
        sound_map = {
            "train": "train_whistle",
            "bus": "bus_horn",
            "fire_truck": "siren",
            "police_car": "police_siren",
            "sports_car": "rev",
            "cycle": "bell",
            "bulldozer": "honk",
        }
        cls.play_sound_effect(sound_map.get(vehicle_type, "honk"))
