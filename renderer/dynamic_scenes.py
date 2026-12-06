"""Per-line deep 2D/2.5D animated scene renderer driven by storyboard.json."""

import math
from PIL import Image, ImageDraw

from assets import (
    draw_character,
    draw_flame,
    draw_open_book_stand,
    draw_particles,
    draw_torch,
    make_vignette,
    paste_glow,
)
from scenes import BG_W, H, W, _camera_crop, _clamp01, _lerp, build_backdrop


def render_storyboard_line(scene_spec: dict, local_t: float, dur: float) -> Image.Image:
    """Render one frame for a single spoken line with multi-beat character & camera motion."""
    u = _clamp01(local_t / max(0.01, dur))
    backdrop_kind = scene_spec.get("backdrop", "palace_night")
    if backdrop_kind not in {
        "palace_night", "throne_hall", "magician_chamber", "monk_cave",
        "forest_pass", "village_dusk", "mountain_cliff", "stormy_sea",
        "public_square", "fire_trench", "dawn_epilogue",
    }:
        backdrop_kind = "palace_night"

    bg = build_backdrop(backdrop_kind).copy()
    lighting = scene_spec.get("lighting", "moonlit")
    camera = scene_spec.get("camera", "medium")
    line_idx = int(scene_spec.get("line_index", 0))

    # Ground Y depends on backdrop
    ground_y = 565 if backdrop_kind == "mountain_cliff" else (
        795 if backdrop_kind == "stormy_sea" else (
            812 if backdrop_kind == "fire_trench" else 860
        )
    )

    # Environmental lighting props
    if lighting in ("firelight", "moonlit") and backdrop_kind not in ("stormy_sea", "mountain_cliff"):
        draw_torch(bg, 380, ground_y - 60, 0.95, local_t, line_idx + 1)
        draw_torch(bg, 1760, ground_y - 60, 0.95, local_t, line_idx + 2)
    if backdrop_kind == "monk_cave":
        draw_open_book_stand(bg, 560, ground_y - 55, 1.1, local_t)
    if lighting == "firelight" or backdrop_kind == "fire_trench":
        flame_y = 945 if backdrop_kind == "fire_trench" else ground_y + 75
        for fx in (740, 1080, 1420):
            draw_flame(bg, fx, flame_y, 1.25 if backdrop_kind == "fire_trench" else 1.10, local_t, seed=fx + line_idx)
    if lighting == "golden_ray":
        ray_a = int(65 + 45 * math.sin(math.pi * u))
        d = ImageDraw.Draw(bg, "RGBA")
        d.polygon([(920, 0), (1240, 0), (1440, ground_y), (720, ground_y)], fill=(255, 228, 150, ray_a))
        paste_glow(bg, 1080, ground_y - 220, 260, (255, 232, 160), 110)

    # Stormy sea animated waves
    if backdrop_kind == "stormy_sea":
        d = ImageDraw.Draw(bg, "RGBA")
        for layer, (wy, col) in enumerate([(790, (20, 42, 62, 220)), (855, (14, 30, 48, 245))]):
            pts = [(0, bg.height)]
            for wx in range(0, BG_W + 80, 70):
                pts.append((wx, wy + math.sin(wx * 0.012 + local_t * (2.6 + layer) + layer * 2) * (24 + layer * 10)))
            pts.append((BG_W, bg.height))
            d.polygon(pts, fill=col)

    # Draw solid articulated characters with multi-beat motion per line
    chars = scene_spec.get("characters", [])
    if not chars:
        chars = [{"role": "boy", "x": 1080, "facing": 1, "pose": "idle", "prop": "none"}]

    for idx, ch in enumerate(chars):
        role = ch.get("role", "citizen")
        base_x = float(ch.get("x", 650 + idx * 380))
        # Clamp inside oversized 2160 canvas safe bounds
        base_x = max(320.0, min(1840.0, base_x))
        facing = 1 if int(ch.get("facing", 1)) >= 0 else -1
        pose = ch.get("pose", "idle")
        prop = ch.get("prop", "none")
        if prop == "none":
            prop = None

        # Multi-beat motion: walk travels smoothly; action poses build anticipation -> peak
        x_pos = base_x
        active_pose = pose
        if pose == "walk":
            x_pos = base_x + facing * _lerp(-65, 65, u)
        elif pose in ("throw", "bow_aim", "command", "point", "celebrate"):
            active_pose = "idle" if u < 0.22 else pose
        elif pose == "fall":
            active_pose = "idle" if u < 0.45 else "fall"

        halo = (245, 205, 120) if role in ("boy", "monk", "mother") else None
        draw_character(
            bg, role=role, x=x_pos, y_feet=ground_y,
            scale=1.06, facing=facing, t=local_t + idx * 0.3,
            pose=active_pose, prop=prop, baby=(role == "mother" and pose == "hold_baby"),
            glow_halo=halo,
        )

    draw_particles(bg, local_t, seed=100 + line_idx, count=36, ember=(lighting == "firelight" or backdrop_kind == "fire_trench"))

    # Dynamic camera choreography per line
    cam_x, cam_y, zoom = 0.0, 0.0, 1.04
    sx, sy = 0.0, 0.0
    if camera == "wide":
        zoom = _lerp(1.0, 1.04, u)
    elif camera == "medium":
        zoom = _lerp(1.06, 1.12, u)
        cam_y = -20
    elif camera == "closeup":
        zoom = _lerp(1.18, 1.26, u)
        cam_y = -75
    elif camera == "low_angle":
        zoom = _lerp(1.10, 1.18, u)
        cam_y = 35
    elif camera == "dolly_in":
        zoom = _lerp(1.02, 1.16, u)
        cam_y = _lerp(0, -35, u)
    elif camera == "pan_left":
        cam_x = _lerp(65, -65, u)
        zoom = 1.07
    elif camera == "pan_right":
        cam_x = _lerp(-65, 65, u)
        zoom = 1.07
    elif camera == "shake":
        zoom = 1.08
        sx = math.sin(local_t * 36.0) * 12.0 * (1.0 - abs(u - 0.5))
        sy = math.cos(local_t * 29.0) * 9.0 * (1.0 - abs(u - 0.5))

    frame = _camera_crop(bg, cam_x, cam_y, zoom, sx, sy)
    frame.alpha_composite(make_vignette(W, H, 150))
    return frame.convert("RGB")
