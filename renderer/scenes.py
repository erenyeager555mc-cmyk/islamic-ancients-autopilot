"""15 story-driven 2D/2.5D animated scenes for Ashab-ul-Ukhdood (1920x1080)."""

import math
from functools import lru_cache
from PIL import Image, ImageDraw

from assets import (
    OUTLINE,
    PALETTE,
    draw_character,
    draw_flame,
    draw_gradient_sky,
    draw_mountains_layer,
    draw_open_book_stand,
    draw_particles,
    draw_torch,
    draw_wild_beast,
    make_vignette,
    paste_glow,
)

W, H = 1920, 1080
BG_W, BG_H = 2160, 1215  # Oversized for smooth parallax pan/zoom/shake


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * _clamp01(u)


@lru_cache(maxsize=24)
def build_backdrop(kind: str) -> Image.Image:
    """Build a reusable layered 2160x1215 backdrop for each distinct story location."""
    if kind == "palace_night":
        img = draw_gradient_sky(BG_W, BG_H, (14, 11, 10), (48, 32, 20))
        paste_glow(img, 1520, 260, 180, (245, 220, 150), 120)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse((1455, 195, 1585, 325), fill=(252, 232, 172, 240))
        draw_mountains_layer(img, [(0, 620), (420, 410), (860, 560), (1320, 390), (1780, 540), (2160, 430)], (34, 26, 18), (110, 88, 60))
        # Distant palace silhouette
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((260, 470, 820, 860), fill=(26, 20, 16, 255), outline=OUTLINE, width=3)
        for bx in range(280, 810, 65):
            d.rectangle((bx, 430, bx + 38, 475), fill=(26, 20, 16, 255), outline=OUTLINE, width=2)
        d.pieslice((420, 340, 660, 540), 180, 360, fill=(32, 24, 18, 255), outline=OUTLINE, width=3)
        d.rectangle((0, 840, BG_W, BG_H), fill=(20, 15, 11, 255))
        d.line([(0, 840), (BG_W, 840)], fill=(96, 76, 52, 180), width=3)
        return img

    if kind == "throne_hall":
        img = draw_gradient_sky(BG_W, BG_H, (20, 14, 12), (56, 30, 18))
        d = ImageDraw.Draw(img, "RGBA")
        # Stone brick wall grid
        for row in range(0, 860, 72):
            off = 45 if (row // 72) % 2 else 0
            for col in range(-80 + off, BG_W, 140):
                d.rectangle((col, row, col + 138, row + 70), fill=(36, 26, 20, 120), outline=(22, 16, 12, 180), width=2)
        # Tall pillars & arches
        for px in [180, 620, 1540, 1960]:
            d.rectangle((px - 42, 80, px + 42, 860), fill=(46, 34, 24, 255), outline=OUTLINE, width=3)
            d.rectangle((px - 56, 70, px + 56, 115), fill=(92, 68, 42, 255), outline=OUTLINE, width=3)
        # Raised throne dais
        d.polygon([(1320, 855), (1860, 855), (1820, 790), (1360, 790)], fill=(68, 46, 30, 255), outline=OUTLINE, width=3)
        d.polygon([(1560, 790), (1760, 790), (1760, 560), (1660, 500), (1560, 560)], fill=(116, 84, 38, 255), outline=OUTLINE, width=3)
        d.rectangle((0, 855, BG_W, BG_H), fill=(22, 16, 12, 255))
        d.line([(0, 855), (BG_W, 855)], fill=(120, 92, 54, 180), width=3)
        return img

    if kind == "magician_chamber":
        img = draw_gradient_sky(BG_W, BG_H, (18, 14, 26), (44, 30, 48))
        d = ImageDraw.Draw(img, "RGBA")
        # Arched stone walls & mystics shelves
        d.chord((420, 100, 1740, 920), 180, 360, fill=(28, 22, 34, 210), outline=OUTLINE, width=4)
        for sx in [360, 1620]:
            d.rectangle((sx, 360, sx + 220, 850), fill=(38, 28, 24, 255), outline=OUTLINE, width=3)
            for sy in [460, 590, 720]:
                d.line([(sx, sy), (sx + 220, sy)], fill=(96, 72, 46, 255), width=6)
        d.rectangle((0, 850, BG_W, BG_H), fill=(20, 16, 18, 255))
        return img

    if kind == "monk_cave":
        img = draw_gradient_sky(BG_W, BG_H, (13, 11, 9), (44, 33, 22))
        paste_glow(img, 1480, 240, 170, (250, 228, 164), 130)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse((1420, 180, 1540, 300), fill=(252, 236, 176, 245))
        draw_mountains_layer(img, [(0, 620), (420, 360), (960, 640), (1440, 390), (2160, 580)], (32, 25, 18), (118, 94, 64))
        # Dark cave rocky arch on left
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(0, 0), (1180, 0), (960, 280), (880, 520), (920, 855), (0, 855)], fill=(22, 17, 13, 255), outline=OUTLINE, width=3)
        d.polygon([(140, 855), (140, 390), (480, 240), (790, 390), (810, 855)], fill=(34, 26, 18, 255), outline=OUTLINE, width=3)
        d.rectangle((0, 855, BG_W, BG_H), fill=(18, 14, 10, 255))
        d.line([(0, 855), (BG_W, 855)], fill=(104, 82, 54, 180), width=3)
        return img

    if kind == "forest_pass":
        img = draw_gradient_sky(BG_W, BG_H, (20, 16, 14), (66, 46, 26))
        draw_mountains_layer(img, [(0, 590), (500, 360), (1080, 610), (1680, 330), (2160, 540)], (36, 28, 20), (126, 98, 66))
        d = ImageDraw.Draw(img, "RGBA")
        # Stylized 2D trees & boulders
        for tx, th in [(190, 440), (420, 380), (1740, 420), (1960, 470)]:
            d.rectangle((tx - 16, 855 - th, tx + 16, 855), fill=(48, 34, 22, 255), outline=OUTLINE, width=3)
            d.ellipse((tx - 95, 855 - th - 110, tx + 95, 855 - th + 40), fill=(38, 48, 28, 255), outline=OUTLINE, width=3)
        d.rectangle((0, 855, BG_W, BG_H), fill=(24, 19, 14, 255))
        d.line([(0, 855), (BG_W, 855)], fill=(112, 88, 56, 180), width=3)
        return img

    if kind == "village_dusk":
        img = draw_gradient_sky(BG_W, BG_H, (18, 16, 22), (76, 52, 30))
        paste_glow(img, 1650, 260, 160, (248, 212, 138), 115)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse((1600, 210, 1700, 310), fill=(252, 228, 164, 235))
        draw_mountains_layer(img, [(0, 640), (580, 480), (1220, 620), (1820, 460), (2160, 610)], (38, 30, 22), (112, 88, 58))
        d = ImageDraw.Draw(img, "RGBA")
        # Mud-brick village houses & arches
        for hx, hw, hh in [(140, 320, 260), (520, 260, 210), (1440, 300, 250), (1800, 280, 230)]:
            d.rectangle((hx, 855 - hh, hx + hw, 855), fill=(62, 46, 32, 255), outline=OUTLINE, width=3)
            d.chord((hx + hw * 0.3, 855 - hh * 0.65, hx + hw * 0.7, 855 + 40), 180, 360, fill=(22, 16, 12, 255), outline=OUTLINE, width=2)
            # Warm lit window
            d.rectangle((hx + 34, 855 - hh + 45, hx + 84, 855 - hh + 95), fill=(242, 176, 72, 230), outline=OUTLINE, width=2)
        d.rectangle((0, 855, BG_W, BG_H), fill=(22, 17, 12, 255))
        return img

    if kind == "mountain_cliff":
        img = draw_gradient_sky(BG_W, BG_H, (14, 16, 22), (48, 42, 40))
        draw_mountains_layer(img, [(0, 740), (520, 480), (1180, 760), (1820, 440), (2160, 680)], (30, 26, 24), (114, 98, 82))
        d = ImageDraw.Draw(img, "RGBA")
        # High dramatic cliff platform on the left
        d.polygon([(0, 560), (1080, 560), (1140, 620), (1020, 1215), (0, 1215)], fill=(38, 30, 24, 255), outline=OUTLINE, width=4)
        d.line([(0, 560), (1080, 560)], fill=(138, 114, 82, 210), width=4)
        return img

    if kind == "stormy_sea":
        img = draw_gradient_sky(BG_W, BG_H, (10, 16, 26), (26, 44, 62))
        paste_glow(img, 1680, 220, 150, (195, 215, 235), 95)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse((1635, 175, 1725, 265), fill=(220, 232, 244, 210))
        # Dark distant horizon
        d.rectangle((0, 760, BG_W, BG_H), fill=(14, 28, 42, 255))
        return img

    if kind == "public_square":
        img = draw_gradient_sky(BG_W, BG_H, (28, 16, 14), (108, 56, 28))
        draw_mountains_layer(img, [(0, 650), (620, 480), (1300, 630), (1920, 470), (2160, 620)], (40, 26, 20), (138, 94, 58))
        d = ImageDraw.Draw(img, "RGBA")
        # City stone wall & battlements behind
        d.rectangle((0, 710, BG_W, 860), fill=(54, 38, 28, 255), outline=OUTLINE, width=3)
        for bx in range(40, BG_W, 110):
            d.rectangle((bx, 680, bx + 55, 715), fill=(54, 38, 28, 255), outline=OUTLINE, width=2)
        d.rectangle((0, 860, BG_W, BG_H), fill=(24, 17, 13, 255))
        return img

    if kind == "fire_trench":
        img = draw_gradient_sky(BG_W, BG_H, (26, 10, 8), (108, 36, 14))
        draw_mountains_layer(img, [(0, 640), (480, 440), (1080, 610), (1680, 420), (2160, 600)], (36, 18, 14), (156, 72, 34))
        d = ImageDraw.Draw(img, "RGBA")
        # Stone-lined trench walls
        d.rectangle((0, 790, BG_W, BG_H), fill=(22, 13, 10, 255))
        d.polygon([(380, 820), (1780, 820), (1900, 1080), (260, 1080)], fill=(18, 8, 6, 255), outline=(146, 68, 28, 255), width=4)
        return img

    # dawn_epilogue
    img = draw_gradient_sky(BG_W, BG_H, (24, 20, 16), (124, 88, 48))
    paste_glow(img, 1080, 470, 280, (255, 212, 128), 140)
    draw_mountains_layer(img, [(0, 680), (540, 430), (1080, 640), (1640, 410), (2160, 650)], (44, 32, 20), (168, 132, 76))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 860, BG_W, BG_H), fill=(22, 16, 11, 255))
    d.line([(0, 860), (BG_W, 860)], fill=(154, 122, 72, 180), width=3)
    return img


def _camera_crop(canvas: Image.Image, cam_x: float, cam_y: float, zoom: float, shake_x: float = 0.0, shake_y: float = 0.0) -> Image.Image:
    """Crop 1920x1080 smoothly from 2160x1215 oversized canvas with zoom & shake."""
    zw = int(W / zoom)
    zh = int(H / zoom)
    cx = BG_W / 2 + cam_x + shake_x
    cy = BG_H / 2 + cam_y + shake_y
    x0 = max(0, min(BG_W - zw, int(cx - zw / 2)))
    y0 = max(0, min(BG_H - zh, int(cy - zh / 2)))
    cropped = canvas.crop((x0, y0, x0 + zw, y0 + zh))
    if cropped.size != (W, H):
        cropped = cropped.resize((W, H), Image.BILINEAR)
    return cropped


def render_scene_frame(scene_id: int, local_t: float, dur: float) -> Image.Image:
    """Render one 1920x1080 RGB frame for the requested story scene at local_t seconds."""
    u = _clamp01(local_t / max(0.01, dur))
    cam_x, cam_y, zoom = 0.0, 0.0, 1.02
    sx, sy = 0.0, 0.0

    if scene_id == 0:
        # Hook: Tyrant King & defiant believers glow at night
        bg = build_backdrop("palace_night").copy()
        draw_torch(bg, 410, 795, 1.05, local_t, 1)
        draw_torch(bg, 1740, 795, 1.05, local_t, 2)
        if u > 0.48:
            paste_glow(bg, 1080, 960, 260, (240, 110, 30), int(125 * _clamp01((u - 0.48) * 3)))
            draw_flame(bg, 940, 920, 0.9, local_t, 1)
            draw_flame(bg, 1180, 920, 1.0, local_t, 2)
        draw_character(bg, "king", 620, 865, 1.12, 1, local_t, pose="command")
        draw_character(bg, "boy", 1420, 865, 1.08, -1, local_t, pose="idle", glow_halo=(235, 195, 105))
        draw_particles(bg, local_t, seed=10, count=36, ember=(u > 0.48))
        cam_x = _lerp(-35, 35, u)
        zoom = _lerp(1.0, 1.09, u)

    elif scene_id == 1:
        # King & Aging Magician + Boy arriving
        bg = build_backdrop("magician_chamber").copy()
        draw_torch(bg, 310, 770, 1.0, local_t, 1)
        draw_torch(bg, 1840, 770, 1.0, local_t, 2)
        draw_character(bg, "king", 610, 855, 1.08, 1, local_t, pose="command")
        draw_character(bg, "magician", 1180, 855, 1.08, -1, local_t, pose="point", prop="staff", glow_halo=(155, 115, 220))
        boy_x = _lerp(1680, 1460, _clamp01(u * 1.4))
        boy_pose = "walk" if u < 0.7 else "idle"
        draw_character(bg, "boy", boy_x, 855, 1.02, -1, local_t, pose=boy_pose)
        draw_particles(bg, local_t, seed=11, count=28, ember=False)
        cam_x = _lerp(30, -20, u)
        zoom = _lerp(1.02, 1.07, u)

    elif scene_id == 2:
        # Mountain cave hermitage: Wise Monk & Boy listening (reference sec_001 homage)
        bg = build_backdrop("monk_cave").copy()
        draw_open_book_stand(bg, 560, 805, 1.15, local_t)
        draw_torch(bg, 725, 815, 0.72, local_t, 3)
        draw_character(bg, "monk", 385, 860, 1.12, 1, local_t, pose="kneel", glow_halo=(245, 200, 115))
        boy_x = _lerp(1360, 830, _clamp01(u * 2.2))
        boy_pose = "walk" if u < 0.45 else "kneel"
        draw_character(bg, "boy", boy_x, 860, 1.04, -1, local_t, pose=boy_pose)
        draw_particles(bg, local_t, seed=12, count=34, ember=False)
        cam_x = _lerp(45, -45, u)
        zoom = _lerp(1.0, 1.08, u)

    elif scene_id == 3:
        # Wild Beast blocking road & Boy throwing pebble
        bg = build_backdrop("forest_pass").copy()
        # Frightened citizens on left
        draw_character(bg, "citizen", 390, 860, 0.96, 1, local_t, pose="fear")
        draw_character(bg, "citizen", 540, 860, 1.0, 1, local_t, pose="fear", tunic_override=(68, 78, 52))
        # Boy steps forward & throws pebble at u ~ 0.62
        boy_x = _lerp(660, 820, _clamp01(u * 2.0))
        if u < 0.45:
            b_pose = "walk"
        elif u < 0.70:
            b_pose = "throw"
        else:
            b_pose = "point"
        draw_character(bg, "boy", boy_x, 860, 1.05, 1, local_t, pose=b_pose)
        # Flying pebble + impact flash
        if 0.56 <= u <= 0.74:
            pu = (u - 0.56) / 0.18
            px = _lerp(boy_x + 55, 1390, pu)
            py = _lerp(690, 740, pu) - math.sin(math.pi * pu) * 140
            paste_glow(bg, px, py, 36, (255, 225, 130), 210)
            ImageDraw.Draw(bg, "RGBA").ellipse((px - 10, py - 10, px + 10, py + 10), fill=(240, 232, 200, 255))
        if 0.72 <= u <= 0.86:
            paste_glow(bg, 1410, 750, 190, (255, 230, 145), int(210 * (1 - abs(u - 0.79) / 0.07)))
        collapsed = _clamp01((u - 0.74) / 0.16)
        draw_wild_beast(bg, 1480, 860, 1.15, local_t, collapsed=collapsed)
        draw_particles(bg, local_t, seed=13, count=30, ember=False)
        cam_x = _lerp(-30, 45, u)
        zoom = _lerp(1.01, 1.08, u)

    elif scene_id == 4:
        # Monk warns the Boy inside the cave
        bg = build_backdrop("monk_cave").copy()
        draw_open_book_stand(bg, 560, 805, 1.1, local_t)
        draw_torch(bg, 720, 815, 0.72, local_t, 5)
        draw_character(bg, "monk", 410, 860, 1.14, 1, local_t, pose="point", glow_halo=(240, 195, 110))
        draw_character(bg, "boy", 790, 860, 1.06, -1, local_t, pose="pray")
        draw_particles(bg, local_t, seed=14, count=26, ember=False)
        cam_x = -80
        zoom = _lerp(1.08, 1.13, u)

    elif scene_id == 5:
        # Blind courtier arrives in village with gifts
        bg = build_backdrop("village_dusk").copy()
        draw_torch(bg, 680, 805, 0.9, local_t, 6)
        draw_torch(bg, 1380, 805, 0.9, local_t, 7)
        draw_character(bg, "boy", 740, 860, 1.06, 1, local_t, pose="point", glow_halo=(235, 200, 120))
        cx = _lerp(1560, 1180, _clamp01(u * 1.4))
        c_pose = "walk" if u < 0.72 else "idle"
        draw_character(bg, "courtier", cx, 860, 1.06, -1, local_t, pose=c_pose, prop="gift", blindfold=True)
        draw_character(bg, "citizen", 430, 860, 0.95, 1, local_t, pose="idle")
        draw_particles(bg, local_t, seed=15, count=30, ember=False)
        cam_x = _lerp(30, -25, u)
        zoom = _lerp(1.01, 1.07, u)

    elif scene_id == 6:
        # Boy prays & light restores Blind Courtier's sight
        bg = build_backdrop("village_dusk").copy()
        draw_torch(bg, 620, 805, 0.9, local_t, 8)
        draw_character(bg, "boy", 780, 860, 1.08, 1, local_t, pose="pray", glow_halo=(255, 224, 140))
        is_healed = u > 0.58
        if 0.42 <= u <= 0.85:
            beam_a = int(155 * math.sin(math.pi * (u - 0.42) / 0.43))
            d = ImageDraw.Draw(bg, "RGBA")
            d.polygon([(1140, 0), (1260, 0), (1380, 860), (1020, 860)], fill=(255, 232, 155, max(0, beam_a)))
            paste_glow(bg, 1200, 620, 220, (255, 236, 170), min(220, beam_a + 40))
        draw_character(
            bg, "courtier", 1200, 860, 1.08, -1, local_t,
            pose="celebrate" if is_healed else "pray",
            blindfold=not is_healed,
            glow_halo=(255, 228, 145) if is_healed else None,
        )
        draw_particles(bg, local_t, seed=16, count=42, ember=False)
        cam_x = 0.0
        zoom = _lerp(1.04, 1.12, u)

    elif scene_id == 7:
        # Healed Courtier confronts King in Throne Hall
        bg = build_backdrop("throne_hall").copy()
        draw_torch(bg, 420, 795, 1.0, local_t, 9)
        draw_torch(bg, 1460, 740, 1.0, local_t, 10)
        draw_character(bg, "soldier", 1840, 855, 1.02, -1, local_t, prop="spear")
        draw_character(bg, "king", 1590, 795, 1.10, -1, local_t, pose="command")
        draw_character(bg, "courtier", 820, 855, 1.06, 1, local_t, pose="point", glow_halo=(235, 195, 115))
        draw_particles(bg, local_t, seed=17, count=26, ember=True, speed=0.6)
        cam_x = _lerp(-35, 35, u)
        zoom = _lerp(1.01, 1.08, u)

    elif scene_id == 8:
        # Arrest & defiance of Monk and Boy before furious King
        bg = build_backdrop("throne_hall").copy()
        draw_torch(bg, 410, 795, 1.05, local_t, 11)
        draw_torch(bg, 1450, 740, 1.05, local_t, 12)
        draw_character(bg, "king", 1600, 795, 1.12, -1, local_t, pose="command")
        draw_character(bg, "soldier", 540, 855, 1.02, 1, local_t, prop="sword")
        draw_character(bg, "monk", 790, 855, 1.04, 1, local_t, pose="idle", glow_halo=(225, 185, 105))
        draw_character(bg, "boy", 1040, 855, 1.04, 1, local_t, pose="idle", glow_halo=(240, 205, 120))
        draw_character(bg, "soldier", 1240, 855, 1.02, -1, local_t, prop="spear")
        draw_particles(bg, local_t, seed=18, count=30, ember=True, speed=0.7)
        cam_x = _lerp(-25, 35, u)
        zoom = _lerp(1.03, 1.10, u)

    elif scene_id == 9:
        # Two-part dramatic sequence: Mountain Cliff -> Stormy Sea Boat
        if u < 0.50:
            su = u / 0.50
            bg = build_backdrop("mountain_cliff").copy()
            quake = 1.0 if 0.36 <= su <= 0.76 else 0.0
            sx = math.sin(local_t * 36.0) * 14.0 * quake
            sy = math.cos(local_t * 29.0) * 10.0 * quake
            draw_character(bg, "boy", 720, 565, 0.96, 1, local_t, pose="pray", glow_halo=(245, 210, 130))
            if su < 0.42:
                draw_character(bg, "soldier", 920, 565, 0.96, 1, local_t, pose="walk", prop="spear")
                draw_character(bg, "soldier", 520, 565, 0.96, 1, local_t, pose="walk", prop="sword")
            else:
                fall_u = _clamp01((su - 0.42) / 0.50)
                draw_character(bg, "soldier", 960 + fall_u * 260, 565 + fall_u * 560, 0.94, 1, local_t, pose="fall")
                draw_character(bg, "soldier", 1110 + fall_u * 210, 585 + fall_u * 590, 0.90, 1, local_t, pose="fall")
            draw_particles(bg, local_t, seed=19, count=36, ember=False)
            cam_x = _lerp(-35, 45, su)
            zoom = _lerp(1.02, 1.08, su)
        else:
            su = (u - 0.50) / 0.50
            bg = build_backdrop("stormy_sea").copy()
            # Animated ocean waves + rocking wooden boat
            d = ImageDraw.Draw(bg, "RGBA")
            tilt = math.sin(local_t * 3.4) * 18.0 + (32.0 if 0.45 < su < 0.80 else 0.0)
            boat_x, boat_y = 1040, 775 + math.sin(local_t * 3.2) * 14.0
            if su < 0.68:
                draw_character(bg, "soldier", boat_x - 110, boat_y - 10, 0.88, 1, local_t, pose="fear" if su > 0.35 else "idle", prop="spear")
                draw_character(bg, "boy", boat_x + 20, boat_y - 10, 0.90, 1, local_t, pose="pray", glow_halo=(245, 215, 140))
                draw_character(bg, "soldier", boat_x + 140, boat_y - 10, 0.88, -1, local_t, pose="fall" if su > 0.48 else "idle")
            else:
                draw_character(bg, "boy", boat_x + 40, 760, 0.96, 1, local_t, pose="idle", glow_halo=(255, 224, 145))
            # Boat hull
            d = ImageDraw.Draw(bg, "RGBA")
            d.polygon(
                [
                    (boat_x - 210, boat_y - 30 - tilt),
                    (boat_x + 210, boat_y - 30 + tilt),
                    (boat_x + 150, boat_y + 42 + tilt * 0.5),
                    (boat_x - 150, boat_y + 42 - tilt * 0.5),
                ],
                fill=(78, 52, 30, 255),
                outline=OUTLINE,
                width=4,
            )
            # Foreground animated waves
            for layer, (wy, col) in enumerate([(790, (20, 42, 62, 225)), (855, (14, 30, 48, 245))]):
                pts = [(0, BG_H)]
                for wx in range(0, BG_W + 80, 70):
                    pts.append((wx, wy + math.sin(wx * 0.012 + local_t * (2.6 + layer) + layer * 2) * (24 + layer * 10)))
                pts.append((BG_W, BG_H))
                d.polygon(pts, fill=col)
            cam_x = _lerp(-30, 30, su)
            zoom = _lerp(1.02, 1.07, su)

    elif scene_id == 10:
        # Public Square: Bow & Arrow + Mass Faith!
        bg = build_backdrop("public_square").copy()
        draw_torch(bg, 480, 800, 0.95, local_t, 13)
        draw_torch(bg, 1680, 800, 0.95, local_t, 14)
        crowd_pose = "celebrate" if u > 0.56 else "idle"
        for cx, col in [(260, (74, 84, 52)), (400, (112, 82, 46)), (550, (56, 72, 88)), (700, (108, 52, 42))]:
            draw_character(bg, "citizen", cx, 860, 0.95, 1, local_t + cx * 0.01, pose=crowd_pose, tunic_override=col)
        king_pose = "bow_aim" if u < 0.42 else "command"
        draw_character(bg, "king", 960, 860, 1.10, 1, local_t, pose=king_pose, prop="bow" if u < 0.42 else None)
        # Flying arrow between u=0.40 and 0.50
        if 0.40 <= u <= 0.51:
            au = (u - 0.40) / 0.11
            ax = _lerp(1030, 1520, au)
            ay = _lerp(665, 685, au)
            d = ImageDraw.Draw(bg, "RGBA")
            d.line([(ax - 60, ay), (ax + 15, ay)], fill=(245, 224, 165, 255), width=5)
            d.polygon([(ax + 12, ay - 7), (ax + 28, ay), (ax + 12, ay + 7)], fill=(255, 240, 195, 255))
        boy_pose = "pray" if u < 0.50 else "fall"
        draw_character(bg, "boy", 1540, 860, 1.06, -1, local_t, pose=boy_pose, glow_halo=(255, 226, 145))
        draw_particles(bg, local_t, seed=20, count=40, ember=True, speed=0.8)
        cam_x = _lerp(-35, 45, u)
        zoom = _lerp(1.01, 1.09, u)

    elif scene_id == 11:
        # Blazing Fire Trenches & Unshaken Believers
        bg = build_backdrop("fire_trench").copy()
        for fx in [540, 780, 1060, 1340, 1600]:
            draw_flame(bg, fx, 935, 1.35, local_t, seed=fx)
        draw_character(bg, "king", 260, 800, 1.06, 1, local_t, pose="command")
        draw_character(bg, "soldier", 430, 805, 1.02, 1, local_t, prop="spear")
        draw_character(bg, "citizen", 1740, 805, 1.02, -1, local_t, pose="pray", glow_halo=(250, 200, 115))
        draw_character(bg, "citizen", 1890, 805, 0.98, -1, local_t, pose="pray", tunic_override=(64, 78, 52), glow_halo=(250, 200, 115))
        draw_particles(bg, local_t, seed=21, count=58, ember=True, speed=1.4)
        cam_x = _lerp(-30, 30, u)
        zoom = _lerp(1.01, 1.08, u)

    elif scene_id == 12:
        # Emotional Medium Close-Up: Mother with Speaking Infant by the Fire
        bg = build_backdrop("fire_trench").copy()
        draw_flame(bg, 1220, 935, 1.45, local_t, seed=31)
        draw_flame(bg, 1520, 945, 1.35, local_t, seed=32)
        mom_x = _lerp(560, 740, _clamp01(u * 0.8))
        mom_pose = "walk" if u < 0.35 else "hold_baby"
        draw_character(bg, "mother", mom_x, 815, 1.14, 1, local_t, pose=mom_pose, baby=True, glow_halo=(255, 224, 140))
        draw_character(bg, "soldier", 360, 815, 1.02, 1, local_t, prop="spear")
        draw_particles(bg, local_t, seed=22, count=52, ember=True, speed=1.2)
        cam_x = -55
        zoom = _lerp(1.07, 1.13, u)

    elif scene_id == 13:
        # Surah Al-Burooj Warning: Believers in Light vs Tyrant's Doom
        bg = build_backdrop("fire_trench").copy()
        draw_flame(bg, 980, 940, 1.25, local_t, seed=41)
        draw_flame(bg, 1260, 940, 1.20, local_t, seed=42)
        # Celestial beam over believers on the right
        d = ImageDraw.Draw(bg, "RGBA")
        d.polygon([(1280, 0), (1760, 0), (1920, 830), (1120, 830)], fill=(255, 224, 140, 65))
        draw_character(bg, "king", 340, 815, 1.08, 1, local_t, pose="fear")
        draw_character(bg, "citizen", 1420, 815, 1.02, -1, local_t, pose="pray", glow_halo=(255, 228, 150))
        draw_character(bg, "mother", 1600, 815, 1.00, -1, local_t, pose="hold_baby", baby=True, glow_halo=(255, 228, 150))
        draw_particles(bg, local_t, seed=23, count=48, ember=True, speed=1.1)
        cam_x = _lerp(-35, 45, u)
        zoom = _lerp(1.02, 1.08, u)

    else:
        # Scene 14: Dawn Epilogue — Timeless Moral & Golden Horizon
        bg = build_backdrop("dawn_epilogue").copy()
        d = ImageDraw.Draw(bg, "RGBA")
        # Soft dawn rays fanning cleanly from horizon behind the mountain pass
        paste_glow(bg, 1080, 560, 380, (255, 212, 128), 110)
        d.polygon([(1080, 560), (320, 0), (840, 0)], fill=(255, 218, 138, 34))
        d.polygon([(1080, 560), (1320, 0), (1840, 0)], fill=(255, 218, 138, 34))
        d.polygon([(1080, 560), (880, 0), (1280, 0)], fill=(255, 224, 150, 42))
        # Fallen empty crown on left foreground shadow
        d.ellipse((490, 845, 575, 875), fill=(196, 154, 68, 235), outline=OUTLINE, width=3)
        # Boy's silhouette standing peacefully on horizon ridge
        draw_character(bg, "boy", 1080, 865, 1.06, 1, local_t, pose="idle", glow_halo=(255, 228, 150))
        draw_particles(bg, local_t, seed=24, count=45, ember=False, speed=0.8)
        cam_x = _lerp(-25, 25, u)
        zoom = _lerp(1.01, 1.10, u)

    frame = _camera_crop(bg, cam_x, cam_y, zoom, sx, sy)
    frame.alpha_composite(make_vignette(W, H, 150))
    return frame.convert("RGB")
