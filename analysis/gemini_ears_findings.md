# Can Gemini be the ears of the edit? — tested 2026-12-07 on the arcade reel (v5 → v7)

Model: `gemini-4-hydrogen` (free tier), `scripts/gemini_review.py` (picture + sound, 4 fps) and blind
variants (same soundtrack over a black picture; one layer alone). Proof of hearing passed every time
(hook transcribed 96 %, on-screen words 75 %), so the model did receive the audio.

## What it got right
- **Voice and music, macro level**: transcription, music style/BPM/entry after the hook, the dry hook.
- **One real DA breach**: the Mixkit "Sci-Fi reject notification" on TRADE IMPOSSIBLE is a designed UI
  buzzer (Earshot: "pro-produced", 0.95) — the DA bans game-show buzzers. Replaced in v7 by a real
  metal door slam (Freesound, CC0).
- **A real bell that sounds fake is still cheap**: the till bell on TRADE OUVERT was a real recording
  (Earshot 0.98) but read as a "synth chime" even soloed. Replaced in v6 by a mechanical cash register.

## What it got wrong — do not act on these without a second check
| Claim (full mix, with picture) | Check | Result |
|---|---|---|
| "Synthesized coins / 8-bit bleeps" in the arcade section | Same model on the SFX layer alone | Rated real recordings |
| "Game-show buzzer at ~30 s" | Blind (black picture), v5 and v7 | "No buzzer" — and in v7 the buzzer no longer exists, yet the picture review still reports it |
| "Music cuts abruptly at 38.4 s" | Music stem levels | No cut, only ducking under the voice |
| Score 5–6/10 | v5, v6, v7 (two runs each) | Unchanged by any fix: not a usable metric |

- **Visual priming**: with an arcade on screen it describes what an arcade *should* sound like.
- **It cannot hear small high-frequency foley in a dense mix**: blind, it detected 2 effects in v5/v6
  and 3–4 in v7, while Real SFX's masking model (critical bands) rates 27/30 (v5) and 29/31 (v7) cues
  clearly audible for a human ear. Its audio is downsampled to a low-bitrate mono stream, which removes
  the 4–10 kHz transients that coins and clicks are made of.
- **Timestamps drift by ~0.3–0.9 s**: never place or move a sound from its times; use the frames.
- Blind, it labels every clean effect "synthesized", recorded whooshes included.

## How to use it from now on
1. Gemini picture review → only for voice intelligibility, music, pacing, and as a list of *suspects*.
2. A "cheap / synthesized" suspect counts only if it survives **both** `earshot realness` and Gemini on
   the **soloed SFX layer** (`ask.py`-style call on picture + sfx track).
3. Audibility → `mix.py --masking` (Real SFX masking model), not Gemini.
4. Final judge: a human on a phone, blind A/B of the moments the critique lists.
