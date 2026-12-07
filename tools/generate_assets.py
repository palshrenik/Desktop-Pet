"""Asset generation script for Desktop Pet.
Generates cute, high-resolution chibi vehicle sprite frames with transparent backgrounds.
Supports 7 distinct vehicles:
1. Bulldozer (Mini Construction Snowplow)
2. Train (Steam Locomotive with cowcatcher & puffing steam)
3. Bus (Classic City / School Transit Bus)
4. Fire Truck (Emergency Fire Engine with ladder & beacons)
5. Police Car (Patrol Cruiser with bullbar & red/blue strobe bar)
6. Sports Car (Sleek Ferrari-Red Racer with racing stripe & spoiler)
7. Bicycle (Nimble Sky-Blue City Cycle with spinning spokes & bell)
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from PIL import Image, ImageDraw


BASE_WIDTH = 140
BASE_HEIGHT = 100

VEHICLE_TYPES = ("bulldozer", "train", "bus", "fire_truck", "police_car", "sports_car", "cycle")


def create_canvas() -> Image.Image:
    """Create a blank RGBA canvas."""
    return Image.new("RGBA", (BASE_WIDTH, BASE_HEIGHT), (0, 0, 0, 0))


def draw_common_emotes(draw: ImageDraw.ImageDraw, emotes: list) -> None:
    """Draw common expressive emote sprites (Zzz, Sweat, Heart)."""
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


# =========================================================================
# 1. BULLDOZER
# =========================================================================
def draw_cute_bulldozer(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute bulldozer pet matching the reference design."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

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

    # 1. Exhaust Pipe
    ex_x = 20
    ex_y = 30 + bounce_y
    draw.rectangle([ex_x, ex_y, ex_x + 5, ex_y + 20], fill=(70, 75, 85), outline=(35, 40, 48))
    draw.rectangle([ex_x - 1, ex_y - 2, ex_x + 6, ex_y + 1], fill=(50, 55, 62))

    # 2. Colors
    yellow_main = (250, 195, 30)
    yellow_light = (255, 235, 120)
    border_color = (175, 110, 10)

    # 3. Cabin
    cab_x0 = 24
    cab_y0 = 16 + bounce_y
    cab_x1 = 78
    cab_y1 = 52 + bounce_y

    draw.rounded_rectangle([cab_x0, cab_y0, cab_x1, cab_y1], radius=7, fill=yellow_main, outline=border_color, width=2)
    draw.line([cab_x0 + 4, cab_y0 + 2, cab_x1 - 4, cab_y0 + 2], fill=yellow_light, width=2)

    # 4. Main Chassis Lower Body
    chassis_x0 = 14
    chassis_y0 = 44 + bounce_y
    chassis_x1 = 110
    chassis_y1 = 68 + bounce_y

    draw.rounded_rectangle([chassis_x0, chassis_y0, chassis_x1, chassis_y1], radius=6, fill=yellow_main, outline=border_color, width=2)
    draw.line([chassis_x0 + 4, chassis_y0 + 2, chassis_x1 - 4, chassis_y0 + 2], fill=yellow_light, width=2)
    draw.line([78, cab_y1 - 2, chassis_x1 - 3, cab_y1 - 2], fill=(235, 150, 15), width=1)

    # 5. Roof Amber Beacon Light
    beacon_color = (255, 140, 0) if beacon_glow else (225, 95, 0)
    draw.rounded_rectangle([47, cab_y0 - 6, 55, cab_y0], radius=2, fill=beacon_color, outline=(135, 45, 0))
    draw.rectangle([49, cab_y0 - 5, 53, cab_y0 - 3], fill=(255, 225, 90))
    if beacon_glow:
        draw.ellipse([43, cab_y0 - 10, 59, cab_y0 + 2], outline=(255, 215, 60, 160))

    # 6. Large Blue Window
    win_x0 = cab_x0 + 7
    win_y0 = cab_y0 + 6
    win_x1 = cab_x1 - 7
    win_y1 = cab_y1 - 5

    draw.rounded_rectangle([win_x0 - 1, win_y0 - 1, win_x1 + 1, win_y1 + 1], radius=5, fill=(2, 132, 199), outline=(14, 116, 144))
    draw.rectangle([win_x0, win_y0, win_x1, win_y1], fill=(14, 165, 233))
    draw.polygon([(win_x0, win_y0), (win_x1, win_y0), (win_x1, win_y0 + 10), (win_x0, win_y0 + 18)], fill=(125, 211, 252))
    draw.polygon([(win_x0 + 3, win_y0 + 2), (win_x1 - 3, win_y0 + 2), (win_x1 - 3, win_y0 + 6), (win_x0 + 3, win_y0 + 11)], fill=(240, 249, 255, 230))

    # 7. Blade Support Arms
    arm_y = 57 + bounce_y + blade_offset_y
    draw.line([92, 57 + bounce_y, 114, arm_y + 4], fill=(70, 75, 85), width=4)
    draw.line([92, 57 + bounce_y, 114, arm_y + 4], fill=(130, 135, 145), width=2)
    draw.ellipse([89, 54 + bounce_y, 95, 60 + bounce_y], fill=(45, 50, 58))
    draw.ellipse([111, arm_y + 1, 117, arm_y + 7], fill=(45, 50, 58))

    # 8. Tall Silver Snowplow Blade
    blade_x = 114
    blade_top_y = 35 + bounce_y + blade_offset_y
    blade_bot_y = 88 + bounce_y + blade_offset_y
    blade_w = 15

    draw.polygon([
        (blade_x, blade_top_y),
        (blade_x + blade_w, blade_top_y + 4),
        (blade_x + blade_w - 2, blade_bot_y),
        (blade_x, blade_bot_y),
        (blade_x - 3, blade_bot_y - 2)
    ], fill=(225, 230, 238), outline=(100, 108, 120))
    draw.line([blade_x + 2, blade_top_y + 3, blade_x + 2, blade_bot_y - 2], fill=(255, 255, 255), width=2)
    draw.line([blade_x + blade_w - 1, blade_top_y + 5, blade_x + blade_w - 3, blade_bot_y - 1], fill=(148, 163, 184), width=1)
    draw.rectangle([blade_x - 2, blade_bot_y - 4, blade_x + blade_w, blade_bot_y], fill=(100, 116, 139))

    # 9. Caterpillar Track Assembly & 4 Wheels
    track_x0 = 8
    track_y0 = 62 + bounce_y
    track_x1 = 114
    track_y1 = 90 + bounce_y

    draw.rounded_rectangle([track_x0, track_y0, track_x1, track_y1], radius=14, fill=(35, 42, 54), outline=(15, 20, 28), width=3)
    draw.rounded_rectangle([track_x0 + 3, track_y0 + 3, track_x1 - 3, track_y1 - 3], radius=11, fill=(22, 27, 34))

    wheel_y = 76 + bounce_y
    wheel_radius = 11.0
    wheel_centers = [22, 46, 72, 98]

    for wx in wheel_centers:
        draw.ellipse([wx - wheel_radius, wheel_y - wheel_radius, wx + wheel_radius, wheel_y + wheel_radius], fill=(241, 245, 249), outline=(71, 85, 105), width=2)
        draw.ellipse([wx - 6.5, wheel_y - 6.5, wx + 6.5, wheel_y + 6.5], fill=(203, 213, 225), outline=(51, 65, 85), width=1)
        draw.ellipse([wx - 3, wheel_y - 3, wx + 3, wheel_y + 3], fill=(30, 41, 59))
        spoke_rot = tread_phase
        for i in range(4):
            ang = spoke_rot + i * (math.pi / 2)
            p1x = wx + int(math.cos(ang) * 4)
            p1y = wheel_y + int(math.sin(ang) * 4)
            p2x = wx + int(math.cos(ang) * (wheel_radius - 2.5))
            p2y = wheel_y + int(math.sin(ang) * (wheel_radius - 2.5))
            draw.line([p1x, p1y, p2x, p2y], fill=(71, 85, 105), width=2)

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 2. TRAIN (Steam Locomotive)
# =========================================================================
def draw_cute_train(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute steam train companion."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    bounce_y = 0
    wheel_phase = 0.0
    smoke_puffs = []
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
        smoke_puffs = [
            (82, 18 - frame_idx * 5, 5 + frame_idx * 2, 200 - frame_idx * 40),
            (72, 10 - frame_idx * 4, 7 + frame_idx * 2, 160 - frame_idx * 35)
        ]
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
        smoke_puffs = [
            (82 - frame_idx * 6, 16 - (frame_idx % 3) * 4, 6 + (frame_idx % 3) * 2, 210 - (frame_idx % 3) * 40),
            (62 - frame_idx * 5, 10 - (frame_idx % 4) * 3, 9 + (frame_idx % 3) * 2, 180 - (frame_idx % 4) * 35)
        ]
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 45, 22 - z_offset, 140 + frame_idx * 25))
        if frame_idx >= 2:
            emotes.append(("z", 58, 14 - z_offset, 120 + frame_idx * 20))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 52, 24, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        emotes.append(("heart", 68, 10, 240))
        smoke_puffs = [(82, 10, 10, 230), (70, 5, 14, 200)]

    for (sx, sy, srad, salpha) in smoke_puffs:
        if sy > -10 and salpha > 0:
            draw.ellipse(
                [sx - srad, sy - srad + bounce_y, sx + srad, sy + srad + bounce_y],
                fill=(240, 245, 255, max(0, min(255, salpha))),
                outline=(205, 215, 230, max(0, min(255, salpha)))
            )

    # 1. Cab
    cab_x0 = 18
    cab_y0 = 20 + bounce_y
    cab_x1 = 58
    cab_y1 = 66 + bounce_y

    draw.rounded_rectangle([cab_x0, cab_y0, cab_x1, cab_y1], radius=5, fill=(30, 41, 59), outline=(15, 23, 42), width=2)
    draw.rounded_rectangle([cab_x0 - 3, cab_y0 - 5, cab_x1 + 3, cab_y0 + 3], radius=3, fill=(220, 38, 38), outline=(153, 27, 27), width=1)
    win_color = (254, 240, 138) if state != "sleep" else (71, 85, 105)
    draw.rounded_rectangle([cab_x0 + 7, cab_y0 + 9, cab_x1 - 7, cab_y0 + 26], radius=4, fill=win_color, outline=(15, 23, 42), width=2)
    if state != "sleep":
        draw.line([cab_x0 + 8, cab_y0 + 17, cab_x1 - 8, cab_y0 + 17], fill=(202, 138, 4), width=1)
        draw.line([(cab_x0 + cab_x1)//2, cab_y0 + 9, (cab_x0 + cab_x1)//2, cab_y0 + 25], fill=(202, 138, 4), width=1)

    # 2. Boiler Cylinder
    boiler_x0 = 54
    boiler_y0 = 28 + bounce_y
    boiler_x1 = 104
    boiler_y1 = 66 + bounce_y

    draw.rounded_rectangle([boiler_x0, boiler_y0, boiler_x1, boiler_y1], radius=8, fill=(44, 55, 72), outline=(15, 23, 42), width=2)
    for bx in (68, 84, 98):
        draw.line([bx, boiler_y0 + 1, bx, boiler_y1 - 1], fill=(245, 158, 11), width=2)

    # 3. Smokestack
    stack_x = 80
    stack_y0 = 12 + bounce_y
    stack_y1 = boiler_y0 + 2
    draw.polygon([
        (stack_x - 4, stack_y1), (stack_x + 8, stack_y1),
        (stack_x + 9, stack_y0 + 3), (stack_x - 5, stack_y0 + 3)
    ], fill=(30, 41, 59), outline=(15, 23, 42))
    draw.rounded_rectangle([stack_x - 7, stack_y0 - 2, stack_x + 11, stack_y0 + 3], radius=2, fill=(245, 158, 11), outline=(180, 83, 9))
    draw.ellipse([63, boiler_y0 - 5, 73, boiler_y0 + 3], fill=(245, 158, 11), outline=(180, 83, 9))

    # 4. Front Headlight
    hl_x0 = boiler_x1 - 2
    hl_y0 = 36 + bounce_y
    hl_x1 = hl_x0 + 8
    hl_y1 = hl_y0 + 14
    draw.rounded_rectangle([hl_x0, hl_y0, hl_x1, hl_y1], radius=3, fill=(245, 158, 11), outline=(180, 83, 9))
    lens_color = (255, 255, 200) if state != "sleep" else (100, 116, 139)
    draw.ellipse([hl_x1 - 4, hl_y0 + 2, hl_x1 + 2, hl_y1 - 2], fill=lens_color, outline=(245, 158, 11))
    if state != "sleep":
        draw.polygon([(hl_x1 + 2, hl_y0 + 7), (hl_x1 + 18, hl_y0 - 3), (hl_x1 + 18, hl_y1 + 7)], fill=(254, 240, 138, 70))

    # 5. Red Cowcatcher / Snowplow Wedge
    plow_x0 = 98
    plow_y0 = 52 + bounce_y
    plow_x1 = 126
    plow_y1 = 78 + bounce_y
    draw.polygon([
        (plow_x0, plow_y0),
        (plow_x1, plow_y1 - 2),
        (plow_x1 - 6, plow_y1),
        (plow_x0 - 4, plow_y1)
    ], fill=(220, 38, 38), outline=(153, 27, 27))
    for px, py in [(104, 60), (112, 66), (119, 72)]:
        draw.line([px, py + bounce_y, px - 4, py + 8 + bounce_y], fill=(250, 204, 21), width=2)

    # 6. Heavy Underframe & Wheels
    chassis_y0 = 62 + bounce_y
    chassis_y1 = 70 + bounce_y
    draw.rectangle([14, chassis_y0, 108, chassis_y1], fill=(15, 23, 42))

    wheel_y = 78 + bounce_y
    wheel_centers = [32, 58, 84]
    wheel_r = 13

    for cx in wheel_centers:
        draw.ellipse([cx - wheel_r, wheel_y - wheel_r, cx + wheel_r, wheel_y + wheel_r], fill=(30, 41, 59), outline=(15, 23, 42), width=2)
        draw.ellipse([cx - wheel_r + 3, wheel_y - wheel_r + 3, cx + wheel_r - 3, wheel_y + wheel_r - 3], fill=(220, 38, 38), outline=(153, 27, 27), width=1)
        draw.ellipse([cx - 4, wheel_y - 4, cx + 4, wheel_y + 4], fill=(203, 213, 225), outline=(15, 23, 42))
        for spk in range(4):
            ang = wheel_phase + spk * (math.pi / 2)
            px = cx + int(math.cos(ang) * (wheel_r - 4))
            py = wheel_y + int(math.sin(ang) * (wheel_r - 4))
            draw.line([cx, wheel_y, px, py], fill=(245, 158, 11), width=1)

    gw_cx, gw_cy, gw_r = 104, 82 + bounce_y, 8
    draw.ellipse([gw_cx - gw_r, gw_cy - gw_r, gw_cx + gw_r, gw_cy + gw_r], fill=(30, 41, 59), outline=(15, 23, 42), width=1)
    draw.ellipse([gw_cx - 2, gw_cy - 2, gw_cx + 2, gw_cy + 2], fill=(203, 213, 225))

    rod_dx = int(math.cos(wheel_phase) * 5)
    rod_dy = int(math.sin(wheel_phase) * 5)
    rod_y = wheel_y + rod_dy
    p1 = (wheel_centers[0] + rod_dx, rod_y)
    p2 = (wheel_centers[2] + rod_dx + 8, rod_y)
    draw.line([p1[0], p1[1], p2[0], p2[1]], fill=(226, 232, 240), width=4)
    draw.line([p1[0], p1[1], p2[0], p2[1]], fill=(148, 163, 184), width=2)
    for cx in wheel_centers:
        draw.ellipse([cx + rod_dx - 3, rod_y - 3, cx + rod_dx + 3, rod_y + 3], fill=(245, 158, 11), outline=(15, 23, 42))

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 3. BUS
# =========================================================================
def draw_cute_bus(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute city/school bus."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    bounce_y = 0
    wheel_phase = 0.0
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 60, 20 - z_offset, 140 + frame_idx * 25))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 60, 22, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        emotes.append(("heart", 65, 10, 240))

    bus_x0 = 16
    bus_y0 = 24 + bounce_y
    bus_x1 = 118
    bus_y1 = 72 + bounce_y

    yellow_main = (245, 158, 11)
    yellow_light = (253, 230, 138)
    bus_outline = (180, 83, 9)

    draw.rounded_rectangle([bus_x0, bus_y0, bus_x1, bus_y1], radius=10, fill=yellow_main, outline=bus_outline, width=2)
    draw.line([bus_x0 + 8, bus_y0 + 2, bus_x1 - 8, bus_y0 + 2], fill=yellow_light, width=2)

    for rx in (45, 68, 92):
        draw.ellipse([rx - 2, bus_y0 - 3, rx + 2, bus_y0], fill=(251, 191, 36), outline=(180, 83, 9))

    ws_x0, ws_y0, ws_x1, ws_y1 = 92, bus_y0 + 8, 112, bus_y0 + 26
    draw.rounded_rectangle([ws_x0, ws_y0, ws_x1, ws_y1], radius=4, fill=(56, 189, 248), outline=(14, 116, 144), width=1)
    draw.line([ws_x0 + 3, ws_y1 - 3, ws_x1 - 3, ws_y0 + 3], fill=(255, 255, 255, 180), width=2)

    for i, px in enumerate([24, 46, 68]):
        pw_x0 = px
        pw_y0 = bus_y0 + 8
        pw_x1 = px + 18
        pw_y1 = bus_y0 + 26
        draw.rounded_rectangle([pw_x0, pw_y0, pw_x1, pw_y1], radius=3, fill=(125, 211, 252), outline=(14, 116, 144), width=1)
        if i == 1 and state != "sleep":
            draw.ellipse([pw_x0 + 6, pw_y0 + 4, pw_x0 + 12, pw_y0 + 10], fill=(15, 23, 42, 160))
            draw.chord([pw_x0 + 3, pw_y0 + 9, pw_x0 + 15, pw_y0 + 18], 0, 180, fill=(15, 23, 42, 160))
        draw.line([pw_x0 + 2, pw_y1 - 2, pw_x1 - 2, pw_y0 + 2], fill=(255, 255, 255, 140), width=1)

    belt_y0 = bus_y0 + 28
    belt_y1 = bus_y0 + 33
    draw.rectangle([bus_x0 + 2, belt_y0, bus_x1 - 2, belt_y1], fill=(30, 41, 59))
    draw.line([bus_x0 + 2, belt_y1 + 1, bus_x1 - 2, belt_y1 + 1], fill=(254, 240, 138), width=1)

    hl_color = (255, 255, 200) if state != "sleep" else (100, 116, 139)
    draw.ellipse([bus_x1 - 3, bus_y0 + 36, bus_x1 + 4, bus_y0 + 44], fill=hl_color, outline=(245, 158, 11), width=1)
    if state != "sleep":
        draw.polygon([(bus_x1 + 4, bus_y0 + 40), (bus_x1 + 20, bus_y0 + 32), (bus_x1 + 20, bus_y0 + 48)], fill=(254, 240, 138, 60))
    draw.ellipse([bus_x1 - 2, bus_y0 + 28, bus_x1 + 3, bus_y0 + 33], fill=(249, 115, 22), outline=(194, 65, 12))

    draw.rounded_rectangle([bus_x1 - 4, bus_y1 - 10, bus_x1 + 7, bus_y1 + 1], radius=3, fill=(51, 65, 85), outline=(15, 23, 42))
    draw.rounded_rectangle([bus_x0 - 3, bus_y0 + 36, bus_x0 + 2, bus_y0 + 44], radius=2, fill=(239, 68, 68), outline=(153, 27, 27))

    wheel_y = 75 + bounce_y
    wheel_r = 12
    for wx in (38, 96):
        draw.chord([wx - wheel_r - 2, wheel_y - wheel_r - 4, wx + wheel_r + 2, wheel_y + wheel_r], 180, 360, fill=(15, 23, 42))
        draw.ellipse([wx - wheel_r, wheel_y - wheel_r, wx + wheel_r, wheel_y + wheel_r], fill=(30, 41, 59), outline=(15, 23, 42), width=2)
        draw.ellipse([wx - wheel_r + 4, wheel_y - wheel_r + 4, wx + wheel_r - 4, wheel_y + wheel_r - 4], fill=(226, 232, 240), outline=(100, 116, 139))
        draw.ellipse([wx - 3, wheel_y - 3, wx + 3, wheel_y + 3], fill=(71, 85, 105))
        for spk in range(4):
            ang = wheel_phase + spk * (math.pi / 2)
            px = wx + int(math.cos(ang) * (wheel_r - 5))
            py = wheel_y + int(math.sin(ang) * (wheel_r - 5))
            draw.line([wx, wheel_y, px, py], fill=(148, 163, 184), width=1)

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 4. FIRE TRUCK
# =========================================================================
def draw_cute_fire_truck(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute fire truck."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    bounce_y = 0
    wheel_phase = 0.0
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 62, 18 - z_offset, 140 + frame_idx * 25))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 62, 20, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        emotes.append(("heart", 65, 8, 240))

    ft_x0 = 16
    ft_y0 = 26 + bounce_y
    ft_x1 = 118
    ft_y1 = 72 + bounce_y

    red_main = (220, 38, 38)
    red_outline = (153, 27, 27)

    draw.rounded_rectangle([ft_x0, ft_y0, ft_x1, ft_y1], radius=8, fill=red_main, outline=red_outline, width=2)
    draw.rectangle([ft_x0 + 2, ft_y0 + 28, ft_x1 - 2, ft_y0 + 35], fill=(255, 255, 255))
    draw.line([ft_x0 + 2, ft_y0 + 35, ft_x1 - 2, ft_y0 + 35], fill=(203, 213, 225), width=1)

    lad_x0, lad_y0, lad_x1, lad_y1 = 20, ft_y0 - 8, 86, ft_y0 - 1
    draw.rounded_rectangle([lad_x0, lad_y0, lad_x1, lad_y1], radius=2, fill=(241, 245, 249), outline=(100, 116, 139), width=1)
    for rx in range(lad_x0 + 5, lad_x1 - 3, 7):
        draw.line([rx, lad_y0, rx, lad_y1], fill=(71, 85, 105), width=2)

    b1_on = (frame_idx % 2 == 0) and state != "sleep"
    b2_on = (frame_idx % 2 == 1) and state != "sleep"
    b1_color = (255, 50, 50) if b1_on else (180, 30, 30)
    draw.rounded_rectangle([92, ft_y0 - 7, 99, ft_y0], radius=2, fill=b1_color, outline=(153, 27, 27))
    if b1_on:
        draw.ellipse([88, ft_y0 - 11, 103, ft_y0 + 4], outline=(255, 150, 150, 160))
    b2_color = (251, 191, 36) if b2_on else (180, 120, 20)
    draw.rounded_rectangle([103, ft_y0 - 7, 110, ft_y0], radius=2, fill=b2_color, outline=(180, 83, 9))
    if b2_on:
        draw.ellipse([99, ft_y0 - 11, 114, ft_y0 + 4], outline=(254, 240, 138, 160))

    ws_x0, ws_y0, ws_x1, ws_y1 = 92, ft_y0 + 7, 114, ft_y0 + 24
    draw.rounded_rectangle([ws_x0, ws_y0, ws_x1, ws_y1], radius=4, fill=(56, 189, 248), outline=(14, 116, 144), width=1)
    draw.line([ws_x0 + 2, ws_y1 - 2, ws_x1 - 2, ws_y0 + 2], fill=(255, 255, 255, 180), width=2)

    for cx in (22, 44, 66):
        draw.rounded_rectangle([cx, ft_y0 + 8, cx + 18, ft_y0 + 25], radius=2, fill=(203, 213, 225), outline=(100, 116, 139))
        for line_y in range(ft_y0 + 12, ft_y0 + 24, 4):
            draw.line([cx + 2, line_y, cx + 16, line_y], fill=(148, 163, 184), width=1)

    draw.rounded_rectangle([ft_x1 - 3, ft_y1 - 12, ft_x1 + 8, ft_y1 + 1], radius=3, fill=(226, 232, 240), outline=(100, 116, 139))
    hl_color = (255, 255, 220) if state != "sleep" else (100, 116, 139)
    draw.ellipse([ft_x1 - 2, ft_y0 + 38, ft_x1 + 5, ft_y0 + 46], fill=hl_color, outline=(180, 83, 9))

    wheel_y = 75 + bounce_y
    wheel_r = 12
    for wx in (36, 96):
        draw.chord([wx - wheel_r - 2, wheel_y - wheel_r - 4, wx + wheel_r + 2, wheel_y + wheel_r], 180, 360, fill=(15, 23, 42))
        draw.ellipse([wx - wheel_r, wheel_y - wheel_r, wx + wheel_r, wheel_y + wheel_r], fill=(30, 41, 59), outline=(15, 23, 42), width=2)
        draw.ellipse([wx - wheel_r + 4, wheel_y - wheel_r + 4, wx + wheel_r - 4, wheel_y + wheel_r - 4], fill=(226, 232, 240), outline=(100, 116, 139))
        for spk in range(4):
            ang = wheel_phase + spk * (math.pi / 2)
            px = wx + int(math.cos(ang) * (wheel_r - 5))
            py = wheel_y + int(math.sin(ang) * (wheel_r - 5))
            draw.line([wx, wheel_y, px, py], fill=(148, 163, 184), width=1)

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 5. POLICE CAR
# =========================================================================
def draw_cute_police_car(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute police patrol cruiser."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    bounce_y = 0
    wheel_phase = 0.0
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 62, 16 - z_offset, 140 + frame_idx * 25))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 62, 18, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        emotes.append(("heart", 65, 6, 240))

    pc_x0 = 16
    pc_y0 = 36 + bounce_y
    pc_x1 = 120
    pc_y1 = 72 + bounce_y

    draw.rounded_rectangle([pc_x0, pc_y0, pc_x1, pc_y1], radius=7, fill=(15, 23, 42), outline=(2, 6, 23), width=2)
    draw.rounded_rectangle([48, pc_y0 + 2, 88, pc_y1 - 2], radius=4, fill=(248, 250, 252), outline=(203, 213, 225))
    draw.polygon([(68, pc_y0 + 10), (70, pc_y0 + 16), (76, pc_y0 + 16), (71, pc_y0 + 20), (73, pc_y0 + 26), (68, pc_y0 + 22), (63, pc_y0 + 26), (65, pc_y0 + 20), (60, pc_y0 + 16), (66, pc_y0 + 16)], fill=(245, 158, 11))

    cab_x0, cab_y0, cab_x1, cab_y1 = 38, 20 + bounce_y, 94, pc_y0 + 4
    draw.rounded_rectangle([cab_x0, cab_y0, cab_x1, cab_y1], radius=6, fill=(248, 250, 252), outline=(15, 23, 42), width=2)
    draw.polygon([(cab_x0 + 4, cab_y1 - 2), (cab_x0 + 12, cab_y0 + 4), (56, cab_y0 + 4), (54, cab_y1 - 2)], fill=(2, 132, 199))
    draw.polygon([(60, cab_y1 - 2), (62, cab_y0 + 4), (80, cab_y0 + 4), (88, cab_y1 - 2)], fill=(2, 132, 199))

    bar_x0, bar_y0, bar_x1, bar_y1 = 58, cab_y0 - 7, 78, cab_y0
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y1], radius=2, fill=(30, 41, 59), outline=(15, 23, 42))
    red_active = (frame_idx % 2 == 0) and state != "sleep"
    blue_active = (frame_idx % 2 == 1) and state != "sleep"
    r_color = (239, 68, 68) if red_active else (153, 27, 27)
    draw.rectangle([bar_x0 + 1, bar_y0 + 1, 67, bar_y1 - 1], fill=r_color)
    if red_active:
        draw.ellipse([bar_x0 - 3, bar_y0 - 5, 71, bar_y1 + 4], outline=(255, 100, 100, 180))
    b_color = (59, 130, 246) if blue_active else (29, 78, 216)
    draw.rectangle([69, bar_y0 + 1, bar_x1 - 1, bar_y1 - 1], fill=b_color)
    if blue_active:
        draw.ellipse([65, bar_y0 - 5, bar_x1 + 3, bar_y1 + 4], outline=(100, 180, 255, 180))

    draw.rounded_rectangle([pc_x1 - 4, pc_y1 - 14, pc_x1 + 6, pc_y1 + 1], radius=2, fill=(51, 65, 85), outline=(15, 23, 42))
    draw.line([pc_x1 + 2, pc_y1 - 12, pc_x1 + 2, pc_y1], fill=(203, 213, 225), width=2)
    hl_color = (255, 255, 220) if state != "sleep" else (100, 116, 139)
    draw.ellipse([pc_x1 - 3, pc_y0 + 6, pc_x1 + 3, pc_y0 + 15], fill=hl_color, outline=(245, 158, 11))

    wheel_y = 75 + bounce_y
    wheel_r = 12
    for wx in (36, 98):
        draw.chord([wx - wheel_r - 2, wheel_y - wheel_r - 4, wx + wheel_r + 2, wheel_y + wheel_r], 180, 360, fill=(15, 23, 42))
        draw.ellipse([wx - wheel_r, wheel_y - wheel_r, wx + wheel_r, wheel_y + wheel_r], fill=(30, 41, 59), outline=(15, 23, 42), width=2)
        draw.ellipse([wx - wheel_r + 4, wheel_y - wheel_r + 4, wx + wheel_r - 4, wheel_y + wheel_r - 4], fill=(203, 213, 225), outline=(71, 85, 105))
        for spk in range(4):
            ang = wheel_phase + spk * (math.pi / 2)
            px = wx + int(math.cos(ang) * (wheel_r - 5))
            py = wheel_y + int(math.sin(ang) * (wheel_r - 5))
            draw.line([wx, wheel_y, px, py], fill=(100, 116, 139), width=1)

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 6. SPORTS CAR
# =========================================================================
def draw_cute_sports_car(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a sleek, 4x-supersampled red supercar coupe."""
    bounce_y = 0
    wheel_phase = 0.0
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 62, 16 - z_offset, 140 + frame_idx * 25))
        if frame_idx >= 2:
            emotes.append(("z", 74, 9 - z_offset, 120 + frame_idx * 20))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 62, 18, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        emotes.append(("heart", 67, 8, 240))

    # Draw at 4x resolution and downsample with LANCZOS for crisp anti-aliased curves
    S = 4
    hi = Image.new("RGBA", (BASE_WIDTH * S, BASE_HEIGHT * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)

    def pt(x: float, y: float) -> tuple[float, float]:
        return (x * S, (y + bounce_y) * S)

    def rect(x0: float, y0: float, x1: float, y1: float) -> list[float]:
        return [x0 * S, (y0 + bounce_y) * S, x1 * S, (y1 + bounce_y) * S]

    red_main = (225, 29, 45)
    red_shade = (175, 18, 32)
    red_outline = (115, 12, 22)
    red_highlight = (254, 175, 175)
    carbon_dark = (22, 27, 36)
    carbon_edge = (58, 68, 84)

    # 1. Rear GT Swan-Neck Spoiler Wing
    d.polygon([pt(18, 50), pt(22, 50), pt(20, 41), pt(16, 41)], fill=carbon_dark)
    d.polygon([
        pt(8, 37.5), pt(29, 39.5), pt(27, 42.5), pt(7, 40.5)
    ], fill=carbon_dark, outline=carbon_edge, width=S)
    d.line([pt(9, 38.5), pt(27, 40.2)], fill=(100, 116, 139), width=2)
    # Wing red endplate
    d.polygon([pt(7, 37), pt(11, 37.5), pt(10, 42.5), pt(6.5, 41.5)], fill=red_shade, outline=red_outline, width=2)

    # 2. Main Low-Slung Aerodynamic Supercar Body
    body_poly = [
        pt(12, 68),     # Rear diffuser corner
        pt(13.5, 51),   # Rear fascia top
        pt(39, 48.5),   # Rear engine deck
        pt(55, 36.5),   # Fastback C-pillar
        pt(79, 36.5),   # Coupe roof
        pt(100, 49.0),  # Raked A-pillar / cowl
        pt(119, 53.5),  # Sculpted front hood
        pt(129, 60.5),  # Aero nose tip
        pt(130.5, 68),  # Front bumper lower
        pt(127, 74),    # Front splitter join
        pt(17, 74),     # Side sill bottom
    ]
    d.polygon(body_poly, fill=red_main, outline=red_outline, width=2 * S)

    # Lower rocker shadow band
    d.polygon([
        pt(16, 68), pt(129, 68), pt(127, 73.5), pt(17, 73.5)
    ], fill=red_shade)

    # Crisp metallic shoulder highlight line
    d.line([
        pt(16, 52), pt(40, 50), pt(96, 51), pt(122, 56.5)
    ], fill=red_highlight, width=2)
    d.line([pt(56, 37.8), pt(78, 37.8)], fill=red_highlight, width=2)

    # Rear engine deck louvers
    for lx in (23, 28, 33):
        d.line([pt(lx, 49.5), pt(lx + 3, 51.5)], fill=carbon_dark, width=3)

    # 3. Carbon-Fiber Aero Kit (Rear Diffuser, Side Skirt, Front Splitter)
    # Rear diffuser
    d.polygon([pt(10, 69.5), pt(23, 69.5), pt(23, 75), pt(11, 75)], fill=carbon_dark, outline=carbon_edge, width=2)
    for fx in (14, 18):
        d.line([pt(fx, 70), pt(fx, 75)], fill=carbon_edge, width=2)

    # Side skirt & silver-white racing rocker pinstripe between wheel wells
    d.rectangle(rect(47, 72.2, 91, 75.0), fill=carbon_dark, outline=carbon_edge, width=2)
    d.line([pt(48, 70.2), pt(90, 70.2)], fill=(241, 245, 249), width=3)

    # Front carbon splitter
    d.polygon([
        pt(115, 71.5), pt(133.5, 72.5), pt(132, 75), pt(114, 75)
    ], fill=carbon_dark, outline=carbon_edge, width=2)
    d.line([pt(117, 72.2), pt(132.5, 73.0)], fill=(148, 163, 184), width=2)

    # Front grille intake
    d.polygon([pt(125, 65.5), pt(130.5, 66.5), pt(129.5, 71.5), pt(123, 71.5)], fill=(15, 20, 28))

    # 4. Sleek Tinted Coupe Greenhouse & Side Mirror
    glass_poly = [
        pt(46, 48.5),
        pt(57.5, 38.8),
        pt(78.5, 38.8),
        pt(95.5, 48.8),
    ]
    d.polygon(glass_poly, fill=(14, 52, 82), outline=(15, 23, 42), width=3)
    # Upper glass sky reflection band
    d.polygon([
        pt(50, 46.5), pt(58.5, 40.0), pt(77.5, 40.0), pt(88, 46.5), pt(84, 43.2), pt(59, 43.2)
    ], fill=(125, 211, 252, 130))
    # Dark B-pillar divider
    d.polygon([pt(67, 38.8), pt(70, 38.8), pt(68.5, 48.8), pt(65.5, 48.8)], fill=(15, 23, 42))

    # Aerodynamic side mirror
    d.line([pt(88, 49), pt(86, 47)], fill=carbon_dark, width=3)
    d.rounded_rectangle(rect(83, 44.5, 90, 47.8), radius=1.5 * S, fill=red_main, outline=red_outline, width=2)

    # 5. Side Air Intake Scoop & Door Seam
    d.polygon([
        pt(45, 57), pt(59, 54.5), pt(57.5, 68), pt(46.5, 68)
    ], fill=carbon_dark, outline=red_outline, width=2)
    d.line([pt(47, 61.5), pt(58, 61.5)], fill=red_main, width=3)
    # Subtle door panel line
    d.line([pt(79, 50), pt(83, 60), pt(80, 69)], fill=red_outline, width=2)

    # 6. LED Headlight, Tail Light & Twin Exhausts
    # Sleek swept-back LED headlight
    d.polygon([
        pt(115, 56.5), pt(126.5, 59.5), pt(123.5, 62.5), pt(113.5, 59.5)
    ], fill=(15, 23, 42), outline=(51, 65, 85), width=2)
    drl_color = (240, 249, 255) if state != "sleep" else (100, 116, 139)
    d.line([pt(115, 58.2), pt(125.2, 60.6)], fill=drl_color, width=3)
    if state != "sleep":
        d.polygon([pt(126, 60.5), pt(139, 55), pt(139, 66)], fill=(254, 249, 195, 70))

    # Rear LED tail light bar
    tail_color = (255, 85, 85) if state != "sleep" else (127, 29, 29)
    d.polygon([pt(12.8, 53), pt(18.5, 54), pt(17.5, 56.8), pt(12.5, 55.8)], fill=tail_color)

    # Twin brushed-chrome exhaust tips
    d.rounded_rectangle(rect(8.5, 66.5, 13.5, 70.5), radius=1 * S, fill=(203, 213, 225), outline=(51, 65, 85), width=2)
    if state == "walk" and (frame_idx % 2 == 1):
        d.polygon([pt(8.5, 68.5), pt(1.5, 66.2), pt(3.5, 68.5), pt(1.5, 70.8)], fill=(56, 189, 248, 220))
        d.polygon([pt(8.5, 68.5), pt(4.5, 67.3), pt(4.5, 69.7)], fill=(251, 146, 60, 240))

    # 7. Forged Alloy Wheels, Drilled Brake Rotors & Calipers (tucked inside rim!)
    wheel_y = 75.0
    wheel_r = 12.5
    rim_r = 9.0
    rotor_r = 6.8

    for wx in (34.0, 103.5):
        # Dark wheel-arch recess
        d.chord(
            rect(wx - wheel_r - 2.2, wheel_y - wheel_r - 2.5, wx + wheel_r + 2.2, wheel_y + wheel_r),
            180, 360, fill=(15, 20, 28)
        )
        # Low-profile tire
        d.ellipse(
            rect(wx - wheel_r, wheel_y - wheel_r, wx + wheel_r, wheel_y + wheel_r),
            fill=(20, 24, 32), outline=(10, 14, 20), width=3
        )
        # Inner dark wheel barrel
        d.ellipse(
            rect(wx - rim_r, wheel_y - rim_r, wx + rim_r, wheel_y + rim_r),
            fill=(30, 36, 48), outline=(148, 163, 184), width=3
        )
        # Metallic brake rotor
        d.ellipse(
            rect(wx - rotor_r, wheel_y - rotor_r, wx + rotor_r, wheel_y + rotor_r),
            fill=(148, 163, 184), outline=(71, 85, 105), width=2
        )
        # Gold Brembo-style brake caliper tucked cleanly inside the rim
        d.pieslice(
            rect(wx - rotor_r - 0.8, wheel_y - rotor_r - 0.8, wx + rotor_r + 0.8, wheel_y + rotor_r + 0.8),
            200, 265, fill=(245, 158, 11), outline=(180, 83, 9), width=2
        )
        # 5 twin forged alloy spokes
        for spk in range(5):
            base_ang = wheel_phase + spk * (math.pi * 2 / 5)
            for delta in (-0.11, 0.11):
                ang = base_ang + delta
                p_in = pt(wx + math.cos(ang) * 2.5, wheel_y + math.sin(ang) * 2.5)
                p_out = pt(wx + math.cos(ang) * (rim_r - 0.6), wheel_y + math.sin(ang) * (rim_r - 0.6))
                d.line([p_in, p_out], fill=(241, 245, 249), width=3)
        # Center hub + red center-lock nut
        d.ellipse(rect(wx - 3.2, wheel_y - 3.2, wx + 3.2, wheel_y + 3.2), fill=(226, 232, 240), outline=(51, 65, 85), width=2)
        d.ellipse(rect(wx - 1.4, wheel_y - 1.4, wx + 1.4, wheel_y + 1.4), fill=red_main)

    # Downsample cleanly to 140x100
    img = hi.resize((BASE_WIDTH, BASE_HEIGHT), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(img)
    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


# =========================================================================
# 7. CYCLE (Bicycle)
# =========================================================================
def draw_cute_cycle(
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Renders a single frame of the cute sky-blue city bicycle."""
    img = create_canvas()
    draw = ImageDraw.Draw(img)

    bounce_y = 0
    wheel_phase = 0.0
    bell_ring = False
    emotes = []

    if state == "idle":
        bounce_y = 1 if (frame_idx in (1, 3)) else 0
    elif state == "walk":
        bounce_y = 2 if (frame_idx % 2 == 1) else 0
        wheel_phase = (frame_idx / 6.0) * math.pi * 2
    elif state == "turn":
        bounce_y = 1
        wheel_phase = frame_idx * 1.5
    elif state == "sleep":
        bounce_y = 0
        z_offset = frame_idx * 4
        emotes.append(("Z", 62, 14 - z_offset, 140 + frame_idx * 25))
        if frame_idx >= 2:
            emotes.append(("z", 74, 8 - z_offset, 120 + frame_idx * 20))
    elif state == "drag":
        bounce_y = -3
        emotes.append(("sweat", 62, 16, 220))
    elif state == "interact":
        bounce_y = -5 if (frame_idx in (1, 2)) else 0
        bell_ring = (frame_idx in (1, 2))
        emotes.append(("heart", 66, 6, 240))

    rear_wx = 36
    front_wx = 104
    wheel_y = 71 + bounce_y
    wheel_r = 17

    crank_x = 64
    crank_y = 71 + bounce_y
    seat_cx = 53
    seat_cy = 44 + bounce_y
    head_tx = 90
    head_ty = 40 + bounce_y
    head_bx = 93
    head_by = 48 + bounce_y

    # 1. Wheels (tires, rims, spinning spokes, reflectors, fenders)
    for wx in (rear_wx, front_wx):
        # Tire
        draw.ellipse(
            [wx - wheel_r, wheel_y - wheel_r, wx + wheel_r, wheel_y + wheel_r],
            outline=(30, 41, 59), width=4
        )
        # Silver inner rim
        draw.ellipse(
            [wx - wheel_r + 3, wheel_y - wheel_r + 3, wx + wheel_r - 3, wheel_y + wheel_r - 3],
            outline=(226, 232, 240), width=2
        )
        # 6 rotating spokes
        for spk in range(6):
            ang = wheel_phase + spk * (math.pi / 3)
            px = wx + int(math.cos(ang) * (wheel_r - 4))
            py = wheel_y + int(math.sin(ang) * (wheel_r - 4))
            draw.line([wx, wheel_y, px, py], fill=(203, 213, 225), width=2)
        # Orange wheel reflector
        ref_ang = wheel_phase + 0.5
        rx = wx + int(math.cos(ref_ang) * (wheel_r - 7))
        ry = wheel_y + int(math.sin(ref_ang) * (wheel_r - 7))
        draw.ellipse([rx - 2, ry - 2, rx + 2, ry + 2], fill=(249, 115, 22))
        # Hub
        draw.ellipse([wx - 4, wheel_y - 4, wx + 4, wheel_y + 4], fill=(148, 163, 184), outline=(30, 41, 59), width=1)

    # Rear & front mudguard arcs
    draw.arc([rear_wx - wheel_r - 2, wheel_y - wheel_r - 2, rear_wx + wheel_r + 2, wheel_y + wheel_r + 2], 195, 315, fill=(14, 116, 144), width=3)
    draw.arc([front_wx - wheel_r - 2, wheel_y - wheel_r - 2, front_wx + wheel_r + 2, wheel_y + wheel_r + 2], 210, 300, fill=(14, 116, 144), width=3)

    # 2. Chain (upper & lower chain lines)
    draw.line([rear_wx, wheel_y - 3, crank_x, crank_y - 5], fill=(71, 85, 105), width=2)
    draw.line([rear_wx, wheel_y + 3, crank_x, crank_y + 5], fill=(71, 85, 105), width=2)

    # 3. Kickstand when sleeping
    if state == "sleep":
        draw.line([crank_x - 4, crank_y + 2, crank_x - 13, 88], fill=(71, 85, 105), width=3)

    # 4. Frame tubes (outline shadow pass + vibrant sky-blue fill pass)
    frame_segments = [
        (rear_wx, wheel_y, crank_x, crank_y),    # Chainstay
        (rear_wx, wheel_y, seat_cx, seat_cy),    # Seatstay
        (crank_x, crank_y, seat_cx, seat_cy),    # Seat tube
        (seat_cx, seat_cy, head_tx, head_ty),    # Top tube
        (crank_x, crank_y, head_bx, head_by),    # Down tube
        (head_tx, head_ty, head_bx, head_by),    # Head tube
        (head_bx, head_by, front_wx, wheel_y),   # Front fork
    ]
    for x0, y0, x1, y1 in frame_segments:
        draw.line([x0, y0, x1, y1], fill=(3, 105, 161), width=6)
    for x0, y0, x1, y1 in frame_segments:
        draw.line([x0, y0, x1, y1], fill=(56, 189, 248), width=3)

    # Cute rear rack & tail light
    draw.line([seat_cx - 4, seat_cy + 4, rear_wx - 8, seat_cy + 4], fill=(148, 163, 184), width=3)
    draw.line([rear_wx - 5, seat_cy + 4, rear_wx, wheel_y], fill=(148, 163, 184), width=2)
    draw.ellipse([rear_wx - 11, seat_cy + 2, rear_wx - 6, seat_cy + 7], fill=(239, 68, 68), outline=(153, 27, 27))

    # 5. Seatpost & Leather Saddle
    draw.line([seat_cx, seat_cy, seat_cx - 3, seat_cy - 10], fill=(203, 213, 225), width=3)
    draw.polygon([
        (seat_cx - 12, seat_cy - 13),
        (seat_cx + 7, seat_cy - 11),
        (seat_cx + 4, seat_cy - 7),
        (seat_cx - 10, seat_cy - 8),
    ], fill=(120, 53, 15), outline=(69, 26, 3))

    # 6. Handlebar Stem, Grips & Brass Bell
    stem_top_x = head_tx - 1
    stem_top_y = head_ty - 12
    draw.line([head_tx, head_ty, stem_top_x, stem_top_y], fill=(203, 213, 225), width=3)
    draw.line([stem_top_x - 8, stem_top_y, stem_top_x + 7, stem_top_y], fill=(203, 213, 225), width=3)
    draw.rounded_rectangle([stem_top_x - 12, stem_top_y - 2, stem_top_x - 4, stem_top_y + 3], radius=2, fill=(30, 41, 59))

    # Brass Bell
    bell_x, bell_y = stem_top_x + 2, stem_top_y - 4
    draw.chord([bell_x - 4, bell_y - 4, bell_x + 4, bell_y + 4], 180, 360, fill=(250, 204, 21), outline=(161, 98, 7))
    draw.rectangle([bell_x - 4, bell_y, bell_x + 4, bell_y + 2], fill=(202, 138, 4))
    if bell_ring:
        draw.arc([bell_x - 9, bell_y - 9, bell_x + 9, bell_y + 7], 200, 340, fill=(250, 204, 21), width=2)
        draw.arc([bell_x - 13, bell_y - 13, bell_x + 13, bell_y + 11], 210, 330, fill=(253, 224, 71), width=1)

    # 7. Compact Front Wicker Basket & Headlight
    bk_x0, bk_y0, bk_x1, bk_y1 = stem_top_x + 5, stem_top_y + 3, stem_top_x + 21, stem_top_y + 16
    draw.polygon([
        (bk_x0, bk_y0), (bk_x1, bk_y0), (bk_x1 - 2, bk_y1), (bk_x0 + 1, bk_y1)
    ], fill=(217, 155, 82), outline=(146, 64, 14))
    draw.line([bk_x0 + 1, bk_y0 + 4, bk_x1 - 1, bk_y0 + 4], fill=(180, 105, 40), width=1)
    draw.line([bk_x0 + 1, bk_y0 + 9, bk_x1 - 2, bk_y0 + 9], fill=(180, 105, 40), width=1)

    # Headlight below basket
    hl_x, hl_y = head_bx + 4, head_by - 1
    hl_color = (255, 255, 200) if state != "sleep" else (100, 116, 139)
    draw.rounded_rectangle([hl_x - 3, hl_y - 3, hl_x + 4, hl_y + 3], radius=2, fill=(226, 232, 240), outline=(71, 85, 105))
    draw.ellipse([hl_x + 2, hl_y - 3, hl_x + 7, hl_y + 3], fill=hl_color, outline=(245, 158, 11))
    if state != "sleep":
        draw.polygon([(hl_x + 7, hl_y), (hl_x + 22, hl_y - 7), (hl_x + 22, hl_y + 7)], fill=(254, 240, 138, 65))

    # 8. Crankset & Rotating Pedals
    draw.ellipse([crank_x - 7, crank_y - 7, crank_x + 7, crank_y + 7], fill=(203, 213, 225), outline=(51, 65, 85), width=2)
    draw.ellipse([crank_x - 3, crank_y - 3, crank_x + 3, crank_y + 3], fill=(56, 189, 248))
    ped_x = crank_x + int(math.cos(wheel_phase) * 9)
    ped_y = crank_y + int(math.sin(wheel_phase) * 9)
    draw.line([crank_x, crank_y, ped_x, ped_y], fill=(226, 232, 240), width=3)
    draw.rounded_rectangle([ped_x - 4, ped_y - 2, ped_x + 4, ped_y + 2], radius=1, fill=(30, 41, 59))

    draw_common_emotes(draw, emotes)
    if not facing_right:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


def draw_vehicle(
    vehicle_type: str,
    frame_idx: int = 0,
    state: str = "idle",
    facing_right: bool = True
) -> Image.Image:
    """Dispatches drawing to the specific vehicle renderer."""
    if vehicle_type == "train":
        return draw_cute_train(frame_idx, state, facing_right)
    elif vehicle_type == "bus":
        return draw_cute_bus(frame_idx, state, facing_right)
    elif vehicle_type == "fire_truck":
        return draw_cute_fire_truck(frame_idx, state, facing_right)
    elif vehicle_type == "police_car":
        return draw_cute_police_car(frame_idx, state, facing_right)
    elif vehicle_type == "sports_car":
        return draw_cute_sports_car(frame_idx, state, facing_right)
    elif vehicle_type == "cycle":
        return draw_cute_cycle(frame_idx, state, facing_right)
    else:
        return draw_cute_bulldozer(frame_idx, state, facing_right)


def generate_all_assets() -> None:
    """Generate all frames for all 7 vehicle types into the assets directory."""
    base_dir = Path(__file__).resolve().parent.parent / "assets"

    configs = [
        ("idle", 4),
        ("walk", 6),
        ("turn", 3),
        ("sleep", 4),
        ("drag", 2),
        ("interact", 4),
    ]

    # 1. Generate frames for each vehicle in assets/vehicles/<vehicle>/<state>/
    for vtype in VEHICLE_TYPES:
        for state, frame_count in configs:
            folder = base_dir / "vehicles" / vtype / state
            folder.mkdir(parents=True, exist_ok=True)
            for idx in range(frame_count):
                img = draw_vehicle(vtype, frame_idx=idx, state=state, facing_right=True)
                out_file = folder / f"frame_{idx}.png"
                img.save(out_file, "PNG")

        print(f"Generated all frames for vehicle: {vtype}")

    # 2. Generate app icon & tray icon
    icons_folder = base_dir / "icons"
    icons_folder.mkdir(parents=True, exist_ok=True)
    icon_img = draw_cute_bulldozer(frame_idx=0, state="idle", facing_right=True)
    icon_path = icons_folder / "app_icon.png"
    icon_img.save(icon_path, "PNG")
    print(f"Generated {icon_path.relative_to(base_dir.parent)}")

    try:
        ico_path = icons_folder / "app_icon.ico"
        icon_img.resize((64, 64), Image.Resampling.LANCZOS).save(ico_path, format="ICO")
        print(f"Generated {ico_path.relative_to(base_dir.parent)}")
    except Exception as e:
        print(f"ICO generation note: {e}")


if __name__ == "__main__":
    generate_all_assets()
