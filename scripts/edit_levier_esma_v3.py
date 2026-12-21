#!/usr/bin/env python3
"""Reel « Levier ESMA ×30 vs ×400 » V3 — same cut and voice as V2 (scripts/edit_levier_esma.py), new picture:

- the explainer animations in the « Stage » style (scripts/stage_anim.py, coded, nothing paid), inspired by
  https://www.instagram.com/reel/DgnBMs0OMoL/ (the user's v3 brief replaced the arcade-machine style);
- lines 3-4 and 17-18: split screen, animation on top (1080x960), the face below (DROITE, front-on), #f4c430 seam;
- lines 6-11 and 14-15 (filmed from behind): the animation takes the whole screen (the user's answer);
- captions in the style of https://www.instagram.com/reel/DgWv0rNBAjC/: Plus Jakarta Sans ExtraBold, white, the key
  word in a #f4c430 selection box with corner handles; word cards in Unbounded ExtraBold.

Outputs (exports/levier_esma/): picture_v3.mp4 (upload-master encode, no audio), voice_raw.wav, timeline_v3.json,
boxes_v3.json. Usage: python3 -I scripts/edit_levier_esma_v3.py <tmpdir>      PREVIEW_T=1.0,20.5 → stills only

Inputs (read-only): original/SCRIPT_LEVIER_ESMA/PLAN_{FACE,GAUCHE,DROITE}.MOV, analysis/levier_esma/segments.json,
analysis/levier_esma/words_*.json, assets/levier_esma/*.png, assets/fonts (Plus Jakarta Sans, Unbounded: OFL).
"""
import json, math, os, subprocess, sys, unicodedata, difflib, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_anim as SA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(ROOT, "original/SCRIPT_LEVIER_ESMA")
AN = os.path.join(ROOT, "analysis/levier_esma")
OUTDIR = os.path.join(ROOT, "exports/levier_esma"); os.makedirs(OUTDIR, exist_ok=True)
TMP = sys.argv[1] if len(sys.argv) > 1 else "/tmp/edit_levier"; os.makedirs(TMP, exist_ok=True)
FONTS = os.path.join(ROOT, "assets/fonts")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
W, H, FPS, SR = 1080, 1920, 30, 48000
DA = (0xF4, 0xC4, 0x30); WHITE = (255, 255, 255); RED = (255, 70, 70); GREEN = (90, 240, 140); CYAN = (90, 220, 255)
F_SANS, F_SERIF, F_LIGHT, F_PIX = ("Montserrat-Bold.ttf", "PlayfairDisplay-SemiBoldItalic.ttf",
                                   "Montserrat-Light.ttf", "PressStart2P-Regular.ttf")
F_CAP, F_CARD = "PlusJakartaSans-ExtraBold.ttf", "Unbounded-ExtraBold.ttf"     # v3 fonts (OFL, assets/fonts)
INK = (14, 14, 18)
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
 dict(seg="A03", scene="split3", cap="En Europe, | les brokers | *CFD* | régulés | limitent | l'effet de levier | à *×30.*"),
 dict(seg="A04", scene="split4", cap="Hors | de ce cadre, | l'effet de levier | peut parfois | monter | à *×400.*"),
 # v2: line 5 in one piece (v1 cut « dans le trading des particuliers » and froze a frame), tighter DROITE framing
 dict(seg="A05", scene="cam", cam="DROITE_S", push=1.10, push_at=("A05", "seule"),
      cap="Mais | cela ne va | changer | qu'une | *seule* | chose | dans le trading | des *particuliers,* | c'est la"),
 dict(seg="A05c", scene="card_marge"),
 dict(seg="A06", scene="stage1"), dict(seg="A07", scene="stage1"), dict(seg="A08", scene="stage1"),
 dict(seg="A09", scene="stage1"), dict(seg="A10", scene="stage1"), dict(seg="A11", scene="stage1"),
 dict(seg="A12a", scene="cam", cam="FACE_XS", text12=True),
 dict(seg="A12b", scene="card_change"),
 dict(seg="A13", scene="cam", cam="GAUCHE_S", darken=True, cap="Mais | cette | liberté | peut | devenir | *dangereuse.*"),
 dict(seg="A14", scene="stage4"), dict(seg="A15a", scene="stage4"),
 dict(seg="A15b", scene="stage4"),   # v2: same take, contiguous: the actor's own 0.33 s pause, no inserted gap
 dict(seg="A16", scene="cam", cam="GAUCHE_S", cap="C'est exactement | pour ça | que l'Europe | *limite* | l'effet de levier."),
 # v2: line 18 restored (same take): the inset slider goes up to ×100 on line 17 and back down to ×5 on « à fond »
 dict(seg="A17", scene="split17",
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

# ------------------------------------------------------------------ Stage animations (style « Stage », v3)
TOK = lambda seg, tok, nth=0: wt(seg, tok, nth)
I = {k: item(k) for k in ("A03", "A04", "A06", "A07", "A08", "A09", "A10", "A11", "A14", "A15a", "A15b", "A17")}
t0_ = lambda k: I[k]["t0"]
end_ = lambda k: I[k]["t0"] + I[k]["dur"]
ESMA_IMG = newspaper(Image.open(os.path.join(ROOT, "assets/levier_esma/image1_esma.png")).convert("RGB"))
LEV_IMG = Image.open(os.path.join(ROOT, "assets/levier_esma/image2_broker_nologo.png")).convert("RGB")
ESMA_LOGO = (0.36, 0.66)      # the ESMA logo on the phone, as fractions of image 1
clamp = SA.clamp
def fade(T, t_in, t_out=None, d=0.25):
    a = ease_out((T - t_in) / d)
    if t_out is not None: a *= 1 - ease_out((T - t_out) / d)
    return a
def pick(T, seq):
    """seq = [(t, value), ...] sorted: the value whose time was reached last (and that time)."""
    cur = (seq[0][0], seq[0][1])
    for t, v in seq:
        if T >= t: cur = (t, v)
    return cur

def chart_pts(x0, x1, ytop, ybot, shape):
    return [(x0 + (x1 - x0) * u, ytop + (ybot - ytop) * v) for u, v in shape]
WAVE = [(0, .55), (.12, .5), (.24, .62), (.36, .38), (.5, .2), (.62, .35), (.74, .3), (.86, .7), (1, .82)]
DOWN = [(0, .1), (.14, .18), (.28, .12), (.42, .34), (.56, .3), (.7, .58), (.84, .66), (1, .92)]

# anim n°1-3 (lines 6-11), full screen
TM1 = dict(t500=TOK("A06", "500"), t020=TOK("A07", "0"), t20k=TOK("A07", "20", 1), tstop=TOK("A08", "stop"),
           t10=TOK("A08", "10"), t30=TOK("A09", "30"), t667=TOK("A09", "667"), tpas=TOK("A09", "pas"), tref=TOK("A09", "refus"),
           t400=TOK("A10", "400"), t50=TOK("A10", "50"), tsuf=TOK("A10", "suffisent"), tpos=TOK("A11", "position"),
           tmv=TOK("A11", "mouvement"), tg=TOK("A11", "gain"), tp=TOK("A11", "perte"))
def draw1(l, T):
    m = TM1; F = SA.FLOOR
    if T < t0_("A09"):
        # ---- n°1: the account, the position, the stop
        if T < t0_("A07"):
            SA.headline(l, T, "IMAGINE", "500 €", pill="sur ton compte", t_num=m["t500"], col=DA, t_kick=t0_("A06"))
        elif T < t0_("A08"):
            SA.headline(l, T, "TA POSITION · EUR/USD", "0,20 LOT", pill="≈ 20 000 € d'exposition", t_num=m["t020"], col=WHITE,
                        t_kick=t0_("A07"), t_pill=m["t20k"], prev=("500 €", DA), prev_out=t0_("A07"))
        else:
            SA.headline(l, T, "TON STOP", "−10 € MAX", pill="ta perte est limitée", t_num=m["t10"], col=RED, t_kick=t0_("A08"),
                        t_pill=m["t10"] + 0.5, prev=("0,20 LOT", WHITE), prev_out=t0_("A08"))
        a_obj = 1 - ease_out((T - t0_("A08")) / 0.3)                       # account + position leave for the chart
        SA.stick(l, 320, "idle", DA, a=fade(T, t0_("A06")) * (1 - ease_out((T - t0_("A07")) / 0.3)), t=T)
        n = int(clamp((T - m["t500"]) / 0.6) * 5 + 0.999) if T >= m["t500"] else 0
        cx = 650 + (300 - 650) * ease((T - t0_("A07")) / 0.5)
        SA.coins(l, cx, n, a=a_obj, label="500 €" if n == 5 else None)
        if T >= m["t020"]:
            h = 60 + 320 * ease_out((T - m["t20k"]) / 0.6) if T >= m["t20k"] else 60 * ease_out((T - m["t020"]) / 0.3)
            SA.block(l, 700, 300, h * SA.OBJ, DA, a=a_obj, label="0,20 LOT", sub="20 000 €" if T >= m["t20k"] + 0.2 else None)
        if T >= t0_("A08"):
            pts = chart_pts(150, 930, F - 430, F - 200, WAVE)
            SA.polyline(l, pts, ease((T - t0_("A08")) / 1.3), DA, a=fade(T, t0_("A08")))
            if T >= m["tstop"]:
                SA.hline(l, F - 110, 150, 620, RED, a=fade(T, m["tstop"]), label="STOP −10 €")
    elif T < t0_("A11"):
        # ---- n°2: margin at ×30 (refused) vs ×400 (accepted), the account as the yardstick
        refused = T >= m["tref"]
        if T < t0_("A10"):
            SA.headline(l, T, "LEVIER ×30", "MARGE 667 €", pill="il te manque 167 €", t_num=m["t667"],
                        col=RED if refused else WHITE, t_kick=m["t30"] - 0.1, t_pill=m["tpas"], prev=("−10 € MAX", RED), prev_out=m["t30"] - 0.1)
        else:
            SA.headline(l, T, "LEVIER ×400", "MARGE 50 €", pill="ordre accepté", t_num=m["t50"], col=GREEN,
                        t_kick=t0_("A10"), t_pill=m["tsuf"], prev=("MARGE 667 €", RED), prev_out=t0_("A10"))
        ga = ease_out((T - t0_("A09")) / 0.4); u = SA.OBJ; hc = 220 * u           # heights to scale: 500 € <-> 220 px x u
        SA.block(l, 320, 250, hc * ga, DA, a=ga, label="COMPTE", sub="500 €")
        SA.hline(l, F - hc, 170, 860, DA, a=0.55 * ga)
        if T >= m["t667"]:
            hm = hc * 667 / 500 * ease_out((T - m["t667"]) / 0.5)
            col = RED if refused else DA
            if T >= m["t50"]:
                p = ease((T - m["t50"]) / 0.55); hm = hc * (667 + (50 - 667) * p) / 500; col = SA.mix(RED, GREEN, p)
            SA.block(l, 700, 250, hm, col, label="MARGE", sub="50 €" if T >= m["t50"] + 0.3 else "667 €", fill_a=95)
            if refused and T < t0_("A10") + 0.25:
                SA.mark(l, 700, F - hc * 667 / 500 - 90 * u, False, ease_out((T - m["tref"]) / 0.3) * (1 - ease_out((T - t0_("A10")) / 0.25)))
            if T >= m["tsuf"]: SA.mark(l, 700, F - 190 * u, True, ease_out((T - m["tsuf"]) / 0.3))
    else:
        # ---- n°3: the same position, side by side
        pill_t, pill = pick(T, [(m["tmv"], "même mouvement"), (m["tg"], "même gain"), (m["tp"], "même perte")])
        SA.headline(l, T, "MÊME POSITION", "0,20 LOT", pill=pill if T >= m["tmv"] else None, t_num=m["tpos"] - 0.2, col=WHITE,
                    t_kick=t0_("A11") + 0.05, t_pill=pill_t, prev=("MARGE 50 €", GREEN), prev_out=t0_("A11"))
        a = fade(T, t0_("A11") + 0.1)
        for cx, lev in ((320, "×30"), (760, "×400")):
            x0, x1 = cx - 190, cx + 190
            d = ImageDraw.Draw(l)
            d.rounded_rectangle(SA.S(x0 - 20, F - 470, x1 + 20, F - 60), radius=24 * SA.SS, outline=DA + (int(90 * a),), width=3 * SA.SS)
            SA.badge(l, cx, F - 470, "LEVIER", lev, head_col=DA, a=a, scale=0.9)
            p = clamp((T - m["tmv"]) / (m["tp"] + 0.5 - m["tmv"])) if T >= m["tmv"] else 0
            SA.polyline(l, chart_pts(x0, x1, F - 360, F - 120, WAVE), p, RED if T >= m["tp"] else DA, a=a, width=5)
            if T >= m["tp"]:
                SA.text_mm(l, (cx, F - 20), "−10 €", SA.F_NUM, 48, RED, int(255 * fade(T, m["tp"], d=0.2)), kind="label")

# anim n°4 (lines 14-15), full screen
TM4 = dict(tx=t0_("A14") + 0.2, t500=TOK("A14", "500"), tlot=TOK("A14", "lot"), t100=TOK("A14", "100"), texp=TOK("A14", "exposition"),
           tpour=TOK("A14", "pour"), t250=TOK("A14", "250"), t025=TOK("A15a", "0"), tcontre=TOK("A15a", "contre"),
           tperds=TOK("A15b", "perds"), tmoit=TOK("A15b", "moitie"))
def draw4(l, T):
    m = TM4; F = SA.FLOOR
    if T < t0_("A15a"):
        if T < m["t100"]:
            SA.headline(l, T, "LEVIER ×400", "1 LOT ENTIER", pill="avec tes 500 €", t_num=m["tlot"], col=DA, t_kick=m["tx"], t_pill=m["t500"])
            if T < m["tlot"]: SA.badge(l, W / 2, SA.NY - 4, "LEVIER", "×400", head_col=RED, a=fade(T, m["tx"]), scale=1.0)
        elif T < m["t250"]:
            SA.headline(l, T, "LEVIER ×400", "100 000 €", pill="d'exposition", t_num=m["t100"], col=WHITE, t_kick=m["tx"],
                        t_pill=m["texp"], prev=("1 LOT ENTIER", DA))
        else:
            SA.headline(l, T, "LEVIER ×400", "MARGE 250 €", pill="la moitié de ton compte", t_num=m["t250"], col=DA, t_kick=m["tx"],
                        t_pill=m["t250"] + 0.3, prev=("100 000 €", WHITE))
        a_bl = fade(T, m["tlot"], m["tpour"])
        if T >= m["tlot"]:
            SA.block(l, 320, 220, 100, DA, a=0.7 * a_bl, label="0,20 LOT", dashed=True, fill_a=25)
            SA.block(l, 700, 300, 500 * ease_out((T - m["tlot"]) / 0.7), DA, a=a_bl, label="1 LOT",
                     sub="100 000 €" if T >= m["t100"] else None, fill_a=80)
        if m["t500"] <= T < m["tlot"] + 0.3:
            SA.coins(l, 540, 10, a=fade(T, m["t500"], m["tlot"]), label="500 €")
        if T >= m["tpour"]:
            a_c = fade(T, m["tpour"]); hl = 5 if T >= m["t250"] else 0
            SA.coins(l, 540, 10, a=a_c, hl=hl, hl_col=WHITE, label="500 €")
            if hl:                                                   # bracket on the 5 locked coins
                u = SA.OBJ; a_h = fade(T, m["t250"]); st = 21 * u; ytop = F - 14 - 9.5 * st; ybot = F - 14 - 4.5 * st; bx = 540 + 74 * u + 24
                d = ImageDraw.Draw(l); c_ = WHITE + (int(255 * a_h),)
                d.line(SA.S(bx, ytop, bx + 16, ytop, bx + 16, ybot, bx, ybot), fill=c_, width=4 * SA.SS)
                SA.text_mm(l, (bx + 110, (ytop + ybot) / 2 - 18), "MARGE", SA.F_UI, 30 * u, WHITE, int(255 * a_h), kind="label")
                SA.text_mm(l, (bx + 110, (ytop + ybot) / 2 + 22), "250 €", SA.F_NUM, 30 * u, DA, int(255 * a_h), kind="label")
    else:
        if T < t0_("A15b"):
            SA.headline(l, T, "LE MARCHÉ BOUGE", "−0,25 %", pill="contre toi", t_num=m["t025"], col=RED, t_kick=t0_("A15a"),
                        t_pill=m["tcontre"], prev=("MARGE 250 €", DA), prev_out=t0_("A15a"))
        elif T < m["tmoit"]:
            SA.headline(l, T, "TU PERDS", "−250 €", pill="0,25 % de 100 000 €", t_num=m["tperds"], col=RED, t_kick=m["tperds"] - 0.1,
                        t_pill=m["tperds"] + 0.35, prev=("−0,25 %", RED))
            SA.burst(l, W / 2, SA.NY, (T - m["tperds"]) / 0.6, RED)
        else:
            SA.headline(l, T, "IL TE RESTE", "250 €", pill="la moitié de ton compte", t_num=m["tmoit"], col=WHITE, t_kick=m["tmoit"],
                        t_pill=m["tmoit"] + 0.2, prev=("−250 €", RED))
        cx = 540 + (300 - 540) * ease((T - t0_("A15a")) / 0.45)
        drop = clamp((T - m["tperds"] - 0.1) / 0.9) if T >= m["tperds"] else None
        SA.coins(l, cx, 10, hl=5, hl_col=WHITE if drop is None else RED, gone=5 if drop is not None else 0, drop=drop,
                 label="250 €" if drop is not None and drop >= 1 else "500 €")
        a_ch = fade(T, t0_("A15a"), t0_("A15b"))
        if a_ch > 0:
            p = ease((T - m["t025"]) / 1.1) if T >= m["t025"] else 0
            SA.polyline(l, chart_pts(560, 900, F - 430, F - 120, DOWN), p, RED, a=a_ch)
        if T >= t0_("A15b"):
            SA.stick(l, 720, "worried", RED, a=fade(T, m["tperds"]), t=T)
        if T >= m["tmoit"]:
            SA.badge(l, 300, F - 330, "PERTE", "−50 %", head_col=RED, a=fade(T, m["tmoit"] + 0.25))

# split screen (lines 3-4, 17-18): the animation panel on top
TM3 = dict(t30=TOK("A03", "30"), t400=TOK("A04", "400"), tmait=TOK("A17", "maitrise"), tlev=TOK("A17", "levier"), tfond=TOK("A17", "fond"))
def card_crop(T):
    if T < t0_("A04"):
        t = T - t0_("A03"); dur = I["A03"]["dur"]; iw, ih = ESMA_IMG.size; ar = 1.75
        z = 1 + 1.1 * ease((t - 0.4) / (dur - 0.5)); vh = ih / z; vw = min(iw, vh * ar); vh = vw / ar
        fx = ease((t - 0.4) / (dur - 0.5)); cx, cy = ESMA_LOGO[0] * iw, ESMA_LOGO[1] * ih
        x0 = (iw - vw) / 2 * (1 - fx) + (cx - vw / 2) * fx; y0 = (ih - vh) / 2 * (1 - fx) + (cy - vh / 2) * fx
        x0 = min(max(x0, 0), iw - vw); y0 = min(max(y0, 0), ih - vh)
        return ESMA_IMG.crop((int(x0), int(y0), int(x0 + vw), int(y0 + vh))), t
    t = T - t0_("A04"); dur = I["A04"]["dur"]; iw, ih = LEV_IMG.size; vw = ih * 1.75
    x0 = (iw - vw) * ease((t - 0.5) / (dur - 0.7))
    return LEV_IMG.crop((int(x0), 0, int(x0 + vw), ih)).filter(ImageFilter.UnsharpMask(2, 80, 2)), t
def lev_value(T):
    m = TM3; ks = [(t0_("A17"), 1), (m["tmait"], 1), (m["tmait"] + 0.6, 100), (m["tfond"] - 0.3, 100), (m["tfond"] + 0.08, 5), (end_("A17") + 1, 5)]
    ts = [k[0] for k in ks]; vs = [math.log(k[1]) for k in ks]
    return math.exp(float(np.interp(T, ts, vs)))
def panel(T):
    """Top half of the split screen (1080x960, RGB)."""
    SA.configure("panel"); SA.NOW[0] = T; base = SA.background(T); l = SA.layer(); m = TM3
    if T < end_("A04"):
        if T < t0_("A04"):
            SA.headline(l, T, "EN EUROPE · CFD RÉGULÉS", "×30", pill="levier maximum", t_num=m["t30"], col=DA, t_kick=t0_("A03") + 0.05)
        else:
            SA.headline(l, T, "HORS DE CE CADRE", "×400", pill="parfois", t_num=m["t400"], col=RED, t_kick=t0_("A04"))
        base = SA.glow_composite(base, l, 10, 1.1)
        img, t = card_crop(T)
        SA.card_image(base, img, (250, 520, 830, 851), T - t0_("A03") if T < t0_("A04") else t + 0.35)
        return base.convert("RGB")
    v = lev_value(T); col = RED if v > 30 else (GREEN if T > m["tfond"] else WHITE)
    SA.headline(l, T, "TON LEVIER", f"×{round(v)}", pill="c'est toi qui le règles" if T >= m["tfond"] else None, t_num=t0_("A17"), col=col,
                t_kick=t0_("A17"), t_pill=m["tfond"] - 0.1)
    a = fade(T, t0_("A17"))
    kx = SA.slider(l, W / 2, 640, v, 100, col=col if v > 1.05 else DA, a=a, w=620)    # ×100 label ends at x < 900
    x30 = W / 2 - 310 + 620 * math.log(30) / math.log(100)            # the European cap on the same scale
    d = ImageDraw.Draw(l)
    for yy in range(560, 615, 14): d.line(SA.S(x30, yy, x30, yy + 7), fill=DA + (int(220 * a),), width=3 * SA.SS)
    SA.text_mm(l, (x30, 540), "LIMITE UE ×30", SA.F_UI, 22, DA, int(255 * a), kind="label")
    return SA.glow_composite(base, l, 10, 1.1).convert("RGB")

PANEL_CAMS = {"A03": ("DROITE", 860, 1500, 1300, 1156), "A04": ("DROITE", 860, 1500, 1300, 1156),
              "A17": ("DROITE", 1160, 1640, 1000, 889)}          # face below, front-on, eyes in the upper half
_pvig = []
def face_frames(seg, a, n):
    src, x, y, w, h = PANEL_CAMS[seg]
    if not _pvig:
        yy, xx = np.mgrid[0:960, 0:W].astype(np.float32)
        _pvig.append((1 - 0.5 * np.clip(np.hypot((xx - W / 2) / (W * 0.7), (yy - 380) / 700), 0, 1.2) ** 2).clip(0.3, 1)[..., None])
    vf = f"crop={w}:{h}:{x}:{y},scale={W}:960:flags=lanczos,{GRADE}"
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.4f}", "-i", os.path.join(ORIG, f"PLAN_{src}.MOV"), "-map", "0:v:0",
                           "-an", "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        buf = pr.stdout.read(W * 960 * 3)
        if len(buf) == W * 960 * 3: last = (np.frombuffer(buf, np.uint8).reshape(960, W, 3) * _pvig[0]).astype(np.uint8)
        yield Image.fromarray(last)
    pr.stdout.close(); pr.wait()
SEAM = 960
def split(top, bottom):
    img = Image.new("RGB", (W, H)); img.paste(top, (0, 0)); img.paste(bottom, (0, SEAM))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).rectangle([0, SEAM - 2, W, SEAM + 2], fill=DA + (255,))
    g = lay.filter(ImageFilter.GaussianBlur(8)); base = img.convert("RGBA"); base.alpha_composite(g); base.alpha_composite(lay)
    return base.convert("RGB")
def stage_full(T, draw):
    SA.configure("full"); SA.NOW[0] = T; base = SA.background(T); l = SA.layer(); draw(l, T)
    return SA.glow_composite(base, l, 10, 1.1).convert("RGB")

def card_words(img, t, lines, y_mid, slam_t=0.0, size=200):
    """Lines of (text, colour); each sized to fit 720 px, the whole block centred on y_mid; slam-in."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s = 1.0 + 0.45 * (1 - ease_out((t - slam_t) / 0.14)) if t >= slam_t else 0
    if s <= 0: return img
    fs = [fit_font(F_CARD, tx, size, 680) for tx, _ in lines]   # 680 + slam shake stays in 180..900
    hs = [f.size * 1.1 for f in fs]; y = y_mid - sum(hs) / 2
    shake = 8 * math.sin(t * 90) * max(0, 1 - (t - slam_t) / 0.25)
    for (tx, col), f, hh in zip(lines, fs, hs):
        ff = font(F_CARD, int(f.size * s))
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
CAP_PX = 74
def draw_caption(img, T, y=None):
    """v3 captions (reference https://www.instagram.com/reel/DgWv0rNBAjC/): Plus Jakarta Sans ExtraBold, white with a soft
    shadow; the key word (*word*) sits in a #f4c430 selection box, dark text, two corner handles (top-left, bottom-right)."""
    y = CAP_Y if y is None else y
    for s0, e, c in CAPS:
        if not (s0 <= T < e): continue
        parts = [(p.strip(), i % 2 == 1) for i, p in enumerate(c.split("*")) if p.strip()]
        sc = 0.9 + 0.1 * back_out((T - s0) / 0.12, 2.2)
        size = CAP_PX * sc; f = font(F_CAP, size); gap = size * 0.28; pad = size * 0.16
        widths = [f.getlength(tx) + (2 * pad if em else 0) for tx, em in parts]
        tw = sum(widths) + gap * (len(parts) - 1)
        if tw > 720:
            k = 720 / tw; size *= k; f = font(F_CAP, size); gap *= k; pad *= k
            widths = [f.getlength(tx) + (2 * pad if em else 0) for tx, em in parts]; tw = sum(widths) + gap * (len(parts) - 1)
        asc = size * 0.72; desc = size * 0.22                     # cap-height box around the line
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ds, d = ImageDraw.Draw(sh), ImageDraw.Draw(lay); x = W / 2 - tw / 2; x0 = x
        for (tx, em), wd in zip(parts, widths):
            if em:
                pop = back_out((T - s0) / 0.16, 2.0)
                bx0, by0, bx1, by1 = x, y - asc / 2 - pad * 1.25, x + wd, y + asc / 2 + desc * 0.55 + pad
                ds.rectangle([bx0, by0 + 6, bx1, by1 + 6], fill=(0, 0, 0, 150))
                cxm = (bx0 + bx1) / 2; hw = (bx1 - bx0) / 2 * (0.6 + 0.4 * min(pop, 1.08))
                d.rectangle([cxm - hw, by0, cxm + hw, by1], fill=DA + (255,))
                for hx, hy in ((cxm - hw, by0), (cxm + hw, by1)):          # selection handles
                    r = max(5, size * 0.085); d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=WHITE + (255,), outline=INK + (255,), width=2)
                d.text((x + pad, y), tx, font=f, fill=INK + (255,), anchor="lm")
            else:
                ds.text((x, y + 5), tx, font=f, fill=(0, 0, 0, 200), anchor="lm")
                d.text((x, y), tx, font=f, fill=WHITE + (255,), anchor="lm")
            x += wd + gap
        log_box("caption", c, [x0, y - asc / 2 - pad * 1.25, x0 + tw, y + asc / 2 + desc + pad])
        base = img.convert("RGBA"); base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9))); base.alpha_composite(lay)
        return base.convert("RGB")
    return img

def banner(img, T, t0, lines, y_mid, emo=None, emo_after=None):
    """Two-line on-screen text (not spoken), white bold on a dark rounded plate, in the caption band."""
    if T < t0: return img
    a = ease_out((T - t0) / 0.18); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fs = [fit_font(F_CAP, tx, 62, 690) for tx, _ in lines]; lh = [f.size * 1.25 for f in fs]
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
    elif sc in ("split3", "split4", "split17"):
        for k, face in enumerate(face_frames(it["seg"], it["a"], it["n"])):
            yield split(panel(it["t0"] + k / FPS), face)
    elif sc == "card_marge":
        for k in range(it["n"]): yield scene_card_marge(it, k)
    elif sc == "card_change":
        for k in range(it["n"]): yield scene_card_change(it, k)
    elif sc == "stage1":
        for k in range(it["n"]): yield stage_full(it["t0"] + k / FPS, draw1)
    elif sc == "stage4":
        for k in range(it["n"]): yield stage_full(it["t0"] + k / FPS, draw4)

ZT = 7   # frames of the zoom-through (≈ 0.23 s) on each side of the hook -> ESMA cut
def zoom_blur(fr, z, blur, dim):
    w2, h2 = W / z, H / z; x0, y0 = (W - w2) / 2, (H - h2) * 0.42
    im = fr.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w2, y0 + h2))
    if blur > 0.5: im = im.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), dim) if dim > 0 else im
def transition(fr, it, k):
    """v2: the hook no longer sits on the face: last 7 frames rush forward (zoom 1 -> 1.9, blur), the ESMA card
    lands out of the same motion (zoom 1.5 -> 1, blur -> 0). v3: the split screen lands out of it."""
    if it["scene"] == "hook" and k >= it["n"] - ZT:
        p = (k - (it["n"] - ZT) + 1) / ZT; return zoom_blur(fr, 1 + 0.9 * p * p, 22 * p, 0.25 * p)
    if it["scene"] == "split3" and k < ZT:
        p = 1 - k / ZT; return zoom_blur(fr, 1 + 0.5 * p * p, 18 * p, 0.0)
    return fr

def overlay(fr, it, k):
    T = it["t0"] + k / FPS; NOW[0] = T
    if it["scene"] in ("stage1", "stage4"): return fr           # no captions on the animations (the doc's rule)
    if it["scene"] == "hook":
        t_ouv = wt("A01", "ouvrir") + 0.12
        if T < t_ouv: fr = draw_caption(fr, T)
        else: fr = banner(fr, T, t_ouv, [("ORDRE REFUSÉ", WHITE), ("FONDS INSUFFISANTS", RED)], CAP_Y, emo="❌")
        return fr
    if it.get("text12"):
        tm = wt("A12a", "taille")
        return banner(fr, T, tm, [("MÊME TAILLE", WHITE), ("= MÊME RÉSULTAT", DA)], CAP_Y)
    if it.get("cta"):
        tc = wt("A19c", "dis") - 0.05
        if T >= tc: return banner(fr, T, tc, [("Envoie ça au pote", WHITE), ("qui trade avec ×400", DA)], CAP_Y, emo="👇")
    if it["scene"].startswith("split"): return draw_caption(fr, T, SEAM)
    return draw_caption(fr, T)

if __name__ == "__main__":
    tl = dict(total_s=round(TOTAL, 3), items=[{k: v for k, v in it.items() if k not in ("words",)} | {"words": [list(w) for w in it["words"]]} for it in ITEMS],
              captions=[list(c) for c in CAPS])
    json.dump(tl, open(os.path.join(OUTDIR, "timeline_v3.json"), "w"), indent=1, ensure_ascii=False)
    print(f"timeline: {len(ITEMS)} items, {TOTAL:.2f} s, {NFR} frames")
    prev_t = [float(x) for x in os.environ.get("PREVIEW_T", "").split(",") if x]
    enc = None
    if not prev_t:
        args = subprocess.run(["bash", os.path.join(ROOT, ".claude/skills/nugz-reel-editor/scripts/upload_master.sh"), "args"],
                              capture_output=True, text=True).stdout.split()
        args = [a.replace("\\,", ",") for a in args]
        # v3: the coded stage scenes are flat and dark: at CRF 12 x264 spends only ~11 Mb/s (under the 15 Mb/s upload-master
        # floor), and those dark gradients / dust dots are what the apps' re-encode bands first -> CRF 7 (~16 Mb/s; CRF 8 gave 14.98)
        args = [os.environ.get("PIC_CRF", "7") if a == "12" and args[i - 1] == "-crf" else a for i, a in enumerate(args)]
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-"] + args + ["-an", os.path.join(OUTDIR, "picture_v3.mp4")], stdin=subprocess.PIPE)
    for it in ITEMS:
        if prev_t and not any(it["t0"] <= x < it["t0"] + it["dur"] for x in prev_t): continue
        want = {round((x - it["t0"]) * FPS) for x in prev_t if it["t0"] <= x < it["t0"] + it["dur"]}
        for k, fr in enumerate(frames_of(it)):
            if prev_t and k not in want:
                if k > max(want): break
                continue
            fr = transition(fr, it, k)
            fr = overlay(fr, it, k)
            # DA flash into the full-screen animations
            if it["scene"] in ("stage1", "stage4") and ITEMS[ITEMS.index(it) - 1]["scene"] not in ("stage1", "stage4") and k < 5:
                fr = Image.blend(fr, Image.new("RGB", (W, H), DA), 0.3 * (1 - k / 5))
            if prev_t: fr.save(os.path.join(TMP, f"preview_{it['t0'] + k / FPS:06.2f}.jpg"), quality=92)
            else: enc.stdin.write(fr.tobytes())
        print(f"{it.get('seg', 'gap'):5s} {it['scene']:11s} {it['t0']:6.2f}s +{it['dur']:.2f}", flush=True)
    if enc: enc.stdin.close(); enc.wait()
    json.dump(BOXES + SA.BOXES, open(os.path.join(OUTDIR, "boxes_v3.json"), "w"), ensure_ascii=False)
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
    print(f"done picture_v3.mp4 + voice_raw.wav, {TOTAL:.2f} s")
