# -*- coding: utf-8 -*-
"""
壁纸资源生成器（纯 Pillow，无需 numpy / 无需联网）
生成 24 张 1920x1080 原图 + 640x360 缩略图，并同步写出 data/wallpapers.js。
用法：python tools/generate_wallpapers.py
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL_DIR = os.path.join(ROOT, "images", "full")
THUMB_DIR = os.path.join(ROOT, "images", "thumb")
DATA_DIR = os.path.join(ROOT, "data")
for folder in (FULL_DIR, THUMB_DIR, DATA_DIR):
    os.makedirs(folder, exist_ok=True)

W, H = 1920, 1080
TW, TH = 640, 360
random.seed(20261206)

CATEGORIES = [
    {"id": "nature", "name": "自然风光", "color": "#4ade80"},
    {"id": "city", "name": "城市夜景", "color": "#f472b6"},
    {"id": "abstract", "name": "抽象艺术", "color": "#a78bfa"},
    {"id": "space", "name": "星空宇宙", "color": "#60a5fa"},
    {"id": "minimal", "name": "极简主义", "color": "#fbbf24"},
    {"id": "flora", "name": "花卉植物", "color": "#34d399"},
]
CAT_NAMES = {c["id"]: c["name"] for c in CATEGORIES}


# ---------------------------------------------------------------- 基础工具
def _smooth(t):
    return t * t * (3 - 2 * t)


def vgrad(stops):
    """垂直渐变：stops = [(0~1, (r,g,b)), ...]"""
    strip = Image.new("RGB", (1, H))
    px = strip.load()
    ordered = sorted(stops)
    for y in range(H):
        t = y / (H - 1)
        color = ordered[-1][1]
        for i in range(len(ordered) - 1):
            p0, c0 = ordered[i]
            p1, c1 = ordered[i + 1]
            if p0 <= t <= p1:
                f = _smooth((t - p0) / max(1e-6, p1 - p0))
                color = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                break
        px[0, y] = color
    return strip.resize((W, H), Image.Resampling.BICUBIC).convert("RGBA")


def hgrad(stops):
    strip = Image.new("RGB", (W, 1))
    px = strip.load()
    ordered = sorted(stops)
    for x in range(W):
        t = x / (W - 1)
        color = ordered[-1][1]
        for i in range(len(ordered) - 1):
            p0, c0 = ordered[i]
            p1, c1 = ordered[i + 1]
            if p0 <= t <= p1:
                f = _smooth((t - p0) / max(1e-6, p1 - p0))
                color = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3))
                break
        px[x, 0] = color
    return strip.resize((W, H), Image.Resampling.BICUBIC).convert("RGBA")


def glow(img, cx, cy, radius, color, alpha=140, blur=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius),
              fill=(*color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur or radius * 0.5))
    img.alpha_composite(layer)


def stars(img, count=240, max_y=None, tint=(255, 255, 255)):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    limit = int(max_y or H)
    for _ in range(count):
        x = random.randint(0, W - 1)
        y = random.randint(0, max(0, limit))
        r = random.choice([1, 1, 1, 2, 2, 3])
        a = random.randint(90, 235)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*tint, a))
    img.alpha_composite(layer)


def ridge(img, base_y, amplitude, color, phase=0.0, step=50):
    points = [(0, H)]
    for x in range(0, W + step, step):
        y = base_y + math.sin(x / 270 + phase) * amplitude + math.sin(x / 95 + phase * 2) * amplitude * 0.28
        points.append((x, int(y)))
    points.append((W, H))
    ImageDraw.Draw(img).polygon(points, fill=color)


def finish(img):
    """统一暗角 + 细颗粒，输出 RGB。"""
    img = img.convert("RGBA")
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((-W * 0.18, -H * 0.24, W * 1.18, H * 1.24), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(170))
    img = Image.composite(img, Image.new("RGBA", (W, H), (3, 5, 15, 255)), mask)
    try:
        noise = Image.effect_noise((W, H), 16).convert("RGB")
        img = Image.blend(img.convert("RGB"), noise, 0.035).convert("RGBA")
    except Exception:
        pass
    return img.convert("RGB")


# ---------------------------------------------------------------- 场景
def s_aurora():
    img = vgrad([(0, (3, 6, 24)), (0.45, (9, 28, 60)), (1, (2, 7, 20))])
    stars(img, 280, int(H * 0.7))
    for color, offset, alpha in [
        ((52, 235, 175), 0, 120), ((100, 140, 255), 130, 100), ((188, 96, 255), -110, 80)
    ]:
        top, bottom = [], []
        for x in range(0, W + 1, 40):
            y = H * 0.16 + offset + math.sin(x / 230 + offset) * 72 + math.sin(x / 88) * 20
            top.append((x, y))
            bottom.append((x, y + 155 + math.sin(x / 170) * 42))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(top + list(reversed(bottom)), fill=(*color, alpha))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(52)))
    ridge(img, H * 0.79, 92, (5, 11, 26, 255), 0.7)
    ridge(img, H * 0.89, 52, (2, 5, 14, 255), 2.1)
    return finish(img)


def s_sunrise_lake():
    img = vgrad([(0, (26, 30, 72)), (0.34, (188, 92, 112)),
                 (0.60, (255, 170, 112)), (1, (86, 72, 104))])
    glow(img, W * 0.62, H * 0.50, 320, (255, 220, 160), 200, 190)
    ridge(img, H * 0.63, 62, (58, 48, 84, 235), 0.4)
    ridge(img, H * 0.71, 42, (36, 30, 62, 255), 1.6)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle((0, int(H * 0.72), W, H), fill=(20, 24, 56, 175))
    d.ellipse((W * 0.62 - 100, H * 0.73, W * 0.62 + 100, H * 1.02), fill=(255, 172, 120, 105))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(16)))
    spark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(spark)
    for i in range(34):
        y = H * 0.74 + i * 8.2
        half = 40 + i * 8
        sd.line((W * 0.62 - half, y, W * 0.62 + half, y), fill=(255, 206, 160, 45), width=2)
    img.alpha_composite(spark.filter(ImageFilter.GaussianBlur(4)))
    return finish(img)


def s_desert_dunes():
    img = vgrad([(0, (60, 82, 138)), (0.42, (238, 168, 122)),
                 (0.72, (206, 116, 84)), (1, (118, 58, 56))])
    glow(img, W * 0.30, H * 0.42, 280, (255, 224, 168), 150, 180)
    for base, color, phase in [
        (H * 0.62, (216, 140, 98, 255), 0.2),
        (H * 0.73, (180, 98, 76, 255), 1.4),
        (H * 0.86, (126, 60, 58, 255), 2.6),
    ]:
        pts = [(0, H)]
        for x in range(0, W + 40, 40):
            pts.append((x, int(base + math.sin(x / 260 + phase) * 58 + math.sin(x / 92 + phase) * 13)))
        pts.append((W, H))
        ImageDraw.Draw(img).polygon(pts, fill=color)
    return finish(img)


def s_ocean_waves():
    img = vgrad([(0, (6, 40, 66)), (0.5, (14, 94, 114)), (1, (4, 36, 58))])
    glow(img, W * 0.70, H * 0.28, 360, (88, 222, 204), 80, 190)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(17):
        pts = [(x, int(H * 0.10 + i * 61 + math.sin(x / 150 + i * 0.62) * 27))
               for x in range(0, W + 1, 30)]
        d.line(pts, fill=(136, 228, 224, 55 + (i % 3) * 28), width=3)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(3)))
    foam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(foam)
    for _ in range(900):
        x = random.randint(0, W - 1)
        y = random.randint(int(H * 0.12), H - 1)
        fd.ellipse((x, y, x + 3, y + 2), fill=(210, 255, 250, random.randint(20, 80)))
    img.alpha_composite(foam)
    return finish(img)


def s_neon_rain():
    img = vgrad([(0, (9, 7, 27)), (0.6, (28, 16, 54)), (1, (9, 7, 23))])
    city = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(city)
    for i in range(18):
        bw = random.randint(74, 150)
        x = i * 112 - 34
        bh = random.randint(280, 690)
        y = H * 0.78 - bh
        d.rectangle((x, y, x + bw, H * 0.78), fill=(12, 12, 32, 255))
        for wy in range(int(y) + 14, int(H * 0.78) - 10, 27):
            for wx in range(x + 10, x + bw - 8, 21):
                if random.random() < 0.40:
                    c = random.choice([(255, 105, 180), (90, 220, 255), (255, 205, 130)])
                    d.rectangle((wx, wy, wx + 7, wy + 11), fill=(*c, 215))
    img.alpha_composite(city)
    reflected = city.crop((0, int(H * 0.5), W, int(H * 0.78))).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    reflected = reflected.filter(ImageFilter.GaussianBlur(13))
    rlayer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rlayer.paste(reflected, (0, int(H * 0.78)))
    img.alpha_composite(rlayer)
    rain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rain)
    for _ in range(700):
        x = random.randint(0, W - 1)
        y = random.randint(0, H - 1)
        rd.line((x, y, x - 9, y + 30), fill=(180, 210, 255, random.randint(20, 65)), width=1)
    img.alpha_composite(rain)
    return finish(img)


def s_blue_hour():
    img = vgrad([(0, (14, 30, 66)), (0.55, (52, 78, 132)), (1, (16, 28, 58))])
    glow(img, W * 0.76, H * 0.22, 90, (238, 244, 255), 210, 40)
    skyline = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(skyline)
    for i in range(26):
        bw = random.randint(40, 110)
        x = i * 78 - 20
        bh = random.randint(120, 440)
        d.rectangle((x, H * 0.70 - bh, x + bw, H * 0.70), fill=(10, 18, 42, 255))
        for wy in range(int(H * 0.70 - bh) + 12, int(H * 0.70) - 6, 20):
            for wx in range(x + 8, x + bw - 5, 16):
                if random.random() < 0.32:
                    d.rectangle((wx, wy, wx + 5, wy + 7), fill=(255, 214, 150, 190))
    img.alpha_composite(skyline)
    river = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(river)
    rd.rectangle((0, int(H * 0.70), W, H), fill=(12, 26, 56, 220))
    for i in range(26):
        y = H * 0.72 + i * 11
        rd.line((random.randint(0, 300), y, random.randint(W - 300, W), y),
                fill=(160, 190, 240, 38), width=2)
    img.alpha_composite(river.filter(ImageFilter.GaussianBlur(5)))
    return finish(img)


def s_tokyo_alley():
    img = vgrad([(0, (11, 9, 29)), (1, (26, 14, 40))])
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(0, 0), (W * 0.42, H * 0.40), (W * 0.42, H * 0.74), (0, H)], fill=(18, 16, 42, 255))
    d.polygon([(W, 0), (W * 0.58, H * 0.40), (W * 0.58, H * 0.74), (W, H)], fill=(15, 13, 36, 255))
    palette = [(255, 80, 140), (90, 220, 255), (255, 196, 90), (175, 120, 255)]
    for i in range(10):
        y = H * 0.14 + i * 54
        c = palette[i % len(palette)]
        d.rounded_rectangle((W * (0.06 + i * 0.011), y, W * (0.06 + i * 0.011) + 78, y + 26),
                            radius=6, fill=(*c, 225))
        d.rounded_rectangle((W * 0.94 - i * 0.012 - 78, y + 18, W * 0.94 - i * 0.012, y + 44),
                            radius=6, fill=(*palette[(i + 2) % 4], 215))
    img.alpha_composite(layer)
    glow(img, W * 0.50, H * 0.48, 260, (255, 120, 190), 90, 140)
    wet = layer.filter(ImageFilter.GaussianBlur(15))
    img.alpha_composite(wet)
    return finish(img)


def s_light_trails():
    img = vgrad([(0, (5, 7, 22)), (1, (13, 10, 30))])
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(core)
    palette = [(255, 84, 124), (255, 190, 80), (86, 202, 255), (200, 110, 255)]
    for i in range(16):
        y = H * 0.55 + random.randint(0, 300)
        pts = [(x, int(y + math.sin(x / 230 + i) * 42 - x * 0.055)) for x in range(0, W + 1, 30)]
        c = palette[i % len(palette)]
        d.line(pts, fill=(*c, 190), width=random.choice([3, 4, 5, 7]))
    img.alpha_composite(core.filter(ImageFilter.GaussianBlur(9)))
    img.alpha_composite(core)
    return finish(img)


def s_fluid_waves():
    img = vgrad([(0, (11, 10, 42)), (1, (34, 18, 68))])
    for i, c in enumerate([(122, 92, 255), (60, 204, 232), (255, 112, 190), (120, 255, 204)]):
        top = [(x, int(H * (0.18 + i * 0.17) + math.sin(x / 240 + i) * 62)) for x in range(0, W + 1, 30)]
        bottom = [(p[0], p[1] + int(H * 0.34)) for p in top]
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(top + list(reversed(bottom)), fill=(*c, 95))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(42)))
    return finish(img)


def s_geometric():
    img = vgrad([(0, (18, 16, 48)), (1, (44, 24, 78))])
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(16):
        x = random.randint(-100, W)
        y = random.randint(-100, H)
        r = random.randint(90, 380)
        c = random.choice([(126, 105, 255), (255, 120, 190), (86, 216, 240)])
        if i % 3 == 0:
            d.ellipse((x - r, y - r, x + r, y + r), outline=(*c, 150), width=6)
        elif i % 3 == 1:
            d.ellipse((x - r, y - r, x + r, y + r), fill=(*c, 46))
        else:
            d.rectangle((x - r, y - r, x + r, y + r), outline=(*c, 110), width=4)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2)))
    glow(img, W * 0.7, H * 0.3, 420, (150, 110, 255), 70, 220)
    return finish(img)


def s_gradient_mesh():
    img = vgrad([(0, (8, 10, 32)), (1, (16, 12, 40))])
    for c, x, y, r, a in [
        ((255, 92, 160), 0.18, 0.28, 620, 150),
        ((92, 128, 255), 0.78, 0.26, 660, 160),
        ((86, 232, 208), 0.52, 0.86, 700, 130),
        ((190, 110, 255), 0.90, 0.78, 520, 120),
    ]:
        glow(img, W * x, H * y, r, c, a, r * 0.62)
    return finish(img)


def s_liquid_marble():
    img = vgrad([(0, (12, 16, 40)), (1, (30, 22, 58))])
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(22):
        pts = [(x, int(H * 0.5 + math.sin(x / (170 + i * 9) + i * 0.7) * (150 + i * 10) + (i - 11) * 34))
               for x in range(0, W + 1, 26)]
        c = [(120, 190, 255), (255, 150, 200), (170, 130, 255), (120, 235, 210)][i % 4]
        d.line(pts, fill=(*c, 85), width=random.randint(6, 20))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(20)))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(4)))
    return finish(img)


def s_nebula():
    img = vgrad([(0, (2, 3, 14)), (1, (6, 8, 28))])
    stars(img, 780, H)
    for c, x, y, r, a in [
        ((92, 110, 255), 0.30, 0.42, 560, 150),
        ((216, 88, 200), 0.62, 0.55, 520, 130),
        ((70, 220, 230), 0.78, 0.30, 430, 110),
        ((255, 180, 120), 0.48, 0.72, 340, 90),
    ]:
        glow(img, W * x, H * y, r, c, a, r * 0.55)
    dust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for _ in range(14):
        x = random.randint(0, W)
        y = random.randint(0, H)
        dd.ellipse((x - 180, y - 60, x + 180, y + 60), fill=(0, 0, 8, 85))
    img.alpha_composite(dust.filter(ImageFilter.GaussianBlur(45)))
    stars(img, 260, H)
    return finish(img)


def s_planet_rise():
    img = vgrad([(0, (2, 4, 18)), (1, (8, 12, 34))])
    stars(img, 620, H)
    glow(img, W * 0.52, H * 0.62, 520, (80, 140, 255), 110, 210)
    planet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(planet)
    cx, cy, r = W * 0.52, H * 0.98, 560
    pd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(32, 48, 92, 255))
    pd.arc((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=(150, 205, 255, 210), width=12)
    img.alpha_composite(planet)
    band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for i in range(7):
        y = int(H * 0.58 + i * 26)
        bd.arc((cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18), 186 + i * 2, 354 - i * 2,
               fill=(120, 170, 230, 40), width=random.randint(3, 9))
    img.alpha_composite(band.filter(ImageFilter.GaussianBlur(7)))
    return finish(img)


def s_galaxy_core():
    img = vgrad([(0, (2, 3, 12)), (1, (5, 6, 22))])
    stars(img, 900, H)
    for i in range(9):
        r = 130 + i * 82
        glow(img, W * 0.5, H * 0.5, r,
             [(255, 220, 170), (255, 165, 130), (150, 140, 255), (100, 190, 255)][i % 4],
             max(24, 110 - i * 10), r * 0.45)
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core)
    for _ in range(260):
        a = random.uniform(0, math.tau)
        d = random.gauss(0, 240)
        x = W * 0.5 + math.cos(a) * d
        y = H * 0.5 + math.sin(a) * d * 0.55
        cd.ellipse((x, y, x + 2, y + 2), fill=(255, 240, 220, random.randint(50, 180)))
    img.alpha_composite(core.filter(ImageFilter.GaussianBlur(1.5)))
    return finish(img)


def s_meteor():
    img = vgrad([(0, (2, 5, 20)), (1, (8, 12, 32))])
    stars(img, 700, H)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(9):
        x = random.randint(200, W)
        y = random.randint(40, int(H * 0.55))
        length = random.randint(120, 320)
        c = random.choice([(180, 220, 255), (255, 210, 170), (200, 180, 255)])
        d.line((x, y, x - length, y + length * 0.45), fill=(*c, 210), width=4)
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 255, 255, 240))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(layer)
    ridge(img, H * 0.86, 46, (3, 6, 16, 255), 1.1)
    return finish(img)


def s_pastel_sky():
    img = vgrad([(0, (172, 196, 255)), (0.5, (246, 206, 226)), (1, (255, 226, 190))])
    for c, x, y, r in [((255, 255, 255), 0.22, 0.28, 260), ((255, 186, 214), 0.78, 0.46, 340),
                       ((186, 214, 255), 0.50, 0.82, 380)]:
        glow(img, W * x, H * y, r, c, 95, r * 0.6)
    return finish(img)


def s_line_mountains():
    img = vgrad([(0, (232, 240, 248)), (1, (196, 214, 232))])
    glow(img, W * 0.70, H * 0.30, 180, (255, 218, 170), 150, 90)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((W * 0.70 - 120, H * 0.30 - 120, W * 0.70 + 120, H * 0.30 + 120),
              outline=(240, 160, 120, 200), width=5)
    for k, base in enumerate([H * 0.58, H * 0.70, H * 0.82]):
        pts = [(x, int(base + math.sin(x / 210 + k * 1.7) * (60 + k * 18))) for x in range(0, W + 1, 22)]
        d.line(pts, fill=(70, 96, 138, 190), width=4)
    img.alpha_composite(layer)
    return finish(img)


def s_sun_horizon():
    img = vgrad([(0, (250, 214, 178)), (0.52, (238, 158, 128)), (1, (186, 104, 108))])
    glow(img, W * 0.50, H * 0.52, 300, (255, 232, 180), 200, 150)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((W * 0.50 - 230, H * 0.52 - 230, W * 0.50 + 230, H * 0.52 + 230),
              fill=(255, 240, 200, 255))
    d.rectangle((0, int(H * 0.52), W, H), fill=(126, 70, 96, 255))
    img.alpha_composite(layer)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(6):
        y = int(H * 0.56 + i * 30)
        sd.rectangle((0, y, W, y + 5), fill=(255, 190, 160, 45))
    img.alpha_composite(shade.filter(ImageFilter.GaussianBlur(6)))
    return finish(img)


def s_soft_blobs():
    img = vgrad([(0, (238, 230, 250)), (1, (206, 224, 246))])
    for c, x, y, r in [((186, 164, 250), 0.22, 0.34, 330), ((250, 176, 200), 0.74, 0.30, 300),
                       ((150, 220, 230), 0.55, 0.78, 360)]:
        glow(img, W * x, H * y, r, c, 130, r * 0.55)
    return finish(img)


def s_cherry_blossom():
    img = vgrad([(0, (58, 48, 82)), (0.55, (136, 96, 126)), (1, (206, 156, 166))])
    glow(img, W * 0.72, H * 0.28, 260, (255, 214, 196), 130, 170)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    branches = [[(0, 0), (W * 0.18, H * 0.16), (W * 0.40, H * 0.26), (W * 0.66, H * 0.32)],
                [(W * 0.18, H * 0.16), (W * 0.26, H * 0.40), (W * 0.34, H * 0.60)],
                [(W * 0.40, H * 0.26), (W * 0.52, H * 0.10), (W * 0.78, H * 0.08)]]
    for br in branches:
        d.line(br, fill=(58, 36, 48, 255), width=13, joint="curve")
    for _ in range(520):
        bx = random.choice([W * 0.18, W * 0.40, W * 0.66, W * 0.26, W * 0.52])
        by = random.choice([H * 0.16, H * 0.26, H * 0.32, H * 0.40, H * 0.10])
        x = bx + random.gauss(0, 130)
        y = by + random.gauss(0, 95)
        r = random.randint(5, 13)
        d.ellipse((x - r, y - r, x + r, y + r),
                  fill=random.choice([(255, 198, 216, 230), (255, 222, 234, 220), (244, 166, 194, 220)]))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1)))
    return finish(img)


def s_lotus_pond():
    img = vgrad([(0, (10, 34, 44)), (1, (14, 58, 62))])
    glow(img, W * 0.68, H * 0.24, 300, (120, 220, 200), 80, 180)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = W * 0.46, H * 0.64
    for i in range(12):
        a = math.tau * i / 12
        px = cx + math.cos(a) * 150
        py = cy + math.sin(a) * 72
        d.ellipse((px - 62, py - 30, px + 62, py + 30),
                  fill=(255, 196, 214, 215), outline=(255, 226, 236, 230), width=3)
    d.ellipse((cx - 78, cy - 42, cx + 78, cy + 42), fill=(246, 214, 140, 255))
    img.alpha_composite(layer)
    ripple = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ripple)
    for i in range(9):
        rd.ellipse((cx - 220 - i * 92, cy - 90 - i * 38, cx + 220 + i * 92, cy + 90 + i * 38),
                   outline=(140, 226, 210, 55), width=4)
    img.alpha_composite(ripple.filter(ImageFilter.GaussianBlur(5)))
    return finish(img)


def s_tropical_leaves():
    img = vgrad([(0, (8, 34, 36)), (1, (6, 22, 30))])
    glow(img, W * 0.72, H * 0.22, 420, (70, 190, 150), 90, 220)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(16):
        x = random.randint(-80, W)
        y = random.randint(-80, H)
        length = random.randint(220, 520)
        angle = random.uniform(0, math.tau)
        c = random.choice([(36, 132, 96, 235), (62, 168, 118, 225), (24, 96, 82, 235)])
        pts = []
        for t in range(0, length + 1, 20):
            wx = math.sin(t / length * math.pi) * 52
            px = x + math.cos(angle) * t - math.sin(angle) * wx
            py = y + math.sin(angle) * t + math.cos(angle) * wx
            pts.append((px, py))
        for t in range(length, -1, -20):
            wx = -math.sin(t / length * math.pi) * 52
            px = x + math.cos(angle) * t - math.sin(angle) * wx
            py = y + math.sin(angle) * t + math.cos(angle) * wx
            pts.append((px, py))
        d.polygon(pts, fill=c)
        d.line((x, y, x + math.cos(angle) * length, y + math.sin(angle) * length),
               fill=(180, 226, 180, 130), width=4)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1)))
    return finish(img)


def s_sunflower_field():
    img = vgrad([(0, (96, 172, 224)), (0.62, (188, 218, 226)), (1, (112, 148, 92))])
    glow(img, W * 0.78, H * 0.20, 240, (255, 240, 176), 190, 120)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for row in range(5):
        y = H * (0.66 + row * 0.085)
        scale = 0.6 + row * 0.22
        for i in range(15):
            x = i * 140 + random.randint(-25, 25) + row * 55
            r = int(34 * scale)
            for p in range(12):
                a = math.tau * p / 12
                px = x + math.cos(a) * r
                py = y + math.sin(a) * r
                d.ellipse((px - r * 0.55, py - r * 0.28, px + r * 0.55, py + r * 0.28),
                          fill=(255, 206, 74, 235))
            d.ellipse((x - r * 0.65, y - r * 0.55, x + r * 0.65, y + r * 0.55),
                      fill=(104, 66, 40, 255))
    d.rectangle((0, int(H * 0.96), W, H), fill=(70, 118, 74, 255))
    img.alpha_composite(layer)
    return finish(img)


SCENES = [
    ("01-aurora", "极光之境", "Aurora Realm", "nature", ["极光", "山脉", "星空"], s_aurora),
    ("02-sunrise-lake", "晨曦湖畔", "Sunrise Lake", "nature", ["日出", "湖泊", "薄雾"], s_sunrise_lake),
    ("03-desert-dunes", "沙丘日落", "Desert Dunes", "nature", ["沙漠", "沙丘", "暖色"], s_desert_dunes),
    ("04-ocean-waves", "海浪之上", "Ocean Waves", "nature", ["海洋", "俯拍", "波浪"], s_ocean_waves),
    ("05-neon-rain", "霓虹雨夜", "Neon Rain", "city", ["霓虹", "雨天", "街道"], s_neon_rain),
    ("06-blue-hour", "蓝调时刻", "Blue Hour", "city", ["天际线", "黄昏", "城市"], s_blue_hour),
    ("07-tokyo-alley", "深夜小巷", "Tokyo Alley", "city", ["街巷", "招牌", "夜景"], s_tokyo_alley),
    ("08-light-trails", "光轨长廊", "Light Trails", "city", ["车流", "光轨", "公路"], s_light_trails),
    ("09-fluid-waves", "流体波纹", "Fluid Waves", "abstract", ["流体", "渐变", "波纹"], s_fluid_waves),
    ("10-geometric", "几何秩序", "Geometric Order", "abstract", ["几何", "圆形", "线条"], s_geometric),
    ("11-gradient-mesh", "渐变之网", "Gradient Mesh", "abstract", ["渐变", "光晕", "色彩"], s_gradient_mesh),
    ("12-liquid-marble", "流彩大理石", "Liquid Marble", "abstract", ["大理石", "曲线", "艺术"], s_liquid_marble),
    ("13-nebula", "深空星云", "Deep Nebula", "space", ["星云", "宇宙", "星尘"], s_nebula),
    ("14-planet-rise", "行星升起", "Planet Rise", "space", ["行星", "大气层", "太空"], s_planet_rise),
    ("15-galaxy-core", "星系核心", "Galaxy Core", "space", ["星系", "银河", "宇宙"], s_galaxy_core),
    ("16-meteor", "流星之夜", "Meteor Night", "space", ["流星", "夜空", "群山"], s_meteor),
    ("17-pastel-sky", "马卡龙天空", "Pastel Sky", "minimal", ["粉彩", "柔和", "天空"], s_pastel_sky),
    ("18-line-mountains", "山峦线条", "Line Mountains", "minimal", ["线条", "极简", "山脉"], s_line_mountains),
    ("19-sun-horizon", "地平线上的太阳", "Sun Horizon", "minimal", ["太阳", "地平线", "极简"], s_sun_horizon),
    ("20-soft-blobs", "柔软色块", "Soft Blobs", "minimal", ["色块", "模糊", "清新"], s_soft_blobs),
    ("21-cherry-blossom", "樱花枝头", "Cherry Blossom", "flora", ["樱花", "花朵", "春日"], s_cherry_blossom),
    ("22-lotus-pond", "荷塘月色", "Lotus Pond", "flora", ["荷花", "池塘", "涟漪"], s_lotus_pond),
    ("23-tropical-leaves", "热带雨林", "Tropical Leaves", "flora", ["绿叶", "热带", "植物"], s_tropical_leaves),
    ("24-sunflower-field", "向日葵花田", "Sunflower Field", "flora", ["向日葵", "花田", "阳光"], s_sunflower_field),
]


def main():
    records = []
    for slug, title, en, category, tags, func in SCENES:
        image = func()
        full_name = slug + ".jpg"
        thumb_name = slug + ".jpg"
        image.save(os.path.join(FULL_DIR, full_name), "JPEG", quality=90, optimize=True, progressive=True)
        image.resize((TW, TH), Image.Resampling.LANCZOS).save(
            os.path.join(THUMB_DIR, thumb_name), "JPEG", quality=82, optimize=True, progressive=True
        )
        records.append({
            "id": slug,
            "title": title,
            "en": en,
            "category": category,
            "categoryName": CAT_NAMES[category],
            "tags": tags,
            "full": "images/full/" + full_name,
            "thumb": "images/thumb/" + thumb_name,
            "width": W,
            "height": H,
        })
        print("generated:", full_name)

    js = (
        "/* 由 tools/generate_wallpapers.py 自动生成，修改请改脚本后重新运行 */\n"
        "window.WALLPAPER_CATEGORIES = " + json.dumps(CATEGORIES, ensure_ascii=False, indent=2) + ";\n\n"
        "window.WALLPAPER_DATA = " + json.dumps(records, ensure_ascii=False, indent=2) + ";\n"
    )
    with open(os.path.join(DATA_DIR, "wallpapers.js"), "w", encoding="utf-8") as f:
        f.write(js)
    print("\nDone. %d wallpapers, data written to data/wallpapers.js" % len(records))


if __name__ == "__main__":
    main()
