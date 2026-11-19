# 🚜 Desktop Pet — Miniature Bulldozer Companion

A lightweight, animated Windows desktop pet featuring a miniature bulldozer with realistic winter snowfall, window ledge snow collection, multi-tab cascading physics, and dynamic snow wave plowing.

---

## ⚡ Quick Start (Double-Click & Run)

Anyone can clone or download this repository and run it immediately:

1. **One-Click Run**:
   - Double-click **`run.bat`**.
   - If Python or dependencies are missing, it sets up an isolated environment (`.venv`), installs requirements, and launches the pet in the background.
2. **One-Click Installer**:
   - Double-click **`install.bat`** to create a Desktop shortcut (`Desktop Pet.lnk`) and optionally register auto-start on Windows startup.
3. **Auto-Start on Boot & Laptop Lid Open**:
   - Double-click **`setup_autostart.bat`** to automatically start Desktop Pet whenever Windows boots or your laptop is opened.
   - To disable, double-click **`remove_autostart.bat`**.

---

## ✨ Features

- **Miniature Bulldozer Pet**:
  - Continuous dark caterpillar tread belt with **4 rotating silver wheels**.
  - Solid golden-yellow chassis with a step-down front hood and rear-middle cabin.
  - Panoramic sky-blue glass window with reflection sheen and an amber roof beacon light.
  - Front steel plow push blade.
  - Animated states: `idle`, `walk` (tread rolling & wheel spoke rotation), `turn`, `sleep` (`Zzz`), `drag`, and `interact`.
  - Fallback procedural vector renderer ensures the pet renders even without image assets.

- **Curling Snow Wave & Plowing Mechanics**:
  - The bulldozer pushes a **28–32 px tall curling wave of snow** in front of its blade as it sweeps across the screen.
  - Cleans the path behind down to a bare, scraped dusting (`0.35 px`).
  - Active snow waves maintain their shape firmly without dissolving during idle pauses.
  - Strict desktop boundary clipping ensures snow remains on the desktop above the taskbar and never obscures it.

- **Window Top Frame Snow Collection**:
  - Snow accumulates in real time strictly on the top frames of open windows and browser tabs.
  - Extending a window allows newly exposed sections to collect freshly falling snow slowly and naturally.
  - Shrinking or moving a window causes unsupported snow to tumble and cascade downwards.

- **Multi-Tab Snow Cascading & Animated Snowmen**:
  - Moving windows shed snow chunks and rolling snowballs that cascade smoothly from upper tabs down onto lower tabs or the floor.
  - Window ledges with accumulated snow spawn an animated companion snowman that rolls snowballs along the window frame.

- **Continuous Operation & Laptop Lid Resume**:
  - Built-in single-instance mutex prevents duplicate processes.
  - Automated watchdog monitors system suspension: when you open your laptop lid or wake from sleep, the app automatically re-queries the desktop geometry, restores window visibility at desktop level (`HWND_BOTTOM`), and wakes the pet.
  - Auto-start integration via Windows Registry (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`), accessible via the right-click System Tray menu or Settings dialog.

---

## 🎮 Controls & Interactions

| Action | Control |
|---|---|
| **Pet / Cheer** | Left-click on pet |
| **Pick Up & Move** | Left-click + drag anywhere on screen |
| **Gravity Drop** | Release in air; pet falls with gravity and bounces on landing |
| **Context Menu** | Right-click directly on the pet |
| **System Tray** | Click tray icon for quick toggles (Show/Hide, Roaming, Snow, Autostart, Settings) |
| **Settings Dialog** | Configure speed, size slider (20%–120%), snow intensity, and auto-start |

---

## 🛠 Manual Setup (For Developers)

### 1. Prerequisites
- Windows 10 or Windows 11
- Python 3.10 or higher

### 2. Installation
```bash
git clone https://github.com/your-username/desktop-pet.git
cd desktop-pet
pip install -r requirements.txt
```

### 3. Generate Sprites
```bash
python tools/generate_assets.py
```

### 4. Run Application
```bash
python main.py
```
Or silently without terminal:
```bash
pythonw main.py
```

### 5. Run Verification Tests
```bash
python tests/test_all_stages.py
```

### 6. Compile Standalone `.exe`
```bash
python build.py
```
Outputs standalone executable to `dist/DesktopPet/DesktopPet.exe`.

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
