"""« Stage » animation style (nugz DA): coded 2.5D motion design on a dark stage, inspired by the reel
https://www.instagram.com/reel/DgnBMs0OMoL/ (studied frame by frame at 1 fps, 2026-12-21): a deep navy-black stage,
a perspective floor grid, glowing outline characters, coin stacks / bars / line charts that build, a small
letter-spaced kicker over one huge number, a pill under it, calendar-style badges, a burst on the payoff number.
Our version keeps the house accent #f4c430 (glow, dust dots, floor grid, neutral objects); red = loss / refused,
green = OK. Everything is drawn in code: the numbers are exact ("pas de place au doute") and nothing is paid.

All drawing happens at 2x on RGBA layers, then is downsampled (clean anti-aliased lines). The panel is W x PH
(the top half of the split screen); coordinates passed to the helpers are in panel pixels.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets/fonts")
W, PH, SS = 1080, 960, 2
DA = (0xF4, 0xC4, 0x30); WHITE = (255, 255, 255); RED = (255, 77, 109); GREEN = (61, 220, 132)
KICK = (222, 205, 150); INK = (12, 14, 22); NAVY_TOP = (5, 7, 13); NAVY_FLOOR = (12, 17, 32)
F_NUM, F_NUM_S, F_UI, F_UI_M = "Unbounded-ExtraBold.ttf", "Unbounded-SemiBold.ttf", "PlusJakartaSans-ExtraBold.ttf", "PlusJakartaSans-Medium.ttf"
OBJ = 1.0                        # object scale (1.3 on the full-screen canvas: read on a phone)
FLOOR = 830                      # y of the stage floor in the panel (configure() switches panel / full screen)
_fc = {}
def font(name, size):
    k = (name, max(1, int(size)))
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FONTS, name), k[1])
    return _fc[k]
clamp = lambda x, a=0.0, b=1.0: min(max(x, a), b)
def ease(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back_out(x, s=1.8): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

BOXES = []       # every text box drawn (panel coords + offset), for safe_zone.py boxes
NOW = [0.0]; OFFSET_Y = [0]
def log_box(kind, text, box):
    x0, y0, x1, y1 = box; o = OFFSET_Y[0]
    BOXES.append(dict(t=round(NOW[0], 2), kind=kind, text=text, box=[int(x0), int(y0 + o), int(x1), int(y1 + o)]))

# ------------------------------------------------------------------ stage background
_bg = {}
def _base():
    key = (PH, FLOOR)
    if key in _bg: return _bg[key]
    import numpy as np                        # vertical gradient, lighter towards the floor
    k = np.clip(1 - np.abs(np.arange(PH) - FLOOR) / 620, 0, 1) ** 1.4
    col = (np.array(NAVY_TOP)[None] + (np.array(NAVY_FLOOR) - np.array(NAVY_TOP))[None] * k[:, None]).astype(np.uint8)
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1), "RGB")
    lay = Image.new("RGBA", (W * SS, PH * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    vx, hy = W / 2 * SS, (FLOOR - 230) * SS                        # vanishing point above the floor
    for i in range(-14, 15):                                        # floor: converging lines
        xb = W / 2 * SS + i * 150 * SS
        x0 = vx + (xb - vx) * 0.0; y0 = FLOOR * SS
        t0 = (FLOOR * SS - hy) / ((PH + 400) * SS - hy)
        d.line([vx + (xb - vx) * t0, FLOOR * SS, xb, (PH + 400) * SS], fill=DA + (60,), width=2 * SS)
    for k in range(1, 9):                                           # floor: horizontal lines, denser far away
        y = FLOOR + (PH - FLOOR) * (k / 8) ** 1.8
        d.line([0, y * SS, W * SS, y * SS], fill=DA + (int(40 + 30 * k / 8),), width=2 * SS)
    d.line([0, FLOOR * SS, W * SS, FLOOR * SS], fill=DA + (70,), width=2 * SS)
    lay = lay.resize((W, PH), Image.LANCZOS)
    glow = Image.new("RGBA", (W, PH), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)  # soft light pool on the stage
    g.ellipse([W / 2 - 430, FLOOR - 260, W / 2 + 430, FLOOR + 120], fill=DA + (26,))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    out = img.convert("RGBA"); out.alpha_composite(glow); out.alpha_composite(lay)
    _bg[key] = out; return out

import random
_rng = random.Random(7)
DUST = [(_rng.uniform(0, W), _rng.uniform(0, 1), _rng.uniform(1.2, 3.0), _rng.uniform(0, 6.28), _rng.uniform(4, 12)) for _ in range(70)]
def background(t):
    """Stage + the DA's #f4c430 dots as slow floating dust."""
    img = _base().copy(); d = ImageDraw.Draw(img); span = FLOOR - 260
    for x, fy, r, ph, sp in DUST[: 46 if PH < 1500 else 70]:
        yy = 250 + (fy * span - t * sp) % span
        a = int(120 * (0.55 + 0.45 * math.sin(t * 1.3 + ph)))
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=DA + (a,))
    return img

# ------------------------------------------------------------------ layers
def layer(): return Image.new("RGBA", (W * SS, PH * SS), (0, 0, 0, 0))
def glow_composite(base, lay, radius=10, strength=1.0):
    """Downsample a 2x layer, add its bloom, composite on base (RGBA, panel size)."""
    small = lay.resize((W, PH), Image.LANCZOS)
    if strength > 0:
        bl = small.filter(ImageFilter.GaussianBlur(radius))
        if strength != 1.0:
            a = bl.getchannel("A").point(lambda v: min(255, int(v * strength))); bl.putalpha(a)
        base.alpha_composite(bl)
    base.alpha_composite(small); return base
def S(*v): return [x * SS for x in v]

def text_mm(lay, xy, s, f_name, size, col, alpha=255, track=0, kind="label", log=True):
    """Centred text on a 2x layer (size in panel px), optional letter tracking; logs its box."""
    f = font(f_name, size * SS); d = ImageDraw.Draw(lay)
    x, y = xy
    if track:
        widths = [f.getlength(ch) for ch in s]; tw = sum(widths) + track * SS * (len(s) - 1)
        cx = x * SS - tw / 2
        for ch, w_ in zip(s, widths):
            d.text((cx, y * SS), ch, font=f, fill=col + (alpha,), anchor="lm"); cx += w_ + track * SS
        tw /= SS
    else:
        d.text((x * SS, y * SS), s, font=f, fill=col + (alpha,), anchor="mm"); tw = f.getlength(s) / SS
    if log and alpha > 200: log_box(kind, s, [x - tw / 2, y - size * 0.55, x + tw / 2, y + size * 0.45])
    return tw
def fit(f_name, s, size, maxw):
    while font(f_name, size).getlength(s) > maxw and size > 10: size -= 2
    return size

# ------------------------------------------------------------------ headline block (kicker / number / pill)
KY, NY, PY = 300, 382, 470       # kicker, number, pill rows (all below the apps' top bar, y > 260)
CANVAS = {  # name: (height, floor, kicker y, number y, pill y)
    "panel": (960, 830, 300, 382, 470),     # top half of the split screen (face below)
    "full": (1920, 1290, 500, 600, 700),    # full screen, centred on the phone: readable things stay in y 260-1440
}
OBJS = {"panel": 1.0, "full": 1.3}
def configure(name):
    """Switch the drawing canvas (the helpers read these module globals at call time)."""
    global PH, FLOOR, KY, NY, PY, OBJ
    PH, FLOOR, KY, NY, PY = CANVAS[name]; OBJ = OBJS[name]
def headline(lay, T, kicker=None, number=None, pill=None, t_num=0.0, col=WHITE, t_kick=None, t_pill=None, prev=None, prev_out=None):
    """kicker (letter-spaced caps) + number (pop-in at t_num; `prev` = the number it replaces, slid up and out at
    `prev_out`, default t_num: pass the kicker's time when the kicker changes, so an old number never sits under a new title)."""
    if kicker:
        a = int(255 * ease_out((T - (t_kick if t_kick is not None else t_num - 0.1)) / 0.2))
        text_mm(lay, (W / 2, KY), kicker, F_NUM_S, fit(F_NUM_S, kicker, 26, 640), KICK, a, track=4, kind="kicker")
    if number:
        p = (T - t_num) / 0.22; q = (T - (t_num if prev_out is None else prev_out)) / 0.22
        if prev and q < 1:
            text_mm(lay, (W / 2, NY - 40 * ease_out(q)), prev[0], F_NUM, fit(F_NUM, prev[0], 92, 720), prev[1], int(255 * (1 - ease_out(q))),
                    log=q < 0)
        if p > 0:
            sz = fit(F_NUM, number, 92, 720); sc = 0.86 + 0.14 * back_out(p)
            text_mm(lay, (W / 2, NY + (24 * (1 - ease_out(p)) if prev else 0)), number, F_NUM, sz * sc, col,
                    int(255 * ease_out(p * 1.4)), kind="number", log=p >= 1)
    if pill:
        tp = t_pill if t_pill is not None else t_num + 0.15
        a = ease_out((T - tp) / 0.2)
        if a > 0:
            f = font(F_UI, 27 * SS); tw = f.getlength(pill) / SS; d = ImageDraw.Draw(lay)
            d.rounded_rectangle(S(W / 2 - tw / 2 - 26, PY - 26, W / 2 + tw / 2 + 26, PY + 26), radius=26 * SS,
                                fill=(14, 16, 26, int(220 * a)), outline=DA + (int(150 * a),), width=2 * SS)
            text_mm(lay, (W / 2, PY + 1), pill, F_UI, 27, (236, 226, 196), int(255 * a), kind="pill")

def badge(lay, cx, cy, head, body, head_col=RED, a=1.0, scale=1.0, kind="badge"):
    """Calendar-like tag: coloured header strip + white body (like the reference's JANVIER / 2008)."""
    if a <= 0: return
    scale *= OBJ; d = ImageDraw.Draw(lay); fb = font(F_NUM, 40 * scale * SS); fh = font(F_NUM_S, 18 * scale * SS)
    w = max(fb.getlength(body), fh.getlength(head)) / SS + 44 * scale; h1, h2 = 30 * scale, 62 * scale
    x0, y0 = cx - w / 2, cy - (h1 + h2) / 2
    d.rounded_rectangle(S(x0, y0, x0 + w, y0 + h1 + h2), radius=12 * scale * SS, fill=(246, 246, 250, int(255 * a)))
    d.rounded_rectangle(S(x0, y0, x0 + w, y0 + h1 + 10 * scale), radius=12 * scale * SS, fill=head_col + (int(255 * a),))
    d.rectangle(S(x0, y0 + h1, x0 + w, y0 + h1 + 10 * scale), fill=(246, 246, 250, int(255 * a)))
    text_mm(lay, (cx, y0 + h1 / 2 + 1), head, F_NUM_S, 18 * scale, WHITE, int(255 * a), track=2, kind=kind)
    text_mm(lay, (cx, y0 + h1 + h2 / 2 + 4), body, F_NUM, 40 * scale, INK, int(255 * a), kind=kind)

# ------------------------------------------------------------------ characters and objects
def stick(lay, x, pose="idle", col=DA, a=1.0, t=0.0, shrink=0.0):
    """Neon outline character standing on the floor. pose: idle | up (arms up) | point | worried | down (slumped)."""
    if a <= 0: return
    d = ImageDraw.Draw(lay); c = col + (int(255 * a),); w = int(12 * OBJ * SS)
    s = (1.0 - 0.12 * shrink) * OBJ; fy = FLOOR; hip = fy - 118 * s; neck = fy - 210 * s; head = fy - 246 * s
    br = math.sin(t * 2.2) * 3                                            # breathing
    d.ellipse(S(x - 26 * s, head - 26 * s + br, x + 26 * s, head + 26 * s + br), outline=c, width=w)
    d.line(S(x, neck + br, x, hip), fill=c, width=w)
    d.line(S(x, hip, x - 30 * s, fy - 4), fill=c, width=w); d.line(S(x, hip, x + 30 * s, fy - 4), fill=c, width=w)
    sh = neck + 14 * s + br
    arms = {"idle": [(-34, 74), (34, 74)], "up": [(-58, -70), (58, -70)], "point": [(-30, 76), (86, 8)],
            "worried": [(-30, -44), (30, -44)], "down": [(-24, 86), (24, 86)]}[pose]
    for ax, ay in arms:
        if pose == "worried":      # hands on the head
            d.line(S(x, sh, x + ax * s, sh - 4 * s), fill=c, width=w); d.line(S(x + ax * s, sh - 4 * s, x + ax * 0.7 * s, head + br), fill=c, width=w)
        else: d.line(S(x, sh, x + ax * s, sh + ay * s), fill=c, width=w)

def coins(lay, x, n, a=1.0, hl=0, hl_col=RED, drop=None, gone=0, label=None, t=0.0):
    """Stack of n gold coins on the floor (ellipses seen from the side). hl = how many top coins are highlighted
    (hl_col); gone = how many top coins have fallen away (drawn falling with drop in 0..1)."""
    if a <= 0: return
    d = ImageDraw.Draw(lay); rw, rh, step = 74 * OBJ, 20 * OBJ, 21 * OBJ
    for i in range(n):
        y = FLOOR - 14 - i * step; col = DA; aa = a
        if i >= n - hl: col = hl_col
        if i >= n - gone:
            k = i - (n - gone); p = clamp((drop or 0) * 1.25 - k * 0.06)
            if p >= 1: continue
            x_off = (60 + 30 * k) * ease_out(p) * (1 if k % 2 else -1); y_off = 300 * p * p; aa = a * (1 - p)
        else: x_off = y_off = 0
        cx, cy = x + x_off, y + y_off
        d.ellipse(S(cx - rw, cy - rh, cx + rw, cy + rh), fill=(30, 24, 8, int(255 * aa)), outline=col + (int(255 * aa),), width=4 * SS)
        d.arc(S(cx - rw * 0.55, cy - rh * 0.5, cx + rw * 0.55, cy + rh * 0.5), 200, 340, fill=col + (int(150 * aa),), width=3 * SS)
    if label:
        top = FLOOR - 14 - (n - gone) * step - 46 * OBJ
        text_mm(lay, (x, top), label, F_NUM, 30 * OBJ, WHITE, int(255 * a), kind="label")

def block(lay, x, w, h, col=DA, a=1.0, label=None, sub=None, fill_a=70, dashed=False):
    """Outlined block standing on the floor with a vertical gradient fill (position size, margin...)."""
    if a <= 0 or h <= 1: return
    d = ImageDraw.Draw(lay); x0, x1, y0 = x - w / 2, x + w / 2, FLOOR - h
    steps = 24
    for k in range(steps):
        yy0 = y0 + h * k / steps; yy1 = y0 + h * (k + 1) / steps
        d.rectangle(S(x0, yy0, x1, yy1), fill=col + (int(a * fill_a * (0.35 + 0.65 * k / steps)),))
    if dashed:
        for yy in range(int(y0), FLOOR, 22):
            d.line(S(x0, yy, x0, min(yy + 12, FLOOR)), fill=col + (int(255 * a),), width=3 * SS)
            d.line(S(x1, yy, x1, min(yy + 12, FLOOR)), fill=col + (int(255 * a),), width=3 * SS)
        for xx in range(int(x0), int(x1), 22): d.line(S(xx, y0, min(xx + 12, x1), y0), fill=col + (int(255 * a),), width=3 * SS)
    else: d.rectangle(S(x0, y0, x1, FLOOR), outline=col + (int(255 * a),), width=4 * SS)
    small = h < 120                    # short block: labels sit above it (label over sub)
    o = OBJ
    if label: text_mm(lay, (x, (y0 - (72 * o if sub else 30 * o)) if small else y0 + 40 * o), label, F_NUM, (26 if small else 28) * o, WHITE, int(255 * a), kind="label")
    if sub: text_mm(lay, (x, y0 - 30 * o if small else y0 + 82 * o), sub, F_UI, 24 * o, (230, 220, 190), int(255 * a), kind="label")

def hline(lay, y, x0, x1, col, a=1.0, dash=True, label=None, label_side="r"):
    if a <= 0: return
    d = ImageDraw.Draw(lay)
    if dash:
        xx = x0
        while xx < x1: d.line(S(xx, y, min(xx + 18, x1), y), fill=col + (int(255 * a),), width=4 * SS); xx += 30
    else: d.line(S(x0, y, x1, y), fill=col + (int(255 * a),), width=4 * SS)
    if label:
        f = font(F_UI, 26 * OBJ * SS); tw = f.getlength(label) / SS
        lx = x1 + 16 + tw / 2 if label_side == "r" else x0 - 16 - tw / 2
        text_mm(lay, (lx, y), label, F_UI, 26 * OBJ, col, int(255 * a), kind="label")

def polyline(lay, pts, p, col, a=1.0, width=6, dot=True):
    """Draw the first fraction p of a polyline (chart), with a glowing head dot."""
    if a <= 0 or p <= 0 or len(pts) < 2: return
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(segs) * clamp(p); out = [pts[0]]
    for i, sl in enumerate(segs):
        if L >= sl: out.append(pts[i + 1]); L -= sl
        else:
            t_ = L / sl; out.append((lerp(pts[i][0], pts[i + 1][0], t_), lerp(pts[i][1], pts[i + 1][1], t_))); break
    d = ImageDraw.Draw(lay); d.line([(x * SS, y * SS) for x, y in out], fill=col + (int(255 * a),), width=width * SS, joint="curve")
    if dot:
        hx, hy = out[-1]; d.ellipse(S(hx - 11, hy - 11, hx + 11, hy + 11), fill=col + (int(255 * a),))
    return out[-1]

def candle(lay, x, top, h, col, a=1.0, w=40):
    if a <= 0: return
    d = ImageDraw.Draw(lay)
    d.line(S(x, top - 26, x, top + h + 26), fill=col + (int(255 * a),), width=5 * SS)
    d.rectangle(S(x - w / 2, top, x + w / 2, top + h), fill=col + (int(235 * a),))

def mark(lay, cx, cy, ok, p, r=None):
    """Round ✅ / ❌ icon popping in (p 0..1)."""
    if p <= 0: return
    r = r or 58 * OBJ
    col = GREEN if ok else RED; s = back_out(p, 2.4); rr = r * s; d = ImageDraw.Draw(lay)
    d.ellipse(S(cx - rr, cy - rr, cx + rr, cy + rr), fill=col + (235,))
    w = int(11 * s * SS)
    if ok: d.line(S(cx - rr * 0.42, cy + rr * 0.02, cx - rr * 0.1, cy + rr * 0.34, cx + rr * 0.45, cy - rr * 0.32), fill=WHITE + (255,), width=w, joint="curve")
    else:
        d.line(S(cx - rr * 0.36, cy - rr * 0.36, cx + rr * 0.36, cy + rr * 0.36), fill=WHITE + (255,), width=w)
        d.line(S(cx - rr * 0.36, cy + rr * 0.36, cx + rr * 0.36, cy - rr * 0.36), fill=WHITE + (255,), width=w)

def burst(lay, cx, cy, p, col=DA, rays=22, r0=60, r1=230):
    """Payoff burst behind a number (rays growing then fading)."""
    if p <= 0 or p >= 1: return
    d = ImageDraw.Draw(lay); a = int(220 * (1 - p) ** 1.2)
    for k in range(rays):
        ang = 2 * math.pi * k / rays + 0.15
        ra = r0 + (r1 - r0) * ease_out(p) * (0.75 + 0.25 * (k % 3) / 2)
        d.line(S(cx + math.cos(ang) * r0 * 0.9, cy + math.sin(ang) * r0 * 0.6, cx + math.cos(ang) * ra, cy + math.sin(ang) * ra * 0.62),
               fill=col + (a,), width=4 * SS)

def slider(lay, cx, cy, value, vmax=100, col=DA, a=1.0, w=700, ticks=(1, 5, 25, 50, 100)):
    """Leverage slider ×1 → ×vmax (log scale), knob at `value`."""
    if a <= 0: return
    d = ImageDraw.Draw(lay); x0, x1 = cx - w / 2, cx + w / 2
    pos = lambda v: x0 + (x1 - x0) * math.log(max(v, 1)) / math.log(vmax)
    d.rounded_rectangle(S(x0, cy - 9, x1, cy + 9), radius=9 * SS, fill=(40, 44, 60, int(255 * a)))
    d.rounded_rectangle(S(x0, cy - 9, pos(value), cy + 9), radius=9 * SS, fill=col + (int(255 * a),))
    for v in ticks:
        xx = pos(v); d.line(S(xx, cy + 22, xx, cy + 34), fill=(200, 200, 210, int(200 * a)), width=3 * SS)
        text_mm(lay, (xx, cy + 58), f"×{v}", F_UI, 24, (210, 210, 220), int(230 * a), kind="label")
    kx = pos(value); d.ellipse(S(kx - 26, cy - 26, kx + 26, cy + 26), fill=WHITE + (int(255 * a),), outline=col + (int(255 * a),), width=6 * SS)
    return kx

def card_image(base, img, box, t, radius=28, a=1.0):
    """Rounded image card with a #f4c430 hairline, popping in (t = time since it appeared)."""
    x0, y0, x1, y1 = box; s = 0.9 + 0.1 * back_out(t / 0.35)
    w, h = int((x1 - x0) * s), int((y1 - y0) * s); im = img.resize((w, h), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=int(255 * a)); im.putalpha(m)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    fr = Image.new("RGBA", (W, PH), (0, 0, 0, 0)); ImageDraw.Draw(fr).rounded_rectangle(
        [cx - w // 2 - 4, cy - h // 2 - 4, cx + w // 2 + 4, cy + h // 2 + 4], radius + 4, outline=DA + (int(220 * a),), width=3)
    base.alpha_composite(fr.filter(ImageFilter.GaussianBlur(8))); base.alpha_composite(fr)
    base.alpha_composite(im, (cx - w // 2, cy - h // 2)); return base
