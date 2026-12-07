# nugz_media_content — reel editing workspace

Raw footage lives in GitHub Releases (never in git). `scripts/fetch_original.sh` restores it
read-only with a SHA-256 check. Never modify, rename or transcode files in `original/`;
everything derived goes to `exports/`.

## DA (direction artistique) — applies to EVERY nugz reel

Set by the team on 2026-11-20 (script "Levier ESMA ×30 vs ×400"):

- **Accent colour: `#f4c430`** (saffron yellow). Used for the **dots in the background** of
  every motion-graphics / "animation IA" scene and of the big word cards (e.g. « LA MARGE »).
- **Background: black**, matching the shoot (yellow desk lighting, monitors on, no background
  light).
- **Explainer animations ("animation IA")** use one of the named styles below. They must
  be crisp and unambiguous ("pas de place au doute"). Numbers and text are drawn in the edit,
  never left to an AI video model.
- **Big word cards**: DA background (black + `#f4c430` dots), very large type inside the real
  9:16 safe area, with an impact sound on the word.
- **Captions**: highly readable, in the @planfomo reel style
  (https://www.instagram.com/reel/DfCo1fKslwY/): one word or short group at a time,
  centred, white, with an italic serif accent on key words. Readable fonts list:
  https://www.tiktok.com/@ben_films/video/7322520525169872161 (Montserrat, Avenir Next,
  Barlow, The Bold Font, Fava Black, Made Soulmaze, Rubik, Minion Pro).
- **Sound** (team feedback 2026-11-21: synthesized sounds "look cheap"): only real
  recorded SFX (Openverse/Freesound and Mixkit, realness-checked with Earshot; see the Sound kit
  section and `analysis/audio_credits.md`), peak-aligned on the cuts; no
  game-show buzzers. Music: dark trap / dark tech beat around 90–100 BPM, the trading-reel
  sound of the references, entering after the hook, ducked ~15 dB under the voice.

## Sound kit — Openverse + Earshot + Real SFX (free, set up 2026-12-07)

From the @gregoire.ia reel "BRUITAGE" (Claude can't hear, so it picks SFX blind). Install in a fresh
container with `bash scripts/setup_sound_tools.sh`. Workflow for every reel's SFX layer:

1. **Openverse** — `python3 -I scripts/openverse.py get "coins dropping" --to ~/sfx_library/openverse/coin`
   (no key; only CC0 / PDM / CC BY are accepted; the manifest keeps the licence and author of each file).
2. **Earshot** (MCP server `earshot` in `.mcp.json`, CLI `earshot`) — `earshot rank "<what the picture
   shows>" <folder>` to choose by listening; **`earshot realness` on every pick: a "likely
   code-synthesized" file is never used** (that is the "cheap" sound the team rejected);
   `earshot timeline FILM.mp4` to check sync after the mix.
3. **Real SFX** (skill `real-sfx`) — event list from the edit's own timeline → `from_cues.py --ui library` →
   `sheet.py set id=…` with Earshot's picks → `mix.py --voice-safe --target-lufs -14` → `critique.py` until
   **PASS** (every axis ≥ 8). Freeze the result like `analysis/sound_v5/` (cue sheet with file paths +
   library manifest) so `scripts/sfx_v5.sh` rebuilds it bit-for-bit.

4. **Gemini review** — `python3 -I scripts/gemini_review.py FILM.mp4 --out review.json` (picture + sound, 4 fps,
   TRUSTED only if it transcribed the hook and read the on-screen words). **Read
   `analysis/gemini_ears_findings.md` first**: it is reliable for voice, music and pacing, but with the
   picture it hallucinates "synth bleeps / buzzers" (visual priming), cannot hear small high-frequency
   foley in a dense mix, and its timestamps drift ~0.5 s. Act on a "cheap sound" claim only if Earshot
   realness AND Gemini on the soloed SFX layer agree; judge audibility with `mix.py --masking`; place
   sounds from the frames, never from Gemini's times. The user's ears on a phone stay the final judge.
5. Build each version from a frozen folder: `bash scripts/sfx_build.sh analysis/sound_vN MUSIC OUT`
   (`cue_sheet.json`, `library_manifest.jsonl`, `base.env` with the audio_v3 settings, `VOICE_WAV` and
   `MIX_ARGS`). Current: **v8** (`scripts/sfx_v8.sh`: remastered voice + SFX under the voice).

**Voice** (user feedback on v7, 2026-12-07: "SFX too loud vs my voice, the voice has an echo"):
- Remaster the voice first: `scripts/voice_master.py raw` then `chain --preset v8` (room EQ 280/380/470 Hz
  cuts, 2-stage compression, presence 3.2 kHz, air 9.5 kHz, de-ess), passed to `audio_v3.py` as `VOICE_WAV`.
  The "echo" of this room is short small-room colour (boxiness 250–500 Hz), not a reverb tail: AI de-reverb
  (UVR Roformer, WPE) removed nothing consistent; EQ won the blind tests (`analysis/voice_v8.md`).
- SFX under speech: no effect within ~7 dB of the full mix while the voice talks (measure it, don't guess);
  only the word-card hits and story beats (door slam, cash register) may stand out, and between words.

Every sound must be caused by something on screen (tokens = real coins, joystick = a real stick click).
Credit the CC BY authors in the reel description (`analysis/audio_credits.md`).

## Animation styles — ALWAYS ask which one when the user adds a new video

When a new raw video arrives, ask the user which animation style to use (list the names
below with one line each) before building the animation scenes. Everything else in the DA
(captions, word cards, sound, `#f4c430`) stays the same whatever the style.

| Style | Look | Reference | How to render |
|---|---|---|---|
| **Grid** | Black background with a `#f4c430` dot grid; minimalist white glowing line icons, charts and outlined containers; one idea per shot. | Silence Capital — https://vm.tiktok.com/ZN8arWp6T/ | `scripts/edit_v2.py` (default, `ANIM_STYLE=grid`). Example: `exports/v3/` |
| **Arcade** | **Real 3D** (not flat drawings), like an old arcade machine: an original cute mascot (blue mini arcade cabinet, CRT face with pixel eyes, coin slot on its head) in glass display cases with thick neon edges (blue = neutral, red = refused, green = OK) on a navy stage with blue perspective laser lines and haze; gold arcade tokens as money, arcade joystick as leverage. Numbers and text are overlays in an arcade pixel font (Press Start 2P) with CRT glow and scanlines, arcade HUD on top (1UP, COMPTE…). | iv2fi — https://www.instagram.com/reel/DgLK1eZhEkS/ (made with hum.studio: Claude agents + AI-generated 3D images/video, motion-graphics overlays) | HeliosGen: one keyframe per beat with `nano-banana-pro` (later keyframes use the first as `refs` to keep the mascot), animated with `kling-3.0` (1080p, no sound). Plan template: `assets/styles/arcade/heliosgen_plan_levier.json`, mascot: `assets/styles/arcade/mascot_reference.jpg`. Then `ANIM_STYLE=arcade ARCADE_DIR=<clips> scripts/edit_v2.py`. Cost ≈ 18 credits per keyframe + ≈ 20 credits per second of Kling. Example: `exports/v4_arcade/` |

To add a style: give it a short name, add a row here, and add a `scene_anim_<name>` renderer
selected by `ANIM_STYLE` in the edit script. Study a reference frame by frame (1 fps) before naming it:
"3D" in a reference means real rendered 3D, never flat 2D shapes with gradients.

## Video generation

HeliosGen (repo `22services/22creations`, `bin/helios`) and its rules apply: budget rule
(ask before more than 4 paid generations, or any 4K / ≥ 15 s shot), resume rather than
re-run failed jobs, never use `seedance-2-mini`.

## Compliance (finance content, France)

Educational framing only: no broker names, logos or affiliate links. The 2023 influencer law
(loi n° 2023-451) restricts the promotion of high-risk products (some CFDs, Forex).
