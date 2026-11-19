import ctypes
from ctypes import wintypes
import psutil

for pid in [16712, 28128]:
    try:
        proc = psutil.Process(pid)
        print(f"PID {pid} status: {proc.status()}, threads: {len(proc.threads())}")
        for t in proc.threads():
            def cb(hwnd, extra):
                rect = wintypes.RECT()
                ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
                is_vis = ctypes.windll.user32.IsWindowVisible(hwnd)
                print(f"  Thread {t.id} HWND {hwnd}: vis={is_vis}, rect=({rect.left}, {rect.top}, {rect.right}, {rect.bottom})")
                return True
            WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
            ctypes.windll.user32.EnumThreadWindows(t.id, WNDPROC(cb), 0)
    except Exception as e:
        print(f"PID {pid} error: {e}")
