# 🚜 Desktop Pet — Miniature Bulldozer Companion

A lightweight, functional Windows desktop application featuring an animated miniature bulldozer pet that roams directly across your desktop. The pet lives on a transparent, frameless desktop overlay, moves with natural physics, interacts with mouse gestures, and can be accompanied by an optional snowfall particle effect.

---

## ✨ Features

- **Transparent Desktop Overlay**:
  - Fully transparent background (`Qt.WA_TranslucentBackground`) with no window frame or title bar.
  - Windows API tool window (`WS_EX_TOOLWINDOW`) integration so it stays unobtrusive and does not clutter your `Alt+Tab` switcher.
  - Optional **Always-on-Top** setting to keep your pet visible above documents, editors, and browsers.

- **Cute Animated Miniature Bulldozer**:
  - Expressive character states: `idle`, `walk`, `turn`, `sleep`, `drag`, and `interact`.
  - Realistic synchronized caterpillar tread rolling and wheel rotation when moving.
  - Gentle cabin bounce, blade bobbing, roof beacon glow, and translucent exhaust smoke puffs.
  - Blinking eyes, cheerful happy emotes, surprised eyes with sweat drops when dragged, and floating `Zzz` bubbles when asleep.
  - Procedural vector fallback renderer ensures the pet never turns blank if asset files are missing.

- **Natural Movement & Roaming Physics**:
  - Smooth 60 FPS subpixel physical movement with variable speed and natural pauses.
  - Automatic screen edge detection and avoidance with turning animations.
  - Two roaming boundaries:
    - **Floor / Taskbar Only**: Rolls back and forth along the bottom of the screen.
    - **Full Desktop Area**: Explores your entire screen space.
  - **Drag & Drop with Gravity**: Pick up the pet anywhere with the mouse, release it in the air, and watch it fall with smooth gravity and a rubber landing bounce!
  - Inactivity sleep timeout: automatically falls asleep after 25 seconds of quiet idling.

- **Interactive Snowfall Particle System**:
  - Optional full-screen falling snow overlay.
  - Particle system featuring independent snowflake sizes, terminal velocities, and sinusoidal wind sway.
  - **Zero interaction interference**: Built with `Qt.WindowTransparentForInput` and `WS_EX_TRANSPARENT` so mouse clicks pass completely through the snow to underlying windows.
  - Highly optimized batch QPainter rendering with negligible CPU footprint.

- **Rich Interaction & System Tray**:
  - Left-click pet to wake it up, make it bounce, cheer with a heart emote, and sound a cute honk.
  - Right-click pet for an instant context menu.
  - Windows System Tray integration with quick controls, show/hide persistence, and balloon notifications.
  - Modern Dark Theme Settings dialog to fine-tune speed, size scaling (70%–180%), snow intensity, and Windows startup.

---

## 🛠 Technology Stack

- **Python 3.12+**
- **PySide6** (Qt for Python 6.12+) — Core windowing, rendering, and event loops
- **Qt Graphics / QPainter** — Anti-aliased 2D rendering and particle processing
- **Pillow** — Sprite generation and image handling
- **Windows API (`ctypes`, `winreg`, `winsound`)** — Work area metrics, taskbar awareness, window styles, sound effects, and startup registry
- **PyInstaller** — Standalone Windows packaging

---

## 📁 Project Architecture

```
Desktop Pet/
│
├── main.py                     # Application entry point
├── DesktopPet.spec             # PyInstaller packaging specification
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation
│
├── config/
│   └── settings.json           # Persistent configuration
│
├── src/
│   ├── __init__.py
│   ├── app.py                  # Main application coordinator
│   ├── pet_window.py           # Frameless transparent overlay window
│   ├── pet_renderer.py         # Sprite frame loader, scaling & vector fallback
│   ├── movement_controller.py  # 60 FPS physics, wandering AI & gravity
│   ├── animation_controller.py # State machine & frame sequencing
│   ├── snow_system.py          # Click-through snowflake particle system
│   ├── interaction_handler.py  # Mouse gestures, dragging & context menu
│   ├── settings_manager.py     # JSON settings persistence & signals
│   ├── settings_dialog.py      # Modern dark-theme configuration UI
│   ├── system_tray.py          # Windows notification area tray icon & menu
│   └── windows_integration.py  # Windows API (ctypes, winreg, winsound)
│
├── assets/
│   ├── pet/
│   │   ├── idle/               # Idle animation frames (frame_0..3)
│   │   ├── walk/               # Walking & tread rolling frames (frame_0..5)
│   │   ├── turn/               # Turning perspective frames (frame_0..2)
│   │   ├── sleep/              # Sleeping & Zzz frames (frame_0..3)
│   │   ├── drag/               # Surprised dragging frames (frame_0..1)
│   │   └── interact/           # Cheerful emote frames (frame_0..3)
│   ├── snow/                   # Snowflake assets
│   └── icons/                  # Application and tray icons (.ico & .png)
│
├── tools/
│   └── generate_assets.py      # Automated sprite generator
│
└── tests/
    └── test_all_stages.py      # Comprehensive automated test suite
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Windows 10 or Windows 11
- Python 3.12 or higher

### 2. Installation
Clone or navigate to the project directory and install the requirements:
```bash
pip install -r requirements.txt
```

### 3. Generate Visual Assets (if needed)
The project comes with an asset generator that creates high-resolution chibi bulldozer sprite frames:
```bash
python tools/generate_assets.py
```

### 4. Running the Application
Launch the desktop pet:
```bash
python main.py
```
Or run silently without a console window using `pythonw`:
```bash
pythonw main.py
```

### 5. Running the Test Suite
Run the automated test suite covering all stages:
```bash
python -m unittest tests/test_all_stages.py
```

---

## 🎮 Controls & Interactions

| Gesture / Input | Action |
|---|---|
| **Left Click** | Cheer / Pet reaction (cute jump, heart emote, and sound effect) |
| **Left Click + Drag** | Pick up pet and move it anywhere on the desktop |
| **Release in Air** | Releases pet with gravity, landing smoothly back onto the floor/taskbar |
| **Right Click** | Opens the pet context menu |
| **System Tray Left Click** | Shows and restores pet window if hidden |
| **System Tray Right Click** | Opens tray menu (Show/Hide, Roaming, Snow, Settings, Exit) |

---

## ⚙ Configuration (`settings.json`)

Settings are saved automatically in `config/settings.json`:

```json
{
  "roaming_enabled": true,
  "roam_mode": "floor",
  "snow_enabled": false,
  "snow_intensity": 100,
  "movement_speed": 2.5,
  "always_on_top": true,
  "pet_scale": 1.0,
  "start_with_windows": false,
  "sound_enabled": true,
  "idle_sleep_timeout_sec": 25,
  "screen_confined": true
}
```

---

## 📦 Building a Standalone Windows Executable

To bundle Desktop Pet into a standalone Windows application using PyInstaller:

```bash
python -m PyInstaller DesktopPet.spec --noconfirm --clean
```

The resulting standalone distribution will be generated in `dist/DesktopPet/DesktopPet.exe`.

---

## 🎨 Adding Custom Characters or Skins

The pet renderer is modular and decouples graphics from physics. To replace or add a new character:
1. Place new PNG sequence files into `assets/pet/<state>/` named `frame_0.png`, `frame_1.png`, etc.
2. The renderer automatically reads the count of frames present in each folder and loops them smoothly at configured frame rates.
3. If any frames are absent, the built-in procedural renderer gracefully handles rendering.
