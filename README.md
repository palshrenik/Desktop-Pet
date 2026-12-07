# 🚜 Desktop Pet — Multi-Vehicle Desktop Companion

A lightweight, animated Windows desktop companion featuring **7 customizable vehicle models** (Bulldozer, Train, Bus, Fire Truck, Police Car, Sports Car, Bicycle) with realistic winter snowfall, window ledge snow collection, multi-tab cascading physics, and dynamic snow wave plowing.

---

## ⚡ Quick Start (Double-Click & Run)

Anyone can clone or download this repository and run it immediately:

1. **One-Click Run**:
   - Double-click **`run.bat`**.
   - If Python or dependencies are missing, it sets up an isolated environment (`.venv`), installs requirements, and launches the pet in the background.
2. **One-Click Shutdown / Stop**:
   - Double-click **`shutdown.bat`** (or **`stop.bat`**) to cleanly stop all running pet instances.
   - Or run `run.bat stop`.
3. **One-Click Installer**:
   - Double-click **`install.bat`** to create a Desktop shortcut (`Desktop Pet.lnk`) and optionally register auto-start on Windows startup.
4. **Auto-Start on Boot & Laptop Lid Open**:
   - Double-click **`setup_autostart.bat`** to automatically start Desktop Pet whenever Windows boots or your laptop is opened.
   - To disable, double-click **`remove_autostart.bat`**.

---

## ✨ Features

- **7 Distinct Vehicle Models**:
  - 🚜 **Mini Bulldozer**: Golden-yellow chassis, 4 rotating silver wheels on caterpillar track, panoramic sky-blue window, beacon light, and steel front snowplow.
  - 🚂 **Steam Train**: Dark locomotive with red cowcatcher snowplow, brass boiler rings, front lantern, 3 drive wheels with animated connecting rods, and billowing steam puffs.
  - 🚌 **City / School Bus**: Amber-yellow transit bus with passenger windows, roof clearance lights, dual wheel axles, and front snow blade bumper.
  - 🚒 **Fire Truck**: Cherry-red emergency engine with roof rescue ladder, chrome side equipment lockers, and alternating flashing red/amber beacon lights.
  - 🚓 **Police Car**: Midnight black & white patrol cruiser with gold star door badge, heavy-duty push bullbar, and alternating red & blue rooftop strobe bar.
  - 🏎️ **Sports Car**: Vibrant red racing coupe with white racing side stripes, aerodynamic spoiler, twin exhaust boost flames, and 5-spoke alloy wheels with gold calipers.
  - 🚲 **Bicycle**: Sky-blue city cycle with spinning spoked wheels, wicker front basket, brass bell, kickstand when sleeping, and glowing headlight.
  - **Instant Vehicle Switching**: Switch anytime via the right-click menu (**Change Vehicle >**), system tray menu, or the Settings dialog!
  - **Custom Vehicle Audio**: Vehicle-specific sound effects when petted (train whistle, bus horn, emergency siren, police chirp, engine rev, bicycle bell, or double honk).

- **Curling Snow Wave & Plowing Mechanics**:
  - Every vehicle can plow snow across your desktop and open windows!
  - Pushes a **28–32 px tall curling wave of snow** ahead of the vehicle as it sweeps across the screen.
  - Cleans the path behind down to a bare, scraped dusting (`0.35 px`).
  - Active snow waves maintain their shape firmly without dissolving during idle pauses.
  - Strict desktop boundary clipping ensures snow remains on the desktop above the taskbar and never obscures it.

- **Window Top Frame Snow Collection**:
  - Snow accumulates in real time strictly on the top frames of open windows and browser tabs.
  - Extending a window allows newly exposed sections to collect freshly falling snow slowly and naturally.
  - Shrinking or moving a window causes unsupported snow to tumble and cascade downwards.

- **Multi-Tab Snow Cascading**:
  - Moving windows shed snow chunks and rolling snowballs that cascade smoothly from upper tabs down onto lower tabs or the floor.

- **Clean Shutdown Options**:
  - **`shutdown.bat`** / **`stop.bat`** scripts in the project root.
  - **Right-click pet menu** -> **🛑 Shutdown Desktop Pet**.
  - **System tray icon** -> **🛑 Shutdown Desktop Pet**.
  - **Settings dialog** -> **🛑 Shutdown Desktop Pet** button.
  - **Command line**: `python main.py --shutdown` or `DesktopPet.exe --shutdown`.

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
