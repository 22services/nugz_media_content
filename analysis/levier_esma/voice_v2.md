# Levier ESMA: the « echo » on the voice (user review of v1, 2026-12-10)

User: "Delete the echo on my voice (but great work to make it louder)". v1 voice = `voice_master.py chain
--preset lav --gain 26 --post-gain 6` (−15.4 LUFS).

## Measurements (`.claude/skills/nugz-reel-editor/scripts/echo_meter.py`)

Phrase ends (speech frame followed by ≥ 250 ms more than 25 dB down), 500 Hz–4 kHz:

| file | decay, first 150 ms | room tail 80–250 ms after (re speech) | room floor (p10) |
|---|---|---|---|
| voice_raw (lav, untouched) | −25.0 dB/100 ms | −39.8 dB | −49.9 dB |
| v1 `lav` | −19.9 | −33.8 | −38.1 |
| expander only (on v1) | −27.8 | −38.4 | −52.4 |
| **v2 `lav2`** (match EQ + expander) | −29.6 | −40.0 | −54.0 |

The v1 chain made the voice *roomier than the raw*: the two compressors and the make-up gain pull the word ends
and the room up (slower decay, +6 dB tail, +12 dB floor).

Long-term spectrum of the speech frames (1/3 octave, 0 dB at 1 kHz) vs the reel-1 v8 voice the team accepted
(`exports/v8_arcade_sfx/voice_v8.wav`): v1 had **+4.1 to +6.6 dB from 100 to 200 Hz and +3 dB at 250–315 Hz**,
the chest resonance of a lavalier clipped on the chest plus the room's low-mid build-up. Every blind Gemini note
on v1 said "boxy / hollow / distant / untreated room": that is what reads as echo. `lav2` cuts 100 Hz −3, 160 Hz −6,
280 Hz −3 (and 2 kHz −2.5, the nasal edge) and lands within ±3 dB of v8 from 125 Hz to 8 kHz.

## Tried and rejected

- **VoiceFixer** (AI speech restoration, modes 0 and 1, CPU): decay −29/−26 dB/100 ms but rated no drier by Gemini
  ("room resonance, hollow"), plus "processing artefacts, muffled highs". Not used. (UVR Roformer / WPE on reel 1:
  same conclusion, `analysis/voice_v8.md`.)
- **Gemini A/B with 4 versions in one file** (2 orders × 2 models): the ratings followed the position, not the
  version (hydrogen rated the last version heard 9/10 in both orders). Absolute ratings, one version per request,
  were consistent: all around 4.5–5.8 on "echo" because the boxiness was untouched by the expander alone, which is
  what pointed to the spectrum. The Gemini quota ran out before `lav2` could be rated; it is judged on the
  measurements above and by the user.

## Result

`exports/levier_esma/voice_lav2.wav` = voice_raw.wav → `chain --preset lav2 --gain 26 --post-gain 7`
(post-gain +1 dB over v1 to keep the loudness the user liked after the low-mid cut).
