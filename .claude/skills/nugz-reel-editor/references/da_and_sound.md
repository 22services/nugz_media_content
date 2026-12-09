# DA, animation styles, captions and sound — the nugz house rules and what we learned

Source of truth: `CLAUDE.md` of `22services/nugz_media_content` (read it; it wins if it differs).
This page adds the lessons from the first reel (Levier ESMA, v1 → v8, Nov–Dec 2026).

## DA
- Accent `#f4c430` (saffron): dots in the background of every animation and word card, the accent
  word in captions and cards. Background black, like the shoot (yellow desk light, monitors on).
- Word cards: black + `#f4c430` dot grid, very large Montserrat Bold, whole word inside the card
  safe box (x 180–900, y 300–1400), one impact sound on the word.
- Explainer animations must be unambiguous ("pas de place au doute"): one idea per shot, numbers
  and text drawn by the edit in the DA fonts, never by the video model. Generate AI shots
  **without text** and overlay the numbers (the doc's own advice).

## Animation styles — ask the user every time a new video arrives
| Style | Look | Render |
|---|---|---|
| **Grid** | black + `#f4c430` dot grid, minimalist white glowing line icons, charts, outlined containers (Silence Capital) | coded in the edit (`scripts/edit_v2.py`, `ANIM_STYLE=grid`); free |
| **Arcade** | **real 3D**: original blue mini-arcade-cabinet mascot in neon glass cases (blue neutral, red refused, green OK), navy stage with laser lines, gold tokens = money, joystick = leverage; Press Start 2P overlays with CRT glow, HUD | HeliosGen (`22services/22creations`, `bin/helios`): `nano-banana-pro` keyframes (refs = mascot) → `kling-3.0` 1080p, no sound; then `ANIM_STYLE=arcade ARCADE_DIR=…` |

The doc's prompt annex is written for the Grid look ("flat 2.5D, golden dots"). For Arcade, keep
each prompt's *content* (what happens) and restyle it with `assets/styles/arcade/heliosgen_plan_levier.json`
as the template. Budget rule: ask before > 4 paid generations, any 4K or ≥ 15 s shot; never
`seedance-2-mini`; resume failed runs (`--resume`), never re-run. Cost ≈ 18 credits / keyframe +
≈ 20 credits / s of Kling.

## Captions (@planfomo style)
- One word (or a short group: « 10 € », « ×400 ») at a time, centred, white, Montserrat Bold with a
  soft dark shadow; **key words in Playfair Display SemiBold Italic, `#f4c430`** — the key words
  are the doc's « Appuie X » words plus numbers. Pop-in ≈ 0.12 s.
- Position: centre y ≈ 1230, max width 720 px (see safe_zones.md). Never at y 1470–1830 again.
- Word timing from the transcript of the kept take (faster-whisper word timestamps), corrected to the
  script's spelling (« ×30 », « 667 € », « euro-dollar »).
- No captions over AI animations; captions back on the first talking shot after.

## Sound (house chain, v8)
1. **Voice first**: `scripts/voice_master.py raw` (from the cut list) → `chain --preset v8` (HPF 85,
   cuts 280/380/470 Hz for the room, 2 compressors, presence 3.2 kHz, air 9.5 kHz, de-ess) →
   `VOICE_WAV` for `audio_v3.py`. The "echo" of the user's room is boxiness, not a reverb tail: AI
   de-reverb did nothing consistent. Re-measure on a new shoot (mic distance may change): run the
   1/3-octave spectrum + a loudness-matched blind A/B before trusting the preset.
2. **Music**: dark trap / dark tech 90–100 BPM, enters after the hook, ~15 dB under the voice.
3. **SFX** (Openverse → Earshot rank + `earshot realness` on every pick → Real SFX `from_cues.py`,
   `sheet.py`, `mix.py --voice-safe --target-lufs -14`, `critique.py` until PASS, every axis ≥ 8).
   Each sound is caused by something on screen; no synthesized / game-show sounds; the hook's error
   sound comes back as a callback when the doc says so.
4. **User feedback that sets the balance**: v7 "SFX too loud vs my voice". While the voice talks no
   effect within ~7 dB of the full mix (measure: SFX track vs mix in 100 ms windows over speech);
   only word-card hits and story beats may stand out, between words. A critique "balance" FIX that
   asks to raise the whole layer is overruled by this; raise only the off-speech big sounds.
5. **Gemini review** (`scripts/gemini_review.py`, read `analysis/gemini_ears_findings.md`): good for
   voice / music / pacing and blind A/Bs on the voice alone; hallucinates "synth bleeps" from the
   picture, can't hear small foley, timestamps drift ~0.5 s. Free tier: 20 requests/day/model.
6. Freeze every version in `analysis/sound_vN/` (+ `scripts/sfx_vN.sh`) so it rebuilds bit-for-bit;
   credit CC BY authors in the description (`analysis/audio_credits.md`).

## Compliance (finance, France)
Educational only: no broker names, logos (blur them in screenshots) or affiliate links; loi
n° 2023-451 restricts promoting high-risk products. No promise of gains.

## Shooting advice to give back when the sound is weak
Mic 10–15 cm from the mouth, out of frame (a €15–25 wired lavalier on the phone is the biggest
win), something soft in front of the speaker (behind the camera), a towel on the desk; door open
only if it is quiet outside. Same mic position for every block.
