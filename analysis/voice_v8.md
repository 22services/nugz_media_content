# Voice remaster + SFX balance — v8 (2026-12-07)

User feedback on v7 (≈7/10): "the SFX are still too loud compared to my voice, and my voice needs a remaster:
we hear like an echo".

## What the "echo" is
- **No echo added by the edit**: impulse response raw cut voice → v7 mix (and → v3) is a single tap (no
  doubling, no delay); only the room the shoot was recorded in.
- **No long reverb tail**: four AI de-reverb models (UVR MelBand/BS Roformer, UVR-DeEcho-DeReverb, FoxJoy)
  removed −48 to −58 dB; WPE (nara_wpe, 10–20 taps) −24 to −34 dB, with no measurable change in word-end decay.
- **Small-room colour**: long-term 1/3-octave spectrum has a broad +4…+9 dB bump at 250–500 Hz over 1 kHz and a
  top that falls 12 dB from 2.5 to 8 kHz (veiled). Gemini, blind on the voice alone: "small-room boxiness,
  early reflections, mic at 30–50 cm"; its chain (HPF 85 Hz, −3.5 dB 280 Hz, −2.5 dB 460 Hz, presence 3.2 kHz,
  air 9.5 kHz, de-ess 6.5 kHz, two compressors) matches the MuseHub / Cedar / Audiospectra / Orphiq guides.
- **v7's compressor lifted that room** between words (+3 dB decay level vs raw at 1 kHz).

## Blind A/B (loudness-matched to −16 LUFS, 4 versions, 2 orders, 2 Gemini models, 3 valid runs)
| version | ranks | mean |
|---|---|---|
| **v8 chain** (EQ + 2 compressors + presence/air + de-ess) | 1, 3, 1 | **1.7** |
| gentle (same EQ, one compressor) | 2, 2, 2 | 2.0 |
| WPE de-reverb + gentle | 4, 1, 3 | 2.7 |
| v7 voice (HPF 80 + compressor) | 3, 4, 4 | 3.7 — "untreated room, boxy" every time |

## SFX under the voice (100 ms windows while the voice talks, SFX track vs full mix)
| | 90th pct | loudest | windows above −8 dB |
|---|---|---|---|
| v7 | −6.9 dB | −0.9 dB (cash register over "trade ouvert") | 12 |
| v8 | −10.3 dB | −6.9 dB | 2 |

Real SFX critique: PASS, lowest axis 8.5 (balance 10, speech 10). The user's ears on a phone stay the judge.

Blind mix A/B v7 vs v8 (gemini-3.8-flash, 0–20 s + 18–38 s of each, v7 first): voice 6.5 → **8.0**, SFX balance
6.0 → **8.5** ("v7's impacts poke out and compete with speech; v8 sits the SFX beneath the vocal without losing
energy"), overall 6.5 → **8.5**. The reversed order timed out (free-tier 503/quota), so this is one run only.
