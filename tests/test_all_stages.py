"""Comprehensive automated test suite for Desktop Pet.
Verifies Stages 1 through 8:
- SettingsManager persistence
- WindowsIntegration APIs
- PetRenderer assets & fallback
- MovementController physics & boundaries
- AnimationController state machine
- Snowfall particle system
- InteractionHandler & Context Menu
- SettingsDialog & SystemTray UI components
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

# Ensure workspace root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# Create QApplication instance if not present
app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

from src.settings_manager import SettingsManager, DEFAULT_SETTINGS
from src.windows_integration import WindowsIntegration
from src.pet_renderer import PetRenderer
from src.animation_controller import AnimationController, AnimationState
from src.movement_controller import MovementController, RoamMode
from src.snow_system import Snowflake, SnowOverlayWindow
from src.pet_window import PetWindow
from src.settings_dialog import SettingsDialog
from src.system_tray import SystemTray


class TestDesktopPetStages(unittest.TestCase):
    """Test suite covering all desktop pet subsystems."""

    def setUp(self):
        self.temp_config = BASE_DIR / "config" / "test_settings.json"
        self.settings = SettingsManager(config_path=self.temp_config)

    def tearDown(self):
        if self.temp_config.exists():
            try:
                self.temp_config.unlink()
            except Exception:
                pass

    # --- Stage 1 & 7: Settings Manager ---
    def test_settings_manager_defaults_and_persistence(self):
        # Verify defaults
        self.assertTrue(self.settings.get("roaming_enabled"))
        self.assertEqual(self.settings.get("roam_mode"), "floor")
        self.assertEqual(self.settings.get("pet_scale"), 0.46)
        self.assertFalse(self.settings.get("always_on_top"))

        # Update and save
        self.settings.set("movement_speed", 4.2)
        self.settings.set("snow_enabled", False)
        self.assertEqual(self.settings.get("movement_speed"), 4.2)
        self.assertFalse(self.settings.get("snow_enabled"))

        # Reload from disk
        new_manager = SettingsManager(config_path=self.temp_config)
        self.assertEqual(new_manager.get("movement_speed"), 4.2)
        self.assertFalse(new_manager.get("snow_enabled"))

        # Reset to defaults
        new_manager.reset_to_defaults()
        self.assertEqual(new_manager.get("movement_speed"), DEFAULT_SETTINGS["movement_speed"])

    # --- Stage 2: Pet Rendering ---
    def test_pet_renderer_assets_and_fallback(self):
        renderer = PetRenderer()

        # Check frame counts for all states
        for state in ("idle", "walk", "turn", "sleep", "drag", "interact"):
            count = renderer.get_frame_count(state)
            self.assertGreater(count, 0, f"Frame count for {state} should be > 0")

            # Check right-facing pixmap
            pm_right = renderer.get_pixmap(state, 0, facing_right=True, scale=1.0)
            self.assertFalse(pm_right.isNull(), f"Pixmap right for {state} is null")
            self.assertEqual(pm_right.width(), 140)
            self.assertEqual(pm_right.height(), 100)

            # Check left-facing pixmap
            pm_left = renderer.get_pixmap(state, 0, facing_right=False, scale=1.0)
            self.assertFalse(pm_left.isNull(), f"Pixmap left for {state} is null")

            # Check scaled pixmap
            pm_scaled = renderer.get_pixmap(state, 0, facing_right=True, scale=1.5)
            self.assertEqual(pm_scaled.width(), int(140 * 1.5))
            self.assertEqual(pm_scaled.height(), int(100 * 1.5))

        # Check procedural fallback rendering works without errors
        pm_fallback = renderer._render_procedural_fallback("idle", 0, True, 1.0)
        self.assertFalse(pm_fallback.isNull())

        # Check vehicle models (train, bus, fire_truck, police_car, sports_car, cycle)
        from src.pet_renderer import VEHICLES
        self.assertIn("cycle", VEHICLES)
        for v_id in VEHICLES:
            renderer.set_vehicle(v_id)
            self.assertEqual(renderer.vehicle_type, v_id)
            pm_v = renderer.get_pixmap("idle", 0, facing_right=True, scale=1.0)
            self.assertFalse(pm_v.isNull(), f"Vehicle {v_id} idle pixmap is null")
            pm_walk = renderer.get_pixmap("walk", 1, facing_right=False, scale=1.0)
            self.assertFalse(pm_walk.isNull(), f"Vehicle {v_id} walk pixmap is null")

    # --- Stage 3: Movement Controller ---
    def test_movement_controller_physics_and_bounds(self):
        work_area = (0, 0, 1920, 1040)
        mov = MovementController(pet_width=140, pet_height=100, work_area=work_area)

        # Floor y should be 1040 - 100 = 940
        self.assertEqual(mov.floor_y, 940)

        # Set position
        mov.set_position(500, 940)
        self.assertEqual(mov.x, 500)
        self.assertEqual(mov.y, 940)

        # Test dragging
        mov.start_dragging()
        self.assertTrue(mov._is_dragging)
        mov.update_drag_position(600, 400)
        self.assertEqual(mov.x, 600)
        self.assertEqual(mov.y, 400)

        # Release in air -> should trigger falling
        mov.end_dragging()
        self.assertFalse(mov._is_dragging)
        self.assertTrue(mov._is_falling)

        # Simulate physics steps until landed on floor
        for _ in range(120):  # ~2 seconds of physics
            mov._physics_step()
            if not mov._is_falling:
                break

        self.assertFalse(mov._is_falling)
        self.assertEqual(mov.y, mov.floor_y)

    # --- Stage 4: Animation Controller ---
    def test_animation_controller_transitions(self):
        anim = AnimationController()

        self.assertEqual(anim.current_state, AnimationState.IDLE)
        anim.set_state(AnimationState.WALK)
        self.assertEqual(anim.current_state, AnimationState.WALK)

        # Turn transition
        anim.set_facing_right(False, trigger_turn=True)
        self.assertEqual(anim.current_state, AnimationState.TURN)
        self.assertFalse(anim.is_facing_right)

        # Complete turn frames
        for _ in range(5):
            anim._on_tick()
        # Should return to WALK
        self.assertEqual(anim.current_state, AnimationState.WALK)

        # Play interaction
        anim.play_interaction()
        self.assertEqual(anim.current_state, AnimationState.INTERACT)

    # --- Stage 5: Snow Particle System ---
    def test_snow_particle_system(self):
        flake = Snowflake(screen_w=1920, screen_h=1080, spawn_at_top=True)
        self.assertLess(flake.y, 0)
        initial_y = flake.y

        # Update flake
        flake.update(dt=0.1, screen_w=1920, screen_h=1080, time_sec=1.0)
        self.assertGreater(flake.y, initial_y)

        # Overlay window test
        overlay = SnowOverlayWindow()
        overlay.set_intensity(50)
        overlay.set_active(True)
        self.assertEqual(len(overlay._particles), 50)
        self.assertGreater(len(overlay._snow_bank), 0)
        self.assertEqual(overlay.MAX_DEPTH, 8.5)
        self.assertGreater(max(overlay._snow_bank), 2.0)
        self.assertLessEqual(max(overlay._snow_bank), overlay.MAX_DEPTH)

        # Test plowing (Bulldozer-exclusive)
        ground_y = overlay._get_ground_y()
        temp_cfg = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
        temp_cfg.write("{}")
        temp_cfg.close()
        from src.settings_manager import SettingsManager
        test_settings = SettingsManager(config_path=temp_cfg.name)
        test_settings.set("vehicle_type", "bulldozer")
        overlay.settings = test_settings
        overlay.plow_snow(pet_x=100, pet_y=ground_y - 32, pet_w=44, pet_h=32, facing_right=True)
        self.assertGreater(max(overlay._snow_bank), 8.5, "Bulldozer should push and collect a snow mound > 8.5px")

        # Reset mound when switching away from bulldozer
        overlay.reset_plowed_mound()
        self.assertLessEqual(max(overlay._snow_bank), overlay.MAX_DEPTH)

        # Non-bulldozer vehicles (e.g. train, bus) do NOT plow or collect snow
        test_settings.set("vehicle_type", "train")
        bank_snapshot = list(overlay._snow_bank)
        overlay.plow_snow(pet_x=100, pet_y=ground_y - 32, pet_w=44, pet_h=32, facing_right=True)
        self.assertEqual(overlay._snow_bank, bank_snapshot, "Non-bulldozer vehicle must not collect or alter snow bank")
        try:
            os.remove(temp_cfg.name)
        except OSError:
            pass

        # Stage 5.1: WindowLedge physics & gradual accumulation
        from src.snow_system import CascadingSnow, WindowLedge
        ledge = WindowLedge(hwnd=12345, x1=200.0, x2=400.0, y=150.0)
        # 1. New ledge starts clean (0.0 depth everywhere)
        self.assertEqual(max(ledge.depths), 0.0)

        # 2. Snow accumulates gradually as flakes land
        for _ in range(6):
            ledge.add_snow(250.0, 0.22)
        self.assertGreater(max(ledge.depths), 0.35)
        self.assertLess(max(ledge.depths), 2.0)  # Gathers slowly, not popping in

        # 3. Extending window wider: new section stays strictly 0.0!
        prev_depth_mid = ledge.get_surface_y(250.0)
        ledge.update_position(new_x1=200.0, new_x2=600.0, new_y=150.0)
        # Old snow preserved
        self.assertEqual(ledge.get_surface_y(250.0), prev_depth_mid)
        # Newly extended section is bare (0.0)
        self.assertEqual(ledge.get_surface_y(550.0), 150.0)

        # 4. Shrinking window drops snow chunks (even when resizing slowly by 1px steps)
        slow_ledge = WindowLedge(hwnd=9999, x1=100.0, x2=300.0, y=200.0)
        for _ in range(6):
            slow_ledge.add_snow(290.0, 0.22)
        slow_dropped = []
        def on_slow_drop(x, y, d, *args, **kwargs):
            slow_dropped.append((x, y, d))
        for s in range(1, 20):
            slow_ledge.update_position(100.0, 300.0 - s * 1.0, 200.0, drop_callback=on_slow_drop)
        self.assertGreater(len(slow_dropped), 0)

        # 5. Multi-tab cascading: upper tab drops snow onto lower tab
        upper_tab = WindowLedge(hwnd=7001, x1=400.0, x2=800.0, y=200.0)
        lower_tab = WindowLedge(hwnd=7002, x1=300.0, x2=700.0, y=400.0)
        for _ in range(10):
            upper_tab.add_snow(500.0, 0.35)
        cascade_ball = CascadingSnow(
            x=500.0, y=205.0, depth_or_radius=5.0, vx=0.0, vy=30.0, is_snowball=True, source_hwnd=7001
        )
        for _ in range(250):
            if not cascade_ball.update(0.016, [upper_tab, lower_tab], ground_y=800.0):
                break
        self.assertGreater(max(lower_tab.depths), 0.0, "Cascade must deposit snow on lower tab!")

        # 6. Real-time window ledge snow accumulation and boundary capping
        test_tab = WindowLedge(hwnd=7003, x1=100.0, x2=500.0, y=250.0)
        for i in range(120):
            test_tab.add_snow(100.0 + i * 3.0, 2.5)
        self.assertGreater(max(test_tab.depths), 1.0, "Window ledge should accumulate snow")
        self.assertLessEqual(max(test_tab.depths), 11.0, "Snow depth should not exceed max ledge limit")

        overlay._on_tick()
        overlay.set_active(False)
        self.assertEqual(len(overlay._particles), 0)
        overlay.close()
        overlay.deleteLater()

    # --- Stage 6, 7 & 8: Pet Window, Context Menu & Tray ---
    def test_pet_window_and_components(self):
        pet_win = PetWindow(self.settings)
        self.assertIsNotNone(pet_win.renderer)
        self.assertIsNotNone(pet_win.movement)
        self.assertIsNotNone(pet_win.animation)
        self.assertIsNotNone(pet_win.interaction)

        # Verify initial size matches 64x46 (compact 46% scale)
        self.assertEqual(pet_win.width(), 64)
        self.assertEqual(pet_win.height(), 46)

        # Reset position
        pet_win.reset_position()
        self.assertGreater(pet_win.y(), 0)

        # Settings Dialog
        dialog = SettingsDialog(self.settings)
        self.assertEqual(dialog.slider_speed.value(), 25)
        self.assertEqual(dialog.slider_scale.value(), 46)

        # System Tray
        tray = SystemTray(self.settings)
        self.assertIsNotNone(tray.menu)

        # Windows integration metrics
        work_area = WindowsIntegration.get_desktop_work_area()
        self.assertEqual(len(work_area), 4)
        self.assertGreater(work_area[2], 0)
        self.assertGreater(work_area[3], 0)

        pet_win.close()
        pet_win.deleteLater()
        dialog.close()
        dialog.deleteLater()
        tray.deleteLater()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestDesktopPetStages)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
