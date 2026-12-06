"""Reusable 2D cutout assets, solid articulated characters, props, and glow primitives."""

import math
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter

OUTLINE = (18, 14, 10, 255)

PALETTE = {
    "sky_night_top": (14, 11, 9),
    "sky_night_bot": (42, 31, 20),
    "sky_fire_top": (24, 10, 8),
    "sky_fire_bot": (88, 34, 16),
    "sky_sea_top": (10, 17, 26),
    "sky_sea_bot": (26, 44, 58),
    "sky_dawn_top": (28, 22, 18),
    "sky_dawn_bot": (98, 72, 42),
    "mtn_far": (36, 28, 20),
    "mtn_mid": (26, 20, 14),
    "mtn_rim": (122, 98, 68),
    "ground": (18, 14, 10),
    "gold": (222, 180, 88),
    "gold_bright": (250, 222, 140),
    "amber": (235, 132, 44),
    "crimson": (132, 34, 30),
    "maroon": (92, 26, 26),
    "olive": (62, 74, 44),
    "slate": (46, 58, 72),
    "ochre": (144, 102, 46),
    "skin_warm": (138, 96, 68),
    "skin_light": (162, 120, 88),
    "skin_elder": (130, 96, 74),
}


@lru_cache(maxsize=64)
def make_glow_sprite(radius: int, color: tuple[int, int, int], max_alpha: int = 160) -> Image.Image:
    size = radius * 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    steps = 18
    for i in range(steps, 0, -1):
        frac = i / steps
        r = int(radius * frac)
        a = int(max_alpha * ((1.0 - frac) ** 1.8) * 0.35 + max_alpha * (1.0 - frac) * 0.15)
        a = max(1, min(255, a))
        draw.ellipse((radius - r, radius - r, radius + r, radius + r), fill=(*color, a))
    return img.filter(ImageFilter.GaussianBlur(radius=max(2, radius // 8)))


def paste_glow(canvas: Image.Image, cx: float, cy: float, radius: int, color: tuple[int, int, int], alpha: int = 150):
    spr = make_glow_sprite(radius, color, alpha)
    canvas.alpha_composite(spr, (int(cx - radius), int(cy - radius)))


@lru_cache(maxsize=8)
def make_vignette(w: int, h: int, strength: int = 155) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Soft dark border rectangles blurred for vignette
    border = 90
    draw.rectangle((0, 0, w, h), outline=(0, 0, 0, strength), width=border)
    return img.filter(ImageFilter.GaussianBlur(radius=85))


def draw_gradient_sky(w: int, h: int, top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    strip = Image.new("RGB", (1, h))
    px = strip.load()
    for y in range(h):
        u = y / max(1, h - 1)
        px[0, y] = (
            int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * u),
            int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * u),
            int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * u),
        )
    return strip.resize((w, h), Image.BILINEAR).convert("RGBA")


def draw_mountains_layer(
    img: Image.Image,
    peaks: list[tuple[int, int]],
    fill_rgb: tuple[int, int, int],
    rim_rgb: tuple[int, int, int] | None = None,
):
    w, h = img.size
    draw = ImageDraw.Draw(img)
    poly = [(0, h)] + peaks + [(w, h)]
    draw.polygon(poly, fill=(*fill_rgb, 255))
    if rim_rgb:
        draw.line(peaks, fill=(*rim_rgb, 190), width=3)


def draw_particles(canvas: Image.Image, t: float, seed: int = 1, count: int = 38, ember: bool = False, speed: float = 1.0):
    w, h = canvas.size
    rng = random.Random(seed)
    draw = ImageDraw.Draw(canvas, "RGBA")
    for i in range(count):
        x0 = rng.uniform(0, w)
        y0 = rng.uniform(0, h)
        vx = rng.uniform(-12, 12) * speed
        vy = rng.uniform(-48, -14) * speed if ember else rng.uniform(-14, -4) * speed
        r = rng.uniform(2.0, 5.5) if ember else rng.uniform(1.8, 4.0)
        phase = rng.uniform(0, 6.28)
        x = (x0 + vx * t + 14 * math.sin(t * 1.3 + phase)) % w
        y = (y0 + vy * t) % h
        pulse = 0.55 + 0.45 * math.sin(t * 2.8 + phase)
        if ember:
            col = (255, int(145 + 75 * pulse), 52, int(190 * pulse))
            halo = (255, 110, 30, int(65 * pulse))
        else:
            col = (255, 232, 165, int(175 * pulse))
            halo = (240, 200, 120, int(55 * pulse))
        draw.ellipse((x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2), fill=halo)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=col)


def draw_flame(canvas: Image.Image, cx: float, cy: float, scale: float, t: float, seed: int = 0):
    sway = math.sin(t * 7.5 + seed) * 6 * scale
    flick = 1.0 + 0.12 * math.sin(t * 11.0 + seed * 2.1)
    paste_glow(canvas, cx, cy - 35 * scale, int(130 * scale), (245, 120, 30), 145)
    draw = ImageDraw.Draw(canvas, "RGBA")
    # Outer orange flame
    outer = [
        (cx - 34 * scale, cy),
        (cx - 40 * scale + sway * 0.3, cy - 42 * scale * flick),
        (cx + sway, cy - 115 * scale * flick),
        (cx + 38 * scale + sway * 0.3, cy - 44 * scale * flick),
        (cx + 34 * scale, cy),
    ]
    draw.polygon(outer, fill=(235, 92, 22, 240))
    # Mid amber flame
    mid = [
        (cx - 22 * scale, cy),
        (cx - 24 * scale + sway * 0.4, cy - 32 * scale * flick),
        (cx + sway * 0.8, cy - 82 * scale * flick),
        (cx + 24 * scale + sway * 0.4, cy - 34 * scale * flick),
        (cx + 22 * scale, cy),
    ]
    draw.polygon(mid, fill=(252, 168, 42, 245))
    # Inner bright core
    inner = [
        (cx - 11 * scale, cy),
        (cx - 12 * scale + sway * 0.3, cy - 18 * scale * flick),
        (cx + sway * 0.5, cy - 48 * scale * flick),
        (cx + 12 * scale + sway * 0.3, cy - 20 * scale * flick),
        (cx + 11 * scale, cy),
    ]
    draw.polygon(inner, fill=(255, 236, 155, 250))


def draw_torch(canvas: Image.Image, cx: float, cy: float, scale: float, t: float, seed: int = 0):
    draw = ImageDraw.Draw(canvas, "RGBA")
    # Wooden/bronze stand
    draw.polygon(
        [
            (cx - 8 * scale, cy),
            (cx + 8 * scale, cy),
            (cx + 14 * scale, cy + 44 * scale),
            (cx - 14 * scale, cy + 44 * scale),
        ],
        fill=(78, 52, 32, 255),
        outline=OUTLINE,
        width=2,
    )
    draw.rectangle(
        (cx - 16 * scale, cy - 8 * scale, cx + 16 * scale, cy + 4 * scale),
        fill=(110, 74, 42, 255),
        outline=OUTLINE,
        width=2,
    )
    draw_flame(canvas, cx, cy - 6 * scale, scale * 0.42, t, seed=seed)


def draw_open_book_stand(canvas: Image.Image, cx: float, cy: float, scale: float, t: float):
    paste_glow(canvas, cx, cy - 15 * scale, int(115 * scale), (245, 210, 120), 115)
    draw = ImageDraw.Draw(canvas, "RGBA")
    # X-stand (rehal)
    draw.line([(cx - 42 * scale, cy + 52 * scale), (cx + 36 * scale, cy - 6 * scale)], fill=(96, 64, 38, 255), width=max(3, int(9 * scale)))
    draw.line([(cx + 42 * scale, cy + 52 * scale), (cx - 36 * scale, cy - 6 * scale)], fill=(82, 54, 32, 255), width=max(3, int(9 * scale)))
    # Open luminous pages
    draw.polygon(
        [
            (cx, cy),
            (cx - 48 * scale, cy - 12 * scale),
            (cx - 36 * scale, cy - 34 * scale),
            (cx, cy - 22 * scale),
        ],
        fill=(248, 232, 170, 255),
        outline=OUTLINE,
        width=2,
    )
    draw.polygon(
        [
            (cx, cy),
            (cx + 48 * scale, cy - 12 * scale),
            (cx + 36 * scale, cy - 34 * scale),
            (cx, cy - 22 * scale),
        ],
        fill=(240, 220, 152, 255),
        outline=OUTLINE,
        width=2,
    )


def _rot_pt(px: float, py: float, ox: float, oy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = px - ox, py - oy
    return (ox + dx * c - dy * s, oy + dx * s + dy * c)


def _limb_quad(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    angle_deg: float,
    length: float,
    w_top: float,
    w_bot: float,
    fill: tuple[int, int, int, int],
    cuff_color: tuple[int, int, int, int] | None = None,
):
    """Draw a solid tapered limb segment from (x0, y0) at angle_deg (0 = straight down)."""
    rad = math.radians(angle_deg)
    # Direction vector (0 deg = down: (0, 1); +deg swings forward/right)
    dx, dy = math.sin(rad), math.cos(rad)
    nx, ny = dy, -dx
    x1, y1 = x0 + dx * length, y0 + dy * length
    poly = [
        (x0 - nx * w_top * 0.5, y0 - ny * w_top * 0.5),
        (x0 + nx * w_top * 0.5, y0 + ny * w_top * 0.5),
        (x1 + nx * w_bot * 0.5, y1 + ny * w_bot * 0.5),
        (x1 - nx * w_bot * 0.5, y1 - ny * w_bot * 0.5),
    ]
    draw.polygon(poly, fill=fill, outline=OUTLINE, width=3)
    if cuff_color:
        cx0 = x1 - dx * (length * 0.18)
        cy0 = y1 - dy * (length * 0.18)
        cpoly = [
            (cx0 - nx * (w_bot * 0.58), cy0 - ny * (w_bot * 0.58)),
            (cx0 + nx * (w_bot * 0.58), cy0 + ny * (w_bot * 0.58)),
            (x1 + nx * (w_bot * 0.54), y1 + ny * (w_bot * 0.54)),
            (x1 - nx * (w_bot * 0.54), y1 - ny * (w_bot * 0.54)),
        ]
        draw.polygon(cpoly, fill=cuff_color, outline=OUTLINE, width=2)
    return x1, y1


CHARACTER_STYLES = {
    "king": {
        "skin": (146, 102, 72),
        "tunic": (118, 28, 28),
        "skirt": (82, 22, 24),
        "cape": (142, 26, 28),
        "sash": (218, 174, 78),
        "headgear": "crown",
        "beard": (26, 20, 18),
        "height_mul": 1.08,
    },
    "magician": {
        "skin": (132, 96, 72),
        "tunic": (50, 42, 68),
        "skirt": (38, 32, 54),
        "cape": (32, 26, 46),
        "sash": (188, 146, 72),
        "headgear": "tall_turban",
        "beard": (178, 172, 164),
        "height_mul": 1.02,
    },
    "monk": {
        "skin": (138, 102, 78),
        "tunic": (84, 74, 50),
        "skirt": (66, 58, 38),
        "cape": (48, 42, 30),
        "sash": (168, 140, 88),
        "headgear": "sage_turban",
        "beard": (196, 190, 178),
        "height_mul": 1.0,
    },
    "boy": {
        "skin": (156, 114, 82),
        "tunic": (74, 92, 56),
        "skirt": (56, 68, 42),
        "cape": (118, 44, 34),
        "sash": (214, 172, 84),
        "headgear": "headband",
        "beard": None,
        "height_mul": 0.90,
    },
    "courtier": {
        "skin": (144, 104, 76),
        "tunic": (48, 66, 82),
        "skirt": (36, 50, 64),
        "cape": (34, 42, 52),
        "sash": (205, 166, 86),
        "headgear": "turban",
        "beard": (38, 30, 26),
        "height_mul": 1.0,
    },
    "soldier": {
        "skin": (132, 92, 64),
        "tunic": (64, 62, 60),
        "skirt": (108, 34, 32),
        "cape": (28, 24, 24),
        "sash": (158, 126, 76),
        "headgear": "helmet",
        "beard": (24, 20, 18),
        "height_mul": 1.02,
    },
    "mother": {
        "skin": (162, 120, 88),
        "tunic": (102, 38, 44),
        "skirt": (78, 30, 36),
        "cape": (62, 24, 30),
        "sash": (208, 170, 92),
        "headgear": "hijab",
        "beard": None,
        "height_mul": 0.94,
    },
    "citizen": {
        "skin": (146, 106, 78),
        "tunic": (96, 72, 46),
        "skirt": (72, 54, 36),
        "cape": (54, 44, 34),
        "sash": (182, 148, 86),
        "headgear": "turban",
        "beard": (42, 34, 28),
        "height_mul": 0.98,
    },
}


def draw_character(
    canvas: Image.Image,
    role: str,
    x: float,
    y_feet: float,
    scale: float = 1.0,
    facing: int = 1,
    t: float = 0.0,
    pose: str = "idle",
    prop: str | None = None,
    blindfold: bool = False,
    baby: bool = False,
    tunic_override: tuple[int, int, int] | None = None,
    glow_halo: tuple[int, int, int] | None = None,
):
    """Draw a complete solid 2D cutout character (zero stick figures) anchored at feet."""
    st = CHARACTER_STYLES.get(role, CHARACTER_STYLES["citizen"])
    s = scale * st["height_mul"]
    skin = (*st["skin"], 255)
    tunic = (*(tunic_override or st["tunic"]), 255)
    skirt = (*st["skirt"], 255)
    cape = (*st["cape"], 245)
    sash = (*st["sash"], 255)
    gold = (224, 182, 86, 255)

    # Render character onto a local transparent canvas at facing=+1 then flip if facing=-1
    cw, ch = int(460 * s), int(520 * s)
    cx, cy_feet = cw // 2, int(ch * 0.90)
    local = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(local, "RGBA")

    # Compute articulated angles (in degrees; 0 = straight down; + = forward/right)
    breathe = math.sin(t * 2.2) * 2.5
    hip_drop = 0.0
    l_thigh, l_calf = -8.0, -4.0
    r_thigh, r_calf = 10.0, 2.0
    l_sh, l_el = -14.0, 12.0
    r_sh, r_el = 22.0, 44.0
    torso_lean = 0.0
    head_tilt = breathe * 0.6

    if pose == "walk":
        cyc = math.sin(t * 5.2)
        l_thigh = cyc * 24.0
        r_thigh = -cyc * 24.0
        l_calf = l_thigh - max(0.0, -cyc) * 22.0
        r_calf = r_thigh - max(0.0, cyc) * 22.0
        l_sh = -cyc * 20.0
        r_sh = cyc * 22.0 + 14.0
        l_el = l_sh + 18.0
        r_el = r_sh + 24.0
        hip_drop = abs(cyc) * 4.0
    elif pose == "kneel":
        hip_drop = 58.0
        l_thigh, l_calf = 78.0, -82.0
        r_thigh, r_calf = 64.0, -78.0
        r_sh, r_el = 48.0, 86.0
        l_sh, l_el = 36.0, 76.0
    elif pose == "pray":
        r_sh, r_el = 62.0, 108.0 + breathe
        l_sh, l_el = 48.0, 96.0 + breathe
        head_tilt = -8.0
    elif pose == "point":
        r_sh, r_el = 84.0, 90.0 + breathe * 0.4
        l_sh, l_el = -12.0, 10.0
    elif pose == "command":
        r_sh, r_el = 92.0, 98.0 + math.sin(t * 3.0) * 5.0
        l_sh, l_el = -18.0, 5.0
        torso_lean = 4.0
    elif pose == "throw":
        # Dynamic throw arc
        r_sh, r_el = 115.0 + math.sin(t * 6.0) * 18.0, 130.0
        l_sh, l_el = -25.0, 15.0
        torso_lean = 8.0
    elif pose == "bow_aim":
        r_sh, r_el = 88.0, 92.0
        l_sh, l_el = 88.0, 118.0
        torso_lean = -3.0
    elif pose == "celebrate":
        wave = math.sin(t * 4.2) * 8.0
        r_sh, r_el = 128.0 + wave, 148.0 + wave
        l_sh, l_el = 112.0 - wave, 138.0 - wave
        head_tilt = -10.0
    elif pose == "fear":
        r_sh, r_el = 38.0, 118.0
        l_sh, l_el = 25.0, 105.0
        torso_lean = -8.0
        hip_drop = 8.0
    elif pose == "fall":
        torso_lean = 12.0
        hip_drop = 14.0
        r_sh, r_el = 96.0, 128.0
        l_sh, l_el = 35.0, 68.0
        l_thigh, l_calf = -14.0, -8.0
        r_thigh, r_calf = 18.0, 12.0
    elif pose == "hold_baby":
        r_sh, r_el = 42.0, 96.0
        l_sh, l_el = 30.0, 88.0
        head_tilt = 8.0

    # Anchor hierarchy
    hip_x = cx
    hip_y = cy_feet - 124 * s + hip_drop * s
    sh_x, sh_y = _rot_pt(hip_x, hip_y - 98 * s + breathe * 0.4 * s, hip_x, hip_y, torso_lean)
    neck_x, neck_y = _rot_pt(sh_x, sh_y - 16 * s, sh_x, sh_y, torso_lean)
    head_x, head_y = _rot_pt(neck_x + 4 * s, neck_y - 26 * s, neck_x, neck_y, head_tilt)

    # 1. Flowing cape behind body
    cape_sway = math.sin(t * 2.4) * 9 * s
    cape_poly = [
        (sh_x - 16 * s, sh_y - 4 * s),
        (sh_x - 54 * s + cape_sway, hip_y + 110 * s),
        (hip_x - 10 * s + cape_sway * 0.5, hip_y + 104 * s),
        (hip_x + 6 * s, hip_y),
    ]
    draw.polygon(cape_poly, fill=cape, outline=OUTLINE, width=3)
    draw.line([cape_poly[1], cape_poly[2]], fill=gold, width=max(2, int(3 * s)))

    # 2. Back arm (left)
    lel_x, lel_y = _limb_quad(draw, sh_x - 6 * s, sh_y + 6 * s, l_sh, 46 * s, 18 * s, 14 * s, skin, cuff_color=gold)
    lha_x, lha_y = _limb_quad(draw, lel_x, lel_y, l_el, 44 * s, 14 * s, 11 * s, skin, cuff_color=gold)
    draw.ellipse((lha_x - 9 * s, lha_y - 9 * s, lha_x + 9 * s, lha_y + 9 * s), fill=skin, outline=OUTLINE, width=2)

    # 3. Back leg (left) + sandal
    if pose != "kneel":
        lk_x, lk_y = _limb_quad(draw, hip_x - 10 * s, hip_y, l_thigh, 60 * s, 24 * s, 18 * s, skin)
        lf_x, lf_y = _limb_quad(draw, lk_x, lk_y, l_calf, 58 * s, 18 * s, 13 * s, skin)
        draw.polygon(
            [(lf_x - 8 * s, lf_y - 3 * s), (lf_x + 22 * s, lf_y + 7 * s), (lf_x - 10 * s, lf_y + 9 * s)],
            fill=(56, 38, 24, 255),
            outline=OUTLINE,
            width=2,
        )

    # 4. Front leg (right) + sandal
    if pose != "kneel":
        rk_x, rk_y = _limb_quad(draw, hip_x + 8 * s, hip_y, r_thigh, 60 * s, 25 * s, 18 * s, skin)
        rf_x, rf_y = _limb_quad(draw, rk_x, rk_y, r_calf, 58 * s, 18 * s, 13 * s, skin)
        draw.polygon(
            [(rf_x - 8 * s, rf_y - 3 * s), (rf_x + 24 * s, rf_y + 7 * s), (rf_x - 10 * s, rf_y + 9 * s)],
            fill=(64, 44, 28, 255),
            outline=OUTLINE,
            width=2,
        )

    # 5. Solid Skirt / Lower Robe with gold trim & dots (matches reference!)
    skirt_top_l = _rot_pt(hip_x - 24 * s, hip_y - 4 * s, hip_x, hip_y, torso_lean)
    skirt_top_r = _rot_pt(hip_x + 24 * s, hip_y - 4 * s, hip_x, hip_y, torso_lean)
    if pose == "kneel":
        skirt_bot_l = (hip_x - 42 * s, cy_feet + 2 * s)
        skirt_bot_r = (hip_x + 48 * s, cy_feet + 2 * s)
    else:
        skirt_bot_l = (hip_x - 34 * s, hip_y + 62 * s)
        skirt_bot_r = (hip_x + 32 * s, hip_y + 60 * s)
    draw.polygon([skirt_top_l, skirt_top_r, skirt_bot_r, skirt_bot_l], fill=skirt, outline=OUTLINE, width=3)
    # Decorative white/gold dots on hem
    for k in range(5):
        u = (k + 0.6) / 5.2
        dx = skirt_bot_l[0] + (skirt_bot_r[0] - skirt_bot_l[0]) * u
        dy = skirt_bot_l[1] + (skirt_bot_r[1] - skirt_bot_l[1]) * u - 8 * s
        draw.ellipse((dx - 2.5 * s, dy - 2.5 * s, dx + 2.5 * s, dy + 2.5 * s), fill=(235, 224, 198, 220))

    # 6. Solid Torso / Tunic + Diagonal Sash + Gold Belt
    t_tl = _rot_pt(sh_x - 24 * s, sh_y - 8 * s, sh_x, sh_y, torso_lean)
    t_tr = _rot_pt(sh_x + 22 * s, sh_y - 8 * s, sh_x, sh_y, torso_lean)
    draw.polygon([t_tl, t_tr, skirt_top_r, skirt_top_l], fill=tunic, outline=OUTLINE, width=3)
    # Diagonal sash
    draw.polygon(
        [
            (t_tl[0] + 6 * s, t_tl[1]),
            (t_tl[0] + 18 * s, t_tl[1]),
            (skirt_top_r[0] - 2 * s, skirt_top_r[1] - 4 * s),
            (skirt_top_r[0] - 14 * s, skirt_top_r[1] - 4 * s),
        ],
        fill=sash,
        outline=OUTLINE,
        width=2,
    )
    # Gold waist belt
    draw.polygon(
        [
            (skirt_top_l[0] - 2 * s, skirt_top_l[1] - 8 * s),
            (skirt_top_r[0] + 2 * s, skirt_top_r[1] - 8 * s),
            (skirt_top_r[0] + 2 * s, skirt_top_r[1] + 5 * s),
            (skirt_top_l[0] - 2 * s, skirt_top_l[1] + 5 * s),
        ],
        fill=gold,
        outline=OUTLINE,
        width=2,
    )

    # 7. Head + Face + Beard + Headgear
    # Neck
    draw.rectangle((neck_x - 9 * s, neck_y - 10 * s, neck_x + 9 * s, neck_y + 18 * s), fill=skin, outline=OUTLINE, width=2)
    # Head oval + nose profile
    hr = 24 * s
    draw.ellipse((head_x - hr, head_y - hr, head_x + hr, head_y + hr), fill=skin, outline=OUTLINE, width=3)
    draw.polygon(
        [(head_x + hr * 0.72, head_y - 6 * s), (head_x + hr * 1.18, head_y + 5 * s), (head_x + hr * 0.72, head_y + 9 * s)],
        fill=skin,
        outline=OUTLINE,
        width=2,
    )
    # Eye
    ex, ey = head_x + 11 * s, head_y - 4 * s
    if blindfold:
        draw.rectangle((head_x - hr, head_y - 11 * s, head_x + hr * 0.96, head_y + 3 * s), fill=(36, 30, 28, 255), outline=OUTLINE, width=2)
    else:
        draw.ellipse((ex - 7 * s, ey - 4.5 * s, ex + 7 * s, ey + 4.5 * s), fill=(246, 240, 224, 255), outline=OUTLINE, width=2)
        draw.ellipse((ex - 2.2 * s, ey - 3.2 * s, ex + 3.8 * s, ey + 3.2 * s), fill=(24, 18, 16, 255))
        draw.line([(ex - 8 * s, ey - 8 * s), (ex + 8 * s, ey - 7 * s)], fill=OUTLINE, width=max(2, int(3 * s)))

    # Beard
    if st["beard"]:
        bcol = (*st["beard"], 255)
        draw.polygon(
            [
                (head_x - 8 * s, head_y + 10 * s),
                (head_x + hr * 0.88, head_y + 10 * s),
                (head_x + hr * 0.65, head_y + 38 * s),
                (head_x - 2 * s, head_y + 34 * s),
            ],
            fill=bcol,
            outline=OUTLINE,
            width=2,
        )

    # Headgear
    hg = st["headgear"]
    if hg == "crown":
        draw.chord((head_x - 26 * s, head_y - 34 * s, head_x + 26 * s, head_y - 4 * s), 180, 360, fill=gold, outline=OUTLINE, width=3)
        # Twin crescents/horns (like reference sec_009!)
        draw.polygon([(head_x - 12 * s, head_y - 26 * s), (head_x - 22 * s, head_y - 54 * s), (head_x - 4 * s, head_y - 30 * s)], fill=(245, 228, 172, 255), outline=OUTLINE, width=2)
        draw.polygon([(head_x + 10 * s, head_y - 26 * s), (head_x + 20 * s, head_y - 54 * s), (head_x + 2 * s, head_y - 30 * s)], fill=(245, 228, 172, 255), outline=OUTLINE, width=2)
    elif hg == "tall_turban":
        draw.ellipse((head_x - 30 * s, head_y - 44 * s, head_x + 26 * s, head_y - 6 * s), fill=(62, 46, 86, 255), outline=OUTLINE, width=3)
        draw.ellipse((head_x - 10 * s, head_y - 32 * s, head_x + 2 * s, head_y - 20 * s), fill=gold, outline=OUTLINE, width=2)
    elif hg in ("sage_turban", "turban"):
        tcol = (210, 200, 178, 255) if hg == "sage_turban" else (182, 148, 92, 255)
        draw.ellipse((head_x - 28 * s, head_y - 36 * s, head_x + 25 * s, head_y - 6 * s), fill=tcol, outline=OUTLINE, width=3)
    elif hg == "headband":
        draw.chord((head_x - 26 * s, head_y - 30 * s, head_x + 26 * s, head_y - 6 * s), 180, 360, fill=(44, 38, 34, 255), outline=OUTLINE, width=3)
        draw.rectangle((head_x - 25 * s, head_y - 18 * s, head_x + 25 * s, head_y - 10 * s), fill=(186, 62, 44, 255), outline=OUTLINE, width=2)
    elif hg == "helmet":
        draw.chord((head_x - 27 * s, head_y - 34 * s, head_x + 27 * s, head_y - 6 * s), 180, 360, fill=(88, 92, 98, 255), outline=OUTLINE, width=3)
        draw.rectangle((head_x - 27 * s, head_y - 16 * s, head_x + 27 * s, head_y - 9 * s), fill=(124, 128, 134, 255), outline=OUTLINE, width=2)
    elif hg == "hijab":
        draw.polygon(
            [(head_x - 28 * s, head_y - 26 * s), (head_x + 20 * s, head_y - 28 * s), (head_x + 10 * s, head_y + 24 * s), (head_x - 30 * s, head_y + 42 * s)],
            fill=(72, 28, 36, 255),
            outline=OUTLINE,
            width=3,
        )
        draw.ellipse((head_x - 16 * s, head_y - 18 * s, head_x + 22 * s, head_y + 18 * s), fill=skin, outline=OUTLINE, width=2)
        draw.ellipse((ex - 7 * s, ey - 4.5 * s, ex + 7 * s, ey + 4.5 * s), fill=(246, 240, 224, 255), outline=OUTLINE, width=2)
        draw.ellipse((ex - 2.2 * s, ey - 3.2 * s, ex + 3.8 * s, ey + 3.2 * s), fill=(24, 18, 16, 255))

    # Gold earring detail (matches reference!)
    draw.ellipse((head_x - 14 * s, head_y + 6 * s, head_x - 6 * s, head_y + 14 * s), fill=gold, outline=OUTLINE, width=2)

    # 8. Front arm (right) + gold armband & cuff + optional prop
    rel_x, rel_y = _limb_quad(draw, sh_x + 6 * s, sh_y + 6 * s, r_sh, 46 * s, 19 * s, 15 * s, skin, cuff_color=gold)
    rha_x, rha_y = _limb_quad(draw, rel_x, rel_y, r_el, 44 * s, 15 * s, 12 * s, skin, cuff_color=gold)
    draw.ellipse((rha_x - 10 * s, rha_y - 10 * s, rha_x + 10 * s, rha_y + 10 * s), fill=skin, outline=OUTLINE, width=2)

    # Swaddled baby held forward in arms if baby=True
    if baby:
        bx, by = sh_x + 54 * s, sh_y + 28 * s
        paste_glow(local, bx, by - 4 * s, int(48 * s), (255, 226, 145), 115)
        draw.ellipse((bx - 28 * s, by - 14 * s, bx + 28 * s, by + 16 * s), fill=(232, 218, 184, 255), outline=OUTLINE, width=2)
        draw.ellipse((bx + 8 * s, by - 18 * s, bx + 30 * s, by + 4 * s), fill=skin, outline=OUTLINE, width=2)

    # Props held in right hand
    if prop == "spear":
        draw.line([(rha_x - 28 * s, rha_y + 72 * s), (rha_x + 42 * s, rha_y - 115 * s)], fill=(92, 62, 36, 255), width=max(3, int(6 * s)))
        draw.polygon([(rha_x + 34 * s, rha_y - 110 * s), (rha_x + 50 * s, rha_y - 144 * s), (rha_x + 52 * s, rha_y - 106 * s)], fill=(230, 224, 200, 255), outline=OUTLINE, width=2)
    elif prop == "sword":
        draw.polygon([(rha_x, rha_y - 6 * s), (rha_x + 12 * s, rha_y - 102 * s), (rha_x + 2 * s, rha_y - 116 * s), (rha_x - 10 * s, rha_y - 6 * s)], fill=(236, 238, 240, 255), outline=OUTLINE, width=2)
    elif prop == "staff":
        draw.line([(rha_x - 6 * s, rha_y + 92 * s), (rha_x + 12 * s, rha_y - 95 * s)], fill=(78, 52, 32, 255), width=max(3, int(7 * s)))
        paste_glow(local, rha_x + 12 * s, rha_y - 98 * s, int(28 * s), (180, 130, 255), 140)
        draw.ellipse((rha_x + 4 * s, rha_y - 106 * s, rha_x + 20 * s, rha_y - 90 * s), fill=(215, 175, 255, 255), outline=OUTLINE, width=2)
    elif prop == "bow":
        draw.arc((rha_x - 14 * s, rha_y - 62 * s, rha_x + 48 * s, rha_y + 62 * s), -85, 85, fill=(218, 176, 86, 255), width=max(3, int(6 * s)))
        draw.line([(rha_x + 18 * s, rha_y - 58 * s), (rha_x - 6 * s, rha_y), (rha_x + 18 * s, rha_y + 58 * s)], fill=(235, 228, 205, 200), width=2)
        draw.line([(rha_x - 6 * s, rha_y), (rha_x + 68 * s, rha_y)], fill=(235, 215, 165, 255), width=3)
    elif prop == "gift":
        draw.polygon([(rha_x - 14 * s, rha_y - 4 * s), (rha_x + 22 * s, rha_y - 4 * s), (rha_x + 16 * s, rha_y + 22 * s), (rha_x - 8 * s, rha_y + 22 * s)], fill=gold, outline=OUTLINE, width=2)
    elif prop == "torch":
        draw.line([(rha_x, rha_y + 18 * s), (rha_x + 12 * s, rha_y - 36 * s)], fill=(84, 56, 32, 255), width=max(3, int(7 * s)))
        draw_flame(local, rha_x + 14 * s, rha_y - 40 * s, s * 0.35, t, seed=int(x))

    if facing < 0:
        local = local.transpose(Image.FLIP_LEFT_RIGHT)

    if pose == "fall":
        local = local.rotate(-72 * facing, resample=Image.BICUBIC, expand=True)
        cw, ch = local.size
        cy_feet = int(ch * 0.78)

    if glow_halo:
        paste_glow(canvas, x, y_feet - 140 * s, int(135 * s), glow_halo, 115)

    canvas.alpha_composite(local, (int(x - cw / 2), int(y_feet - cy_feet)))


def draw_wild_beast(canvas: Image.Image, x: float, y_feet: float, scale: float, t: float, collapsed: float = 0.0):
    """Draw a solid 2D illustrated ferocious lion-like beast (no stick limbs)."""
    s = scale
    cw, ch = int(420 * s), int(300 * s)
    local = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(local, "RGBA")

    bx, by = cw * 0.55, ch * 0.62 + collapsed * 45 * s
    fur = (118, 72, 34, 255)
    mane = (62, 34, 18, 255)
    growl = math.sin(t * 6.0) * (1.0 - collapsed) * 5 * s

    # Tail
    draw.line([(bx + 90 * s, by - 12 * s), (bx + 145 * s, by - 45 * s + growl), (bx + 158 * s, by - 25 * s)], fill=fur, width=max(4, int(10 * s)))
    # Solid four legs
    for lx, rx in [(bx - 65 * s, -12), (bx - 35 * s, 8), (bx + 45 * s, -6), (bx + 75 * s, 14)]:
        _limb_quad(draw, lx, by + 10 * s, rx * (1.0 - collapsed) + collapsed * 78, 74 * s, 26 * s, 16 * s, fur)
    # Torso
    draw.ellipse((bx - 92 * s, by - 48 * s, bx + 98 * s, by + 36 * s), fill=fur, outline=OUTLINE, width=3)
    # Jagged mane
    hx, hy = bx - 92 * s, by - 26 * s + growl * 0.5
    mane_pts = []
    for k in range(14):
        ang = k * (2 * math.pi / 14)
        rad = (64 if k % 2 == 0 else 48) * s
        mane_pts.append((hx + math.cos(ang) * rad, hy + math.sin(ang) * rad))
    draw.polygon(mane_pts, fill=mane, outline=OUTLINE, width=3)
    # Head & jaws
    draw.ellipse((hx - 40 * s, hy - 34 * s, hx + 28 * s, hy + 28 * s), fill=fur, outline=OUTLINE, width=3)
    # Glowing amber eye
    if collapsed < 0.7:
        draw.ellipse((hx - 24 * s, hy - 14 * s, hx - 10 * s, hy - 2 * s), fill=(255, 195, 45, 255), outline=OUTLINE, width=2)
    # Fangs
    draw.polygon([(hx - 38 * s, hy + 8 * s), (hx - 32 * s, hy + 22 * s), (hx - 26 * s, hy + 8 * s)], fill=(242, 236, 220, 255))

    canvas.alpha_composite(local, (int(x - cw / 2), int(y_feet - ch * 0.90)))
