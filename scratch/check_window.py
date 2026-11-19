import ctypes
from ctypes import wintypes
import psutil

pids = {}
for p in psutil.process_iter(['pid', 'name']):
    if 'python' in p.info['name'].lower() or 'pet' in p.info['name'].lower():
        pids[p.info['pid']] = p.info['name']

print("Monitored PIDs:", pids)

def enum_windows_callback(hwnd, extra):
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value in pids:
        rect = wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        buff = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
        is_vis = ctypes.windll.user32.IsWindowVisible(hwnd)
        ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
        style = ctypes.windll.user32.GetWindowLongW(hwnd, -16)
        print(f"WINDOW: HWND={hwnd}, PID={pid.value}, Vis={is_vis}, Rect=({rect.left}, {rect.top}, {rect.right}, {rect.bottom}), Style={hex(style)}, ExStyle={hex(ex_style)}, Title='{buff.value}'")
    return True

WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
ctypes.windll.user32.EnumWindows(WNDENUMPROC(enum_windows_callback), 0)
