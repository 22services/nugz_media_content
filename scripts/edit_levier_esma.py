#!/usr/bin/env python3
"""Reel « Levier ESMA ×30 vs ×400 » V2 — shoot of 2026-12-09 (Drive folder SCRIPT_REEL_LEVIER_ESMA),
edited from the script doc (analysis/levier_esma/script.json) in the Arcade style.

Inputs (read-only): original/SCRIPT_LEVIER_ESMA/PLAN_{FACE,GAUCHE,DROITE}.MOV (4K HEVC, portrait),
analysis/levier_esma/segments.json (kept takes, cut points refined on the audio),
analysis/levier_esma/words_*.json (Whisper medium word times), exports/arcade_shots/s1-s4.mp4 (first
reel), exports/levier_esma/arcade/s5-s7.mp4 (generated for this reel), assets/levier_esma/*.png.

Outputs (exports/levier_esma/): picture.mp4 (upload-master encode, no audio), voice_raw.wav (the
kept takes on the reel timeline, untouched), timeline.json (items + word times on the reel
timeline, for the sound pass), boxes.json (every text box drawn, for safe_zone.py boxes).

Usage: python3 -I scripts/edit_levier_esma.py <tmpdir>      PREVIEW_T=1.0,20.5 → stills only
"""
import json, math, os, subprocess, sys, unicodedata, difflib, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, "original/SCRIPT_LEVIER_ESMA")
AN = os.path.join(ROOT, "analysis/levier_esma")
OUTDIR = os.path.join(ROOT, "exports/levier_esma"); os.makedirs(OUTDIR, exist_ok=True)
ARC_OLD = os.path.join(ROOT, "exports/arcade_shots"); ARC_NEW = os.path.join(OUTDIR, "arcade")
TMP = sys.argv[1] if len(sys.argv) > 1 else "/tmp/edit_levier"; os.makedirs(TMP, exist_ok=True)
FONTS = os.path.join(ROOT, "assets/fonts")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
W, H, FPS, SR = 1080, 1920, 30, 48000
DA = (0xF4, 0xC4, 0x30); WHITE = (255, 255, 255); RED = (255, 70, 70); GREEN = (90, 240, 140); CYAN = (90, 220, 255)
F_SANS, F_SERIF, F_LIGHT, F_PIX = ("Montserrat-Bold.ttf", "PlayfairDisplay-SemiBoldItalic.ttf",
                                   "Montserrat-Light.ttf", "PressStart2P-Regular.ttf")
_fc = {}
def font(name, size):
    k = (name, max(1, int(size)))
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FONTS, name), k[1])
    return _fc[k]

ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * min(max(x, 0), 1))
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back_out(x, s=1.7): x = min(max(x, 0), 1) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

# ------------------------------------------------------------------ text boxes (safe-zone log)
BOXES = []; NOW = [0.0]
def log_box(kind, text, box):
    BOXES.append(dict(t=round(NOW[0], 2), kind=kind, text=text, box=[int(v) for v in box]))

# ------------------------------------------------------------------ segments → reel timeline
SEG = {s["id"]: s for s in json.load(open(os.path.join(AN, "segments.json")))}
WORDS = {k: [w for s in json.load(open(os.path.join(AN, f"words_{k}.json"))) for w in s["words"]]
         for k in ("FACE", "GAUCHE", "DROITE")}
q = lambda t: round(t * FPS) / FPS

# Each item: seg (audio+cam source) or gap (room tone); scene = how the picture is drawn.
# cap = caption chunks (what is said, spelled right; *word* = key word, italic serif yellow).
ITEMS = [
 dict(seg="A01", scene="hook", cap="Et si | je te disais | qu'en Europe, | tu peux | préparer | un trade | avec | même pas | *10 €* | de risque… | et ne même pas | pouvoir | *l'ouvrir ?*"),
 dict(seg="A03", scene="esma", cap="En Europe, | les brokers | *CFD* | régulés | limitent | l'effet de levier | à *×30.*"),
 dict(seg="A04", scene="lev", cap="Hors | de ce cadre, | l'effet de levier | peut parfois | monter | à *×400.*"),
 # v2: line 5 in one piece (v1 cut « dans le trading des particuliers » and froze a frame), tighter DROITE framing
 dict(seg="A05", scene="cam", cam="DROITE_S", push=1.10, push_at=("A05", "seule"),
      cap="Mais | cela ne va | changer | qu'une | *seule* | chose | dans le trading | des *particuliers,* | c'est la"),
 dict(seg="A05c", scene="card_marge"),
 dict(seg="A06", scene="arc1"), dict(seg="A07", scene="arc1"), dict(seg="A08", scene="arc1"),
 dict(seg="A09", scene="arc1"), dict(seg="A10", scene="arc1"), dict(seg="A11", scene="arc1"),
 dict(seg="A12a", scene="cam", cam="FACE_XS", text12=True),
 dict(seg="A12b", scene="card_change"),
 dict(seg="A13", scene="cam", cam="GAUCHE_S", darken=True, cap="Mais | cette | liberté | peut | devenir | *dangereuse.*"),
 dict(seg="A14", scene="arc4"), dict(seg="A15a", scene="arc4"),
 dict(gap=0.15, src="DROITE", scene="arc4"), dict(seg="A15b", scene="arc4"),
 dict(seg="A16", scene="cam", cam="GAUCHE_S", cap="C'est exactement | pour ça | que l'Europe | *limite* | l'effet de levier."),
 # v2: line 18 restored (same take): the inset slider goes up to ×100 on line 17 and back down to ×5 on « à fond »
 dict(seg="A17", scene="cam", cam="DROITE_M", inset=True,
      cap="Mais | ça *freine* | aussi | ceux qui | *maîtrisent* | le risque. | Parce qu'avoir | un gros *levier,* | ça ne t'oblige pas | à l'utiliser | *à fond.*"),
 # v2: line 19's two pauses tightened, the cuts hidden by alternating framings (punch-in 1.10)
 dict(seg="A19a", scene="cam", cam="FACE_S", cap="Alors, | selon toi,"),
 dict(seg="A19b", scene="cam", cam="FACE_S", zoom=1.10, cap="l'Europe | doit-elle | laisser | plus de *libertés* | aux particuliers, | ou ces limites | sont *nécessaires ?*"),
 dict(seg="A19c", scene="cam", cam="FACE_S", cta=True, cap="Dis-le-nous | en commentaire."),
]

def norm(w):
    w = unicodedata.normalize("NFKD", w.lower().replace("€", " euros ").replace("×", " x "))
    w = "".join(c for c in w if not unicodedata.combining(c))
    return [t for t in "".join(c if c.isalnum() else " " for c in w).split() if t]

t = 0.0
for it in ITEMS:
    if "seg" in it:
        s = SEG[it["seg"]]; it["src"] = s["src"]
        it["a"] = q(s["a_ref"]); it["b"] = q(s["b_ref"] + it.get("tail", s.get("tail", 0.0)))
        it["n"] = round((it["b"] - it["a"]) * FPS)
    else:
        it["n"] = round(it["gap"] * FPS)
    it["t0"] = t; it["dur"] = it["n"] / FPS; t += it["dur"]
TOTAL = t; NFR = sum(it["n"] for it in ITEMS)

def word_times(it):
    """Words of a segment mapped onto the reel timeline: [(t_start, t_end, normalized)]."""
    if "seg" not in it: return []
    s = SEG[it["seg"]]
    ws = [w for w in WORDS[it["src"]] if w["s"] >= s["a_ref"] - 0.05 and w["s"] < s["b_ref"]]
    out = []
    for w in ws:
        for tok in norm(w["w"]):
            out.append((it["t0"] + max(0.0, w["s"] - it["a"]), it["t0"] + max(0.0, w["e"] - it["a"]), tok))
    return out
for it in ITEMS: it["words"] = word_times(it)

def chunks(it):
    """Caption chunks with times: align the display words to Whisper's words (difflib on normalized tokens)."""
    if not it.get("cap"): return []
    disp = [c.strip() for c in it["cap"].split("|")]
    toks, owner = [], []
    for k, c in enumerate(disp):
        for tk in norm(c.replace("*", "")): toks.append(tk); owner.append(k)
    wt = it["words"]; ref = [w[2] for w in wt]
    sm = difflib.SequenceMatcher(None, toks, ref, autojunk=False)
    tmap = {}
    for a0, b0, size in sm.get_matching_blocks():
        for k in range(size): tmap[a0 + k] = wt[b0 + k][0]
    # interpolate unmatched tokens between known neighbours
    known = sorted(tmap); t_first = it["t0"] + 0.05; t_last = it["t0"] + it["dur"] - 0.2
    for i in range(len(toks)):
        if i in tmap: continue
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        tl = tmap[lo] if lo is not None else t_first; th = tmap[hi] if hi is not None else t_last
        il = lo if lo is not None else -1; ih = hi if hi is not None else len(toks)
        tmap[i] = tl + (th - tl) * (i - il) / max(1, ih - il)
    starts = {}
    for i, k in enumerate(owner): starts.setdefault(k, tmap[i])
    out = []
    for k, c in enumerate(disp):
        s0 = starts[k]; s1 = starts.get(k + 1, it["t0"] + it["dur"])
        out.append((s0, max(s1, s0 + 0.12), c))
    return out
CAPS = [c for it in ITEMS for c in chunks(it)]

def wt(seg_id, token, nth=0):
    """Reel time of the nth occurrence of a word in a segment."""
    it = next(i for i in ITEMS if i.get("seg") == seg_id)
    hits = [w[0] for w in it["words"] if w[2] == token] or [w[0] for w in it["words"] if w[2].startswith(token)]
    if len(hits) <= nth: print(f"  ! word '{token}' not found in {seg_id}", file=sys.stderr)
    return hits[nth] if len(hits) > nth else it["t0"] + 0.3
def item(seg_id): return next(i for i in ITEMS if i.get("seg") == seg_id)
# anim n°5 inset: reel time -> clip time (clip: ×1 until 0.9 s, ×100 0.9-2.6 s, back to ×5 after 2.6 s)
_i17 = item("A17")
INSET_MAP = ([_i17["t0"], wt("A17", "maitrise"), wt("A17", "levier") + 0.3, wt("A17", "fond") - 0.05, _i17["t0"] + _i17["dur"]],
             [0.0, 1.5, 1.9, 2.65, 3.4])

# ------------------------------------------------------------------ drawing helpers
def text_c(img, xy, s, f, fill, kind="label", anchor="mm", stroke=0, stroke_fill=None, log=True):
    d = ImageDraw.Draw(img); d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)
    if log: log_box(kind, s, d.textbbox(xy, s, font=f, anchor=anchor, stroke_width=stroke))

def fit_font(name, s, size, maxw):
    f = font(name, size)
    while f.getlength(s) > maxw and size > 10: size -= 2; f = font(name, size)
    return f

def glow(layer, radius=14, strength=1.6):
    small = layer.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 2))
    a = np.asarray(small.resize((W, H), Image.BILINEAR), dtype=np.float32); a[..., 3] = np.clip(a[..., 3] * strength, 0, 255)
    out = Image.fromarray(a.astype(np.uint8), "RGBA"); out.alpha_composite(layer); return out

def rounded(img, r):
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], r, fill=255)
    out = img.convert("RGBA"); out.putalpha(m); return out

_bg = {}
def da_background(t=0.0):
    """Black + #f4c430 dot grid (the DA), soft vignette, slow drift."""
    key = int((t * 6) % 54)
    if key not in _bg:
        img = Image.new("RGB", (W, H), (6, 6, 8)); d = ImageDraw.Draw(img); sp = 54
        for y in range(-sp + key, H + sp, sp):
            for x in range(sp // 2, W, sp):
                r = math.hypot((x - W / 2) / (W * 0.62), (y - H / 2) / (H * 0.62)); a = max(0.0, 1 - r) ** 1.3
                if a < 0.04: continue
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=tuple(int(6 + (v - 6) * 0.3 * a) for v in DA))
        _bg[key] = img
    return _bg[key].copy()

_emo = {}
def emoji(ch, size):
    k = (ch, size)
    if k not in _emo:
        im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((0, 0), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
        im = im.crop(im.getbbox()); _emo[k] = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
    return _emo[k]

def newspaper(img):
    a = np.asarray(img.convert("RGB"), dtype=np.float32); g = a.mean(axis=2, keepdims=True)
    a = (g * 0.45 + a * 0.55) * np.array([1.04, 1.0, 0.9]) + 6
    a += np.random.default_rng(7).normal(0, 6, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ------------------------------------------------------------------ camera sources
# Source frames are 2160x3840 (portrait after rotation). Crop (x, y, w, h) per framing; ffmpeg delivers
# 1.25x the output size so the punch-ins (≤ 1.25) keep full detail; grade = G1 (darker wall, warm lamp, vignette
# on the face), the closest this daylight shoot gets to the DA's dark set.
OS = 1.25; OW, OH = int(W * OS), int(H * OS)
CAMS = {   # framing from PLAN: (src, crop x, y, w, h, face centre in the crop as fractions)
    "FACE_S":   ("FACE",   380, 965, 1640, 2916, (0.50, 0.30)),    # serré épaules
    "FACE_XS":  ("FACE",   640, 1250, 1137, 2021, (0.50, 0.30)),   # très serré visage (l'accent)
    "GAUCHE_S": ("GAUCHE", 432, 758, 1728, 3072, (0.52, 0.30)),    # serré
    "DROITE_L": ("DROITE", 232, 412, 1928, 3428, (0.78, 0.46)),    # large (bureau + écran) — v1, the user found it odd
    "DROITE_S": ("DROITE", 920, 1182, 1240, 2204, (0.51, 0.36)),   # v2 line 5: serré, eyes on the upper third, monitor edge behind
    "DROITE_M": ("DROITE", 560, 894, 1600, 2844, (0.74, 0.38)),    # v2 lines 17-18: face right, room on the left for the inset
}
GRADE = ("curves=all='0/0 0.25/0.2 0.5/0.42 0.75/0.6 1/0.72',"
         "colorbalance=rs=0.04:gs=0.01:bs=-0.06:rm=0.05:gm=0.02:bm=-0.05,eq=saturation=1.08")
def vignette_mask(cx, cy, strength):
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    r = np.hypot((xx - cx * OW) / (OW * 0.75), (yy - cy * OH) / (OH * 0.62))
    return (1 - strength * np.clip(r, 0, 1.2) ** 2).clip(0.25, 1)[..., None]
VIG = {k: vignette_mask(*v[5], 0.55) for k, v in CAMS.items()}
VIG_DARK = {k: vignette_mask(*v[5], 0.85) for k, v in CAMS.items()}

def cam_frames(cam, a, n):
    src, x, y, w, h, _ = CAMS[cam]
    vf = f"crop={w}:{h}:{x}:{y},scale={OW}:{OH}:flags=lanczos,{GRADE}"
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-i", os.path.join(ORIG, f"PLAN_{src}.MOV"),
                           "-map", "0:v:0", "-an", "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        buf = pr.stdout.read(OW * OH * 3)
        if len(buf) < OW * OH * 3: yield last; continue
        last = np.frombuffer(buf, np.uint8).reshape(OH, OW, 3); yield last
    pr.stdout.close(); pr.wait()

def cam_out(arr, cam, z=1.0, darken=0.0):
    """Graded oversize frame → 1080x1920 with a zoom z (1 = full crop) around the face."""
    m = VIG[cam] if darken <= 0 else VIG[cam] * (1 - darken) + VIG_DARK[cam] * darken
    a = (arr.astype(np.float32) * m).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    fx, fy = CAMS[cam][5]; vw, vh = OW / z, OH / z
    x0 = min(max(fx * OW - vw * fx, 0), OW - vw); y0 = min(max(fy * OH - vh * fy, 0), OH - vh)
    return im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh))

# ------------------------------------------------------------------ arcade clips
class Clip:
    """Frames of a 3D shot, 1080x1920, from `off` seconds, played at `speed` (hold the last frame if short)."""
    def __init__(self, path, off, speed, n):
        vf = f"trim=start={off:.3f},setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           capture_output=True)
        k = len(r.stdout) // (W * H * 3)
        self.fr = [r.stdout[i * W * H * 3:(i + 1) * W * H * 3] for i in range(k)]
    def get(self, i): return Image.frombuffer("RGB", (W, H), self.fr[min(i, len(self.fr) - 1)])
def clip_path(name): return os.path.join(ARC_OLD if name in ("s1", "s2", "s3", "s4") else ARC_NEW, name + ".mp4")

def pix(lay, xy, s, size, col, anchor="mm", alpha=255, kind="label", log=True):
    d = ImageDraw.Draw(lay); f = font(F_PIX, size); x, y = xy
    d.text((x + 3, y + 3), s, font=f, fill=(0, 0, 0, int(alpha * .7)), anchor=anchor)
    d.text((x, y), s, font=f, fill=col + (alpha,), anchor=anchor)
    if log and alpha > 40: log_box(kind, s, d.textbbox((x, y), s, font=f, anchor=anchor))

def pop_in(T, t0, dur=0.25): return back_out((T - t0) / dur, 2.0) if T >= t0 else 0.0

def big(lay, T, t0, s, col, y, size, sub=None, subcol=WHITE, x=W // 2):
    if T < t0: return
    sc = max(pop_in(T, t0), 0.05)
    cap = size                                            # the overshoot of the pop never leaves x 190..890
    while font(F_PIX, cap).getlength(s) > 700 and cap > 12: cap -= 2
    pix(lay, (x, y), s, min(int(size * sc), cap), col)
    if sub and T >= t0 + 0.12: pix(lay, (x, y + int(size * 0.95)), sub, 32, subcol)

def hud(lay, T, title, bal=None):
    pix(lay, (110, 300), "1UP", 30, (255, 70, 70), anchor="lm", kind="hud")
    pix(lay, (470, 300), title, 24, WHITE, kind="hud")
    if bal is not None:
        pix(lay, (880, 284), "COMPTE", 22, CYAN, anchor="rm", kind="hud")
        pix(lay, (880, 324), f"{bal} €", 30, DA, anchor="rm", kind="hud")

def cross(d, x, y, s, col, w=16):
    d.line([x - s, y - s, x + s, y + s], fill=col, width=w); d.line([x - s, y + s, x + s, y - s], fill=col, width=w)
def check(d, x, y, s, col, w=16):
    d.line([x - s, y, x - s * 0.3, y + s * 0.7, x + s, y - s * 0.8], fill=col, width=w, joint="curve")

def finish_arcade(base, lay):
    # soft dark halo behind every overlay (dilated + blurred text alpha) so pixel text reads on busy 3D
    al = lay.getchannel("A").resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(6))
    m = np.asarray(al.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255.0
    base = Image.fromarray((np.asarray(base.convert("RGB"), np.float32) * (1 - 0.62 * np.clip(m * 1.8, 0, 1))).astype(np.uint8))
    img = base.convert("RGBA"); img.alpha_composite(glow(lay, 12, 1.1))
    a = np.asarray(img.convert("RGB"), np.float32); a[::3] *= 0.93            # CRT scanlines
    return Image.fromarray(a.astype(np.uint8))

# Arcade scene 1 (animation IA n°1-3, lines 06-11): clip per line, overlays on the spoken words.
A1 = [("A06", "s1", 0.0), ("A07", "s2", 0.0), ("A08", "s2", None), ("A09", "s3", 0.0), ("A10", "s4", 1.4), ("A11", "s5", 0.0)]
def build_arc1():
    plan = []
    for sid, clip, off in A1:
        it = item(sid); plan.append((it, clip, off))
    clips = {}
    # s2 spans lines 07 + 08: slowed to cover both
    i7, i8 = item("A07"), item("A08"); span = i8["t0"] + i8["dur"] - i7["t0"]
    clips["A07"] = Clip(clip_path("s2"), 0.0, min(1.0, 6.0 / span), round(span * FPS) + 2)
    clips["A06"] = Clip(clip_path("s1"), 0.0, 1.0, item("A06")["n"] + 2)
    clips["A09"] = Clip(clip_path("s3"), 0.0, min(1.0, 6.0 / item("A09")["dur"]), item("A09")["n"] + 2)
    clips["A10"] = Clip(clip_path("s4"), 1.4, 1.0, item("A10")["n"] + 2)
    clips["A11"] = Clip(clip_path("s5"), 0.0, min(1.0, 5.0 / item("A11")["dur"]), item("A11")["n"] + 2)
    return clips
def scene_arc1(it, k, C):
    T = it["t0"] + k / FPS; sid = it["seg"]
    if sid == "A08": base = C["A07"].get(round((T - item("A07")["t0"]) * FPS))
    else: base = C[sid].get(k)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    blink = (T * 2.5) % 1 < 0.62
    t500 = wt("A06", "500"); bal = int(round(500 * ease((T - t500) / 0.8))) if T >= t500 else 0
    hud(lay, T, "EXEMPLE CONCRET", bal)
    if sid == "A06":
        if T < t500:
            if blink: pix(lay, (W // 2, 560), "INSERT COIN", 52, WHITE)
        else: big(lay, T, t500, "500 €", DA, 560, 110, sub="SUR TON COMPTE")
    elif sid in ("A07", "A08"):
        t020 = wt("A07", "0"); t20k = wt("A07", "20", 1)
        big(lay, T, t020, "0,20 LOT", DA, 480, 84, sub="EUR/USD")
        big(lay, T, t20k, "≈ 20 000 €", WHITE, 680, 64, sub="DE POSITION")
        if sid == "A08":
            t10 = wt("A08", "10")
            if T >= t10:
                p = ease_out((T - t10) / 0.35); y = 900
                d.line([180, y, 180 + int(720 * p), y], fill=RED + (255,), width=8)
                big(lay, T, t10 + 0.1, "STOP -10 €", RED, y + 70, 48)
    elif sid == "A09":
        big(lay, T, it["t0"] + 0.05, "LEVIER ×30", CYAN, 440, 64)
        t667 = wt("A09", "667"); big(lay, T, t667, "MARGE 667 €", WHITE, 590, 72)
        if T >= t667 + 0.2: pix(lay, (W // 2, 700), "> TON COMPTE 500 €", 28, DA)
        tref = wt("A09", "refus")                          # Whisper spells it "refusez": prefix match
        if T >= tref:
            sc = pop_in(T, tref); cross(d, W // 2, 860, int(70 * sc), RED + (255,), 18)
            if blink or T < tref + 0.6: pix(lay, (W // 2, 1000), "REFUSÉ", 72, RED)
    elif sid == "A10":
        big(lay, T, it["t0"] + 0.05, "LEVIER ×400", CYAN, 440, 64)
        t50 = wt("A10", "50"); big(lay, T, t50, "MARGE 50 €", WHITE, 590, 72)
        if T >= t50 + 0.45:
            sc = pop_in(T, t50 + 0.45); check(d, W // 2, 820, int(70 * sc), GREEN + (255,), 18)
            pix(lay, (W // 2, 960), "VALIDÉ", 72, GREEN)
    elif sid == "A11":
        pix(lay, (335, 1100), "×30", 46, CYAN); pix(lay, (745, 1100), "×400", 46, CYAN)
        for k3, (tok, label) in enumerate((("mouvement", "MÊME MOUVEMENT"), ("gain", "MÊME GAIN"), ("perte", "MÊME PERTE"))):
            tk = wt("A11", tok)
            if T >= tk: big(lay, T, tk, label, WHITE if k3 < 2 else RED, 470 + k3 * 110, 44)
        tp = wt("A11", "perte")
        if T >= tp:
            for x in (335, 745): big(lay, T, tp, "-10 €", RED, 1290, 46, x=x)
    return finish_arcade(base, lay)

# Arcade scene 4 (animation IA n°4, lines 14-15)
def build_arc4():
    C = {}
    i14 = item("A14"); t_ent = wt("A14", "entier") + 0.35; n1 = round((t_ent - i14["t0"]) * FPS)
    C["A14a"] = (Clip(clip_path("s4"), 3.4, 1.0, n1 + 2), n1)
    n2 = i14["n"] - n1; C["A14b"] = Clip(clip_path("s6"), 0.0, min(1.0, 4.0 / (n2 / FPS)), n2 + 2)
    i15a = item("A15a"); gap = next(i for i in ITEMS if i.get("gap") == 0.15)
    C["A15a"] = Clip(clip_path("s5"), 2.4, 1.0, i15a["n"] + gap["n"] + 2)
    i15b = item("A15b"); C["A15b"] = Clip(clip_path("s6"), 4.0, min(1.0, 4.0 / i15b["dur"]), i15b["n"] + 2)
    return C
def scene_arc4(it, k, C):
    T = it["t0"] + k / FPS; i14, i15a, i15b = item("A14"), item("A15a"), item("A15b")
    if T < i15a["t0"]:
        n1 = C["A14a"][1]; j = round((T - i14["t0"]) * FPS)
        base = C["A14a"][0].get(j) if j < n1 else C["A14b"].get(j - n1)
    elif T < i15b["t0"]: base = C["A15a"].get(round((T - i15a["t0"]) * FPS))
    else: base = C["A15b"].get(round((T - i15b["t0"]) * FPS))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    blink = (T * 2.5) % 1 < 0.62
    tperds = wt("A15b", "perds"); bal = 500 if T < tperds else int(round(500 - 250 * ease((T - tperds) / 0.9)))
    hud(lay, T, "SUREXPOSITION", bal)
    if T < i15a["t0"]:
        big(lay, T, i14["t0"] + 0.05, "LEVIER ×400", CYAN, 440, 64)
        tl = wt("A14", "lot"); big(lay, T, tl, "1 LOT ENTIER", DA, 570, 64)
        t100 = wt("A14", "100"); big(lay, T, t100, "= 100 000 €", WHITE, 690, 64, sub="D'EXPOSITION")
        t250 = wt("A14", "250")
        if T >= t250: big(lay, T, t250, "MARGE 250 €", DA, 900, 56)
    elif T < i15b["t0"]:
        t25 = wt("A15a", "0")
        if T >= t25:
            sc = pop_in(T, t25); cx, top = W // 2, 520                     # red candle, drawn
            hh = int(220 * ease_out((T - t25) / 0.5))
            d.line([cx, top - 40, cx, top + hh + 40], fill=RED + (255,), width=6)
            d.rectangle([cx - 46, top, cx + 46, top + hh], fill=RED + (255,))
            big(lay, T, t25, "-0,25 %", RED, 880, 78, sub="CONTRE TOI")
    else:
        big(lay, T, tperds, "-250 €", RED, 520, 96)
        tm = wt("A15b", "moitie")
        if T >= tm:
            big(lay, T, tm, "500 € → 250 €", WHITE, 700, 52)
            if blink: pix(lay, (W // 2, 800), "LA MOITIÉ DU COMPTE", 30, RED)
    return finish_arcade(base, lay)

# ------------------------------------------------------------------ image scenes, cards
ESMA_IMG = newspaper(Image.open(os.path.join(ROOT, "assets/levier_esma/image1_esma.png")).convert("RGB"))
LEV_IMG = Image.open(os.path.join(ROOT, "assets/levier_esma/image2_broker_nologo.png")).convert("RGB")
ESMA_LOGO = (0.36, 0.66)      # the ESMA logo on the phone, as fractions of image 1
CARD = (110, 380, 970, 1030)  # image card box: inside the safe area, above the caption band

def card_frame(img, t, crop_img, label):
    x0, y0, x1, y1 = CARD; cw, ch = x1 - x0, y1 - y0
    s_in = 0.88 + 0.12 * back_out(t / 0.35)
    c = rounded(crop_img.resize((cw, ch), Image.LANCZOS), 40)
    c = c.resize((int(cw * s_in), int(ch * s_in)), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    d.rounded_rectangle([cx - c.width // 2 - 6, cy - c.height // 2 - 6, cx + c.width // 2 + 6, cy + c.height // 2 + 6], 46,
                        outline=DA + (230,), width=5)
    lay.alpha_composite(c, (cx - c.width // 2, cy - c.height // 2))
    img.alpha_composite(glow(lay, 24, 0.6))
    a = int(255 * ease_out((t - 0.15) / 0.3))
    text_c(img, (W // 2, 310), label, fit_font(F_SANS, label, 52, 700), WHITE + (a,), kind="header")

def scene_esma(it, k):
    t = k / FPS; dur = it["dur"]; img = da_background(it["t0"] + t).convert("RGBA")
    iw, ih = ESMA_IMG.size; ar = (CARD[2] - CARD[0]) / (CARD[3] - CARD[1])
    z = 1 + 1.1 * ease((t - 0.4) / (dur - 0.5)); vh = ih / z; vw = min(iw, vh * ar); vh = vw / ar
    fx = ease((t - 0.4) / (dur - 0.5)); cx, cy = ESMA_LOGO[0] * iw, ESMA_LOGO[1] * ih
    x0 = (iw - vw) / 2 * (1 - fx) + (cx - vw / 2) * fx; y0 = (ih - vh) / 2 * (1 - fx) + (cy - vh / 2) * fx
    x0 = min(max(x0, 0), iw - vw); y0 = min(max(y0, 0), ih - vh)
    card_frame(img, t, ESMA_IMG.crop((int(x0), int(y0), int(x0 + vw), int(y0 + vh))), "LIMITE EUROPÉENNE : ×30")
    return img.convert("RGB")

def scene_lev(it, k):
    t = k / FPS; dur = it["dur"]; img = da_background(it["t0"] + t).convert("RGBA")
    iw, ih = LEV_IMG.size; ar = (CARD[2] - CARD[0]) / (CARD[3] - CARD[1]); vw = ih * ar
    fx = ease((t - 0.5) / (dur - 0.7))                   # hold the title, then pan to the leverage picture
    x0 = (iw - vw) * fx
    crop = LEV_IMG.crop((int(x0), 0, int(x0 + vw), ih)).filter(ImageFilter.UnsharpMask(2, 80, 2))
    card_frame(img, t, crop, "HORS EUROPE : ×400 ET PLUS")
    return img.convert("RGB")

def card_words(img, t, lines, y_mid, slam_t=0.0, size=200):
    """Lines of (text, colour); each sized to fit 720 px, the whole block centred on y_mid; slam-in."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s = 1.0 + 0.45 * (1 - ease_out((t - slam_t) / 0.14)) if t >= slam_t else 0
    if s <= 0: return img
    fs = [fit_font(F_SANS, tx, size, 680) for tx, _ in lines]   # 680 + slam shake stays in 180..900
    hs = [f.size * 1.1 for f in fs]; y = y_mid - sum(hs) / 2
    shake = 8 * math.sin(t * 90) * max(0, 1 - (t - slam_t) / 0.25)
    for (tx, col), f, hh in zip(lines, fs, hs):
        ff = font(F_SANS, int(f.size * s))
        text_c(lay, (W / 2 + shake, y + hh / 2), tx, ff, col + (255,), kind="card", log=(s < 1.02))
        y += hh
    img.alpha_composite(glow(lay, 30, 1.2)); return img

def scene_card_marge(it, k):
    t = k / FPS; img = da_background(it["t0"] + t).convert("RGBA")
    return card_words(img, t, [("MARGE", DA)], 840, 0.0, 250).convert("RGB")

CHANGE_T0 = [None]
def scene_card_change(it, k):
    T = it["t0"] + k / FPS
    if CHANGE_T0[0] is None: CHANGE_T0[0] = T
    t = T - CHANGE_T0[0]; img = da_background(T).convert("RGBA")
    tm = wt("A12b", "marge") - CHANGE_T0[0]
    img = card_words(img, t, [("SEULE", WHITE), ("LA MARGE", DA), ("CHANGE", WHITE)], 820, 0.0, 170)
    if t >= tm:   # « marge » spoken: the word flashes
        a = int(120 * max(0, 1 - (t - tm) / 0.3)); ov = Image.new("RGBA", (W, H), DA + (a,)); img.alpha_composite(ov)
    return img.convert("RGB")

# ------------------------------------------------------------------ captions (@planfomo), on-screen texts
CAP_Y = 1230
def draw_caption(img, T):
    for s, e, c in CAPS:
        if s <= T < e:
            em = c.startswith("*") or "*" in c
            parts = []                         # [(text, emphasised)]
            for i, p in enumerate(c.split("*")):
                if p.strip(): parts.append((p.strip(), i % 2 == 1))
            pop = back_out((T - s) / 0.12, 2.2); sc = 0.85 + 0.15 * pop
            fs = [font(F_SERIF if e_ else F_SANS, (100 if e_ else 84) * sc) for _, e_ in parts]
            gap = 22 * sc; tw = sum(f.getlength(tx) for (tx, _), f in zip(parts, fs)) + gap * (len(parts) - 1)
            if tw > 720:
                k = 720 / tw; fs = [font(f.path.split("/")[-1], f.size * k) for f in fs]; gap *= k
                tw = sum(f.getlength(tx) for (tx, _), f in zip(parts, fs)) + gap * (len(parts) - 1)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            x = W / 2 - tw / 2
            for (tx, e_), f in zip(parts, fs):
                d.text((x, CAP_Y), tx, font=f, fill=(0, 0, 0, 190), anchor="lm"); x += f.getlength(tx) + gap
            sh = lay.filter(ImageFilter.GaussianBlur(10)); d2 = ImageDraw.Draw(sh); x = W / 2 - tw / 2
            x0 = x
            for (tx, e_), f in zip(parts, fs):
                d2.text((x, CAP_Y), tx, font=f, fill=(DA if e_ else WHITE) + (255,), anchor="lm"); x += f.getlength(tx) + gap
            log_box("caption", c, [x0, CAP_Y - max(f.size for f in fs) * 0.62, x0 + tw, CAP_Y + max(f.size for f in fs) * 0.45])
            base = img.convert("RGBA"); base.alpha_composite(sh); return base.convert("RGB")
    return img

def banner(img, T, t0, lines, y_mid, emo=None, emo_after=None):
    """Two-line on-screen text (not spoken), white bold on a dark rounded plate, in the caption band."""
    if T < t0: return img
    a = ease_out((T - t0) / 0.18); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fs = [fit_font(F_SANS, tx, 64, 690) for tx, _ in lines]; lh = [f.size * 1.2 for f in fs]
    top = y_mid - sum(lh) / 2
    wmax = max(f.getlength(tx) for (tx, _), f in zip(lines, fs)) + (90 if emo else 0)
    d.rounded_rectangle([W / 2 - wmax / 2 - 30, top - 22, W / 2 + wmax / 2 + 30, top + sum(lh) + 22], 28, fill=(0, 0, 0, int(170 * a)))
    y = top
    for (tx, col), f, hh in zip(lines, fs, lh):
        text_c(lay, (W / 2 - (45 if emo else 0), y + hh / 2), tx, f, col + (int(255 * a),), kind="text")
        y += hh
    if emo:
        e = emoji(emo, 76); lay.alpha_composite(e, (int(W / 2 + wmax / 2 - 70), int(y_mid - e.height / 2)))
    sc = 0.9 + 0.1 * back_out((T - t0) / 0.2)
    base = img.convert("RGBA"); base.alpha_composite(lay); return base.convert("RGB")

# ------------------------------------------------------------------ render
def frames_of(it):
    sc = it["scene"]
    if sc == "hook":
        t_stop = wt("A01", "ouvrir"); z0, z1 = 1.0, 1.12
        for k, arr in enumerate(cam_frames("FACE_S", it["a"], it["n"])):
            T = it["t0"] + k / FPS
            z = z0 + (z1 - z0) * ease_out((T - it["t0"]) / (t_stop - it["t0"])) if T < t_stop else 1.20   # stops dead + punch 120 %
            yield cam_out(arr, "FACE_S", z / 1.0 if z <= 1.25 else 1.25)
    elif sc == "cam":
        it_dark = it.get("darken"); push = it.get("push", 1.0)
        for k, arr in enumerate(cam_frames(it["cam"], it["a"], it["n"])):
            t = k / FPS; z = it.get("zoom", 1.0)
            if it.get("push_at"): z = 1.0 + (push - 1.0) * ease((it["t0"] + t - wt(*it["push_at"])) / 0.6)
            elif it.get("push"): z = 1.0 + (push - 1.0) * ease_out(t / 0.12)
            if it["cam"] == "FACE_XS": z = 1.0 + 0.06 * ease(t / it["dur"])
            dk = 0.8 * ease(t / 0.8) if it_dark else 0.0
            yield cam_out(arr, it["cam"], z, dk)
    elif sc == "freeze":
        prev = ITEMS[ITEMS.index(it) - 1]
        arr = next(cam_frames(it["cam"], prev["b"] - 1 / FPS, 1))
        fr = cam_out(arr, it["cam"], it.get("push", 1.0))
        for k in range(it["n"]): yield fr
    elif sc == "esma":
        for k in range(it["n"]): yield scene_esma(it, k)
    elif sc == "lev":
        for k in range(it["n"]): yield scene_lev(it, k)
    elif sc == "card_marge":
        for k in range(it["n"]): yield scene_card_marge(it, k)
    elif sc == "card_change":
        for k in range(it["n"]): yield scene_card_change(it, k)
    elif sc == "arc1":
        for k in range(it["n"]): yield scene_arc1(it, k, ARC1)
    elif sc == "arc4":
        for k in range(it["n"]): yield scene_arc4(it, k, ARC4)

ZT = 7   # frames of the zoom-through (≈ 0.23 s) on each side of the hook -> ESMA cut
def zoom_blur(fr, z, blur, dim):
    w2, h2 = W / z, H / z; x0, y0 = (W - w2) / 2, (H - h2) * 0.42
    im = fr.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w2, y0 + h2))
    if blur > 0.5: im = im.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), dim) if dim > 0 else im
def transition(fr, it, k):
    """v2: the hook no longer sits on the face: last 7 frames rush forward (zoom 1 -> 1.9, blur), the ESMA card
    lands out of the same motion (zoom 1.5 -> 1, blur -> 0)."""
    if it["scene"] == "hook" and k >= it["n"] - ZT:
        p = (k - (it["n"] - ZT) + 1) / ZT; return zoom_blur(fr, 1 + 0.9 * p * p, 22 * p, 0.25 * p)
    if it["scene"] == "esma" and k < ZT:
        p = 1 - k / ZT; return zoom_blur(fr, 1 + 0.5 * p * p, 18 * p, 0.0)
    return fr

INSET = (110, 330, 560, 1130)       # anim n°5 inset (rounded), left, inside the safe area
def overlay(fr, it, k):
    T = it["t0"] + k / FPS; NOW[0] = T
    if it["scene"] == "hook":
        t_ouv = wt("A01", "ouvrir") + 0.12
        if T < t_ouv: fr = draw_caption(fr, T)
        else: fr = banner(fr, T, t_ouv, [("ORDRE REFUSÉ", WHITE), ("FONDS INSUFFISANTS", RED)], CAP_Y, emo="❌")
        return fr
    if it.get("text12"):
        tm = wt("A12a", "taille")
        return banner(fr, T, tm, [("MÊME TAILLE", WHITE), ("= MÊME RÉSULTAT", DA)], CAP_Y)
    if it.get("inset"):
        x0, y0, x1, y1 = INSET; iw, ih = x1 - x0, y1 - y0
        sp = float(np.interp(T, *INSET_MAP))                       # anim n°5 clip time: ×100 on line 17, ×5 on « à fond »
        f5 = INS.get(min(int(sp * FPS), len(INS.fr) - 1)).resize((iw, ih), Image.LANCZOS)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(lay)
        a_in = ease_out(k / 6)
        g.rounded_rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], 36, outline=DA + (int(230 * a_in),), width=5)
        lay.alpha_composite(rounded(f5, 32), (x0, y0))
        lab = "×100" if 0.9 < sp < 2.6 else ("×5" if sp >= 2.6 else "×1")
        col = RED if lab == "×100" else (GREEN if lab == "×5" else WHITE)
        pix(lay, ((x0 + x1) // 2, y0 + 60), "LEVIER " + lab, 30, col)
        base = fr.convert("RGBA"); base.alpha_composite(lay); fr = base.convert("RGB")
    if it.get("cta"):
        tc = wt("A19c", "dis") - 0.05
        if T >= tc: return banner(fr, T, tc, [("Envoie ça au pote", WHITE), ("qui trade avec ×400", DA)], CAP_Y, emo="👇")
    return draw_caption(fr, T)

if __name__ == "__main__":
    tl = dict(total_s=round(TOTAL, 3), items=[{k: v for k, v in it.items() if k not in ("words",)} | {"words": [list(w) for w in it["words"]]} for it in ITEMS],
              captions=[list(c) for c in CAPS])
    json.dump(tl, open(os.path.join(OUTDIR, "timeline.json"), "w"), indent=1, ensure_ascii=False)
    print(f"timeline: {len(ITEMS)} items, {TOTAL:.2f} s, {NFR} frames")
    ARC1 = build_arc1(); ARC4 = build_arc4()
    INS = Clip(clip_path("s7"), 0.0, 1.0, 150)
    prev_t = [float(x) for x in os.environ.get("PREVIEW_T", "").split(",") if x]
    enc = None
    if not prev_t:
        args = subprocess.run(["bash", os.path.join(ROOT, ".claude/skills/nugz-reel-editor/scripts/upload_master.sh"), "args"],
                              capture_output=True, text=True).stdout.split()
        args = [a.replace("\\,", ",") for a in args]
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-"] + args + ["-an", os.path.join(OUTDIR, "picture.mp4")], stdin=subprocess.PIPE)
    for it in ITEMS:
        if prev_t and not any(it["t0"] <= x < it["t0"] + it["dur"] for x in prev_t): continue
        want = {round((x - it["t0"]) * FPS) for x in prev_t if it["t0"] <= x < it["t0"] + it["dur"]}
        for k, fr in enumerate(frames_of(it)):
            if prev_t and k not in want:
                if k > max(want): break
                continue
            fr = transition(fr, it, k)
            fr = overlay(fr, it, k)
            # DA flash into / out of the arcade scenes
            if it["scene"] in ("arc1", "arc4") and ITEMS[ITEMS.index(it) - 1]["scene"] not in ("arc1", "arc4") and k < 5:
                fr = Image.blend(fr, Image.new("RGB", (W, H), DA), 0.3 * (1 - k / 5))
            if prev_t: fr.save(os.path.join(TMP, f"preview_{it['t0'] + k / FPS:06.2f}.jpg"), quality=92)
            else: enc.stdin.write(fr.tobytes())
        print(f"{it.get('seg', 'gap'):5s} {it['scene']:11s} {it['t0']:6.2f}s +{it['dur']:.2f}", flush=True)
    if enc: enc.stdin.close(); enc.wait()
    json.dump(BOXES, open(os.path.join(OUTDIR, "boxes.json"), "w"), ensure_ascii=False)
    if prev_t: sys.exit(0)
    # ---- voice_raw.wav: the kept takes on the reel timeline (room tone in the gaps), untouched
    def load(src):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ORIG, f"PLAN_{src}.MOV"), "-map", "0:a:0", "-ac", "1",
                              "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.float32)
    AUD = {s: load(s) for s in ("FACE", "GAUCHE", "DROITE")}
    ROOM = {"DROITE": (232.0, 248.0), "FACE": (99.0, 108.0), "GAUCHE": (50.0, 64.0)}   # quiet stretches between takes
    out = np.zeros(int(round(TOTAL * SR)) + SR, np.float32)
    for j, it in enumerate(ITEMS):
        i0 = int(round(it["t0"] * SR)); n = int(round(it["dur"] * SR))
        nx = ITEMS[j + 1] if j + 1 < len(ITEMS) else {}; pv = ITEMS[j - 1] if j else {}
        joined_in = "seg" in it and pv.get("src") == it["src"] and "seg" in pv and abs(pv["b"] - it["a"]) < 1e-6
        joined_out = "seg" in it and nx.get("src") == it["src"] and "seg" in nx and abs(it["b"] - nx["a"]) < 1e-6
        if "seg" in it: x = AUD[it["src"]][int(round(it["a"] * SR)): int(round(it["a"] * SR)) + n].copy()
        else: a, _ = ROOM[it["src"]]; x = AUD[it["src"]][int(a * SR): int(a * SR) + n].copy()
        f = min(len(x) // 2, int(0.011 * SR)); r = np.linspace(0, 1, f)
        if not joined_in: x[:f] *= r                                  # 11 ms de-click fades on every real cut
        if not joined_out: x[len(x) - f:] *= r[::-1]
        out[i0: i0 + len(x)] += x
    out = out[: int(round(TOTAL * SR))]
    with wave.open(os.path.join(OUTDIR, "voice_raw.wav"), "w") as w:
        w.setnchannels(1); w.setsampwidth(3); w.setframerate(SR)
        v = (np.clip(out, -1, 1) * (2 ** 23 - 1)).astype(np.int32)
        w.writeframes(b"".join(int(s).to_bytes(3, "little", signed=True) for s in v) if False else
                      np.frombuffer(v.astype("<i4").tobytes(), np.uint8).reshape(-1, 4)[:, :3].tobytes())
    print(f"done picture.mp4 + voice_raw.wav, {TOTAL:.2f} s")
