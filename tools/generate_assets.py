"""Asset generation script for Desktop Pet.
Generates cute, high-resolution chibi bulldozer sprite frames with transparent backgrounds.
Uses Pillow to create clean, polished 2D cartoon sprites matching the reference image.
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
    Renders a single frame of the cute bulldozer pet matching the reference design.
    facing_right=True renders facing right (shovel on right side).
    """
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    # Animation offsets based on state and frame
    bounce_y = 0
    tread_phase = 0.0
    blade_offset_y = 0
    beacon_glow = False
    smoke_puffs = []
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
        beacon_glow = (frame_idx % 2 == 1)
        smoke_puffs = [
            (21, 20 - frame_idx * 4, 4 + frame_idx * 2, 180 - frame_idx * 35)
        ]

    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        tread_phase = (frame_idx / 6.0) * math.pi * 2
        blade_offset_y = -1 if (frame_idx % 3 == 0) else 1
        beacon_glow = True
        smoke_puffs = [
            (21 - frame_idx * 2, 22 - (frame_idx % 4) * 5, 5 + (frame_idx % 3) * 2, 200 - (frame_idx % 4) * 40)
        ]

    elif state == "turn":
        bounce_y = 1
        tread_phase = frame_idx * 1.5

    elif state == "sleep":
        bounce_y = 0
        blade_offset_y = 3
        z_offset = frame_idx * 4
        emotes.append(("Z", 75, 25 - z_offset, 140 + frame_idx * 25))
        if frame_idx >= 2:
            emotes.append(("z", 88, 16 - z_offset, 120 + frame_idx * 20))

    elif state == "drag":
        bounce_y = -3
        blade_offset_y = 4
        emotes.append(("sweat", 48, 28, 220))

    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        blade_offset_y = -6 if (frame_idx in (1, 2)) else 0
        beacon_glow = True
        emotes.append(("heart", 65, 12, 240))

    # --- Draw Smoke Puffs ---
    for (sx, sy, srad, salpha) in smoke_puffs:
        if sy > 0 and salpha > 0:
            draw.ellipse(
                [sx - srad, sy - srad + bounce_y, sx + srad, sy + srad + bounce_y],
                fill=(220, 225, 235, max(0, min(255, salpha))),
                outline=(190, 200, 215, max(0, min(255, salpha)))
            )

    # --- 1. Exhaust Pipe (Rear behind cabin) ---
    ex_x = 20
    ex_y = 30 + bounce_y
    draw.rectangle([ex_x, ex_y, ex_x + 5, ex_y + 20], fill=(70, 75, 85), outline=(35, 40, 48))
    draw.rectangle([ex_x - 1, ex_y - 2, ex_x + 6, ex_y + 1], fill=(50, 55, 62))

    # --- 2. Colors ---
    yellow_main = (250, 195, 30)       # Rich golden yellow matching image
    yellow_light = (255, 235, 120)
    border_color = (175, 110, 10)

    # --- 3. Cabin (Rises above the rear-middle of chassis) ---
    cab_x0 = 24
    cab_y0 = 16 + bounce_y
    cab_x1 = 78
    cab_y1 = 52 + bounce_y

    draw.rounded_rectangle(
        [cab_x0, cab_y0, cab_x1, cab_y1],
        radius=7,
        fill=yellow_main,
        outline=border_color,
        width=2
    )

    # Cabin Roof Highlight
    draw.line([cab_x0 + 4, cab_y0 + 2, cab_x1 - 4, cab_y0 + 2], fill=yellow_light, width=2)

    # --- 4. Main Chassis Lower Body (Yellow bar spanning tracks) ---
    chassis_x0 = 14
    chassis_y0 = 44 + bounce_y
    chassis_x1 = 110
    chassis_y1 = 68 + bounce_y

    draw.rounded_rectangle(
        [chassis_x0, chassis_y0, chassis_x1, chassis_y1],
        radius=6,
        fill=yellow_main,
        outline=border_color,
        width=2
    )

    # Chassis highlight line
    draw.line([chassis_x0 + 4, chassis_y0 + 2, chassis_x1 - 4, chassis_y0 + 2], fill=yellow_light, width=2)

    # Front hood step line
    draw.line([78, cab_y1 - 2, chassis_x1 - 3, cab_y1 - 2], fill=(235, 150, 15), width=1)

    # --- 5. Roof Amber Beacon Light (Centered on cabin roof) ---
    beacon_color = (255, 140, 0) if beacon_glow else (225, 95, 0)
    draw.rounded_rectangle([47, cab_y0 - 6, 55, cab_y0], radius=2, fill=beacon_color, outline=(135, 45, 0))
    draw.rectangle([49, cab_y0 - 5, 53, cab_y0 - 3], fill=(255, 225, 90))
    if beacon_glow:
        draw.ellipse([43, cab_y0 - 10, 59, cab_y0 + 2], outline=(255, 215, 60, 160))

    # --- 6. Large Blue Window (Iconic matching the user image) ---
    win_x0 = cab_x0 + 7
    win_y0 = cab_y0 + 6
    win_x1 = cab_x1 - 7
    win_y1 = cab_y1 - 5

    # Blue glass frame
    draw.rounded_rectangle(
        [win_x0 - 1, win_y0 - 1, win_x1 + 1, win_y1 + 1],
        radius=5,
        fill=(2, 132, 199),      # #0284c7
        outline=(14, 116, 144)
    )

    # Two-tone sky blue glass gradient effect
    mid_win_y = (win_y0 + win_y1) // 2
    draw.rounded_rectangle(
        [win_x0, win_y0, win_x1, win_y1],
        radius=4,
        fill=(56, 189, 248)       # #38bdf8
    )
    # Top lighter blue half
    draw.rounded_rectangle(
        [win_x0, win_y0, win_x1, mid_win_y],
        radius=4,
        fill=(125, 211, 252)      # #7dd3fc
    )

    # Crisp white reflection sheen
    draw.line([win_x0 + 3, win_y0 + 3, win_x0 + 18, win_y0 + 3], fill=(255, 255, 255, 240), width=2)
    draw.line([win_x0 + 3, win_y0 + 3, win_x0 + 3, win_y0 + 11], fill=(255, 255, 255, 240), width=2)

    # Sleep or emote in window if applicable
    eye_x = (win_x0 + win_x1) // 2 + 2
    eye_y = (win_y0 + win_y1) // 2 + 1
    if state == "sleep":
        draw.arc([eye_x - 6, eye_y - 4, eye_x + 6, eye_y + 4], start=180, end=360, fill=(15, 23, 42), width=2)
    elif state == "interact":
        draw.arc([eye_x - 6, eye_y - 5, eye_x + 6, eye_y + 5], start=180, end=360, fill=(15, 23, 42), width=2)
        draw.ellipse([eye_x - 9, eye_y + 4, eye_x - 3, eye_y + 7], fill=(255, 140, 160, 200))

    # --- 7. Front Snowplow Blade Assembly ---
    blade_x0 = 114
    blade_y0 = 46 + bounce_y + blade_offset_y
    blade_x1 = 126
    blade_y1 = 94 + bounce_y + blade_offset_y

    # Hydraulic arm
    draw.line([chassis_x1 - 4, 62 + bounce_y, blade_x0, 68 + bounce_y], fill=(100, 116, 139), width=5)
    draw.line([chassis_x1 - 4, 62 + bounce_y, blade_x0, 68 + bounce_y], fill=(148, 163, 184), width=2)
    draw.ellipse([chassis_x1 - 7, 59 + bounce_y, chassis_x1 - 1, 65 + bounce_y], fill=(51, 65, 85))

    # Curved steel snow blade
    blade_pts = [
        (blade_x0, blade_y0 + 4),
        (blade_x1 - 3, blade_y0),
        (blade_x1, blade_y1 - 6),
        (blade_x1 - 2, blade_y1),
        (blade_x0, blade_y1),
        (blade_x0 - 2, blade_y0 + 10),
    ]
    draw.polygon(blade_pts, fill=(203, 213, 225), outline=(100, 116, 139))
    draw.line([blade_x0, blade_y1, blade_x1, blade_y1], fill=(241, 245, 249), width=2)
    draw.line([blade_x0 + 1, blade_y0 + 5, blade_x1 - 4, blade_y0 + 2], fill=(255, 255, 255), width=2)

    # --- 8. Caterpillar Treads (4 Silver Wheels) ---
    track_x0 = 12
    track_y0 = 66
    track_x1 = 106
    track_y1 = 94

    # Dark outer rubber belt
    draw.rounded_rectangle(
        [track_x0, track_y0, track_x1, track_y1],
        radius=14,
        fill=(30, 41, 59),       # Dark slate belt
        outline=(15, 23, 42),
        width=2
    )

    # Inner trench
    draw.rounded_rectangle(
        [track_x0 + 3, track_y0 + 3, track_x1 - 3, track_y1 - 3],
        radius=11,
        fill=(51, 65, 85)
    )

    # Rolling tread ridges on the belt
    ridge_count = 14
    for r in range(ridge_count):
        rel_pos = ((r / float(ridge_count)) + (tread_phase / (2 * math.pi))) % 1.0
        # Bottom tread segment
        if 0.1 <= rel_pos <= 0.9:
            rx = track_x0 + int(rel_pos * (track_x1 - track_x0))
            draw.line([rx, track_y1 - 2, rx, track_y1 + 1], fill=(15, 23, 42), width=2)
        # Top tread segment
        elif rel_pos < 0.1 or rel_pos > 0.9:
            rx = track_x0 + int(((rel_pos + 0.5) % 1.0) * (track_x1 - track_x0))
            draw.line([rx, track_y0 - 1, rx, track_y0 + 2], fill=(15, 23, 42), width=2)

    # 4 Identical Silver Wheels
    wheel_centers = [25, 47, 69, 91]
    wheel_radius = 9.5
    wy = 80.0

    for wx in wheel_centers:
        # Silver rim
        draw.ellipse(
            [wx - wheel_radius, wy - wheel_radius, wx + wheel_radius, wy + wheel_radius],
            fill=(226, 232, 240),
            outline=(100, 116, 139),
            width=1
        )
        draw.ellipse(
            [wx - wheel_radius + 2, wy - wheel_radius + 2, wx + wheel_radius - 2, wy + wheel_radius - 2],
            outline=(148, 163, 184),
            width=1
        )
        # Dark hub center
        draw.ellipse(
            [wx - 3.5, wy - 3.5, wx + 3.5, wy + 3.5],
            fill=(30, 41, 59)
        )
        # Rotating spokes
        spoke_rot = tread_phase
        for i in range(4):
            ang = spoke_rot + i * (math.pi / 2)
            p1x = wx + int(math.cos(ang) * 4)
            p1y = wy + int(math.sin(ang) * 4)
            p2x = wx + int(math.cos(ang) * (wheel_radius - 2.5))
            p2y = wy + int(math.sin(ang) * (wheel_radius - 2.5))
            draw.line([p1x, p1y, p2x, p2y], fill=(71, 85, 105), width=2)

    # --- Draw Emotes (Zzz, Sweat, Heart) ---
    for emote_type, ex, ey, ealpha in emotes:
        if emote_type == "Z":
            draw.text((ex, ey), "Z", fill=(100, 200, 255, min(255, ealpha)))
        elif emote_type == "z":
            draw.text((ex, ey), "z", fill=(140, 220, 255, min(255, ealpha)))
        elif emote_type == "sweat":
            draw.ellipse([ex, ey, ex + 6, ey + 8], fill=(80, 170, 255, ealpha))
            draw.polygon([(ex + 3, ey - 3), (ex, ey + 2), (ex + 6, ey + 2)], fill=(80, 170, 255, ealpha))
        elif emote_type == "heart":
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
