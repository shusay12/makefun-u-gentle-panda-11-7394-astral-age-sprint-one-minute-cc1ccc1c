#!/usr/bin/env python3
"""Astral Age Sprint — procedural pilot generator (v1).

Everything is original and procedural: PIL-drawn nebulae, chrome
geometry, glowing sigils, a hooded traveller, and a synthesised
ambient synth-pad soundtrack. No stock footage, music, art or
borrowed characters. Renders 8 distinct 1080x1920 scenes, animates
each with a slow zoom in ffmpeg, and mixes a 60 s WAV pad bed.
"""
import math, os, random, struct, wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
ROOT = os.path.dirname(os.path.abspath(__file__))
SCENES = os.path.join(ROOT, "scenes")
os.makedirs(SCENES, exist_ok=True)

FONT_BIG = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size, serif=False):
    return ImageFont.truetype(FONT_BIG if serif else FONT, size)

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def vgrad(top, bottom):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / H))
    return img

def glow_layer(img, cx, cy, r, color, alpha=160):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    steps = 24
    for i in range(steps, 0, -1):
        rr = r * i / steps
        a = int(alpha * (1 - i / steps) ** 2)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (a,))
    ov = ov.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(ov)

def nebula(img, seed, palette, n=90):
    rng = random.Random(seed)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for _ in range(n):
        cx, cy = rng.randint(0, W), rng.randint(0, int(H * 0.72))
        rx, ry = rng.randint(60, 260), rng.randint(30, 130)
        c = rng.choice(palette)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                  fill=c + (rng.randint(18, 55),))
    ov = ov.filter(ImageFilter.GaussianBlur(42))
    img.alpha_composite(ov)

def stars(img, seed, n=260):
    rng = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(n):
        x, y = rng.randint(0, W - 1), rng.randint(0, int(H * 0.85))
        r = rng.choice([1, 1, 2, 2, 3])
        b = rng.randint(150, 255)
        col = (b, b, 255) if rng.random() < 0.7 else (255, 220, 180)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
        if r >= 3:
            d.line([x - 9, y, x + 9, y], fill=col + (140,), width=1)
            d.line([x, y - 9, x, y + 9], fill=col + (140,), width=1)

def chrome_poly(img, pts, light=(235, 245, 255), mid=(150, 165, 200),
                dark=(60, 70, 105)):
    grad = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = (y / H)
        c = lerp(dark, light, abs(math.sin(t * 5.2)) * 0.85 + 0.15)
        gd.line([(0, y), (W, y)], fill=c)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    img.paste(Image.composite(grad, img.convert("RGB"), mask).convert("RGBA"),
              (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts + [pts[0]], fill=(255, 255, 255, 200), width=5)

def crystal(img, x, y, w, h, hue):
    pts = [(x, y - h), (x + w // 2, y - h // 3), (x + w // 2, y),
           (x - w // 2, y), (x - w // 2, y - h // 3)]
    chrome_poly(img, pts, light=hue, mid=tuple(v // 2 for v in hue),
                dark=(30, 20, 60))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(x, y - h), (x, y)], fill=(255, 255, 255, 220), width=3)

def sigil(img, cx, cy, r, color=(0, 255, 240)):
    d = ImageDraw.Draw(img, "RGBA")
    for rr, wdt in ((r, 6), (int(r * 0.82), 3), (int(r * 0.55), 4)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=color + (230,), width=wdt)
    for k in range(12):
        a = k * math.pi / 6
        x1, y1 = cx + int(r * 0.82 * math.cos(a)), cy + int(r * 0.82 * math.sin(a))
        x2, y2 = cx + int(r * math.cos(a)), cy + int(r * math.sin(a))
        d.line([x1, y1, x2, y2], fill=color + (220,), width=4)
        d.ellipse([x2 - 7, y2 - 7, x2 + 7, y2 + 7], fill=color + (255,))
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        x, y = cx + int(r * 0.55 * math.cos(a)), cy + int(r * 0.55 * math.sin(a))
        a2 = -math.pi / 2 + (k + 2) * 2 * math.pi / 5
        x2, y2 = cx + int(r * 0.55 * math.cos(a2)), cy + int(r * 0.55 * math.sin(a2))
        d.line([x, y, x2, y2], fill=(255, 120, 220, 220), width=4)
    glow_layer(img, cx, cy, r, color, 70)

def traveller(img, cx, gy, s=1.0, rim=(0, 255, 240)):
    """Hooded traveller silhouette, back/three-quarter view."""
    d = ImageDraw.Draw(img, "RGBA")
    w = 118 * s
    # cloak — narrow, hooded silhouette
    cloak = [(cx - w * 0.55, gy), (cx - w * 0.38, gy - 330 * s),
             (cx - w * 0.14, gy - 430 * s), (cx + w * 0.14, gy - 430 * s),
             (cx + w * 0.38, gy - 330 * s), (cx + w * 0.55, gy)]
    d.polygon(cloak, fill=(12, 8, 32, 255))
    # hood
    d.ellipse([cx - 50 * s, gy - 505 * s, cx + 50 * s, gy - 405 * s],
              fill=(12, 8, 32, 255))
    d.ellipse([cx - 28 * s, gy - 480 * s, cx + 28 * s, gy - 428 * s],
              fill=(8, 4, 20, 255))
    # face glow inside hood
    glow_layer(img, cx, gy - 455 * s, 40 * s, (150, 220, 255), 150)
    d.ellipse([cx - 16 * s, gy - 472 * s, cx + 16 * s, gy - 438 * s],
              fill=(190, 235, 255, 255))
    # rim light
    d.arc([cx - 50 * s, gy - 505 * s, cx + 50 * s, gy - 405 * s],
          start=200, end=340, fill=rim + (255,), width=5)
    d.line([cx + w * 0.38, gy - 330 * s, cx + w * 0.55, gy],
           fill=rim + (200,), width=4)
    # staff with glowing orb
    sx = cx + w * 0.62
    d.line([sx, gy, sx, gy - 540 * s], fill=(90, 70, 140, 255), width=9)
    glow_layer(img, sx, gy - 560 * s, 60 * s, (0, 255, 240), 200)
    d.ellipse([sx - 22 * s, gy - 582 * s, sx + 22 * s, gy - 538 * s],
              fill=(200, 255, 250, 255))
    # ground glow
    glow_layer(img, cx, gy, 260 * s, (120, 80, 255), 60)

def ground(img, y, top, bottom):
    d = ImageDraw.Draw(img, "RGBA")
    for yy in range(y, H):
        d.line([(0, yy), (W, yy)], fill=lerp(top, bottom, (yy - y) / (H - y)) + (255,))
    # neon horizon line
    d.line([(0, y), (W, y)], fill=(0, 255, 240, 255), width=4)
    # fill the lower band: distant spire silhouettes + faint star reflections
    rng = random.Random(y * 7 + 3)
    for _ in range(5):
        sx = rng.randint(40, W - 40)
        sw, sh = rng.randint(30, 70), rng.randint(90, 220)
        d.polygon([(sx - sw, H), (sx, H - sh), (sx + sw, H)],
                  fill=(40, 30, 80, 160))
    for _ in range(60):
        x, yy = rng.randint(0, W - 1), rng.randint(y + 30, H - 20)
        b = rng.randint(90, 200)
        d.ellipse([x - 1, yy - 1, x + 1, yy + 1], fill=(b, b, 255, 140))

def title(img, text, y, size=110, color=(255, 255, 255)):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(size, serif=True)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, y), text, font=f, fill=color + (255,),
           stroke_width=3, stroke_fill=(20, 0, 50, 255))
    return y + size + 20

def subtitle(img, text, y, size=44, color=(180, 240, 255)):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(size)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, y), text, font=f, fill=color + (255,),
           stroke_width=2, stroke_fill=(10, 0, 30, 255))

def base(top, bottom, seed, palette):
    img = vgrad(top, bottom).convert("RGBA")
    nebula(img, seed, palette)
    stars(img, seed + 7)
    return img

# --- 8 shots, 7.5 s each = 60 s -------------------------------------------
def shot1():
    img = base((8, 4, 40), (70, 20, 90), 11,
               [(255, 80, 180), (140, 60, 255), (255, 150, 90)])
    glow_layer(img, 540, 480, 420, (255, 90, 200), 130)
    # twin moons
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([820, 180, 980, 340], fill=(255, 240, 210, 255))
    d.ellipse([120, 300, 220, 400], fill=(200, 230, 255, 220))
    sigil(img, 540, 470, 190)
    chrome_poly(img, [(180, 1560), (540, 1080), (900, 1560)])
    ground(img, 1560, (25, 10, 55), (5, 2, 18))
    traveller(img, 540, 1560, 1.15)
    title(img, "ASTRAL AGE", 1600)
    subtitle(img, "a pilot  •  one minute of star magic", 1740)
    return img

def shot2():
    img = base((20, 4, 60), (90, 20, 110), 23,
               [(255, 120, 60), (200, 60, 255), (60, 200, 255)])
    glow_layer(img, 540, 700, 500, (255, 140, 80), 120)
    chrome_poly(img, [(540, 420), (820, 980), (260, 980)])
    chrome_poly(img, [(300, 1150), (470, 900), (640, 1150)])
    crystal(img, 180, 1500, 150, 420, (120, 240, 255))
    crystal(img, 900, 1500, 170, 520, (255, 120, 220))
    sigil(img, 540, 700, 150, (255, 180, 60))
    ground(img, 1500, (30, 12, 60), (6, 3, 20))
    subtitle(img, "the chrome pyramid wakes", 1620)
    return img

def shot3():
    img = base((4, 20, 50), (60, 10, 90), 37,
               [(60, 220, 255), (160, 80, 255), (255, 90, 160)])
    for x, y, w, h, hue in [(150, 1450, 170, 500, (120, 240, 255)),
                            (420, 1500, 200, 640, (255, 120, 220)),
                            (720, 1480, 180, 560, (140, 255, 220)),
                            (950, 1520, 130, 380, (200, 160, 255))]:
        crystal(img, x, y, w, h, hue)
    sigil(img, 540, 520, 170, (0, 255, 240))
    glow_layer(img, 540, 520, 300, (0, 255, 240), 90)
    ground(img, 1500, (20, 30, 70), (4, 6, 22))
    subtitle(img, "crystals remember the old songs", 1640)
    return img

def shot4():
    img = base((30, 6, 55), (80, 25, 100), 51,
               [(255, 90, 190), (120, 90, 255), (255, 170, 90)])
    glow_layer(img, 540, 900, 420, (255, 120, 200), 110)
    chrome_poly(img, [(120, 1500), (220, 700), (320, 1500)])
    chrome_poly(img, [(760, 1500), (860, 700), (960, 1500)])
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(320, 1250), (760, 1250)], fill=(0, 255, 240, 255), width=10)
    d.line([(320, 1330), (760, 1330)], fill=(255, 120, 220, 200), width=5)
    sigil(img, 540, 1080, 110, (255, 200, 80))
    ground(img, 1500, (28, 12, 58), (5, 2, 18))
    traveller(img, 540, 1250, 0.85)
    subtitle(img, "the traveller crosses the light bridge", 1640)
    return img

def shot5():
    img = base((5, 4, 45), (70, 15, 95), 67,
               [(180, 70, 255), (255, 80, 180), (60, 220, 255)])
    d = ImageDraw.Draw(img, "RGBA")
    # spiral vortex rings
    for k in range(9):
        r = 120 + k * 62
        d.ellipse([540 - r, 850 - r, 540 + r, 850 + r],
                  outline=((255 - k * 18) % 255, 120 + k * 10, 255, 200), width=7)
    sigil(img, 540, 850, 210, (255, 90, 200))
    glow_layer(img, 540, 850, 260, (255, 90, 200), 140)
    chrome_poly(img, [(380, 1560), (540, 1300), (700, 1560)])
    ground(img, 1560, (25, 10, 55), (5, 2, 18))
    subtitle(img, "the sigil opens", 1680)
    return img

def shot6():
    img = base((10, 25, 60), (50, 15, 85), 83,
               [(60, 200, 255), (200, 80, 255), (255, 150, 90)])
    # neon grid horizon
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(13):
        x = i * 90
        d.line([(x, 1150), (540 + (x - 540) * 3, 1920)],
               fill=(0, 255, 240, 130), width=2)
    for i in range(7):
        y = 1150 + i * 110
        d.line([(0, y), (W, y)], fill=(255, 120, 220, 110), width=2)
    chrome_poly(img, [(180, 1150), (540, 520), (900, 1150)])
    sigil(img, 540, 760, 130, (0, 255, 240))
    for cx, cy, r, c in [(200, 500, 55, (255, 180, 80)),
                         (880, 420, 70, (120, 240, 255)),
                         (820, 900, 45, (255, 120, 220))]:
        glow_layer(img, cx, cy, r + 40, c, 130)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c + (255,))
    ground(img, 1150, (18, 28, 66), (4, 5, 20))
    subtitle(img, "the chrome temple hums", 1640)
    return img

def shot7():
    img = base((40, 8, 70), (15, 40, 90), 97,
               [(255, 120, 90), (255, 80, 200), (120, 160, 255)])
    # aurora bands
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for k, c in enumerate([(0, 255, 200), (255, 80, 200), (120, 140, 255)]):
        pts = [(0, 500 + k * 130)]
        for x in range(0, W + 1, 60):
            pts.append((x, 500 + k * 130 + int(70 * math.sin(x / 180 + k))))
        pts += [(W, 700 + k * 130), (0, 700 + k * 130)]
        od.polygon(pts, fill=c + (70,))
    ov = ov.filter(ImageFilter.GaussianBlur(30))
    img.alpha_composite(ov)
    # winged comet / chrome phoenix silhouette: swept wings + body
    chrome_poly(img, [(540, 480), (760, 900), (540, 820), (320, 900)])
    chrome_poly(img, [(520, 620), (180, 760), (300, 860), (520, 760)],
                light=(255, 220, 160), mid=(200, 120, 80), dark=(60, 30, 60))
    chrome_poly(img, [(560, 620), (900, 760), (780, 860), (560, 760)],
                light=(255, 220, 160), mid=(200, 120, 80), dark=(60, 30, 60))
    glow_layer(img, 540, 700, 320, (255, 180, 90), 110)
    crystal(img, 300, 1560, 160, 460, (255, 170, 90))
    crystal(img, 800, 1560, 150, 400, (140, 240, 255))
    ground(img, 1560, (30, 12, 60), (5, 3, 18))
    subtitle(img, "a comet with chrome wings", 1680)
    return img

def shot8():
    img = base((50, 10, 60), (95, 25, 70), 113,
               [(255, 160, 80), (255, 90, 190), (140, 80, 255)])
    # twin suns rising
    d = ImageDraw.Draw(img, "RGBA")
    glow_layer(img, 400, 620, 300, (255, 190, 90), 150)
    d.ellipse([300, 520, 500, 720], fill=(255, 230, 170, 255))
    glow_layer(img, 700, 560, 220, (255, 120, 200), 130)
    d.ellipse([620, 480, 780, 640], fill=(255, 190, 230, 255))
    sigil(img, 540, 430, 150, (255, 200, 90))
    chrome_poly(img, [(150, 1560), (540, 1020), (930, 1560)])
    ground(img, 1560, (30, 12, 55), (6, 2, 18))
    traveller(img, 540, 1560, 1.15)
    title(img, "THE JOURNEY", 1600, size=88)
    subtitle(img, "begins  •  astral age", 1740)
    return img

SHOTS = [shot1, shot2, shot3, shot4, shot5, shot6, shot7, shot8]

def render_scenes():
    for i, fn in enumerate(SHOTS, 1):
        p = os.path.join(SCENES, f"scene-{i}.png")
        fn().save(p)
        print("scene", i, p)

def synth_wav(path, seconds=60, sr=22050):
    # Slow synth-pad chords: Am - F - C - G, detuned sines + shimmer.
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [196.0, 261.63, 329.63], [164.81, 246.94, 293.66]]
    n = seconds * sr
    out = bytearray()
    for i in range(n):
        t = i / sr
        chord = chords[int(t // 15) % 4]
        # smooth crossfade between chords over 2 s
        pos = (t % 15)
        w = min(1.0, pos / 2.0) if pos < 2 else 1.0
        prev = chords[(int(t // 15) - 1) % 4]
        v = 0.0
        for f in prev:
            v += 0.10 * (1 - w) * math.sin(2 * math.pi * f * t)
            v += 0.05 * (1 - w) * math.sin(2 * math.pi * f * 2.01 * t)
        for f in chord:
            v += 0.10 * w * math.sin(2 * math.pi * f * t)
            v += 0.05 * w * math.sin(2 * math.pi * f * 1.005 * t)
        v += 0.045 * math.sin(2 * math.pi * 55.0 * t)  # low drone
        # sparse shimmer arpeggio
        arp = [880.0, 1046.5, 1318.5, 1568.0]
        step = int(t * 2) % 4
        ph = (t * 2) % 1
        if ph < 0.5:
            v += 0.05 * math.exp(-ph * 6) * math.sin(2 * math.pi * arp[step] * t)
        # slow overall swell
        v *= 0.75 + 0.25 * math.sin(2 * math.pi * t / 30)
        s = max(-1.0, min(1.0, v))
        out += struct.pack("<h", int(s * 20000))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(bytes(out))
    print("audio", path)

if __name__ == "__main__":
    render_scenes()
    synth_wav(os.path.join(ROOT, "audio.wav"))
