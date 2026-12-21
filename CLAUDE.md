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
- SFX under speech: no effect within ~7 dB of the full mix while the voice talks (measure it, don't guess:
  `scripts/sfx_vs_voice.py MIX BASE VOICE RESOLVED_CUES`, 100 ms blocks); only the word-card hits and story
  beats (door slam, cash register) may stand out, and between words.

**Lessons from « Levier ESMA » (2026-12-10, `scripts/edit_levier_esma.py`, `scripts/sfx_levier_esma.sh`):**
- Slates on this shoot are « Ligne X, séquence Y » (Whisper hears "Line / L'une / Une"), grouped lines
  (« ligne 3 à 5 », « 1415 » = 14–15) and free-form voice-off slates (« plan animation IA, voix off,
  séquence N »): `takes.py` handles the first three; pick voice-off takes by hand from the transcript.
- The lavalier recorded very quietly (−44 LUFS on speech, peaks −22 dBFS) and boxy (+8 dB at 400–630 Hz,
  −7 dB at 3–6 kHz): `voice_master.py chain --preset lav --gain 26 --post-gain 6` (blind Gemini A/B winner;
  post-gain = make-up after the compressors, without it the master stalls at −21 LUFS). Ask the actor to
  record the mic hotter (peaks around −12 dBFS).
- Shot in daylight on a white wall (not the dark DA set): grade G1 in the edit script pulls it toward the DA.
- Real SFX `keep_audio` must be `"yes"` with `base_audio` stems (with `"no"` the voice and music vanish).
- The critique's `low_end` counts the VOICE's own 100–140 Hz as "bass already there": hits on a word need a
  steep (8-pole) highpass copy in `$SFX_LIBRARY/derived/`, and a sub-only boom (deep cinematic impact) is
  inaudible on a phone anyway; pick a hit with body at 150–600 Hz (`ov_boom_impact_2`).
- Its `balance` / `audibility` axes (broadband level) push SFX up under continuous speech and contradict the
  user's −7 dB rule: keep the rule, judge audibility with `--masking`, say which axes stayed under 8 and why.
- A music track's own structure is an edit tool: C.B.P.D drops at 13.23 s and breaks at 64.6–66.2 s; offset
  so the drop lands on the cut out of the hook and the break on the reel's worst moment (« tu perds 250 € »).

**Lessons from the user's review of « Levier ESMA » v1 (8/10, 2026-12-10) — fixed in v2:**
- "Delete the echo on my voice": measure it with `.claude/skills/nugz-reel-editor/scripts/echo_meter.py RAW MASTER
  exports/v8_arcade_sfx/voice_v8.wav`. Cause here: the chest lav's +4–6.6 dB at 100–315 Hz (vs the accepted v8 voice)
  and the compressors lifting the room tail 6 dB. Fix: `voice_master.py chain --preset lav2 --gain 26 --post-gain 7`
  (match EQ + downward expander). VoiceFixer (AI restore) tried too: no drier, artefacts.
- Dead air: out points from the speech envelope (Whisper stretches a take's last word over the silence after it),
  0.18–0.25 s after the last phoneme; `cut_check.py VOICE timeline.json` must show no silence ≥ 0.4 s at a cut.
- Never cut a clause out of a sentence, no freeze frame, no jump cut on the same framing; frame every line on the eyes.
- The hook leaves on its last word + ~0.6 s, with a zoom-through into the next scene.
- Don't drop a line that carries the argument without asking (line 18 was needed).
- Gemini A/B: one version per request; several versions in one file are rated by position.

Every sound must be caused by something on screen (tokens = real coins, joystick = a real stick click).
Credit the CC BY authors in the reel description (`analysis/audio_credits.md`).

**Lessons from the user's v3 brief for « Levier ESMA » (2026-12-21):**
- New animation style « Stage » (see the styles table below) replaced Arcade for this reel; captions in the style of
  https://www.instagram.com/reel/DgWv0rNBAjC/: Plus Jakarta Sans ExtraBold white, the key word in a `#f4c430` selection
  box (dark text, corner handles); word cards in Unbounded ExtraBold (fonts + OFL in `assets/fonts/`).
- Split screen « animation on top, face below »: two 1080×960 halves, a 4 px `#f4c430` seam at y 960, captions centred
  on the seam. It needs takes filmed facing the camera: here lines 6–11 and 14–15 were shot from behind (voice-off), so
  the user chose full-screen animation there. Check the angle of every take before promising a layout, and ask.
- "The mic sounds saturated": the recording was clean (kept takes peak −19.5 dBFS, no flat tops, no extra HF on loud
  frames); the grit came from the chain. A fast compressor (5 ms / 60 ms) adds ~1 % THD on a 140 Hz voice, a 2 ms / 40 ms
  limiter more when pushed. `voice_master.py chain --preset lav3 --gain 26 --post-gain 11`: gentle 2:1 (20 / 250 ms),
  phase rotator (4 allpasses at 300 Hz, −2.1 dB peaks), slow limiter (5 / 150 ms): THD 0.28 % vs 1.36 %, louder
  (−14.7 vs −15.2 LUFS), echo still off. Measure THD on a voice-like tone and the limiter's workload before shipping a chain.
  A blind Gemini test still rated « saturation » 6/10 for both lav2 and lav3 (the raw take, only amplified, 8/10):
  the user's ears on a phone decide (`exports/levier_esma/voice_AB_v2_then_v3.m4a`, loudness-matched A/B).
- Coded flat, dark scenes compress too well: at CRF 12 the picture was 11 Mb/s (under the 15 Mb/s upload-master floor);
  `edit_levier_esma_v3.py` encodes at CRF 7 (`PIC_CRF`), 15.3 Mb/s. Check `upload_master.sh check` before the sound pass.

## Animation styles — ALWAYS ask which one when the user adds a new video

When a new raw video arrives, ask the user which animation style to use (list the names
below with one line each) before building the animation scenes. Everything else in the DA
(captions, word cards, sound, `#f4c430`) stays the same whatever the style.

| Style | Look | Reference | How to render |
|---|---|---|---|
| **Grid** | Black background with a `#f4c430` dot grid; minimalist white glowing line icons, charts and outlined containers; one idea per shot. | Silence Capital — https://vm.tiktok.com/ZN8arWp6T/ | `scripts/edit_v2.py` (default, `ANIM_STYLE=grid`). Example: `exports/v3/` |
| **Arcade** | **Real 3D** (not flat drawings), like an old arcade machine: an original cute mascot (blue mini arcade cabinet, CRT face with pixel eyes, coin slot on its head) in glass display cases with thick neon edges (blue = neutral, red = refused, green = OK) on a navy stage with blue perspective laser lines and haze; gold arcade tokens as money, arcade joystick as leverage. Numbers and text are overlays in an arcade pixel font (Press Start 2P) with CRT glow and scanlines, arcade HUD on top (1UP, COMPTE…). | iv2fi — https://www.instagram.com/reel/DgLK1eZhEkS/ (made with hum.studio: Claude agents + AI-generated 3D images/video, motion-graphics overlays) | HeliosGen: one keyframe per beat with `nano-banana-pro` (later keyframes use the first as `refs` to keep the mascot), animated with `kling-3.0` (1080p, no sound). Plan template: `assets/styles/arcade/heliosgen_plan_levier.json`, mascot: `assets/styles/arcade/mascot_reference.jpg`. Then `ANIM_STYLE=arcade ARCADE_DIR=<clips> scripts/edit_v2.py`. Cost ≈ 18 credits per keyframe + ≈ 20 credits per second of Kling. Example: `exports/v4_arcade/` |
| **Stage** | Coded 2.5D motion design on a deep navy stage: a `#f4c430` perspective floor grid and floating `#f4c430` dust dots, glowing outline stick figure, gold coin stacks (money), outlined blocks with gradient fill (account / margin / position size, heights to scale), line charts that draw, calendar-style badges (coloured header + white body), ❌ / ✅ round marks, a burst on the payoff number. Headline block: small letter-spaced kicker (Unbounded SemiBold) over one huge number (Unbounded ExtraBold), a pill under it (Plus Jakarta Sans, `#f4c430` outline). Red = loss / refused, green = OK, `#f4c430` = neutral. | https://www.instagram.com/reel/DgnBMs0OMoL/ (frame by frame at 1 fps, 2026-12-21) | `scripts/stage_anim.py` (helpers, canvases `panel` 1080×960 for the top of a split screen and `full` 1080×1920 with objects ×1.3), drawn per beat on the voice's word times in the edit script (`scripts/edit_levier_esma_v3.py`: `draw1`, `draw4`, `panel`). Nothing paid. Example: `exports/levier_esma/levier_esma_v3.mp4` |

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
