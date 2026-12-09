#!/usr/bin/env python3
"""Safe zones for one 1080x1920 master posted on TikTok, Instagram Reels and YouTube Shorts.

  python3 -I safe_zone.py spec                       # the numbers (JSON) - also importable: from safe_zone import SAFE
  python3 -I safe_zone.py overlay OUT.png            # transparent guide to lay over a frame / an editor
  python3 -I safe_zone.py sheet FILM.mp4 OUT.jpg [--every 2 | --times 1.2,5,9.8]
                                                     # frames with the 3 platforms' UI drawn on top: LOOK at it
  python3 -I safe_zone.py boxes BOXES.json           # renderer-logged text boxes -> violations (exit 1 if any)

BOXES.json: [{"t": 3.2, "kind": "caption"|"card"|"label"|"cta", "text": "MARGE", "box": [x0, y0, x1, y1]}, ...]

The UI rectangles are the organic (non-ad) layouts, cross-checked against several public guides
(see references/safe_zones.md); they are approximations by design: the apps change, the user's
caption length changes the bottom block, phones differ. SAFE is their union plus a margin, so text
inside SAFE is clear on all three. Ads are stricter (Meta: bottom 35 %); see the reference.
"""
import json, os, subprocess, sys, tempfile

W, H = 1080, 1920

# (x0, y0, x1, y1) rectangles covered by each app's own interface, organic feed, 1080x1920 frame
UI = {
    "tiktok": [(0, 0, W, 130),            # Following / For You tabs, LIVE, search
               (0, 1560, W, H),           # username, caption (2 lines), sound + nav bar
               (960, 860, W, 1560)],      # avatar + like / comment / save / share / disc column
    "reels":  [(0, 0, W, 220),            # "Reels" header, camera
               (0, 1500, W, H),           # username, Follow, caption, audio, "liked by"
               (940, 1100, W, 1500)],     # like / comment / share / more column
    "shorts": [(0, 0, W, 240),            # search / menu, "Shorts"
               (0, 1520, W, H),           # channel, Subscribe, title, sound, nav bar
               (900, 1000, W, 1520)],     # like / dislike / comment / share / remix column
}
COLORS = {"tiktok": (37, 244, 238), "reels": (255, 48, 108), "shorts": (255, 0, 0)}

# Where text goes. Centred text uses the full centred width; a centred block can be up to 720 px wide.
SAFE = {
    "text":    (90, 260, 900, 1440),      # any text/graphic that must be read (union of UIs + ~40-60 px)
    "centred_max_width": 720,             # x 180..900 when centred on x = 540
    "caption_band": (1120, 1340),         # one-word captions: centre y ~ 1230, never below 1440
    "card": (180, 300, 900, 1400),        # big word cards («MARGE»): the whole glyph box inside this
    "face_eyes": (420, 1000),             # keep the eye line in this band on talking shots
    "ads_meta_bottom_y": 1248,            # Meta ads: keep text above (bottom 35 %); not used for organic
}


def inside(box, area="text"):
    x0, y0, x1, y1 = box
    if area == "card":
        a = SAFE["card"]
    else:
        a = SAFE["text"]
    return x0 >= a[0] and y0 >= a[1] and x1 <= a[2] and y1 <= a[3]


def hidden_by(box):
    """Platforms whose interface overlaps the box."""
    x0, y0, x1, y1 = box
    return sorted({p for p, rects in UI.items() for (a, b, c, d) in rects if x0 < c and x1 > a and y0 < d and y1 > b})


def overlay_image(alpha=90):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    for p, rects in UI.items():
        for r in rects:
            d.rectangle(r, fill=COLORS[p] + (alpha // 3,), outline=COLORS[p] + (230,), width=4)
    t = SAFE["text"]; d.rectangle(t, outline=(244, 196, 48, 255), width=6)          # DA yellow = safe text box
    cb = SAFE["caption_band"]; d.rectangle((180, cb[0], 900, cb[1]), outline=(255, 255, 255, 200), width=3)
    return img


def sheet(film, out, times):
    from PIL import Image, ImageDraw, ImageFont
    ov = overlay_image(); tiles = []
    tmp = tempfile.mkdtemp()
    for t in times:
        f = os.path.join(tmp, f"{t:07.2f}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", film, "-frames:v", "1",
                        "-vf", f"scale={W}:{H}", f], check=True)
        im = Image.open(f).convert("RGBA"); im.alpha_composite(ov)
        d = ImageDraw.Draw(im); d.rectangle((0, 0, 330, 90), fill=(0, 0, 0, 200))
        d.text((20, 15), f"{t:6.2f}s", fill=(255, 255, 255, 255), font=ImageFont.load_default(size=60))
        tiles.append(im.convert("RGB").resize((360, 640)))
    cols = min(6, len(tiles)); rows = (len(tiles) + cols - 1) // cols
    S = Image.new("RGB", (cols * 360, rows * 640), "black")
    for i, im in enumerate(tiles): S.paste(im, ((i % cols) * 360, (i // cols) * 640))
    S.save(out, quality=88); print(out, len(tiles), "frames")


def duration(film):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "spec":
        print(json.dumps(dict(frame=[W, H], ui=UI, safe=SAFE), indent=1))
    elif cmd == "overlay":
        overlay_image().save(sys.argv[2]); print(sys.argv[2])
    elif cmd == "sheet":
        film, out = sys.argv[2], sys.argv[3]; args = sys.argv[4:]
        if "--times" in args:
            times = [float(x) for x in args[args.index("--times") + 1].split(",")]
        else:
            every = float(args[args.index("--every") + 1]) if "--every" in args else 2.0
            n = int(duration(film) / every); times = [round(0.5 + i * every, 2) for i in range(n)]
        sheet(film, out, times)
    elif cmd == "boxes":
        bad = []
        for b in json.load(open(sys.argv[2])):
            area = "card" if b.get("kind") == "card" else "text"
            if not inside(b["box"], area):
                bad.append((b.get("t"), b.get("kind"), b.get("text"), b["box"], hidden_by(b["box"])))
        for t, k, txt, box, hid in bad:
            print(f"OUT OF SAFE ZONE  t={t}  {k}  {txt!r}  box={box}  under the UI of: {', '.join(hid) or 'edge margin'}")
        print(f"{len(bad)} violation(s)"); sys.exit(1 if bad else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
