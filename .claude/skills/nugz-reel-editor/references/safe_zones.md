# Dead zones / safe zones — TikTok, Instagram Reels, YouTube Shorts (1080×1920)

One master is posted on the three apps, so text must be clear of **all three** interfaces. The
numbers live in `scripts/safe_zone.py` (`UI`, `SAFE`); this page says where they come from and how
much to trust them.

## What the apps cover (organic feed, approximate)

| app | top band | bottom block | right icon column |
|---|---|---|---|
| TikTok | 0–130 px (Following / For You, LIVE, search) | 1560–1920 (username, caption, sound, nav) — grows with a longer caption | x > 960, from y ≈ 860 (avatar, like, comment, save, share, disc) |
| Instagram Reels | 0–220 ("Reels", camera) | 1500–1920 (username, Follow, caption, audio, liked by) | x > 940, from y ≈ 1100 |
| YouTube Shorts | 0–240 (search, menu) | 1520–1920 (channel, Subscribe, title, sound, nav) | x > 900, from y ≈ 1000 |

## Where to put things (the `SAFE` box)

- **Any text that must be read** (captions, word cards, labels, numbers, CTA): inside
  x 90–900, y 260–1440. Centred text is centred on x = 540 and **at most 720 px wide** (x 180–900),
  because the right column takes ~120–180 px.
- **One-word captions**: centre y ≈ 1230 (band 1120–1340). Lower than 1440 = under the username /
  caption block on all three apps. Higher than ~1100 = over the face on a talking shot.
- **Big word cards** (« MARGE »): the whole glyph box inside x 180–900, y 300–1400. Size the type
  to fit 720 px, not the full 1080.
- **HUD / headers in animations** (1UP, COMPTE…): below y 260, never in the top band.
- **Faces**: eye line between y 420 and 1000 on FACE / GAUCHE / DROITE shots, so the head is
  neither under the top band nor pushed into the captions.
- Full-bleed **pictures** (footage, AI animation backgrounds) can use the whole frame: only
  readable information has to stay in SAFE.
- **Ads** are stricter: Meta asks to keep the bottom 35 % (40 % with a disclaimer), top 14 % and
  ~6 % sides clear in Reels ads — text above y ≈ 1248. Use only if the reel is boosted / run as an ad.

## Check, don't assume

1. The renderer logs every text box it draws (`[{t, kind, text, box}]`) and
   `safe_zone.py boxes` must report 0 violations.
2. `safe_zone.py sheet FILM.mp4 sheet.jpg --every 2` and **look at the sheet**: the three apps'
   UI is drawn on every frame (cyan = TikTok, pink = Reels, red = Shorts, yellow = SAFE).
3. Before posting, the user can check one upload in each app's preview (drafts / private).

Known issue in v2–v8 of the first reel (Levier ESMA): captions at y 1470 (talking shots) and
1800–1830 (animations, ESMA card) are under the bottom block of all three apps; the arcade HUD sits
in the top band; « LA MARGE » spills past x 900. Fixed from the next reel on.

## Sources (they disagree, so the box above takes the union plus a margin)

- Meta Business Help Centre, safe zones for 9:16 ads (top 14 %, bottom 35 %, sides 6 %), as quoted by
  [Hopper HQ](https://www.hopperhq.com/blog/instagram-reel-size/) and
  [Lilach Bullock](https://www.lilachbullock.com/instagram-reels-safe-zone/).
- TikTok: 108 top / 320 bottom / 60 left / 120 right in
  [ManyPixels](https://www.manypixels.co/blog/social-media-design/tiktok-ad-specs),
  [Quso](https://quso.ai/blog/tiktok-dimensions), [Zeely](https://zeely.ai/blog/tiktok-safe-zones/);
  stricter in-feed ad zones in [Merginit](https://merginit.com/tools/safe-zone-checker/tiktok).
- YouTube Shorts: no official pixel spec; 288 top / 672 bottom / 48 left / 192 right
  ([Merginit](https://merginit.com/tools/safe-zone-checker/youtube-shorts)) vs ~300–420 bottom and
  96–200 right ([Overseeros](https://www.overseeros.com/blog/youtube-shorts-safe-zone-guide),
  [Reap](https://reap.video/blog/short-form-video-safe-zones),
  [Kapwing overlay](https://www.kapwing.com/video-editor/youtube-shorts/safe-zone)).
- Cross-platform summaries: [AdaptlyPost 2026](https://adaptlypost.com/blog/social-media-safe-zones-2026-complete-guide),
  [Ignite](https://www.ignitesocialmedia.com/content-creation/what-are-the-safe-zones-for-tiktoks-and-instagram-reels/),
  and the user's own TikTok/Reels guide image (right icon column only in the lower half).
