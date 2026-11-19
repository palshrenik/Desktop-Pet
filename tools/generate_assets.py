"""Asset generation script for Desktop Pet.
Generates cute, high-resolution chibi bulldozer sprite frames with transparent backgrounds.
Uses Pillow to create clean, polished 2D cartoon sprites.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from PIL import Image, ImageDraw


BASE_WIDTH = 140
BASE_HEIGHT = 100


def create_canvas() -> Image.Image:
    """Create a blank RGBA canvas."""
    return Image.new("RGBA", (BASE_WIDTH, BASE_HEIGHT), (0, 0, 0, 0))


def draw_cute_bulldozer(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """
    Renders a single frame of the cute bulldozer pet.
    facing_right=True renders facing right (shovel on right side).
    """
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    # Animation offsets based on state and frame
    bounce_y = 0
    tread_phase = 0.0
    blade_offset_y = 0
    eye_state = "open"  # "open", "blink", "sleep", "surprised", "happy"
    smoke_puffs = []
    beacon_glow = False
    emotes = []

    if state == "idle":
        # Subtle gentle breathing/idling vibration
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
        eye_state = "blink" if (frame_idx == 2) else "open"
        smoke_puffs = [
            (25, 20 - frame_idx * 4, 4 + frame_idx * 2, 180 - frame_idx * 35)
        ]
        beacon_glow = (frame_idx % 2 == 1)

    elif state == "walk":
        # Rhythmic driving bounce and tread rolling
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        tread_phase = (frame_idx / 6.0) * math.pi * 2
        blade_offset_y = -1 if (frame_idx % 3 == 0) else 1
        smoke_puffs = [
            (25 - frame_idx * 2, 22 - (frame_idx % 4) * 5, 5 + (frame_idx % 3) * 2, 200 - (frame_idx % 4) * 40)
        ]
        beacon_glow = True

    elif state == "turn":
        bounce_y = 1
        tread_phase = frame_idx * 1.5
        eye_state = "open"

    elif state == "sleep":
        bounce_y = 0
        blade_offset_y = 3
        eye_state = "sleep"
        # Floating Zzz
        z_offset = frame_idx * 4
        emotes.append(("Z", 75, 25 - z_offset, 140 + frame_idx * 25))
        if frame_idx >= 2:
            emotes.append(("z", 88, 16 - z_offset, 120 + frame_idx * 20))

    elif state == "drag":
        bounce_y = -3
        blade_offset_y = 4
        eye_state = "surprised"
        # Sweat drop
        emotes.append(("sweat", 48, 28, 220))

    elif state == "interact":
        # Cheerful jump!
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        blade_offset_y = -6 if (frame_idx in (1, 2)) else 0
        eye_state = "happy"
        beacon_glow = True
        # Heart emote above cabin
        emotes.append(("heart", 65, 12, 240))

    # --- Draw Smoke Puffs ---
    for (sx, sy, srad, salpha) in smoke_puffs:
        if sy > 0 and salpha > 0:
            draw.ellipse(
                [sx - srad, sy - srad + bounce_y, sx + srad, sy + srad + bounce_y],
                fill=(220, 225, 235, max(0, min(255, salpha))),
                outline=(190, 200, 215, max(0, min(255, salpha)))
            )

    # --- Exhaust Pipe (Rear top) ---
    ex_x = 24
    ex_y = 35 + bounce_y
    draw.rectangle([ex_x, ex_y, ex_x + 6, ex_y + 18], fill=(90, 95, 105), outline=(50, 55, 60))
    draw.rectangle([ex_x - 1, ex_y - 2, ex_x + 7, ex_y + 2], fill=(70, 75, 80))

    # --- Main Chassis Body (Yellow Dozer) ---
    body_x0 = 22
    body_y0 = 42 + bounce_y
    body_x1 = 100
    body_y1 = 78 + bounce_y

    # Main yellow chassis
    draw.rounded_rectangle(
        [body_x0, body_y0, body_x1, body_y1],
        radius=8,
        fill=(252, 196, 25),      # Golden sunny yellow
        outline=(190, 140, 10),   # Darker warm border
        width=2
    )

    # Engine compartment lines / vents (rear half)
    for vx in (30, 36, 42):
        draw.line([vx, body_y0 + 12, vx, body_y0 + 26], fill=(215, 155, 15), width=2)

    # --- Cabin (Front-center top) ---
    cab_x0 = 50
    cab_y0 = 22 + bounce_y
    cab_x1 = 94
    cab_y1 = 52 + bounce_y

    # Cabin outer structure
    draw.rounded_rectangle(
        [cab_x0, cab_y0, cab_x1, cab_y1],
        radius=6,
        fill=(255, 212, 59),
        outline=(190, 140, 10),
        width=2
    )

    # Roof warning beacon
    beacon_color = (255, 120, 0) if beacon_glow else (200, 80, 0)
    draw.rounded_rectangle([68, cab_y0 - 5, 76, cab_y0], radius=2, fill=beacon_color, outline=(150, 50, 0))
    if beacon_glow:
        # Glow halo
        draw.ellipse([64, cab_y0 - 8, 80, cab_y0 + 2], outline=(255, 200, 50, 160))

    # Cabin Window (large, friendly glass)
    win_x0 = cab_x0 + 6
    win_y0 = cab_y0 + 6
    win_x1 = cab_x1 - 5
    win_y1 = cab_y1 - 4
    draw.rounded_rectangle(
        [win_x0, win_y0, win_x1, win_y1],
        radius=4,
        fill=(40, 60, 85),        # Deep tint glass
        outline=(30, 45, 65),
        width=1
    )

    # Window reflection highlight
    draw.line([win_x0 + 3, win_y0 + 3, win_x0 + 12, win_y0 + 3], fill=(130, 180, 230, 200), width=1)

    # --- Cute Face / Eyes in Window ---
    eye_x = win_x0 + 18
    eye_y = win_y0 + 11

    if eye_state == "open":
        # Cute large anime eye
        draw.ellipse([eye_x - 5, eye_y - 6, eye_x + 5, eye_y + 6], fill=(255, 255, 255))
        draw.ellipse([eye_x - 3, eye_y - 4, eye_x + 4, eye_y + 4], fill=(35, 70, 120))
        # Eye shine
        draw.ellipse([eye_x - 1, eye_y - 4, eye_x + 2, eye_y - 1], fill=(255, 255, 255))

    elif eye_state == "blink":
        # Narrow horizontal line
        draw.line([eye_x - 5, eye_y, eye_x + 5, eye_y], fill=(240, 240, 250), width=2)

    elif eye_state == "sleep":
        # Peaceful closed arc: ^
        draw.arc([eye_x - 5, eye_y - 4, eye_x + 5, eye_y + 4], start=180, end=360, fill=(240, 240, 250), width=2)

    elif eye_state == "surprised":
        # Wide round dot
        draw.ellipse([eye_x - 6, eye_y - 6, eye_x + 6, eye_y + 6], fill=(255, 255, 255))
        draw.ellipse([eye_x - 2, eye_y - 2, eye_x + 2, eye_y + 2], fill=(20, 20, 20))

    elif eye_state == "happy":
        # Cheerful curve ^ and blush
        draw.arc([eye_x - 6, eye_y - 5, eye_x + 6, eye_y + 5], start=180, end=360, fill=(255, 255, 255), width=2)
        # Pink cheek blush
        draw.ellipse([eye_x - 8, eye_y + 4, eye_x - 2, eye_y + 7], fill=(255, 130, 150, 180))

    # --- Front Blade / Shovel Arms & Scoop ---
    blade_x0 = 102
    blade_y0 = 54 + bounce_y + blade_offset_y
    blade_x1 = 120
    blade_y1 = 88 + bounce_y + blade_offset_y

    # Hydraulic piston arm from chassis to blade
    piston_arm_y = 66 + bounce_y + (blade_offset_y // 2)
    draw.line([75, piston_arm_y, blade_x0, blade_y0 + 12], fill=(160, 165, 175), width=4)
    draw.line([75, piston_arm_y, blade_x0, blade_y0 + 12], fill=(220, 225, 230), width=2)
    # Pivot joint bolts
    draw.ellipse([73, piston_arm_y - 2, 77, piston_arm_y + 2], fill=(70, 75, 80))

    # Dozer Blade (Curved steel scoop)
    blade_pts = [
        (blade_x0, blade_y0),
        (blade_x1 - 4, blade_y0 + 2),
        (blade_x1, blade_y1 - 6),
        (blade_x1 - 2, blade_y1),
        (blade_x0, blade_y1),
    ]
    draw.polygon(blade_pts, fill=(185, 192, 202), outline=(100, 108, 120))
    # Blade bottom cutting edge
    draw.line([blade_x0, blade_y1, blade_x1, blade_y1], fill=(240, 245, 250), width=2)

    # --- Caterpillar Treads / Wheels Assembly ---
    track_x0 = 14
    track_y0 = 68
    track_x1 = 98
    track_y1 = 94

    # Track dark rubber outer band
    draw.rounded_rectangle(
        [track_x0, track_y0, track_x1, track_y1],
        radius=13,
        fill=(42, 45, 50),
        outline=(25, 28, 32),
        width=2
    )

    # Inner track space
    draw.rounded_rectangle(
        [track_x0 + 4, track_y0 + 4, track_x1 - 4, track_y1 - 4],
        radius=9,
        fill=(65, 70, 78)
    )

    # Wheels inside tracks: Left, Center, Right wheels
    wheels = [(track_x0 + 14, 81), (track_x0 + 42, 81), (track_x1 - 14, 81)]
    wheel_radius = 9

    for (wx, wy) in wheels:
        # Wheel rim
        draw.ellipse([wx - wheel_radius, wy - wheel_radius, wx + wheel_radius, wy + wheel_radius],
                     fill=(245, 190, 25), outline=(180, 130, 10), width=1)
        # Hub cap
        draw.ellipse([wx - 3, wy - 3, wx + 3, wy + 3], fill=(50, 55, 60))

        # Rotating spokes when walking
        if state == "walk" or tread_phase != 0.0:
            spoke_angle = tread_phase
            for i in range(3):
                ang = spoke_angle + (i * math.pi * 2 / 3)
                sx = wx + int(math.cos(ang) * (wheel_radius - 2))
                sy = wy + int(math.sin(ang) * (wheel_radius - 2))
                draw.line([wx, wy, sx, sy], fill=(120, 90, 10), width=2)

    # Tread ridges on the track belt (rolling animation!)
    ridge_count = 14
    track_perimeter = (track_x1 - track_x0) * 2
    for r in range(ridge_count):
        rel_pos = ((r / float(ridge_count)) + (tread_phase / (2 * math.pi))) % 1.0
        # Bottom tread segment
        if 0.1 <= rel_pos <= 0.9:
            rx = track_x0 + int(rel_pos * (track_x1 - track_x0))
            draw.line([rx, track_y1 - 2, rx, track_y1 + 1], fill=(20, 22, 25), width=2)
        # Top tread segment
        elif rel_pos < 0.1 or rel_pos > 0.9:
            rx = track_x0 + int(((rel_pos + 0.5) % 1.0) * (track_x1 - track_x0))
            draw.line([rx, track_y0 - 1, rx, track_y0 + 2], fill=(20, 22, 25), width=2)

    # --- Draw Emotes (Zzz, Sweat, Heart) ---
    for emote_type, ex, ey, ealpha in emotes:
        if emote_type == "Z":
            # Stylized Z
            draw.text((ex, ey), "Z", fill=(100, 200, 255, min(255, ealpha)))
        elif emote_type == "z":
            draw.text((ex, ey), "z", fill=(140, 220, 255, min(255, ealpha)))
        elif emote_type == "sweat":
            # Blue teardrop
            draw.ellipse([ex, ey, ex + 6, ey + 8], fill=(80, 170, 255, ealpha))
            draw.polygon([(ex + 3, ey - 3), (ex, ey + 2), (ex + 6, ey + 2)], fill=(80, 170, 255, ealpha))
        elif emote_type == "heart":
            # Cute mini pink heart
            draw.ellipse([ex - 5, ey - 5, ex, ey], fill=(255, 80, 120, ealpha))
            draw.ellipse([ex, ey - 5, ex + 5, ey], fill=(255, 80, 120, ealpha))
            draw.polygon([(ex - 5, ey - 2), (ex + 5, ey - 2), (ex, ey + 5)], fill=(255, 80, 120, ealpha))

    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)

    return img


def generate_all_assets() -> None:
    """Generate all frames into the assets directory."""
    base_dir = Path(__file__).resolve().parent.parent / "assets"

    configs = [
        ("idle", 4),
        ("walk", 6),
        ("turn", 3),
        ("sleep", 4),
        ("drag", 2),
        ("interact", 4),
    ]

    for state, frame_count in configs:
        folder = base_dir / "pet" / state
        folder.mkdir(parents=True, exist_ok=True)
        for idx in range(frame_count):
            img = draw_cute_bulldozer(frame_idx=idx, state=state, facing_right=True)
            out_file = folder / f"frame_{idx}.png"
            img.save(out_file, "PNG")
            print(f"Generated {out_file.relative_to(base_dir.parent)}")

    # Generate app icon & tray icon
    icons_folder = base_dir / "icons"
    icons_folder.mkdir(parents=True, exist_ok=True)
    icon_img = draw_cute_bulldozer(frame_idx=0, state="idle", facing_right=True)
    icon_path = icons_folder / "app_icon.png"
    icon_img.save(icon_path, "PNG")
    print(f"Generated {icon_path.relative_to(base_dir.parent)}")

    # Save as .ico as well
    try:
        ico_path = icons_folder / "app_icon.ico"
        icon_img.resize((64, 64), Image.Resampling.LANCZOS).save(ico_path, format="ICO")
        print(f"Generated {ico_path.relative_to(base_dir.parent)}")
    except Exception as e:
        print(f"ICO generation note: {e}")

    # Generate a snowflake template
    snow_folder = base_dir / "snow"
    snow_folder.mkdir(parents=True, exist_ok=True)
    snow_img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(snow_img)
    sdraw.ellipse([2, 2, 14, 14], fill=(255, 255, 255, 230))
    snow_file = snow_folder / "flake.png"
    snow_img.save(snow_file, "PNG")
    print(f"Generated {snow_file.relative_to(base_dir.parent)}")


if __name__ == "__main__":
    generate_all_assets()
